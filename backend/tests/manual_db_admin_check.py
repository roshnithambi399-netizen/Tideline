import os, sys, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ["JWT_SECRET"] = "x"
os.environ["ADMIN_INITIAL_PASSWORD"] = "AdminPass1"
sys.path.insert(0, "" + os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "")
from fastapi.testclient import TestClient
from app.main import app
from app import db, security as sec
with TestClient(app) as c:
    adm = db.one("SELECT * FROM users WHERE is_main_admin=1")
    H = {"Authorization": "Bearer " + sec.make_token(adm)}
    r = c.get("/api/admin/db/tables", headers=H); print(r.status_code, [(t["name"], t["rows"]) for t in r.json()])
    # users: add, edit, guards
    r = c.post("/api/admin/db/users", headers=H, json={"values": {"email": "z@x.com", "name": "Z", "new_password": "Passw0rd1", "role": "user"}}); print("add user", r.status_code, r.json())
    uid = r.json()["key"]
    print("dup", c.post("/api/admin/db/users", headers=H, json={"values": {"email": "z@x.com", "new_password": "Passw0rd1"}}).json())
    print("weakpw", c.post("/api/admin/db/users", headers=H, json={"values": {"email": "q@x.com", "new_password": "abc"}}).json())
    print("edit", c.put(f"/api/admin/db/users/{uid}", headers=H, json={"values": {"company": "ZCo", "phone": "+919876543210", "new_password": "NewPass22"}}).json())
    print("del main", c.delete(f"/api/admin/db/users/{adm['id']}", headers=H).json())
    print("demote main", c.put(f"/api/admin/db/users/{adm['id']}", headers=H, json={"values": {"role": "user"}}).json())
    print("list users", c.get("/api/admin/db/users?search=ZCo", headers=H).json()["rows"][0].keys())
    # non-main admin cannot touch admins
    c.post("/api/admin/db/users", headers=H, json={"values": {"email": "a2@x.com", "new_password": "Passw0rd1", "role": "admin"}})
    a2 = db.one("SELECT * FROM users WHERE email='a2@x.com'"); H2 = {"Authorization": "Bearer " + sec.make_token(a2)}
    print("a2 edits main", c.put(f"/api/admin/db/users/{adm['id']}", headers=H2, json={"values": {"name": "x"}}).status_code)
    print("a2 makes admin", c.put(f"/api/admin/db/users/{uid}", headers=H2, json={"values": {"role": "admin"}}).status_code)
    print("a2 backup", c.get("/api/admin/db/backup", headers=H2).status_code, "main backup", c.get("/api/admin/db/backup", headers=H).status_code)
    # settings / generic
    print("setting", c.put("/api/admin/db/settings/quote_valid_days", headers=H, json={"values": {"value": "10"}}).json(), db.setting("quote_valid_days"))
    print("add setting", c.post("/api/admin/db/settings", headers=H, json={"values": {"key": "foo", "value": "bar"}}).json())
    print("announce", c.post("/api/admin/db/announcements", headers=H, json={"values": {"text": "Hello", "active": "1"}}).json())
    # csv
    print("pricing", c.put("/api/admin/db/pricing/P0001", headers=H, json={"values": {"target_margin_percent": "12.5", "demand_factor": "1.1"}}).json())
    print("bad", c.put("/api/admin/db/pricing/P0001", headers=H, json={"values": {"target_margin_percent": "90"}}).json())
    print("weather", c.put("/api/admin/db/weather/R0001", headers=H, json={"values": {"storm_probability": "30"}}).json())
    print("customs add", c.post("/api/admin/db/customs", headers=H, json={"values": {"route_id": "R0001", "cargo_type": "Test Cargo", "hs_code_required": "Yes", "commercial_invoice": "Yes", "packing_list": "Yes", "certificate_of_origin": "No", "restricted_cargo": "No", "customs_status": "Valid"}}).json())
    print("routes add", c.post("/api/admin/db/routes", headers=H, json={"values": {}}).json())
    print("route edit", c.put("/api/admin/db/routes/R0002", headers=H, json={"values": {"transit_days": "17", "active": "1"}}).json())
    from app.services import quotation_service as qs
    print("agent reloaded", float(qs.pricing_agent.df.loc["P0001" and "R0001", "target_margin_percent"]), int(qs.route_agent.routes[qs.route_agent.routes.route_id=="R0002"].transit_days.iloc[0]))
    print("del pricing", c.delete("/api/admin/db/pricing/P0001", headers=H).json())
    print("del route", c.delete("/api/admin/db/routes/R0650", headers=H).json())
    print("export", c.get("/api/admin/db/routes/export.csv", headers=H).text[:80].replace("\r\n"," | "), c.get("/api/admin/db/users/export.csv", headers=H).text[:60].replace("\r\n"," | "))
    print("changes", [ (x["source"],x["action"],x["row_key"]) for x in c.get("/api/admin/db/db_changes", headers=H).json()["rows"]][:6])
    print("ro", c.delete("/api/admin/db/db_changes/1", headers=H).json())
    print("quote list cols", len(c.get("/api/admin/db/quotations", headers=H).json()["columns"]), c.get("/api/admin/db/nope", headers=H).status_code)
