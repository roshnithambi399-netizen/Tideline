import os, time, functools, threading
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
_lock = threading.Lock()
STATS = {}   # agent name -> {"calls": n, "errors": n, "total_ms": x, "last_run": ts, "last_error": str}

def tracked(agent_name):
    """Decorator: records calls / errors / speed so the admin 'Agents' page can show agent health."""
    def deco(fn):
        @functools.wraps(fn)
        def wrap(*a, **k):
            t0 = time.time()
            try:
                return fn(*a, **k)
            except Exception as e:
                with _lock:
                    s = STATS.setdefault(agent_name, {"calls": 0, "errors": 0, "total_ms": 0.0, "last_run": None, "last_error": None})
                    s["errors"] += 1; s["last_error"] = str(e)[:200]
                raise
            finally:
                with _lock:
                    s = STATS.setdefault(agent_name, {"calls": 0, "errors": 0, "total_ms": 0.0, "last_run": None, "last_error": None})
                    s["calls"] += 1; s["total_ms"] += (time.time() - t0) * 1000; s["last_run"] = time.time()
        return wrap
    return deco
