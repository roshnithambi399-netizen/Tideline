import os, re, time, datetime as dt
import bcrypt, jwt
from fastapi import Header, HTTPException, Request
from . import db

SECRET = lambda: os.getenv("JWT_SECRET", "dev-secret-change-me")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")

def hash_pw(p): return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()
def check_pw(p, h):
    try: return bcrypt.checkpw(p.encode(), h.encode())
    except Exception: return False
def valid_email(e): return bool(EMAIL_RE.match(e or "")) and len(e) < 120
def normalize_phone(raw):
    """Return the phone as +<country code><number> (digits only) or raise ValueError with a plain message."""
    s = re.sub(r"[\s\-().]", "", (raw or "").strip())
    if not s: raise ValueError("Please enter a phone number.")
    if not s.startswith("+"): raise ValueError("Please include the country code, for example +91 98765 43210.")
    d = s[1:]
    if not d.isdigit(): raise ValueError("The phone number can only have digits (and spaces or dashes).")
    if len(d) < 8: raise ValueError("That phone number is too short. Please check it.")
    if len(d) > 15: raise ValueError("That phone number is too long. Please check it.")
    if len(set(d)) == 1: raise ValueError("Please enter a real phone number.")
    return "+" + d

def strong(p): return len(p or "") >= 8 and re.search(r"[A-Za-z]", p) and re.search(r"\d", p)

def make_token(user):
    return jwt.encode({"sub": user["email"], "role": user["role"], "exp": dt.datetime.utcnow() + dt.timedelta(hours=12)}, SECRET(), algorithm="HS256")

def current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401, "Please sign in.")
    try: d = jwt.decode(authorization[7:], SECRET(), algorithms=["HS256"])
    except Exception: raise HTTPException(401, "Your session expired. Please sign in again.")
    u = db.one("SELECT * FROM users WHERE email=?", (d["sub"],))
    if not u or not u["active"]: raise HTTPException(401, "This account is not active.")
    return u

def current_admin(authorization: str = Header(None)):
    u = current_user(authorization)
    if u["role"] != "admin": raise HTTPException(403, "Admins only.")
    return u

def main_admin(authorization: str = Header(None)):
    u = current_admin(authorization)
    if not u["is_main_admin"]: raise HTTPException(403, "Only the main admin can do this.")
    return u

_attempts = {}
def throttle(key, limit=8, window=600):
    now = time.time(); arr = [t for t in _attempts.get(key, []) if now - t < window]
    if len(arr) >= limit: raise HTTPException(429, "Too many tries. Please wait a few minutes.")
    arr.append(now); _attempts[key] = arr

def public_user(u):
    return {k: u[k] for k in ("email", "name", "company", "phone", "role", "is_main_admin")}

def bootstrap_admin():
    email = os.getenv("MAIN_ADMIN_EMAIL", "tideline.ai@gmail.com").lower()
    pw = os.getenv("ADMIN_INITIAL_PASSWORD", "Tideline@2026")
    if not db.one("SELECT 1 FROM users WHERE email=?", (email,)):
        db.run("INSERT INTO users(email,password_hash,name,company,role,verified,is_main_admin,created_at) VALUES(?,?,?,?,?,?,?,?)",
               (email, hash_pw(pw), "Main Admin", "Tideline", "admin", 1, 1, db.now()))
