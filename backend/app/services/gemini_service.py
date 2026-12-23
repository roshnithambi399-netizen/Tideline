import os, json, re, httpx

class GeminiError(Exception): pass
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACKS = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest"]
_good = {}   # remembers the model that worked
def model(): return _good.get("m") or os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
def is_configured(): return bool(os.getenv("GEMINI_API_KEY"))

def _call(payload):
    if not is_configured(): raise GeminiError("The AI assistant needs a Gemini API key. Add GEMINI_API_KEY to backend/.env and restart.")
    chain = [model()] + [m for m in FALLBACKS if m != model()]
    last = ""
    for m in chain:                       # Google retires models: if one is gone (404), try the next
        try:
            r = httpx.post(f"{BASE}/{m}:generateContent", params={"key": os.environ["GEMINI_API_KEY"].strip()}, json=payload, timeout=40)
        except Exception as e: raise GeminiError(f"Could not reach Gemini: {e}")
        if r.status_code == 404: last = r.text[:160]; continue
        if r.status_code >= 300: raise GeminiError(f"Gemini error {r.status_code}: {r.text[:200]}")
        _good["m"] = m
        try: return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
        except Exception: raise GeminiError("Gemini returned an empty answer. Please try again.")
    raise GeminiError("No Gemini model is available for this key. Set GEMINI_MODEL in backend/.env to a current model name from aistudio.google.com. " + last)

PROJECT_INFO = """Tideline is a freight route comparison and quotation web app. Frontend: React (Vite) with Leaflet maps. Backend: FastAPI (Python) with SQLite. AI: Google Gemini.
Agents: Route, Pricing, Margin, Customs, Weather. Data: routes, pricing, weather and customs CSV files.
Customers: compare every route for a trip, submit a quote (3 steps), tick customs documents, see status, cancel or re-quote, download a PDF once approved, track shipments, check weather, write reviews.
Admins: review, adjust price, approve or reject, update tracking, manage pricing, people and data.
Sign-in uses e-mail one-time codes. Route score = transit 40%, distance 25%, stops 35%.
Limits: weather comes from a stored file, not a live forecast; sea lanes and port congestion are estimates; CO2 is an estimate; the document checklist is not a legal check."""

SYSTEM = """You are Tideline Assistant, a friendly freight-quotation helper inside the Tideline web app.
Use simple words and short answers (max ~120 words; up to ~220 when asked for all details of a quote). Explain shipping terms plainly ("stops" = transshipments).
Use ONLY the project info and app context below for facts about the app, quotes, routes, prices, CO2 and customs.
"This quote" means open_quote, or else the route selected on the New Quote screen (not yet submitted). If neither exists, ask which reference and list recent ones.
When asked for all details, cover reference, status, trip, cargo, route, transit, price breakdown, CO2, risk, weather, customs documents, validity and tracking, where present. Plain text, no markdown. If something is not in the context, say so.
Never invent prices. Customs advice is general guidance, not legal advice."""

def chat(message, history, context):
    contents = [{"role": "model" if h["role"] == "assistant" else "user", "parts": [{"text": h["text"]}]} for h in (history or [])[-8:]]
    contents.append({"role": "user", "parts": [{"text": message}]})
    return _call({"systemInstruction": {"parts": [{"text": SYSTEM + "\n\nPROJECT INFO:\n" + PROJECT_INFO + "\n\nAPP CONTEXT:\n" + json.dumps(context, default=str)[:24000]}]}, "contents": contents,
                  "generationConfig": {"temperature": 0.4, "maxOutputTokens": 900}})

def insight(context):
    prompt = ("You are Tideline's voyage analyst. In 3 short sentences (max 70 words, plain words, no markdown), tell the customer which route is best and why, "
              "mention one trade-off (price, days, CO2 or risk) and one thing to check (customs documents or weather). Use ONLY these facts, never invent numbers.\n" + json.dumps(context, default=str)[:5000])
    return _call({"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.3, "maxOutputTokens": 250}}).strip()

def parse_quote(text, origins, destinations, cargos):
    prompt = f"""Extract a freight quote request from the text. Allowed origins: {origins}. Allowed destinations: {destinations}. Allowed cargo types: {cargos}.
Pick the closest allowed value, or null if not stated. containers is an integer or null. green_offset is true only if the user asks for carbon offset.
Text: {text}"""
    schema = {"type": "OBJECT", "properties": {"origin": {"type": "STRING", "nullable": True}, "destination": {"type": "STRING", "nullable": True},
              "cargo": {"type": "STRING", "nullable": True}, "containers": {"type": "INTEGER", "nullable": True}, "green_offset": {"type": "BOOLEAN"}},
              "required": ["origin", "destination", "cargo", "containers", "green_offset"]}
    out = _call({"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "responseSchema": schema}})
    try: return json.loads(out)
    except Exception: raise GeminiError("Could not understand that request. Try: Quote 15 containers of Automotive from Mumbai to Hamburg.")

def basic_parse(text, origins, destinations, cargos):
    """Fallback used only when Gemini is unavailable (simple pattern match)."""
    t = text.lower(); res = {"origin": None, "destination": None, "cargo": None, "containers": None, "green_offset": "offset" in t}
    m = re.search(r"(\d+)\s*(?:x\s*)?(?:containers?|teu|boxes)?", t); res["containers"] = int(m.group(1)) if m else None
    for c in cargos:
        if c.lower() in t: res["cargo"] = c
    mo = re.search(r"from\s+(.+?)\s+to\s+(.+?)(?:$|\s+(?:with|for|please)|[.,])", t)
    if mo:
        for o in origins:
            if o.lower() == mo.group(1).strip(): res["origin"] = o
        for d in destinations:
            if d.lower() == mo.group(2).strip(): res["destination"] = d
    return res
