import os, secrets, json, re, csv, io, datetime as dt, threading, pandas as pd, math, sqlite3, tempfile, zipfile
from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from . import db, security, security as sec
from .services import otp_service as otp, quotation_service as qs, gemini_service as gem, geo, pdf_service, email_service as es
from .agents.base import STATS, DATA_DIR
from .agents.route_agent import RouteAgent
from .agents.pricing_agent import PricingAgent
from .agents.weather_agent import WeatherAgent
from .agents.customs_agent import CustomsAgent

# =========================================================
# SIGN-IN AND PROFILE
# =========================================================
auth_router = APIRouter(prefix="/api/auth", tags=["auth"])

class SignUp(BaseModel): email: str; password: str; name: str = ""; company: str = ""; phone: str; portal: str = "user"
class Login(BaseModel): email: str; password: str; portal: str = "user"
class Verify(BaseModel): email: str; otp: str; portal: str = "user"
class Email(BaseModel): email: str; purpose: str = "login"
class Reset(BaseModel): email: str; otp: str; new_password: str
class ChangePw(BaseModel): current_password: str; new_password: str
class Profile(BaseModel): name: str = ""; company: str = ""; phone: str = ""

def _otp(email, purpose):
    try: otp.send_otp(email, purpose)
    except otp.OtpError as e: raise HTTPException(e.status, str(e))

def _check_otp(email, purpose, code):
    try: otp.verify_otp(email, purpose, code)
    except otp.OtpError as e: raise HTTPException(e.status, str(e))

