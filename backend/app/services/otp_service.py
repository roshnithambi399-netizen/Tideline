import os, time, secrets, hmac, hashlib
from .. import db
from . import email_service as es

TTL = 600; MAX_ATTEMPTS = 5; COOLDOWN = 45
def _hash(email, purpose, code): return hashlib.sha256(f"{os.getenv('JWT_SECRET','dev')}|{email}|{purpose}|{code}".encode()).hexdigest()

class OtpError(Exception):
    def __init__(self, msg, status=400): super().__init__(msg); self.status = status

def send_otp(email, purpose):
    last = db.one("SELECT created_at FROM otps WHERE email=? AND purpose=? ORDER BY id DESC LIMIT 1", (email, purpose))
    if last and time.time() - last["created_at"] < COOLDOWN:
        raise OtpError(f"Please wait {int(COOLDOWN - (time.time() - last['created_at']))} seconds before asking for another code.", 429)
    if not es.is_configured():
        raise OtpError("E-mail sending is not set up yet. Add your e-mail settings to backend/.env (see README) and restart the server.", 503)
    code = f"{secrets.randbelow(1000000):06d}"
    db.run("UPDATE otps SET used=1 WHERE email=? AND purpose=?", (email, purpose))
    oid = db.run("INSERT INTO otps(email,purpose,code_hash,expires_at,created_at) VALUES(?,?,?,?,?)", (email, purpose, _hash(email, purpose, code), time.time() + TTL, time.time()))
    body = f"""<p>Your Tideline verification code is:</p><p style="font-size:34px;letter-spacing:8px;font-weight:bold;color:#0b6e8f;margin:12px 0">{code}</p>
<p>It expires in 10 minutes. Never share this code with anyone.</p>"""
    try:
        es.send_email(email, "Your Tideline verification code", es.wrap("Verify it's you", body), text=f"Your Tideline code is {code}. It expires in 10 minutes.")
    except es.EmailNotConfigured as e:
        db.run("DELETE FROM otps WHERE id=?", (oid,)); raise OtpError(str(e), 503)
    except es.EmailSendFailed as e:
        print(f"[Tideline] OTP e-mail to {email} FAILED: {e}", flush=True)
        db.run("DELETE FROM otps WHERE id=?", (oid,)); raise OtpError(str(e), 502)

def verify_otp(email, purpose, code):
    row = db.one("SELECT * FROM otps WHERE email=? AND purpose=? AND used=0 ORDER BY id DESC LIMIT 1", (email, purpose))
    if not row: raise OtpError("No active code. Please request a new one.")
    if time.time() > row["expires_at"]: raise OtpError("This code has expired. Please request a new one.")
    if row["attempts"] >= MAX_ATTEMPTS: raise OtpError("Too many wrong attempts. Please request a new code.", 429)
    db.run("UPDATE otps SET attempts=attempts+1 WHERE id=?", (row["id"],))
    if not hmac.compare_digest(row["code_hash"], _hash(email, purpose, str(code).strip())): raise OtpError("That code is not correct.")
    db.run("UPDATE otps SET used=1 WHERE id=?", (row["id"],))
