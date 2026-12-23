"""End-to-end test of the whole quote flow. E-mail is captured in memory (nothing is sent).
Run:  python -m pytest -q tests   (or)   python tests/test_flow.py"""
import os, re, sys, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db"); os.environ["JWT_SECRET"] = "test-secret"
os.environ["MAIN_ADMIN_EMAIL"] = "tideline.ai@gmail.com"; os.environ["ADMIN_INITIAL_PASSWORD"] = "AdminPass1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from app.main import app
from app.services import email_service as es, otp_service

SENT = []
es.is_configured = lambda: True
es.send_email = lambda to, subject, html, text=None: SENT.append((to, subject, html, text))
otp_service.COOLDOWN = 0

def code(to): return re.search(r"\b(\d{6})\b", [m for m in SENT if m[0] == to and "verification" in m[1]][-1][2]).group(1)

def test_everything():
    with TestClient(app) as c:
        H = lambda t: {"Authorization": f"Bearer {t}"}
        # sign up + OTP
        assert c.post("/api/auth/signup", json={"email": "bob@acme.com", "password": "Passw0rd1", "company": "Acme", "phone": "9999999999"}).status_code == 200
        assert c.post("/api/auth/signup/verify", json={"email": "bob@acme.com", "otp": "000000"}).status_code == 400
        tok = c.post("/api/auth/signup/verify", json={"email": "bob@acme.com", "otp": code("bob@acme.com")}).json()["token"]
        # user cannot use admin portal
        assert c.post("/api/auth/login", json={"email": "bob@acme.com", "password": "Passw0rd1", "portal": "admin"}).status_code == 403
        # admin login with OTP
        assert c.post("/api/auth/login", json={"email": "tideline.ai@gmail.com", "password": "bad", "portal": "admin"}).status_code == 401
        assert c.post("/api/auth/login", json={"email": "tideline.ai@gmail.com", "password": "AdminPass1", "portal": "admin"}).status_code == 200
        atok = c.post("/api/auth/login/verify", json={"email": "tideline.ai@gmail.com", "otp": code("tideline.ai@gmail.com"), "portal": "admin"}).json()["token"]
        assert c.get("/api/admin/dashboard", headers=H(tok)).status_code == 403
        # compare: all routes, badges, customer must not see profit
        cmp_ = c.post("/api/compare", headers=H(tok), json={"origin": "Chennai", "destination": "Rotterdam", "cargo": "Electronics", "containers": 5, "green_offset": True}).json()
        assert len(cmp_["routes"]) == 5 and cmp_["best_route_id"] == "R0001" and "Best overall" in cmp_["routes"][0]["badges"]
        assert "profit_usd" not in cmp_["routes"][0]["price"]["per_container"] and cmp_["routes"][0]["price"]["offset_usd"] > 0
        # restricted cargo cannot be quoted
        r = c.post("/api/quotes", headers=H(tok), json={"origin": "Chennai", "destination": "Rotterdam", "cargo": "Pharmaceuticals", "containers": 2, "route_id": "R0004"})
        assert r.status_code == 400
        # create quote
        q = c.post("/api/quotes", headers=H(tok), json={"origin": "Chennai", "destination": "Rotterdam", "cargo": "Electronics", "containers": 5, "route_id": "R0001", "green_offset": True,
                                                       "docs": {"commercial_invoice": True, "packing_list": True, "certificate_of_origin": True, "hs_code": "8517"}}).json()
        assert q["status"] == "Pending" and q["ref"].startswith("TL-")
        assert c.get(f"/api/quotes/{q['id']}/pdf", headers=H(tok)).status_code == 400   # not approved yet
        # admin sees, simulates, adjusts, approves
        d = c.get(f"/api/admin/quotes/{q['id']}", headers=H(atok)).json(); assert d["status"] == "Under review"
        sim = c.post(f"/api/admin/quotes/{q['id']}/simulate", headers=H(atok), json={"margin_percent": 25}).json(); assert sim["profit_change_usd"] > 0
        d = c.post(f"/api/admin/quotes/{q['id']}/adjust", headers=H(atok), json={"margin_percent": 25}).json(); assert d["margin_percent"] == 25
        assert c.post(f"/api/admin/quotes/{q['id']}/decision", headers=H(atok), json={"decision": "Rejected", "remarks": ""}).status_code == 400
        d = c.post(f"/api/admin/quotes/{q['id']}/decision", headers=H(atok), json={"decision": "Approved", "remarks": "Looks good"}).json()
        assert d["status"] == "Approved" and d["email_status"] == "sent" and any("Approved" in m[1] for m in SENT)
        assert [a["action"] for a in d["audit"]] == ["Submitted", "Viewed by admin", "Margin adjusted", "Approved"]
        # user sees status, tracking, PDF; customer view hides admin actors
        mine = c.get(f"/api/quotes/{q['id']}", headers=H(tok)).json()
        assert mine["status"] == "Approved" and mine["tracking_stage"] == "Ordered" and "profit_usd" not in str(mine["price"])
        pdf = c.get(f"/api/quotes/{q['id']}/pdf", headers=H(tok)); assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
        from app.services.pdf_service import sign
        assert c.get("/api/verify", params={"ref": q["ref"], "sig": sign(q["ref"])}).json()["valid"] is True
        assert c.get("/api/verify", params={"ref": q["ref"], "sig": "bad"}).json()["valid"] is False
        # tracking stages
        for st in ["Shipped / In Transit", "Out for Delivery", "Delivered"]:
            assert c.post(f"/api/admin/quotes/{q['id']}/tracking", headers=H(atok), json={"stage": st}).status_code == 200
        assert c.get(f"/api/quotes/{q['id']}", headers=H(tok)).json()["tracking_stage"] == "Delivered"
        # dashboard numbers
        dash = c.get("/api/admin/dashboard", headers=H(atok)).json()
        assert dash["counts"]["Approved"] == 1 and dash["sustainability"]["total_co2_t"] > 0 and dash["revenue_this_month"] > 0 and len(dash["monthly"]) == 12
        # pricing override + preview + agents + export
        assert c.post("/api/admin/pricing/preview", headers=H(atok), json={"scope": "global", "margin_percent": 20}).status_code == 200
        assert c.put("/api/admin/pricing/override", headers=H(atok), json={"scope": "R0001", "margin_percent": 30}).status_code == 200
        c2 = c.post("/api/compare", headers=H(tok), json={"origin": "Chennai", "destination": "Rotterdam", "cargo": "Electronics", "containers": 1}).json()
        assert c2["routes"][0]["total_usd"] > cmp_["routes"][0]["total_usd"] / 5
        assert all(a["status"] == "Healthy" for a in c.get("/api/admin/agents", headers=H(atok)).json()["agents"])
        assert c.get("/api/admin/quotes/export.csv", headers=H(atok)).text.count("\n") >= 2
        # only main admin adds admins; invitation e-mailed
        assert c.post("/api/admin/admins", headers=H(atok), json={"email": "new.admin@x.com"}).status_code == 200
        assert any(m[0] == "new.admin@x.com" for m in SENT)
        assert c.post("/api/admin/admins", headers=H(tok), json={"email": "x@y.com"}).status_code == 403
        # cancel flow
        q2 = c.post("/api/quotes", headers=H(tok), json={"origin": "Mumbai", "destination": "Hamburg", "cargo": "Food", "containers": 1, "route_id": "R0081"}).json()
        assert c.post(f"/api/quotes/{q2['id']}/cancel", headers=H(tok)).json()["status"] == "Cancelled"
        # NL quote builder (basic fallback, no Gemini key)
        f = c.post("/api/chat/quote", headers=H(tok), json={"text": "Quote 15 containers of Automotive from Mumbai to Hamburg"}).json()["fields"]
        assert f["origin"] == "Mumbai" and f["destination"] == "Hamburg" and f["cargo"] == "Automotive" and f["containers"] == 15
        # chat without key => clear message, no crash
        assert c.post("/api/chat", headers=H(tok), json={"message": "hi"}).status_code == 503
    print("ALL TESTS PASSED")

if __name__ == "__main__": test_everything()