@auth_router.post("/signup")
def signup(b: SignUp):
    e = b.email.strip().lower(); admin = b.portal == "admin"
    if not sec.valid_email(e): raise HTTPException(400, "Please enter a valid e-mail address.")
    if not sec.strong(b.password): raise HTTPException(400, "Password needs at least 8 characters with letters and numbers.")
    if not b.name.strip(): raise HTTPException(400, "Please enter your name.")
    if not admin and not b.company.strip(): raise HTTPException(400, "Please enter your company name.")
    try: phone = sec.normalize_phone(b.phone)
    except ValueError as x: raise HTTPException(400, str(x))
    company = "Tideline" if admin else b.company.strip(); role = "admin" if admin else "user"
    ex = db.one("SELECT * FROM users WHERE email=?", (e,))
    if ex and ex["verified"]: raise HTTPException(409, "This e-mail already has an account. Please sign in.")
    if ex and ex["role"] != role: raise HTTPException(409, "This e-mail is already used for the other kind of account.")
    if ex: db.run("UPDATE users SET password_hash=?,name=?,company=?,phone=? WHERE email=?", (sec.hash_pw(b.password), b.name.strip(), company, phone, e))
    else: db.run("INSERT INTO users(email,password_hash,name,company,phone,role,verified,approved,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                 (e, sec.hash_pw(b.password), b.name.strip(), company, phone, role, 0, 0 if admin else 1, db.now()))
    _otp(e, "signup"); return {"otp_sent": True, "message": f"We sent a 6-digit code to {e}."}

@auth_router.post("/signup/verify")
def signup_verify(b: Verify):
    e = b.email.strip().lower(); _check_otp(e, "signup", b.otp)
    u0 = db.one("SELECT * FROM users WHERE email=?", (e,))
    if u0 and u0["role"] == "admin" and not u0["approved"]:
        db.run("UPDATE users SET verified=1 WHERE email=?", (e,))
        from .services import quotation_service as qs
        for m in db.q("SELECT email FROM users WHERE is_main_admin=1"):
            qs.notify(m["email"], "New admin request", f"{u0['name'] or e} ({e}) asked for admin access. Open People to approve or reject.", "/admin/people")
        return {"pending": True, "message": "E-mail confirmed. The main admin must approve your request before you can sign in. We will e-mail you."}
    db.run("UPDATE users SET verified=1,last_login=? WHERE email=?", (db.now(), e))
    u = db.one("SELECT * FROM users WHERE email=?", (e,)); return {"token": sec.make_token(u), "user": sec.public_user(u)}

@auth_router.post("/login")
def login(b: Login, request: Request):
    e = b.email.strip().lower(); sec.throttle(f"login:{e}:{request.client.host if request.client else ''}")
    u = db.one("SELECT * FROM users WHERE email=?", (e,))
    if not u and b.portal != "admin": raise HTTPException(404, "No account found for this e-mail. Please register first.")
    if not u or not sec.check_pw(b.password, u["password_hash"]): raise HTTPException(401, "E-mail or password is not correct.")
    if not u["verified"]: raise HTTPException(403, "Please finish creating your account first (use Create account again to get a new code).")
    if not u["active"]: raise HTTPException(403, "This account has been switched off. Please contact the admin.")
    if u["role"] == "admin" and u.get("approved") == 0: raise HTTPException(403, "Your admin request is waiting for the main admin to approve it.")
    if b.portal == "admin" and u["role"] != "admin": raise HTTPException(403, "This is not an admin account. Please use the customer sign-in.")
    if b.portal == "user" and u["role"] == "admin": raise HTTPException(403, "This is an admin account. Please use the Admin sign-in.")
    _otp(e, "login"); return {"otp_sent": True, "message": f"We sent a 6-digit code to {e}."}

@auth_router.post("/login/verify")
def login_verify(b: Verify):
    e = b.email.strip().lower(); u = db.one("SELECT * FROM users WHERE email=?", (e,))
    if not u: raise HTTPException(401, "Account not found.")
    if (b.portal == "admin") != (u["role"] == "admin"): raise HTTPException(403, "Wrong sign-in page for this account.")
    _check_otp(e, "login", b.otp); db.run("UPDATE users SET last_login=? WHERE email=?", (db.now(), e))
    return {"token": sec.make_token(u), "user": sec.public_user(u)}

@auth_router.post("/resend")
def resend(b: Email):
    e = b.email.strip().lower()
    if b.purpose not in ("login", "signup", "reset"): raise HTTPException(400, "Bad request.")
    if db.one("SELECT 1 FROM users WHERE email=?", (e,)): _otp(e, b.purpose)
    return {"otp_sent": True, "message": "If the account exists, a new code is on its way."}

@auth_router.post("/forgot")
def forgot(b: Email):
    e = b.email.strip().lower()
    u = db.one("SELECT * FROM users WHERE email=? AND verified=1", (e,))
    if u: _otp(e, "reset")
    return {"otp_sent": True, "message": "If that e-mail has an account, we sent a code to it."}

@auth_router.post("/reset")
def reset(b: Reset):
    e = b.email.strip().lower()
    if not sec.strong(b.new_password): raise HTTPException(400, "Password needs at least 8 characters with letters and numbers.")
    _check_otp(e, "reset", b.otp); db.run("UPDATE users SET password_hash=? WHERE email=?", (sec.hash_pw(b.new_password), e)); return {"ok": True}

@auth_router.get("/me")
def me(u=Depends(sec.current_user)): return sec.public_user(u)

@auth_router.put("/profile")
def profile(b: Profile, u=Depends(sec.current_user)):
    phone = ""
    if b.phone.strip():
        try: phone = sec.normalize_phone(b.phone)
        except ValueError as x: raise HTTPException(400, str(x))
    db.run("UPDATE users SET name=?,company=?,phone=? WHERE email=?", (b.name.strip(), b.company.strip(), phone, u["email"]))
    return sec.public_user(db.one("SELECT * FROM users WHERE email=?", (u["email"],)))

@auth_router.post("/change-password")
def change_pw(b: ChangePw, u=Depends(sec.current_user)):
    if not sec.check_pw(b.current_password, u["password_hash"]): raise HTTPException(400, "Current password is not correct.")
    if not sec.strong(b.new_password): raise HTTPException(400, "Password needs at least 8 characters with letters and numbers.")
    db.run("UPDATE users SET password_hash=? WHERE email=?", (sec.hash_pw(b.new_password), u["email"])); return {"ok": True}


# =========================================================
# CUSTOMER
# =========================================================
user_router = APIRouter(prefix="/api", tags=["user"])
HIDE = {"profit_usd", "margin_percent", "csv_margin_percent", "demand_adjusted_cost_usd", "operating_cost_usd"}

def clean_price(p):
    """Customers never see our cost or profit."""
    pc = {k: v for k, v in p["per_container"].items() if k not in HIDE}
    return {"per_container": pc, "containers": p["containers"], "freight_total_usd": p["freight_total_usd"], "offset_usd": p["offset_usd"], "total_usd": p["total_usd"],
            "co2_per_container_t": p["co2_per_container_t"], "co2_total_t": p["co2_total_t"], "offset_rate_usd_per_t": p["offset_rate_usd_per_t"]}

def clean_compare(c):
    for r in c["routes"]: r["price"] = clean_price(r["price"])
    return c

class Trip(BaseModel): origin: str; destination: str; cargo: str; containers: int = 1; green_offset: bool = False
class NewQuote(Trip): route_id: str; docs: dict = {}; notes: str = ""
class Chat(BaseModel): message: str; history: list = []; context: dict = {}
class Text(BaseModel): text: str

def check_trip(t):
    if not 1 <= t.containers <= 500: raise HTTPException(400, "Containers must be between 1 and 500.")
    if t.cargo not in qs.customs_agent.cargos: raise HTTPException(400, "Unknown cargo type.")

@user_router.get("/meta")
def meta():
    c = qs.route_agent.cities()
    ann = db.q("SELECT text FROM announcements WHERE active=1 ORDER BY id DESC LIMIT 3")
    return {**c, "cargos": qs.customs_agent.cargos, "routes_count": len(qs.route_agent.routes), "ports_count": len(geo.PORTS),
            "email_ready": es.is_configured(), "gemini_ready": gem.is_configured(), "announcements": [a["text"] for a in ann],
            "offset_rate": float(db.setting("offset_per_tonne_usd", "15")), "stages": qs.STAGES}

@user_router.post("/compare")
def compare(t: Trip, u=Depends(sec.current_user)):
    check_trip(t); c = qs.compare(t.origin, t.destination, t.cargo, t.containers, t.green_offset)
    if not c: raise HTTPException(404, "We have no routes for that trip yet.")
    return clean_compare(c)

@user_router.get("/weather")
def weather(origin: str, destination: str, u=Depends(sec.current_user)):
    rs = qs.route_agent.find(origin, destination)
    if not rs: raise HTTPException(404, "No routes for that trip.")
    return [{**qs.weather_agent.assess(r["route_id"]), "transit_days": int(r["transit_days"]), "stops": int(r["transshipments"])} for r in rs]

def _mine(qid, u):
    q = db.one("SELECT * FROM quotations WHERE id=? AND user_email=?", (qid, u["email"]))
    if not q: raise HTTPException(404, "Quotation not found.")
    return q

def _view(q, full=False):
    d = {k: q[k] for k in ("id", "ref", "origin", "destination", "cargo", "containers", "route_id", "green_offset", "status", "total_usd", "co2_t", "offset_usd", "admin_remarks",
                           "valid_until", "tracking_stage", "exception_note", "created_at", "updated_at", "decided_at", "notes")}
    if full:
        d["price"] = clean_price(json.loads(q["breakdown"])); d["route"] = json.loads(q["route_snapshot"]); d["docs"] = json.loads(q["docs"] or "{}")
        d["timeline"] = [a for a in db.q("SELECT at,actor,action,note FROM audit WHERE quote_id=? ORDER BY id", (q["id"],)) if a["action"] in ("Submitted", "Viewed by admin", "Approved", "Rejected", "Cancelled")]
        for a in d["timeline"]:
            if a["action"] == "Viewed by admin": a["action"] = "Under review"
            if a["actor"] != q["user_email"]: a["actor"] = "Tideline team"
        d["tracking"] = db.q("SELECT stage,note,at FROM tracking WHERE quote_id=? ORDER BY id", (q["id"],))
        d["stages"] = qs.STAGES
    return d

@user_router.post("/quotes")
def create_quote(b: NewQuote, u=Depends(sec.current_user)):
    check_trip(b)
    try: qid = qs.create_quote(u["email"], b.model_dump())
    except ValueError as e: raise HTTPException(400, str(e))
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    for a in db.q("SELECT email FROM users WHERE role='admin' AND active=1"): qs.notify(a["email"], "New quotation request", f"{q['ref']}: {q['origin']} to {q['destination']}", "/admin/requests")
    qs.notify(u["email"], "Quotation submitted", f"Thank you. Your quotation {q['ref']} ({q['origin']} to {q['destination']}, {q['containers']} x {q['cargo']}, total ${q['total_usd']:,.2f}) was received and is waiting for review. We will e-mail you when it is decided.", f"/app/quotes/{qid}")
    return _view(q, True)

@user_router.get("/quotes")
def mine(u=Depends(sec.current_user)):
    return [_view(q) for q in db.q("SELECT * FROM quotations WHERE user_email=? ORDER BY id DESC", (u["email"],))]

@user_router.get("/quotes/{qid}")
def one(qid: int, u=Depends(sec.current_user)): return _view(_mine(qid, u), True)

@user_router.post("/quotes/{qid}/cancel")
def cancel(qid: int, u=Depends(sec.current_user)):
    q = _mine(qid, u)
    if q["status"] not in ("Pending", "Under review"): raise HTTPException(400, "Only quotations that are still waiting can be cancelled.")
    db.run("UPDATE quotations SET status='Cancelled',updated_at=? WHERE id=?", (db.now(), qid)); qs.audit(qid, u["email"], "Cancelled", "Cancelled by customer")
    qs.notify(u["email"], "Quotation cancelled", f"Your quotation {q['ref']} was cancelled as you asked.", f"/app/quotes/{qid}")
    for a in db.q("SELECT email FROM users WHERE role='admin' AND active=1"): qs.notify(a["email"], "Quotation cancelled by customer", f"{q['ref']} was cancelled by {u['email']}.", "/admin/requests")
    return _view(_mine(qid, u), True)

@user_router.get("/quotes/{qid}/pdf")
def pdf(qid: int, u=Depends(sec.current_user)):
    q = _mine(qid, u)
    if q["status"] != "Approved": raise HTTPException(400, "The official PDF is available once the quotation is approved.")
    return Response(pdf_service.build_quote_pdf(q), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="Tideline-{q["ref"]}.pdf"'})

@user_router.get("/verify")
def verify(ref: str, sig: str):
    if sig != pdf_service.sign(ref): return {"valid": False}
    q = db.one("SELECT * FROM quotations WHERE ref=?", (ref,))
    if not q or q["status"] != "Approved": return {"valid": False}
    return {"valid": True, "ref": ref, "route": f"{q['origin']} to {q['destination']}", "cargo": q["cargo"], "containers": q["containers"], "total_usd": q["total_usd"], "valid_until": q["valid_until"], "approved": q["decided_at"][:10]}

@user_router.get("/notifications")
def notes(u=Depends(sec.current_user)):
    return db.q("SELECT * FROM notifications WHERE user_email=? ORDER BY id DESC LIMIT 30", (u["email"],))

@user_router.post("/notifications/read")
def read(u=Depends(sec.current_user)):
    db.run("UPDATE notifications SET read=1 WHERE user_email=?", (u["email"],)); return {"ok": True}

@user_router.get("/summary")
def summary(u=Depends(sec.current_user)):
    rows = db.q("SELECT status,total_usd,co2_t FROM quotations WHERE user_email=?", (u["email"],))
    ap = [r for r in rows if r["status"] == "Approved"]
    return {"total": len(rows), "pending": sum(r["status"] in ("Pending", "Under review") for r in rows), "approved": len(ap), "rejected": sum(r["status"] == "Rejected" for r in rows),
            "approved_value_usd": round(sum(r["total_usd"] for r in ap), 2), "co2_t": round(sum(r["co2_t"] for r in ap), 2)}

def chat_context(client, message, u):
    """Quote facts come from the database (the signed-in user's own quotes only, cost and profit removed)."""
    ctx = {"today": db.now()[:10], "on_screen": client}
    rows = db.q("SELECT * FROM quotations WHERE user_email=? ORDER BY id DESC", (u["email"],))
    open_id = client.get("quote_id")
    refs = {x.upper() for x in re.findall(r"TL-\d{4}-\d+", message, re.I)}
    current = next((q for q in rows if q["id"] == open_id), None)
    if current: ctx["open_quote"] = _view(current, True)
    named = [_view(q, True) for q in rows if q["ref"] in refs and q is not current][:3]
    if named: ctx["quotes_asked_about"] = named
    ctx["my_quote_count"] = len(rows)
    ctx["my_recent_quotes"] = [{k: q[k] for k in ("ref", "origin", "destination", "cargo", "containers", "status", "total_usd", "valid_until", "tracking_stage", "created_at")} for q in rows[:10]]
    return ctx

@user_router.post("/chat")
def chat(b: Chat, u=Depends(sec.current_user)):
    try: return {"reply": gem.chat(b.message[:1000], b.history, chat_context(b.context, b.message, u))}
    except gem.GeminiError as e: raise HTTPException(503, str(e))

@user_router.post("/chat/quote")
def chat_quote(b: Text, u=Depends(sec.current_user)):
    m = qs.route_agent.cities(); args = (b.text[:500], m["origins"], m["destinations"], qs.customs_agent.cargos)
    try: r = gem.parse_quote(*args); engine = "gemini"
    except gem.GeminiError as e:
        if gem.is_configured(): raise HTTPException(503, str(e))
        r = gem.basic_parse(*args); engine = "basic"
    if r.get("origin") not in m["origins"]: r["origin"] = None
    if r.get("destination") not in m["destinations"]: r["destination"] = None
    if r.get("cargo") not in qs.customs_agent.cargos: r["cargo"] = None
    return {"fields": r, "engine": engine}


class Insight(BaseModel): context: dict = {}

@user_router.post("/insight")
def insight(b: Insight, u=Depends(sec.current_user)):
    """Short Gemini-written summary of the compared routes. Returns insight=None when Gemini is not set up."""
    if not gem.is_configured(): return {"insight": None, "engine": "off"}
    try: return {"insight": gem.insight(b.context), "engine": "gemini"}
    except gem.GeminiError as e: return {"insight": None, "engine": "error", "error": str(e)}


# =========================================================
# ADMIN
# =========================================================
admin_router = APIRouter(prefix="/api/admin", tags=["admin"])
A = Depends(sec.current_admin)

class Decision(BaseModel): decision: str; remarks: str = ""
class Sim(BaseModel): margin_percent: float | None = None; fuel_extra_percent: float | None = None; risk_extra_usd: float | None = None
class Override(BaseModel): scope: str; margin_percent: float | None = None; fuel_extra_percent: float = 0; risk_extra_usd: float = 0; write_csv: bool = False
class Settings(BaseModel): offset_per_tonne_usd: float; quote_valid_days: int
class Stage(BaseModel): stage: str | None = None; note: str = ""; exception: bool = False
class NewAdmin(BaseModel): email: str; name: str = ""
class Ann(BaseModel): text: str

def _quote_row(q):
    return {k: q[k] for k in ("id", "ref", "user_email", "origin", "destination", "cargo", "containers", "route_id", "green_offset", "status", "total_usd", "cost_usd", "profit_usd",
                              "co2_t", "offset_usd", "margin_percent", "created_at", "decided_at", "decided_by", "tracking_stage", "valid_until")}

@admin_router.get("/dashboard")
def dashboard(a=A):
    qrows = db.q("SELECT * FROM quotations"); ap = [q for q in qrows if q["status"] == "Approved"]
    today = dt.date.today(); months = []
    for i in range(11, -1, -1):
        y, m = today.year, today.month - i
        while m <= 0: m += 12; y -= 1
        months.append(f"{y}-{m:02d}")
    rev = {m: 0.0 for m in months}; prof = {m: 0.0 for m in months}
    for q in ap:
        k = (q["decided_at"] or "")[:7]
        if k in rev: rev[k] += q["total_usd"]; prof[k] += q["profit_usd"]
    this = today.strftime("%Y-%m"); n = sum(q["containers"] for q in ap)
    routes = {}
    for q in ap: routes[q["route_id"]] = routes.get(q["route_id"], 0) + 1
    return {"counts": {s: sum(q["status"] == s for q in qrows) for s in qs.STATUSES}, "revenue_this_month": round(rev.get(this, 0), 2),
            "monthly": [{"month": m, "revenue": round(rev[m], 2), "profit": round(prof[m], 2)} for m in months],
            "total_revenue": round(sum(q["total_usd"] for q in ap), 2), "total_profit": round(sum(q["profit_usd"] for q in ap), 2),
            "sustainability": {"total_co2_t": round(sum(q["co2_t"] for q in ap), 2), "avg_co2_per_container_t": round(sum(q["co2_t"] for q in ap) / n, 3) if n else 0,
                               "offset_shipments": sum(1 for q in ap if q["green_offset"]), "offset_revenue_usd": round(sum(q["offset_usd"] for q in ap), 2), "containers": n},
            "top_routes": sorted([{"route_id": k, "count": v} for k, v in routes.items()], key=lambda x: -x["count"])[:5],
            "users": (db.one("SELECT COUNT(*) c FROM users WHERE role='user' AND verified=1") or {"c": 0})["c"],
            "recent": [_quote_row(q) for q in db.q("SELECT * FROM quotations ORDER BY id DESC LIMIT 6")]}

@admin_router.get("/quotes")
def quotes(q: str = "", status: str = "", route: str = "", date_from: str = "", date_to: str = "", a=A):
    sql, args = "SELECT * FROM quotations WHERE 1=1", []
    if q: sql += " AND (user_email LIKE ? OR ref LIKE ? OR origin LIKE ? OR destination LIKE ?)"; args += [f"%{q}%"] * 4
    if status: sql += " AND status=?"; args.append(status)
    if route: sql += " AND route_id=?"; args.append(route)
    if date_from: sql += " AND created_at>=?"; args.append(date_from)
    if date_to: sql += " AND created_at<=?"; args.append(date_to + "T23:59:59Z")
    return [_quote_row(r) for r in db.q(sql + " ORDER BY id DESC LIMIT 500", args)]

@admin_router.get("/quotes/export.csv")
def export_quotes(status: str = "", a=A):
    rows = db.q("SELECT * FROM quotations" + (" WHERE status=?" if status else "") + " ORDER BY id DESC", (status,) if status else ())
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["Ref", "Customer", "Origin", "Destination", "Cargo", "Containers", "Route", "Status", "Total USD", "Cost USD", "Profit USD", "CO2 t", "Green offset USD", "Created", "Decided", "Decided by"])
    for r in rows: w.writerow([r["ref"], r["user_email"], r["origin"], r["destination"], r["cargo"], r["containers"], r["route_id"], r["status"], r["total_usd"], r["cost_usd"], r["profit_usd"], r["co2_t"], r["offset_usd"], r["created_at"], r["decided_at"], r["decided_by"]])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=tideline-quotations.csv"})

def _full(qid):
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not q: raise HTTPException(404, "Quotation not found.")
    u = db.one("SELECT name,company,phone FROM users WHERE email=?", (q["user_email"],)) or {}
    return {**_quote_row(q), "price": json.loads(q["breakdown"]), "route": json.loads(q["route_snapshot"]), "docs": json.loads(q["docs"] or "{}"), "notes": q["notes"],
            "admin_remarks": q["admin_remarks"], "customer": u, "fuel_extra_percent": q["fuel_extra_percent"], "risk_extra_usd": q["risk_extra_usd"], "green_offset": q["green_offset"],
            "audit": db.q("SELECT at,actor,action,note FROM audit WHERE quote_id=? ORDER BY id", (qid,)), "tracking": db.q("SELECT stage,note,at,actor FROM tracking WHERE quote_id=? ORDER BY id", (qid,)),
            "exception_note": q["exception_note"], "stages": qs.STAGES}

@admin_router.get("/quotes/{qid}")
def detail(qid: int, a=A):
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not q: raise HTTPException(404, "Quotation not found.")
    if q["status"] == "Pending":
        db.run("UPDATE quotations SET status='Under review',viewed_at=?,updated_at=? WHERE id=?", (db.now(), db.now(), qid)); qs.audit(qid, a["email"], "Viewed by admin")
        qs.notify(q["user_email"], "Your quotation is being reviewed", f"{q['ref']} is now under review.", f"/app/quotes/{qid}")
    return _full(qid)

@admin_router.post("/quotes/{qid}/simulate")
def simulate(qid: int, s: Sim, a=A):
    cur = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not cur: raise HTTPException(404, "Quotation not found.")
    new = qs.recompute_quote(qid, s.margin_percent, s.fuel_extra_percent, s.risk_extra_usd)
    old = json.loads(cur["breakdown"])
    return {"new": {"total_usd": new["total_usd"], "profit_usd": new["profit_total_usd"], "cost_usd": new["cost_total_usd"], "margin_percent": new["margin_percent"]},
            "old": {"total_usd": old["total_usd"], "profit_usd": old["profit_total_usd"], "cost_usd": old["cost_total_usd"], "margin_percent": old["margin_percent"]},
            "profit_change_usd": round(new["profit_total_usd"] - old["profit_total_usd"], 2), "price_change_usd": round(new["total_usd"] - old["total_usd"], 2)}

@admin_router.post("/quotes/{qid}/adjust")
def adjust(qid: int, s: Sim, a=A):
    cur = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not cur: raise HTTPException(404, "Quotation not found.")
    if cur["status"] not in ("Pending", "Under review"): raise HTTPException(400, "Only waiting quotations can be changed.")
    if s.margin_percent is not None and not 0 <= s.margin_percent <= 60: raise HTTPException(400, "Our profit must be between 0% and 60%.")
    old = json.loads(cur["breakdown"]); new = qs.recompute_quote(qid, s.margin_percent, s.fuel_extra_percent, s.risk_extra_usd, save=True)
    qs.audit(qid, a["email"], "Margin adjusted", f"Profit margin {old['margin_percent']}% to {new['margin_percent']}%; total ${old['total_usd']:,.2f} to ${new['total_usd']:,.2f}")
    if round(old["total_usd"], 2) != round(new["total_usd"], 2):
        qs.notify(cur["user_email"], "Your quotation price was updated", f"{cur['ref']}: the total changed from ${old['total_usd']:,.2f} to ${new['total_usd']:,.2f} after our review.", f"/app/quotes/{qid}")
    return _full(qid)

@admin_router.post("/quotes/{qid}/decision")
def decide(qid: int, d: Decision, a=A):
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not q: raise HTTPException(404, "Quotation not found.")
    if d.decision not in ("Approved", "Rejected"): raise HTTPException(400, "Decision must be Approved or Rejected.")
    if q["status"] not in ("Pending", "Under review"): raise HTTPException(400, f"This quotation is already {q['status']}.")
    if d.decision == "Rejected" and not d.remarks.strip(): raise HTTPException(400, "Please add a short reason so the customer understands.")
    valid = (dt.date.today() + dt.timedelta(days=int(db.setting("quote_valid_days", "7")))).isoformat() if d.decision == "Approved" else None
    db.run("UPDATE quotations SET status=?,admin_remarks=?,decided_at=?,decided_by=?,valid_until=?,tracking_stage=?,updated_at=? WHERE id=?",
           (d.decision, d.remarks.strip(), db.now(), a["email"], valid, "Ordered" if d.decision == "Approved" else None, db.now(), qid))
    qs.audit(qid, a["email"], d.decision, d.remarks.strip())
    if d.decision == "Approved": db.run("INSERT INTO tracking(quote_id,stage,note,at,actor) VALUES(?,?,?,?,?)", (qid, "Ordered", "Order created from approved quotation", db.now(), a["email"]))
    qs.notify(q["user_email"], f"Quotation {d.decision.lower()}", f"{q['ref']} was {d.decision.lower()}. {d.remarks.strip()}", f"/app/quotes/{qid}", mail=False)
    mail = "sent"
    try:
        base = os.getenv("PUBLIC_URL", "http://localhost:5173").rstrip("/")
        es.send_decision_email(q["user_email"], q["ref"], d.decision, d.remarks.strip(), f"{base}/app/quotes/{qid}", q["total_usd"], valid)
    except (es.EmailNotConfigured, es.EmailSendFailed) as e:
        mail = f"not sent: {e}"; qs.audit(qid, "system", "E-mail not sent", str(e)[:150])
    return {**_full(qid), "email_status": mail}

@admin_router.post("/quotes/{qid}/tracking")
def tracking(qid: int, s: Stage, a=A):
    q = db.one("SELECT * FROM quotations WHERE id=?", (qid,))
    if not q or q["status"] != "Approved": raise HTTPException(400, "Tracking is only for approved quotations.")
    if s.exception:
        db.run("UPDATE quotations SET exception_note=?,updated_at=? WHERE id=?", (s.note or "Exception reported", db.now(), qid))
        db.run("INSERT INTO tracking(quote_id,stage,note,at,actor) VALUES(?,?,?,?,?)", (qid, "Exception", s.note or "Exception reported", db.now(), a["email"]))
        qs.audit(qid, a["email"], "Tracking exception", s.note); qs.notify(q["user_email"], "Shipment update: exception", f"{q['ref']}: {s.note}", f"/app/quotes/{qid}")
    else:
        if s.stage not in qs.STAGES: raise HTTPException(400, "Unknown stage.")
        db.run("UPDATE quotations SET tracking_stage=?,exception_note=NULL,updated_at=? WHERE id=?", (s.stage, db.now(), qid))
        db.run("INSERT INTO tracking(quote_id,stage,note,at,actor) VALUES(?,?,?,?,?)", (qid, s.stage, s.note, db.now(), a["email"]))
        qs.audit(qid, a["email"], f"Tracking: {s.stage}", s.note); qs.notify(q["user_email"], f"Shipment update: {s.stage}", f"{q['ref']} is now {s.stage}.", f"/app/quotes/{qid}")
    return _full(qid)

@admin_router.get("/pricing")
def pricing(route: str = "", a=A):
    ov = db.q("SELECT * FROM margin_overrides ORDER BY scope")
    return {"overrides": ov, "settings": {"offset_per_tonne_usd": float(db.setting("offset_per_tonne_usd", "15")), "quote_valid_days": int(db.setting("quote_valid_days", "7"))},
            "average_margin_percent": round(float(qs.pricing_agent.df.target_margin_percent.mean()), 1)}

@admin_router.post("/pricing/preview")
def preview(o: Override, a=A):
    """What would this change do? Shows per-container effect on one sample route and on waiting quotations."""
    rid = o.scope if o.scope != "global" else None
    pend = db.q("SELECT * FROM quotations WHERE status IN ('Pending','Under review')" + (" AND route_id=?" if rid else ""), (rid,) if rid else ())
    delta = 0.0; n = 0
    for q in pend:
        route = qs.route_agent.routes[qs.route_agent.routes.route_id == q["route_id"]].iloc[0].to_dict()
        ov = {"margin_percent": o.margin_percent, "fuel_extra_percent": o.fuel_extra_percent, "risk_extra_usd": o.risk_extra_usd}
        new = qs.price_route(route, q["containers"], bool(q["green_offset"]), ov); delta += new["profit_total_usd"] - q["profit_usd"]; n += 1
    sample = rid or "R0001"; r = qs.route_agent.routes[qs.route_agent.routes.route_id == sample].iloc[0].to_dict()
    cur = qs.price_route(r, 1, False, qs.get_override(sample)); new = qs.price_route(r, 1, False, {"margin_percent": o.margin_percent, "fuel_extra_percent": o.fuel_extra_percent, "risk_extra_usd": o.risk_extra_usd})
    return {"sample_route": sample, "now": {"price": cur["total_usd"], "profit": cur["profit_total_usd"], "margin": cur["margin_percent"]},
            "after": {"price": new["total_usd"], "profit": new["profit_total_usd"], "margin": new["margin_percent"]}, "waiting_quotes": n, "waiting_profit_change_usd": round(delta, 2)}

@admin_router.put("/pricing/override")
def set_override(o: Override, a=A):
    if o.scope != "global" and o.scope not in qs.pricing_agent.df.index: raise HTTPException(400, "Unknown route.")
    if o.margin_percent is not None and not 0 <= o.margin_percent <= 60: raise HTTPException(400, "Our profit must be between 0% and 60%.")
    db.run("INSERT INTO margin_overrides VALUES(?,?,?,?,?,?) ON CONFLICT(scope) DO UPDATE SET margin_percent=excluded.margin_percent,fuel_extra_percent=excluded.fuel_extra_percent,risk_extra_usd=excluded.risk_extra_usd,updated_by=excluded.updated_by,updated_at=excluded.updated_at",
           (o.scope, o.margin_percent, o.fuel_extra_percent, o.risk_extra_usd, a["email"], db.now()))
    if o.write_csv and o.scope != "global" and o.margin_percent is not None: qs.pricing_agent.set_margin(o.scope, o.margin_percent)
    return pricing(a=a)

@admin_router.delete("/pricing/override/{scope}")
def del_override(scope: str, a=A):
    db.run("DELETE FROM margin_overrides WHERE scope=?", (scope,)); return pricing(a=a)

@admin_router.put("/settings")
def settings(s: Settings, a=A):
    if s.offset_per_tonne_usd < 0 or not 1 <= s.quote_valid_days <= 90: raise HTTPException(400, "Check the values.")
    db.set_setting("offset_per_tonne_usd", s.offset_per_tonne_usd); db.set_setting("quote_valid_days", s.quote_valid_days); return pricing(a=a)

@admin_router.get("/users")
def users(a=A):
    return db.q("SELECT id,email,name,company,phone,role,active,is_main_admin,verified,approved,created_at,last_login,(SELECT COUNT(*) FROM quotations q WHERE q.user_email=users.email) quotes FROM users ORDER BY role,id")

@admin_router.post("/admins")
def add_admin(b: NewAdmin, a=Depends(sec.main_admin)):
    e = b.email.strip().lower()
    if not sec.valid_email(e): raise HTTPException(400, "Please enter a valid e-mail address.")
    if not es.is_configured(): raise HTTPException(503, "E-mail is not set up, so we cannot send the new admin their password. Set it up in backend/.env first.")
    if db.one("SELECT 1 FROM users WHERE email=?", (e,)): raise HTTPException(409, "That e-mail already has an account.")
    pw = secrets.token_urlsafe(9) + "7a"
    try:
        base = os.getenv("PUBLIC_URL", "http://localhost:5173").rstrip("/")
        es.send_email(e, "You were added as a Tideline admin", es.wrap("Welcome to the Tideline admin team",
            f"<p>{a['email']} added you as an admin.</p><p>Your temporary password: <b style='font-size:18px'>{pw}</b></p><p>Sign in at <a href='{base}/admin/login'>{base}/admin/login</a>. You will get a code by e-mail each time. Please change your password after signing in.</p>"))
    except (es.EmailNotConfigured, es.EmailSendFailed) as ex: raise HTTPException(502, str(ex))
    db.run("INSERT INTO users(email,password_hash,name,company,role,verified,created_at) VALUES(?,?,?,?,?,?,?)", (e, sec.hash_pw(pw), b.name.strip(), "Tideline", "admin", 1, db.now()))
    return {"ok": True, "message": f"Invitation sent to {e}."}

@admin_router.post("/admins/{uid}/approve")
def approve_admin(uid: int, a=Depends(sec.main_admin)):
    u = db.one("SELECT * FROM users WHERE id=? AND role='admin'", (uid,))
    if not u: raise HTTPException(404, "Request not found.")
    db.run("UPDATE users SET approved=1,active=1 WHERE id=?", (uid,))
    qs.notify(u["email"], "Your admin request was approved", "You can now sign in on the Admin side of Tideline.", "/admin/login")
    return {"ok": True}

@admin_router.post("/admins/{uid}/reject")
def reject_admin(uid: int, a=Depends(sec.main_admin)):
    u = db.one("SELECT * FROM users WHERE id=? AND role='admin' AND approved=0", (uid,))
    if not u: raise HTTPException(404, "Request not found.")
    db.run("DELETE FROM users WHERE id=?", (uid,))
    es.send_notice(u["email"], "Your admin request was not approved", "The main admin did not approve your request for admin access. Please contact them if you think this is a mistake.")
    return {"ok": True}

@admin_router.post("/users/{uid}/toggle")
def toggle_user(uid: int, a=Depends(sec.current_admin)):
    u = db.one("SELECT * FROM users WHERE id=?", (uid,))
    if not u: raise HTTPException(404, "User not found.")
    if u["is_main_admin"]: raise HTTPException(400, "The main admin cannot be switched off.")
    if u["role"] == "admin" and not a["is_main_admin"]: raise HTTPException(403, "Only the main admin can switch admins on or off.")
    db.run("UPDATE users SET active=? WHERE id=?", (0 if u["active"] else 1, uid)); return {"ok": True}

@admin_router.get("/activity")
def activity(a=A):
    return db.q("SELECT a.at,a.actor,a.action,a.note,q.ref FROM audit a JOIN quotations q ON q.id=a.quote_id ORDER BY a.id DESC LIMIT 100")

@admin_router.get("/agents")
def agents(a=A):
    out = []
    for ag in (qs.route_agent, qs.pricing_agent, qs.margin_agent, qs.customs_agent, qs.weather_agent):
        h = ag.health(); s = STATS.get(ag.name, {}); calls = s.get("calls", 0); errs = s.get("errors", 0)
        status = "Down" if not h["ok"] else "Degraded" if calls and errs / calls > .2 else "Healthy"
        out.append({"name": ag.name, "status": status, "detail": h["detail"], "calls": calls, "errors": errs, "avg_ms": round(s["total_ms"] / calls, 1) if calls else None,
                    "last_run": dt.datetime.utcfromtimestamp(s["last_run"]).isoformat() + "Z" if s.get("last_run") else None, "last_error": s.get("last_error")})
    gm = gem.is_configured()
    out.append({"name": "Gemini Agent", "status": "Healthy" if gm else "Not set up", "detail": f"{gem.model()}: chat assistant, quote parsing and voyage insight", "kind": "ai"})
    try: db.one("SELECT 1"); dbok = True
    except Exception: dbok = False
    lane_ok = bool(geo.lane("Chennai", "Rotterdam"))
    svc = [{"name": "Database", "status": "Healthy" if dbok else "Down", "detail": "SQLite"},
           {"name": "E-mail (OTP and notices)", "status": "Healthy" if es.is_configured() else "Not set up", "detail": os.getenv("EMAIL_PROVIDER", "smtp")},
                      {"name": "Sea-lane map engine", "status": "Healthy" if lane_ok else "Down", "detail": f"{len(geo.PORTS)} ports"},
           {"name": "PDF engine", "status": "Healthy", "detail": "ReportLab + QR"}]
    return {"agents": out, "services": svc}

@admin_router.get("/announcements")
def anns(a=A): return db.q("SELECT * FROM announcements ORDER BY id DESC LIMIT 20")

@admin_router.post("/announcements")
def add_ann(b: Ann, a=A):
    db.run("INSERT INTO announcements(text,by,at) VALUES(?,?,?)", (b.text.strip()[:200], a["email"], db.now())); return anns(a=a)

@admin_router.delete("/announcements/{aid}")
def del_ann(aid: int, a=A):
    db.run("UPDATE announcements SET active=0 WHERE id=?", (aid,)); return anns(a=a)


# =========================================================
# ADMIN: ROUTE NETWORK
# =========================================================
routes_router = APIRouter(prefix="/api/admin/routes", tags=["routes"])
A = Depends(sec.current_admin)
_lock = threading.Lock()
TYPES = ("Standard", "Alternative")

class RouteIn(BaseModel):
    origin: str = ""; destination: str = ""; route_type: str = "Alternative"
    distance_nm: int; transit_days: int; transshipments: int; base_freight_usd: float
    fuel_surcharge_usd: float = 75; port_charge_usd: float = 75; risk_surcharge_usd: float = 50; demand_factor: float = 1.0

def _p(name): return os.path.join(DATA_DIR, name)
def _save(df, name):
    tmp = _p(name + ".tmp"); df.to_csv(tmp, index=False); os.replace(tmp, _p(name))
def _reload():
    qs.route_agent, qs.pricing_agent, qs.weather_agent, qs.customs_agent = RouteAgent(), PricingAgent(), WeatherAgent(), CustomsAgent()
def _check_route(b: RouteIn, editing=False):
    if not editing:
        if b.origin not in geo.PORTS or b.destination not in geo.PORTS: raise HTTPException(400, "Choose origin and destination from the port list.")
        if b.origin == b.destination: raise HTTPException(400, "Origin and destination must be different.")
    if b.route_type not in TYPES: raise HTTPException(400, "Route type must be Standard or Alternative.")
    if not 100 <= b.distance_nm <= 30000: raise HTTPException(400, "Distance must be between 100 and 30,000 nautical miles.")
    if not 1 <= b.transit_days <= 120: raise HTTPException(400, "Transit days must be between 1 and 120.")
    if not 0 <= b.transshipments <= 6: raise HTTPException(400, "Stops must be between 0 and 6.")
    if not 100 <= b.base_freight_usd <= 20000: raise HTTPException(400, "Base freight must be between $100 and $20,000.")
    if min(b.fuel_surcharge_usd, b.port_charge_usd, b.risk_surcharge_usd) < 0 or not 0.5 <= b.demand_factor <= 3: raise HTTPException(400, "Check the surcharges (not negative) and demand factor (0.5 to 3).")

def _route_row(r, pr, used):
    return {"route_id": r["route_id"], "origin": r["origin"], "destination": r["destination"], "route_type": r["route_type"], "distance_nm": int(r["distance_nm"]),
            "transit_days": int(r["transit_days"]), "transshipments": int(r["transshipments"]), "base_freight_usd": float(r["base_freight_usd"]), "active": bool(r["active"]),
            "fuel_surcharge_usd": float(pr["fuel_surcharge_usd"]) if pr is not None else None, "port_charge_usd": float(pr["port_charge_usd"]) if pr is not None else None,
            "risk_surcharge_usd": float(pr["risk_surcharge_usd"]) if pr is not None else None, "demand_factor": float(pr["demand_factor"]) if pr is not None else None, "quotes": used.get(r["route_id"], 0)}

@routes_router.get("")
def list_routes(search: str = "", origin: str = "", destination: str = "", status: str = "", page: int = 1, a=A):
    df = qs.route_agent.routes; pdf = qs.pricing_agent.df
    if origin: df = df[df.origin == origin]
    if destination: df = df[df.destination == destination]
    if status == "active": df = df[df.active == 1]
    if status == "off": df = df[df.active == 0]
    if search.strip():
        t = search.strip().lower(); df = df[df.route_id.str.lower().str.contains(t) | df.origin.str.lower().str.contains(t) | df.destination.str.lower().str.contains(t)]
    used = {r["route_id"]: r["n"] for r in db.q("SELECT route_id, COUNT(*) n FROM quotations GROUP BY route_id")}
    total = len(df); size = 25; page = max(1, page); rows = df.iloc[(page - 1) * size: page * size].to_dict("records")
    allr = qs.route_agent.routes
    return {"total": total, "page": page, "pages": max(1, -(-total // size)), "active_total": int((allr.active == 1).sum()), "off_total": int((allr.active == 0).sum()),
            "routes": [_route_row(r, pdf.loc[r["route_id"]] if r["route_id"] in pdf.index else None, used) for r in rows],
            "ports": sorted(geo.PORTS.keys()), "origins": sorted(allr.origin.unique()), "destinations": sorted(allr.destination.unique())}

@routes_router.post("")
def create_route(b: RouteIn, a=A):
    _check_route(b)
    with _lock:
        rt = pd.read_csv(_p("routes.csv")); pr = pd.read_csv(_p("pricing.csv")); we = pd.read_csv(_p("weather.csv")); cu = pd.read_csv(_p("customs.csv"))
        if "active" not in rt.columns: rt["active"] = 1
        if ((rt.origin == b.origin) & (rt.destination == b.destination) & (rt.route_type == b.route_type) & (rt.distance_nm == b.distance_nm) & (rt.transit_days == b.transit_days)).any():
            raise HTTPException(409, "A route with the same details already exists.")
        n = int(rt.route_id.str[1:].astype(int).max()) + 1; rid = f"R{n:04d}"
        sib = rt[(rt.origin == b.origin) & (rt.destination == b.destination)]
        src = sib.route_id.iloc[0] if len(sib) else "R0001"            # weather and customs rules are copied from a route on the same pair (or the first route)
        rt = pd.concat([rt, pd.DataFrame([{"route_id": rid, "origin": b.origin, "destination": b.destination, "distance_nm": b.distance_nm, "transit_days": b.transit_days,
                                           "transshipments": b.transshipments, "route_type": b.route_type, "base_freight_usd": int(b.base_freight_usd), "active": 1}])], ignore_index=True)
        pid = int(pr.pricing_id.str[1:].astype(int).max()) + 1
        pr = pd.concat([pr, pd.DataFrame([{"pricing_id": f"P{pid:04d}", "route_id": rid, "fuel_surcharge_usd": b.fuel_surcharge_usd, "port_charge_usd": b.port_charge_usd,
                                           "demand_factor": b.demand_factor, "risk_surcharge_usd": b.risk_surcharge_usd, "target_margin_percent": 15}])], ignore_index=True)
        w = we[we.route_id == src].copy(); w["route_id"] = rid; we = pd.concat([we, w], ignore_index=True)
        c = cu[cu.route_id == src].copy(); c["route_id"] = rid
        c0 = int(cu.customs_id.str[1:].astype(int).max()); c["customs_id"] = [f"C{c0 + i + 1:05d}" for i in range(len(c))]; cu = pd.concat([cu, c], ignore_index=True)
        for df, nm in ((rt, "routes.csv"), (pr, "pricing.csv"), (we, "weather.csv"), (cu, "customs.csv")): _save(df, nm)
        _reload()
    return {"ok": True, "route_id": rid}

@routes_router.put("/{rid}")
def update(rid: str, b: RouteIn, a=A):
    _check_route(b, editing=True)
    with _lock:
        rt = pd.read_csv(_p("routes.csv")); pr = pd.read_csv(_p("pricing.csv"))
        if "active" not in rt.columns: rt["active"] = 1
        if rid not in set(rt.route_id): raise HTTPException(404, "Route not found.")
        i = rt.index[rt.route_id == rid][0]
        for k in ("route_type", "distance_nm", "transit_days", "transshipments"): rt.loc[i, k] = getattr(b, k)
        rt.loc[i, "base_freight_usd"] = int(b.base_freight_usd)
        j = pr.index[pr.route_id == rid]
        if len(j): pr.loc[j[0], ["fuel_surcharge_usd", "port_charge_usd", "risk_surcharge_usd", "demand_factor"]] = [b.fuel_surcharge_usd, b.port_charge_usd, b.risk_surcharge_usd, b.demand_factor]
        _save(rt, "routes.csv"); _save(pr, "pricing.csv"); _reload()
    return {"ok": True}

@routes_router.post("/{rid}/toggle")
def toggle_route(rid: str, a=A):
    with _lock:
        rt = pd.read_csv(_p("routes.csv"))
        if "active" not in rt.columns: rt["active"] = 1
        if rid not in set(rt.route_id): raise HTTPException(404, "Route not found.")
        i = rt.index[rt.route_id == rid][0]; rt.loc[i, "active"] = 0 if int(rt.loc[i, "active"]) else 1
        _save(rt, "routes.csv"); _reload(); on = bool(rt.loc[i, "active"])
    return {"ok": True, "active": on}


# =========================================================
# REVIEWS
# =========================================================
reviews_router = APIRouter(prefix="/api", tags=["reviews"])

class ReviewIn(BaseModel): rating: int; title: str = ""; comment: str; quote_ref: str = ""
class Reply(BaseModel): text: str
def _who(u): return (u["name"] or "").strip().split(" ")[0] or "Customer"

def _clean(b: ReviewIn, u):
    if not 1 <= b.rating <= 5: raise HTTPException(400, "Please choose 1 to 5 stars.")
    c = b.comment.strip()
    if len(c) < 10: raise HTTPException(400, "Please write at least 10 characters.")
    if len(c) > 1000 or len(b.title.strip()) > 80: raise HTTPException(400, "That is too long (title 80, review 1000 characters).")
    ref = b.quote_ref.strip()
    if ref and not db.one("SELECT 1 FROM quotations WHERE ref=? AND user_email=?", (ref, u["email"])): raise HTTPException(400, "That quotation is not yours.")
    return c, b.title.strip(), ref

@reviews_router.get("/reviews")
def list_reviews(u=Depends(sec.current_user)):
    rows = db.q("SELECT id,user_email,name,company,rating,title,comment,quote_ref,admin_reply,replied_at,created_at FROM reviews WHERE visible=1 ORDER BY id DESC LIMIT 100")
    mine = db.q("SELECT id,rating,title,comment,quote_ref,visible,admin_reply,created_at FROM reviews WHERE user_email=? ORDER BY id DESC", (u["email"],))
    dist = {i: 0 for i in range(1, 6)}
    for r in rows: dist[r["rating"]] += 1
    n = len(rows); avg = round(sum(k * v for k, v in dist.items()) / n, 1) if n else 0
    out = [{"id": r["id"], "name": (r["name"] or "Customer").split(" ")[0], "company": r["company"], "rating": r["rating"], "title": r["title"], "comment": r["comment"],
            "quote_ref": r["quote_ref"], "reply": r["admin_reply"], "replied_at": r["replied_at"], "created_at": r["created_at"], "mine": r["user_email"] == u["email"]} for r in rows]
    refs = [q["ref"] for q in db.q("SELECT ref FROM quotations WHERE user_email=? ORDER BY id DESC", (u["email"],))]
    return {"summary": {"average": avg, "count": n, "distribution": dist}, "reviews": out, "mine": mine, "my_quotes": refs}

@reviews_router.post("/reviews")
def add_review(b: ReviewIn, u=Depends(sec.current_user)):
    if u["role"] == "admin": raise HTTPException(403, "Reviews are written by customers.")
    c, t, ref = _clean(b, u)
    if len(db.q("SELECT id FROM reviews WHERE user_email=?", (u["email"],))) >= 10: raise HTTPException(429, "You have reached the limit of 10 reviews.")
    rid = db.run("INSERT INTO reviews(user_email,name,company,rating,title,comment,quote_ref,created_at) VALUES(?,?,?,?,?,?,?,?)", (u["email"], _who(u), u["company"], b.rating, t, c, ref, db.now()))
    for a in db.q("SELECT email FROM users WHERE role='admin' AND active=1 AND approved!=0"):
        qs.notify(a["email"], "New customer review", f"{_who(u)} ({u['company']}) gave {b.rating} out of 5 stars.", "/admin/reviews", mail=False)
    return {"ok": True, "id": rid}

@reviews_router.put("/reviews/{rid}")
def edit_review(rid: int, b: ReviewIn, u=Depends(sec.current_user)):
    if not db.one("SELECT 1 FROM reviews WHERE id=? AND user_email=?", (rid, u["email"])): raise HTTPException(404, "Review not found.")
    c, t, ref = _clean(b, u)
    db.run("UPDATE reviews SET rating=?,title=?,comment=?,quote_ref=? WHERE id=?", (b.rating, t, c, ref, rid)); return {"ok": True}

@reviews_router.delete("/reviews/{rid}")
def delete_review(rid: int, u=Depends(sec.current_user)):
    if not db.one("SELECT 1 FROM reviews WHERE id=? AND user_email=?", (rid, u["email"])): raise HTTPException(404, "Review not found.")
    db.run("DELETE FROM reviews WHERE id=?", (rid,)); return {"ok": True}

# ---- admin
@reviews_router.get("/admin/reviews")
def admin_reviews(a=Depends(sec.current_admin)):
    rows = db.q("SELECT * FROM reviews ORDER BY id DESC LIMIT 300")
    n = len(rows); vis = [r for r in rows if r["visible"]]
    return {"reviews": rows, "summary": {"total": n, "visible": len(vis), "hidden": n - len(vis), "average": round(sum(r["rating"] for r in vis) / len(vis), 1) if vis else 0}}

@reviews_router.post("/admin/reviews/{rid}/visibility")
def visibility(rid: int, a=Depends(sec.current_admin)):
    r = db.one("SELECT * FROM reviews WHERE id=?", (rid,))
    if not r: raise HTTPException(404, "Review not found.")
    db.run("UPDATE reviews SET visible=? WHERE id=?", (0 if r["visible"] else 1, rid)); return {"ok": True}

@reviews_router.post("/admin/reviews/{rid}/reply")
def reply(rid: int, b: Reply, a=Depends(sec.current_admin)):
    r = db.one("SELECT * FROM reviews WHERE id=?", (rid,))
    if not r: raise HTTPException(404, "Review not found.")
    t = b.text.strip()
    if len(t) > 500: raise HTTPException(400, "Reply is too long (500 characters).")
    db.run("UPDATE reviews SET admin_reply=?,replied_by=?,replied_at=? WHERE id=?", (t or None, a["email"], db.now() if t else None, rid))
    if t: qs.notify(r["user_email"], "We replied to your review", t, "/app/reviews")
    return {"ok": True}


# =========================================================
# ADMIN: DATABASE
# =========================================================
db_admin_router = APIRouter(prefix="/api/admin/db", tags=["database"])
A = Depends(sec.current_admin)
PAGE = 25

SQL_TABLES = {
    "users": dict(label="Users and admins", about="Customer and admin accounts. Passwords are never shown; type a new password to reset one.", warn="Their quotations stay, but they can no longer sign in."),
    "quotations": dict(label="Quotations", about="Every quotation request, price and status.", warn="Its audit trail and tracking history are deleted with it."),
    "tracking": dict(label="Tracking history", about="Shipment stage updates for approved quotations."),
    "audit": dict(label="Audit trail", about="Who did what on each quotation."),
    "notifications": dict(label="Notifications", about="Messages shown under the bell icon."),
    "reviews": dict(label="Reviews", about="Customer reviews and admin replies."),
    "announcements": dict(label="Announcements", about="The notice bar shown at the top of the app."),
    "margin_overrides": dict(label="Margin overrides", about="Profit-margin overrides for all routes ('global') or one route id."),
    "settings": dict(label="Settings", about="Green Offset rate and quotation validity days."),
    "otps": dict(label="E-mail codes (OTP)", about="Sign-in codes that were sent (stored as hashes)."),
    "db_changes": dict(label="Change log", about="Every edit made on this Database page.", readonly=True),
}
CSV_TABLES = {
    "routes": dict(pk="route_id", label="Routes (routes.csv)", about="The route network. New routes cannot be added here.", warn="Its pricing, weather and customs rows are deleted with it. Routes that already have quotations cannot be deleted; switch them off instead.", can_add=False),
    "pricing": dict(pk="pricing_id", label="Pricing (pricing.csv)", about="Surcharges, demand factor and target margin for each route.", warn="", prefix="P", width=4),
    "weather": dict(pk="route_id", label="Weather (weather.csv)", about="Weather figures used for each route.", warn=""),
    "customs": dict(pk="customs_id", label="Customs (customs.csv)", about="Customs rules for each route and cargo type.", warn="", prefix="C", width=5),
}
HIDDEN = {"users": {"password_hash"}, "otps": {"code_hash"}}
LOCKED_EDIT = {"users": {"email", "is_main_admin"}, "quotations": {"ref"}}
JSON_COLS = {"quotations": {"breakdown", "route_snapshot", "docs"}}
LONG = {"notes", "comment", "text", "body", "admin_remarks", "admin_reply", "note", "exception_note"}
BOOLS = {"verified", "active", "is_main_admin", "approved", "read", "visible", "used", "green_offset"}
FLOAT_COLS = {("pricing", "target_margin_percent")}
YN = ["Yes", "No"]
CHOICES = {("users", "role"): ["user", "admin"], ("routes", "route_type"): ["Standard", "Alternative"], ("customs", "customs_status"): ["Valid", "Warning", "Restricted"],
           **{("customs", c): YN for c in ("hs_code_required", "commercial_invoice", "packing_list", "certificate_of_origin", "restricted_cargo")}}

def _choices(t, n):
    if (t, n) == ("quotations", "status"): return list(qs.STATUSES)
    if t == "routes" and n in ("origin", "destination"): return sorted(geo.PORTS.keys())
    return CHOICES.get((t, n))

def _src(name):
    if name in SQL_TABLES or name in CSV_TABLES: return name
    raise HTTPException(404, "Unknown table.")

# ---------------------------------------------------------------- columns
def _sql_cols(t):
    cols = []
    for c in db.q(f"PRAGMA table_info({t})"):
        n = c["name"]
        if n in HIDDEN.get(t, ()): continue
        ty = (c["type"] or "TEXT").upper()
        kind = "bool" if (n in BOOLS and ty.startswith("INT")) else "int" if ty.startswith("INT") else "float" if ty in ("REAL", "FLOAT") else "text"
        if n in JSON_COLS.get(t, ()): kind = "json"
        elif kind == "text" and n in LONG: kind = "long"
        pk = bool(c["pk"]); auto = pk and ty == "INTEGER"
        req = (bool(c["notnull"]) and c["dflt_value"] is None and not pk) or (pk and not auto)
        cols.append(dict(name=n, kind=kind, pk=pk, auto=auto, required=req, choices=_choices(t, n), edit=not pk and n not in LOCKED_EDIT.get(t, ())))
    if t == "users": cols.append(dict(name="new_password", kind="password", pk=False, auto=False, required=False, choices=None, edit=True, virtual=True))
    return cols

def _csv_cols(n):
    df = _load(n); pk = CSV_TABLES[n]["pk"]; auto_pk = "prefix" in CSV_TABLES[n]; cols = []
    for c in df.columns:
        k = "float" if ((n, c) in FLOAT_COLS or df[c].dtype.kind == "f") else "int" if df[c].dtype.kind == "i" else "text"
        if n == "routes" and c == "active": k = "bool"
        cols.append(dict(name=c, kind=k, pk=c == pk, auto=c == pk and auto_pk, required=not (c == pk and auto_pk), choices=_choices(n, c), edit=c != pk))
    return cols

def _cols(s): return _sql_cols(s) if s in SQL_TABLES else _csv_cols(s)

def _load(n):
    df = pd.read_csv(_p(f"{n}.csv"))
    if n == "routes":
        if "active" not in df.columns: df["active"] = 1
        df["active"] = df["active"].fillna(1).astype(int)
    return df

def _py(v):
    if hasattr(v, "item"): v = v.item()
    if isinstance(v, float) and v != v: return None
    return v

def _val(c, raw):
    """Turn what the admin typed into the right type, or raise a plain-language error."""
    k, n = c["kind"], c["name"]
    if raw is None or (isinstance(raw, str) and not raw.strip()): return None
    try:
        if k in ("int", "bool"):
            f = float(raw)
            if not math.isfinite(f) or f != int(f): raise ValueError
            v = int(f)
            if k == "bool" and v not in (0, 1): raise ValueError
            return v
        if k == "float":
            f = float(raw)
            if not math.isfinite(f): raise ValueError
            return f
    except (ValueError, TypeError):
        raise HTTPException(400, f"\u201c{n}\u201d must be " + ("0 or 1." if k == "bool" else "a whole number." if k == "int" else "a number."))
    if k == "json":
        s = raw if isinstance(raw, str) else json.dumps(raw)
        try: json.loads(s)
        except Exception: raise HTTPException(400, f"\u201c{n}\u201d must be valid JSON.")
        return s
    s = str(raw) if k == "long" else str(raw).strip()
    if c.get("choices") and s not in c["choices"]: raise HTTPException(400, f"\u201c{n}\u201d must be one of: {', '.join(c['choices'])}.")
    return s

def _log(a, src, action, key, note=""):
    db.run("INSERT INTO db_changes(at,actor,source,action,row_key,note) VALUES(?,?,?,?,?,?)", (db.now(), a["email"], src, action, str(key), (note or "")[:300]))

def _diff(old, new): return "; ".join(f"{k}: {str(old.get(k))[:30]} -> {str(v)[:30]}" for k, v in new.items() if str(old.get(k)) != str(v))[:300]

# ---------------------------------------------------------------- overview, backup, export
@db_admin_router.get("/tables")
def tables(a=A):
    out = []
    for t, m in SQL_TABLES.items():
        out.append({"name": t, "label": m["label"], "group": "App data" if t != "db_changes" else "System", "rows": db.one(f"SELECT COUNT(*) n FROM {t}")["n"], "kind": "sqlite"})
    for n, m in CSV_TABLES.items():
        out.append({"name": n, "label": m["label"], "group": "Route network files", "rows": len(_load(n)), "kind": "csv"})
    return out

@db_admin_router.get("/backup")
def backup(a=Depends(sec.main_admin)):
    """One zip with the database and the four data files (includes password hashes, so main admin only)."""
    tmp = tempfile.mktemp(suffix=".db"); dst = sqlite3.connect(tmp)
    try: db.conn().backup(dst); dst.close(); blob = open(tmp, "rb").read()
    finally:
        try: os.remove(tmp)
        except OSError: pass
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("tideline.db", blob)
        for n in CSV_TABLES: z.write(_p(f"{n}.csv"), f"data/{n}.csv")
    _log(a, "all", "Backup downloaded", "-")
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": "attachment; filename=tideline-backup.zip"})

@db_admin_router.get("/{src}/export.csv")
def export_table(src: str, a=A):
    _src(src); buf = io.StringIO(); w = csv.writer(buf)
    if src in CSV_TABLES:
        df = _load(src); w.writerow(df.columns)
        for r in df.itertuples(index=False): w.writerow([_py(v) for v in r])
    else:
        names = [c["name"] for c in _sql_cols(src) if not c.get("virtual")]; w.writerow(names)
        for r in db.q(f"SELECT {','.join(names)} FROM {src}"): w.writerow([r[n] for n in names])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=tideline-{src}.csv"})

# ---------------------------------------------------------------- list
@db_admin_router.get("/{src}")
def listing(src: str, search: str = "", page: int = 1, a=A):
    _src(src); cols = _cols(src); page = max(1, page); search = search.strip()
    meta = {**(SQL_TABLES.get(src) or CSV_TABLES[src])}; pk = next(c["name"] for c in cols if c["pk"])
    if src in CSV_TABLES:
        df = _load(src)
        if search: df = df[df.astype(str).apply(lambda s: s.str.contains(search, case=False, regex=False)).any(axis=1)]
        total = len(df); rows = [{k: _py(v) for k, v in r.items()} for r in df.iloc[(page - 1) * PAGE: page * PAGE].to_dict("records")]
    else:
        real = [c["name"] for c in cols if not c.get("virtual")]; where, args = "", []
        if search: where = " WHERE " + " OR ".join(f"CAST({n} AS TEXT) LIKE ?" for n in real); args = [f"%{search}%"] * len(real)
        total = db.one(f"SELECT COUNT(*) n FROM {src}{where}", args)["n"]
        rows = db.q(f"SELECT {','.join(real)} FROM {src}{where} ORDER BY {pk} DESC LIMIT ? OFFSET ?", args + [PAGE, (page - 1) * PAGE])
    ro = bool(meta.get("readonly"))
    return {"source": src, "label": meta["label"], "about": meta.get("about", ""), "warn": meta.get("warn", ""), "readonly": ro, "can_add": (not ro) and meta.get("can_add", True), "pk": pk,
            "columns": cols, "rows": rows, "total": total, "page": page, "pages": max(1, -(-total // PAGE))}

class Body(BaseModel): values: dict = {}

# ---------------------------------------------------------------- SQLite rows
def _guard_user(t, a, action, new=None):
    if (t["is_main_admin"] or t["role"] == "admin") and not a["is_main_admin"]: raise HTTPException(403, "Only the main admin can change or remove admins.")
    if action == "delete":
        if t["is_main_admin"]: raise HTTPException(400, "The main admin cannot be deleted.")
        if t["id"] == a["id"]: raise HTTPException(400, "You cannot delete your own account.")
    if action == "update" and new:
        if new.get("role") == "admin" and not a["is_main_admin"]: raise HTTPException(403, "Only the main admin can make someone an admin.")
        if t["is_main_admin"] and (new.get("role", "admin") != "admin" or new.get("active", 1) != 1): raise HTTPException(400, "The main admin must stay an active admin.")
        if t["id"] == a["id"] and (new.get("active", 1) == 0 or new.get("role", t["role"]) != t["role"]): raise HTTPException(400, "You cannot switch off or demote your own account.")

def _prep(src, cols, values, adding):
    vals = {}
    for c in cols:
        n = c["name"]
        if c.get("virtual") or c["pk"] and (c["auto"] or not adding) or (not adding and not c["edit"]): continue
        if n not in values: 
            if adding and c["required"]: raise HTTPException(400, f"\u201c{n}\u201d is required.")
            continue
        v = _val(c, values[n])
        if v is None and c["required"]: raise HTTPException(400, f"\u201c{n}\u201d is required.")
        if v is None and not adding: vals[n] = None
        elif v is not None: vals[n] = v
    return vals

def _sql_insert(src, cols, values, a):
    vals = _prep(src, cols, values, True); names = {c["name"] for c in cols}
    for t in ("created_at", "at"):
        if t in names and t not in vals: vals[t] = db.now()
    if src == "users":
        e = str(vals.get("email", "")).lower()
        if not sec.valid_email(e): raise HTTPException(400, "Please enter a valid e-mail address.")
        pw = str(values.get("new_password") or "")
        if not sec.strong(pw): raise HTTPException(400, "Password needs at least 8 characters with a letter and a number.")
        if vals.get("role", "user") == "admin" and not a["is_main_admin"]: raise HTTPException(403, "Only the main admin can create admins.")
        if vals.get("phone"):
            try: vals["phone"] = sec.normalize_phone(vals["phone"])
            except ValueError as ex: raise HTTPException(400, str(ex))
        vals.update(email=e, password_hash=sec.hash_pw(pw)); vals.setdefault("role", "user"); vals.setdefault("verified", 1); vals["is_main_admin"] = 0
    if not vals: raise HTTPException(400, "Nothing to save.")
    try: return db.run(f"INSERT INTO {src}({','.join(vals)}) VALUES({','.join('?' * len(vals))})", list(vals.values()))
    except sqlite3.IntegrityError as ex:
        db.conn().rollback(); raise HTTPException(400, "That value already exists or a required field is missing. " + str(ex)[:120])

def _sql_row(src, cols, key):
    pk = next(c for c in cols if c["pk"])
    try: k = int(key) if pk["kind"] == "int" else key
    except ValueError: raise HTTPException(400, "Bad row id.")
    r = db.one(f"SELECT * FROM {src} WHERE {pk['name']}=?", (k,))
    if not r: raise HTTPException(404, "Row not found.")
    return pk["name"], k, r

def _sql_update(src, cols, key, values, a):
    pkn, k, old = _sql_row(src, cols, key); vals = _prep(src, cols, values, False)
    if src == "users":
        _guard_user(old, a, "update", vals)
        if vals.get("phone"):
            try: vals["phone"] = sec.normalize_phone(vals["phone"])
            except ValueError as ex: raise HTTPException(400, str(ex))
        pw = str(values.get("new_password") or "")
        if pw:
            if not sec.strong(pw): raise HTTPException(400, "Password needs at least 8 characters with a letter and a number.")
            vals["password_hash"] = sec.hash_pw(pw)
    if "updated_at" in old and "updated_at" not in vals: vals["updated_at"] = db.now()
    if not vals: return old, "No changes."
    try: db.run(f"UPDATE {src} SET {','.join(n + '=?' for n in vals)} WHERE {pkn}=?", list(vals.values()) + [k])
    except sqlite3.IntegrityError as ex:
        db.conn().rollback(); raise HTTPException(400, "That value already exists or a required field is empty. " + str(ex)[:120])
    return old, _diff(old, {n: v for n, v in vals.items() if n != "password_hash"}) + ("; password reset" if "password_hash" in vals else "")

def _sql_delete(src, cols, key, a):
    pkn, k, old = _sql_row(src, cols, key)
    if src == "users": _guard_user(old, a, "delete")
    if src == "quotations":
        db.run("DELETE FROM audit WHERE quote_id=?", (k,)); db.run("DELETE FROM tracking WHERE quote_id=?", (k,))
    db.run(f"DELETE FROM {src} WHERE {pkn}=?", (k,))
    return old

# ---------------------------------------------------------------- CSV rows
def _need(ok, msg):
    if not ok: raise HTTPException(400, msg)

def _validate_csv(n, r, df, skip=None):
    others = df.drop(index=skip) if skip is not None else df
    rt = set(_load("routes").route_id) if n != "routes" else set()
    if n == "routes":
        _need(r["origin"] in geo.PORTS and r["destination"] in geo.PORTS, "Choose origin and destination from the port list.")
        _need(r["origin"] != r["destination"], "Origin and destination must be different.")
        _need(100 <= r["distance_nm"] <= 30000, "Distance must be between 100 and 30,000 nautical miles.")
        _need(1 <= r["transit_days"] <= 120, "Transit days must be between 1 and 120.")
        _need(0 <= r["transshipments"] <= 6, "Stops must be between 0 and 6.")
        _need(100 <= r["base_freight_usd"] <= 20000, "Base freight must be between $100 and $20,000.")
    else:
        _need(r["route_id"] in rt, f"Route {r['route_id']} does not exist.")
    if n == "pricing":
        _need(min(r["fuel_surcharge_usd"], r["port_charge_usd"], r["risk_surcharge_usd"]) >= 0, "Surcharges cannot be negative.")
        _need(0.5 <= r["demand_factor"] <= 3, "Demand factor must be between 0.5 and 3.")
        _need(0 <= r["target_margin_percent"] <= 60, "Target margin must be between 0% and 60%.")
        _need(not (others.route_id == r["route_id"]).any(), "That route already has a pricing row.")
    if n == "weather":
        _need(not (others.route_id == r["route_id"]).any(), "That route already has a weather row.")
        _need(0 <= r["wind_speed_knots"] <= 200 and 0 <= r["wave_height_m"] <= 30 and 0 <= r["visibility_km"] <= 100, "Check wind (0-200), waves (0-30) and visibility (0-100).")
        _need(0 <= r["storm_probability"] <= 100, "Storm probability must be between 0 and 100.")
    if n == "customs":
        _need(not ((others.route_id == r["route_id"]) & (others.cargo_type == r["cargo_type"])).any(), "That route already has a customs row for this cargo type.")

def _csv_row_values(cols, values, base, adding):
    row = dict(base)
    for c in cols:
        n = c["name"]
        if c["pk"] and (not adding or c["auto"] and not values.get(n)): continue
        if c["pk"] and not adding: continue
        if n in values or adding:
            v = _val(c, values.get(n))
            _need(v is not None, f"\u201c{n}\u201d is required.")
            row[n] = v
    return row

def _set_cell(df, i, n, v, kind):
    if kind == "float" and df[n].dtype.kind == "i": df[n] = df[n].astype(float)
    df.at[i, n] = v

def _csv_insert(n, values, a):
    m = CSV_TABLES[n]
    if m.get("can_add") is False: raise HTTPException(400, "Add new routes on the Routes page, so its pricing, weather and customs rows are created together.")
    cols = _csv_cols(n)
    with _lock:
        df = _load(n); pk = m["pk"]; row = _csv_row_values(cols, values, {}, True)
        if "prefix" in m:
            nxt = int(df[pk].astype(str).str[1:].astype(int).max()) + 1; row[pk] = f"{m['prefix']}{nxt:0{m['width']}d}"
        _need(not (df[pk].astype(str) == str(row[pk])).any(), f"{pk} {row[pk]} already exists.")
        _validate_csv(n, row, df)
        df = pd.concat([df, pd.DataFrame([row])[list(df.columns)]], ignore_index=True)
        _save(df, f"{n}.csv"); _reload()
    return row[pk]

def _csv_update(n, key, values, a):
    cols = _csv_cols(n); pk = CSV_TABLES[n]["pk"]
    with _lock:
        df = _load(n); idx = df.index[df[pk].astype(str) == key]
        if not len(idx): raise HTTPException(404, "Row not found.")
        i = idx[0]; old = {k: _py(v) for k, v in df.loc[i].to_dict().items()}
        new = _csv_row_values(cols, values, old, False); _validate_csv(n, new, df, skip=i)
        for c in cols:
            if not c["pk"]: _set_cell(df, i, c["name"], new[c["name"]], c["kind"])
        _save(df, f"{n}.csv"); _reload()
    return _diff(old, new)

def _csv_delete(n, key, a):
    pk = CSV_TABLES[n]["pk"]
    with _lock:
        df = _load(n); idx = df.index[df[pk].astype(str) == key]
        if not len(idx): raise HTTPException(404, "Row not found.")
        row = df.loc[idx[0]]; rid = row["route_id"]
        if n == "routes":
            used = db.one("SELECT COUNT(*) n FROM quotations WHERE route_id=?", (rid,))["n"]
            _need(used == 0, f"{used} quotation(s) use this route. Switch it off on the Routes page instead of deleting it.")
            for o in ("routes", "pricing", "weather", "customs"):
                d = _load(o); _save(d[d.route_id != rid], f"{o}.csv")
            db.run("DELETE FROM margin_overrides WHERE scope=?", (rid,))
        else:
            if n in ("pricing", "weather"): _need(rid not in set(_load("routes").route_id), "Every route needs a row here. Edit this row, or delete the route itself.")
            _save(df.drop(index=idx[0]), f"{n}.csv")
        _reload()

# ---------------------------------------------------------------- write endpoints
@db_admin_router.post("/{src}")
def add(src: str, b: Body, a=A):
    _src(src)
    if SQL_TABLES.get(src, {}).get("readonly"): raise HTTPException(400, "This table is read-only.")
    key = _csv_insert(src, b.values, a) if src in CSV_TABLES else _sql_insert(src, _sql_cols(src), b.values, a)
    _log(a, src, "Added", key); return {"ok": True, "key": key}

@db_admin_router.put("/{src}/{key}")
def edit(src: str, key: str, b: Body, a=A):
    _src(src)
    if SQL_TABLES.get(src, {}).get("readonly"): raise HTTPException(400, "This table is read-only.")
    note = _csv_update(src, key, b.values, a) if src in CSV_TABLES else _sql_update(src, _sql_cols(src), key, b.values, a)[1]
    if note != "No changes.": _log(a, src, "Edited", key, note)
    return {"ok": True, "note": note}

@db_admin_router.delete("/{src}/{key}")
def remove(src: str, key: str, a=A):
    _src(src)
    if SQL_TABLES.get(src, {}).get("readonly"): raise HTTPException(400, "This table is read-only.")
    if src in CSV_TABLES: _csv_delete(src, key, a)
    else: _sql_delete(src, _sql_cols(src), key, a)
    _log(a, src, "Deleted", key); return {"ok": True}


# =========================================================
# APPLICATION
# =========================================================
@asynccontextmanager
async def lifespan(app):
    db.init(); security.bootstrap_admin()
    if os.getenv("JWT_SECRET", "dev-secret-change-me") == "dev-secret-change-me": print("WARNING: set JWT_SECRET in backend/.env before going live.")
    from .services import email_service
    print("[Tideline] E-mail:", email_service.status(), flush=True)
    yield

app = FastAPI(title="Tideline API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(admin_router)
app.include_router(routes_router)
app.include_router(reviews_router)
app.include_router(db_admin_router)

@app.get("/api/health")
def health(): return {"status": "ok", "app": "Tideline"}
