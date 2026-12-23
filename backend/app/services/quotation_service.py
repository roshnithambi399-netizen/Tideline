import math
from .. import db
from ..agents.route_agent import RouteAgent
from ..agents.pricing_agent import PricingAgent
from ..agents.margin_agent import MarginAgent
from ..agents.customs_agent import CustomsAgent
from ..agents.weather_agent import WeatherAgent
from . import geo, email_service as es

route_agent, pricing_agent, margin_agent, customs_agent, weather_agent = RouteAgent(), PricingAgent(), MarginAgent(), CustomsAgent(), WeatherAgent()

CO2_KG_PER_TEU_KM = 0.045      # editable assumption (sea freight, per container per km)
CO2_T_PER_STOP = 0.02          # extra handling emissions per transshipment stop, per container

def co2_per_container(distance_nm, stops):
    return round(distance_nm * 1.852 * CO2_KG_PER_TEU_KM / 1000 + CO2_T_PER_STOP * stops, 3)

def get_override(route_id):
    """Route-specific override wins over the global one."""
    r = db.one("SELECT * FROM margin_overrides WHERE scope=?", (route_id,)) or db.one("SELECT * FROM margin_overrides WHERE scope='global'")
    return r

def price_route(route, containers, green_offset, ov=None, quote_override=None):
    """All money maths in one place. quote_override (per quotation) beats route/global override."""
    ov = ov or {}
    if quote_override:
        ov = {**ov, **{k: v for k, v in quote_override.items() if v is not None}}
    c = pricing_agent.cost(route["route_id"], route["base_freight_usd"], ov)
    margin = ov.get("margin_percent") if ov.get("margin_percent") is not None else c["csv_margin_percent"]
    m = margin_agent.price(c["demand_adjusted_cost_usd"], margin)
    n = int(containers)
    co2_c = co2_per_container(route["distance_nm"], route["transshipments"])
    co2_t = round(co2_c * n, 3)
    rate = float(db.setting("offset_per_tonne_usd", "15"))
    offset = round(co2_t * rate, 2) if green_offset else 0.0
    freight_total = round(m["selling_price_usd"] * n, 2)
    return {"per_container": {**c, **m}, "containers": n, "cost_total_usd": round(c["demand_adjusted_cost_usd"] * n, 2),
            "profit_total_usd": round(m["profit_usd"] * n, 2), "freight_total_usd": freight_total, "offset_usd": offset,
            "total_usd": round(freight_total + offset, 2), "co2_per_container_t": co2_c, "co2_total_t": co2_t,
            "offset_rate_usd_per_t": rate, "margin_percent": m["margin_percent"]}

def _lane_for(origin, destination, route, min_dist):
    variant = "direct"
    if geo.has_variants(origin, destination) and route["distance_nm"] > 1.25 * min_dist: variant = "cape"
    return geo.lane(origin, destination, variant)

def risk_level(weather_pts, customs_status):
    score = weather_pts + (0 if customs_status == "Valid" else 2 if customs_status == "Warning" else 6)
    lvl = "HIGH" if (customs_status == "Restricted" or score >= 12) else "MEDIUM" if score >= 8 else "LOW"
    return lvl, score

def compare(origin, destination, cargo, containers=1, green_offset=False):
    routes = route_agent.find(origin, destination)
    if not routes: return None
    min_dist = min(r["distance_nm"] for r in routes)
    out = []
    for r in routes:
        rid = r["route_id"]
        p = price_route(r, containers, green_offset, get_override(rid))
        w = weather_agent.assess(rid); cu = customs_agent.check(rid, cargo)
        lvl, score = risk_level(w["risk_points"], cu["status"])
        lane = _lane_for(origin, destination, r, min_dist)
        hubs = geo.pick_hubs(lane["points"], int(r["transshipments"]), origin, destination) if lane else []
        for h in hubs:
            h["congestion"] = geo.estimated_congestion(h["name"], rid)
        out.append({"route_id": rid, "route_type": r["route_type"], "distance_nm": int(r["distance_nm"]), "transit_days": int(r["transit_days"]),
                    "stops": int(r["transshipments"]), "base_freight_usd": float(r["base_freight_usd"]), "score": round(r["route_score"], 1),
                    "score_breakdown": {"transit": round(r["transit_score"], 1), "distance": round(r["distance_score"], 1), "stops": round(r["transshipment_score"], 1)},
                    "price": p, "total_usd": p["total_usd"], "co2_total_t": p["co2_total_t"], "co2_per_container_t": p["co2_per_container_t"],
                    "weather": w, "customs": cu, "risk_level": lvl, "risk_score": score, "restricted": cu["restricted"] or cu["status"] == "Restricted",
                    "lane": lane, "hubs": hubs})
    eligible = [r for r in out if not r["restricted"]] or []
    best = max(eligible, key=lambda r: (r["score"], -int(r["route_id"][1:]))) if eligible else None
    def winners(key, pool):
        if not pool: return set()
        m = min(r[key] for r in pool); return {r["route_id"] for r in pool if r[key] == m}
    B = {"Cheapest": winners("total_usd", eligible), "Fastest": winners("transit_days", eligible),
         "Lowest CO2": winners("co2_total_t", eligible), "Lowest Risk": winners("risk_score", eligible)}
    for r in out:
        r["badges"] = (["Best overall"] if best and r["route_id"] == best["route_id"] else []) + [k for k, v in B.items() if r["route_id"] in v]
        if best:
            r["diff_vs_best"] = {"price_usd": round(r["total_usd"] - best["total_usd"], 2), "days": r["transit_days"] - best["transit_days"],
                                 "co2_t": round(r["co2_total_t"] - best["co2_total_t"], 3)}
    groups = {}
    for r in out:
        if r["lane"]: groups.setdefault(r["lane"]["label"] + "|" + ",".join(r["lane"]["via"]), []).append(r["route_id"])
    for r in out:
        if r["lane"]:
            same = groups[r["lane"]["label"] + "|" + ",".join(r["lane"]["via"])]
            r["shares_lane_with"] = [x for x in same if x != r["route_id"]]
    return {"origin": origin, "destination": destination, "cargo": cargo, "containers": int(containers), "green_offset": bool(green_offset),
            "best_route_id": best["route_id"] if best else None, "why_best": _why(best, out) if best else "Every route for this cargo is restricted. Please contact us.",
            "routes": out, "origin_pos": geo.PORTS.get(origin), "destination_pos": geo.PORTS.get(destination),
            "note": "Sea lanes and port congestion are estimates, not live vessel data."}

