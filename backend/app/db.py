import os, sqlite3, json, threading, datetime as dt
DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tideline.db"))
_local = threading.local()

def conn():
    c = getattr(_local, "c", None)
    if c is None:
        c = sqlite3.connect(DB_PATH, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA foreign_keys=ON")
        _local.c = c
    return c

def now(): return dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, name TEXT,
  company TEXT, phone TEXT, role TEXT NOT NULL DEFAULT 'user', verified INTEGER DEFAULT 0, active INTEGER DEFAULT 1,
  is_main_admin INTEGER DEFAULT 0, created_at TEXT, last_login TEXT);
CREATE TABLE IF NOT EXISTS otps(id INTEGER PRIMARY KEY, email TEXT NOT NULL, purpose TEXT NOT NULL, code_hash TEXT NOT NULL,
  expires_at REAL NOT NULL, attempts INTEGER DEFAULT 0, created_at REAL NOT NULL, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS quotations(id INTEGER PRIMARY KEY, ref TEXT UNIQUE, user_email TEXT NOT NULL, origin TEXT, destination TEXT,
  cargo TEXT, containers INTEGER, route_id TEXT, green_offset INTEGER DEFAULT 0, status TEXT DEFAULT 'Pending',
  breakdown TEXT, route_snapshot TEXT, total_usd REAL, cost_usd REAL, profit_usd REAL, co2_t REAL, offset_usd REAL DEFAULT 0,
  margin_percent REAL, fuel_extra_percent REAL DEFAULT 0, risk_extra_usd REAL DEFAULT 0, docs TEXT, notes TEXT,
  admin_remarks TEXT, valid_until TEXT, tracking_stage TEXT, exception_note TEXT, created_at TEXT, updated_at TEXT,
  viewed_at TEXT, decided_at TEXT, decided_by TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, quote_id INTEGER NOT NULL, at TEXT, actor TEXT, action TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS tracking(id INTEGER PRIMARY KEY, quote_id INTEGER NOT NULL, stage TEXT, note TEXT, at TEXT, actor TEXT);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_email TEXT, title TEXT, body TEXT, link TEXT, read INTEGER DEFAULT 0, at TEXT);
CREATE TABLE IF NOT EXISTS margin_overrides(scope TEXT PRIMARY KEY, margin_percent REAL, fuel_extra_percent REAL DEFAULT 0, risk_extra_usd REAL DEFAULT 0, updated_by TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, user_email TEXT NOT NULL, name TEXT, company TEXT, rating INTEGER NOT NULL, title TEXT, comment TEXT,
  quote_ref TEXT, visible INTEGER DEFAULT 1, admin_reply TEXT, replied_by TEXT, replied_at TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS announcements(id INTEGER PRIMARY KEY, text TEXT, active INTEGER DEFAULT 1, by TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS db_changes(id INTEGER PRIMARY KEY, at TEXT, actor TEXT, source TEXT, action TEXT, row_key TEXT, note TEXT);
"""
DEFAULT_SETTINGS = {"offset_per_tonne_usd": "15", "quote_valid_days": "7"}

def init():
    c = conn(); c.executescript(SCHEMA)
    try: c.execute("ALTER TABLE users ADD COLUMN approved INTEGER DEFAULT 1")   # admins who sign up themselves wait for approval
    except Exception: pass
    for k, v in DEFAULT_SETTINGS.items(): c.execute("INSERT OR IGNORE INTO settings VALUES(?,?)", (k, v))
    c.commit()

def q(sql, args=()): return [dict(r) for r in conn().execute(sql, args).fetchall()]
def one(sql, args=()):
    r = conn().execute(sql, args).fetchone(); return dict(r) if r else None
def run(sql, args=()):
    c = conn(); cur = c.execute(sql, args); c.commit(); return cur.lastrowid
def setting(key, default=None):
    r = one("SELECT value FROM settings WHERE key=?", (key,)); return r["value"] if r else default
def set_setting(key, value): run("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
def j(x): return json.dumps(x, default=str)
