"""OPTIONAL: fills the database with clearly-fake SAMPLE customers and quotations so you can see the
admin charts and tracking screens. Sample users use @sample.tideline.test addresses (they cannot sign in).
Run:  python seed_sample_data.py          Remove later by deleting tideline.db."""
import random, json, datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv; load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
from app import db, security
from app.services import quotation_service as qs
db.init(); security.bootstrap_admin(); rnd = random.Random(11)
pairs = qs.route_agent.routes.groupby(["origin", "destination"]).size().index.tolist()
cargos = qs.customs_agent.cargos; admin = os.getenv("MAIN_ADMIN_EMAIL", "tideline.ai@gmail.com")
for i in range(3):
    e = f"customer{i+1}@sample.tideline.test"
    if not db.one("SELECT 1 FROM users WHERE email=?", (e,)):
        db.run("INSERT INTO users(email,password_hash,name,company,phone,role,verified,active,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (e, "!", f"Sample Customer {i+1}", f"Sample Co {i+1}", "0000000000", "user", 1, 1, db.now()))
n = 0
for k in range(36):
    o, d = rnd.choice(pairs); cargo = rnd.choice(cargos); cm = qs.compare(o, d, cargo, rnd.randint(1, 20), rnd.random() < .3)
    ok = [r for r in cm["routes"] if not r["restricted"]]
    if not ok: continue
    r = rnd.choice(ok); e = f"customer{rnd.randint(1,3)}@sample.tideline.test"
    qid = qs.create_quote(e, {"origin": o, "destination": d, "cargo": cargo, "containers": cm["containers"], "route_id": r["route_id"], "green_offset": cm["green_offset"], "docs": {"commercial_invoice": True, "packing_list": True, "certificate_of_origin": True, "hs_code": "8517"}})
    when = dt.datetime.utcnow() - dt.timedelta(days=rnd.randint(0, 330)); ts = when.replace(microsecond=0).isoformat() + "Z"
    status = rnd.choices(["Approved", "Rejected", "Pending"], [.6, .15, .25])[0]
    db.run("UPDATE quotations SET created_at=?,updated_at=? WHERE id=?", (ts, ts, qid)); db.run("UPDATE audit SET at=? WHERE quote_id=?", (ts, qid))
    if status == "Pending": continue
    valid = (when + dt.timedelta(days=7)).date().isoformat() if status == "Approved" else None
    stage = rnd.choice(qs.STAGES) if status == "Approved" else None
    db.run("UPDATE quotations SET status=?,decided_at=?,decided_by=?,valid_until=?,tracking_stage=?,admin_remarks=? WHERE id=?", (status, ts, admin, valid, stage, "Sample decision", qid))
    qs.audit(qid, admin, status, "Sample data"); n += 1
    if stage:
        for s in qs.STAGES[: qs.STAGES.index(stage) + 1]: db.run("INSERT INTO tracking(quote_id,stage,note,at,actor) VALUES(?,?,?,?,?)", (qid, s, "", ts, admin))
print("Sample data added. Decided quotations:", n)