def _why(best, routes):
    n = len(routes)
    if n == 1: return f"{best['route_id']} is the only route for this trip."
    reasons = []
    if best["stops"] == min(r["stops"] for r in routes): reasons.append(f"fewest stops ({best['stops']})")
    if best["transit_days"] == min(r["transit_days"] for r in routes): reasons.append(f"fastest ({best['transit_days']} days)")
    elif best["transit_days"] <= sorted(r["transit_days"] for r in routes)[max(0, n // 2 - 1)]: reasons.append(f"quick ({best['transit_days']} days)")
    if best["distance_nm"] == min(r["distance_nm"] for r in routes): reasons.append("shortest distance")
    if not reasons: reasons.append("the best mix of time, distance and stops")
    return f"{best['route_id']} ranks first because it has " + ", ".join(reasons) + "."

# ---------- quotations ----------
STATUSES = ["Pending", "Under review", "Approved", "Rejected", "Cancelled"]
STAGES = ["Ordered", "Shipped / In Transit", "Out for Delivery", "Delivered"]

def next_ref():
    import datetime as dt
    n = (db.one("SELECT COUNT(*) c FROM quotations") or {"c": 0})["c"] + 1
    return f"TL-{dt.date.today().year}-{n:04d}"

def audit(qid, actor, action, note=""):
    db.run("INSERT INTO audit(quote_id,at,actor,action,note) VALUES(?,?,?,?,?)", (qid, db.now(), actor, action, note))

def notify(email, title, body, link="", mail=True):
    """In-app notification, plus an e-mail copy (set mail=False when the caller sends its own e-mail)."""
    db.run("INSERT INTO notifications(user_email,title,body,link,at) VALUES(?,?,?,?,?)", (email, title, body, link, db.now()))
    if mail: es.send_notice(email, title, body, link)

def create_quote(user_email, data):
    cmp_ = compare(data["origin"], data["destination"], data["cargo"], data["containers"], data.get("green_offset"))
    if not cmp_: raise ValueError("No routes for this trip.")
    r = next((x for x in cmp_["routes"] if x["route_id"] == data["route_id"]), None)
    if not r: raise ValueError("That route does not belong to this trip.")
    if r["restricted"]: raise ValueError("This cargo is restricted on that route and cannot be quoted online. Please choose another route or contact us.")
    p = r["price"]; ref = next_ref()
    docs = data.get("docs") or {}
    qid = db.run("""INSERT INTO quotations(ref,user_email,origin,destination,cargo,containers,route_id,green_offset,status,breakdown,route_snapshot,total_usd,cost_usd,profit_usd,co2_t,offset_usd,
        margin_percent,docs,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (ref, user_email, data["origin"], data["destination"], data["cargo"], int(data["containers"]), r["route_id"], 1 if data.get("green_offset") else 0, "Pending",
         db.j(p), db.j({k: r[k] for k in ("route_id", "distance_nm", "transit_days", "stops", "lane", "hubs", "weather", "customs", "risk_level", "score", "badges")}),
         p["total_usd"], p["cost_total_usd"], p["profit_total_usd"], p["co2_total_t"], p["offset_usd"], p["margin_percent"], db.j(docs), (data.get("notes") or "")[:500], db.now(), db.now()))
    audit(qid, user_email, "Submitted", f"Route {r['route_id']}, {data['containers']} x {data['cargo']}")
    return qid

def recompute_quote(qid, margin=None, fuel_extra=None, risk_extra=None, save=False, actor=None):
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    route = route_agent.routes[route_agent.routes.route_id == q["route_id"]].iloc[0].to_dict()
    qo = {"margin_percent": margin if margin is not None else q["margin_percent"],
          "fuel_extra_percent": fuel_extra if fuel_extra is not None else q["fuel_extra_percent"],
          "risk_extra_usd": risk_extra if risk_extra is not None else q["risk_extra_usd"]}
    p = price_route(route, q["containers"], bool(q["green_offset"]), None, qo)
    if save:
        db.run("UPDATE quotations SET breakdown=?,total_usd=?,cost_usd=?,profit_usd=?,margin_percent=?,fuel_extra_percent=?,risk_extra_usd=?,offset_usd=?,updated_at=? WHERE id=?",
               (db.j(p), p["total_usd"], p["cost_total_usd"], p["profit_total_usd"], p["margin_percent"], qo["fuel_extra_percent"], qo["risk_extra_usd"], p["offset_usd"], db.now(), qid))
    return p
