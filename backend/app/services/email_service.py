"""Real e-mail sending. Providers: smtp | brevo | resend  (set EMAIL_PROVIDER in .env).
There is NO demo/fallback OTP: if e-mail is not configured, sending fails with a clear error."""
import os, smtplib, ssl, threading, logging, html as _html, httpx
log = logging.getLogger("tideline.mail")
from email.message import EmailMessage

class EmailNotConfigured(Exception): pass
class EmailSendFailed(Exception): pass

def _env(name, default=""):
    v = os.getenv(name, default) or ""
    return v.strip().strip('"').strip("'")

def _cfg():
    return {"provider": os.getenv("EMAIL_PROVIDER", "smtp").lower(), "from_email": os.getenv("EMAIL_FROM", ""), "from_name": os.getenv("EMAIL_FROM_NAME", "Tideline")}

def is_configured():
    c = _cfg(); p = c["provider"]
    if p == "brevo": return bool(os.getenv("BREVO_API_KEY") and c["from_email"])
    if p == "resend": return bool(os.getenv("RESEND_API_KEY") and c["from_email"])
    return bool(_env("SMTP_HOST") and _env("SMTP_USER") and _env("SMTP_PASSWORD"))

def status():
    """Plain-words description of the e-mail setup (used at start-up and by check_email.py)."""
    p = _cfg()["provider"]
    if p == "smtp":
        miss = [k for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD") if not _env(k)]
        return (f"READY (smtp {_env('SMTP_HOST')}:{_env('SMTP_PORT', '587')} as {_env('SMTP_USER')})" if not miss else f"NOT READY. Missing in backend/.env: {', '.join(miss)}")
    miss = [k for k in (("BREVO_API_KEY" if p == "brevo" else "RESEND_API_KEY"), "EMAIL_FROM") if not _env(k)]
    return f"READY ({p})" if not miss else f"NOT READY. Missing in backend/.env: {', '.join(miss)}"

def send_email(to, subject, html, text=None):
    if not is_configured():
        raise EmailNotConfigured("E-mail sending is not set up yet. Add your e-mail settings to backend/.env (see README) and restart the server.")
    c = _cfg(); p = c["provider"]; frm = c["from_email"] or os.getenv("SMTP_USER")
    try:
        if p == "brevo":
            r = httpx.post("https://api.brevo.com/v3/smtp/email", timeout=20, headers={"api-key": os.environ["BREVO_API_KEY"]},
                           json={"sender": {"name": c["from_name"], "email": frm}, "to": [{"email": to}], "subject": subject, "htmlContent": html})
            if r.status_code >= 300: raise EmailSendFailed(f"Brevo error {r.status_code}: {r.text[:200]}")
        elif p == "resend":
            r = httpx.post("https://api.resend.com/emails", timeout=20, headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"},
                           json={"from": f"{c['from_name']} <{frm}>", "to": [to], "subject": subject, "html": html})
            if r.status_code >= 300: raise EmailSendFailed(f"Resend error {r.status_code}: {r.text[:200]}")
        else:
            msg = EmailMessage(); msg["Subject"] = subject; msg["From"] = f"{c['from_name']} <{frm}>"; msg["To"] = to
            msg.set_content(text or "Please view this e-mail in an HTML-capable client."); msg.add_alternative(html, subtype="html")
            host, port = _env("SMTP_HOST"), int(_env("SMTP_PORT", "587") or 587)
            user, pw = _env("SMTP_USER"), _env("SMTP_PASSWORD").replace(" ", "")   # Gmail shows app passwords in groups of 4: spaces are not part of it
            def via_starttls(h, pt):
                with smtplib.SMTP(h, pt, timeout=20) as s:
                    s.starttls(context=ssl.create_default_context()); s.login(user, pw); s.send_message(msg)
            def via_ssl(h, pt):
                with smtplib.SMTP_SSL(h, pt, context=ssl.create_default_context(), timeout=20) as s:
                    s.login(user, pw); s.send_message(msg)
            if port == 465: via_ssl(host, port)
            else:
                try: via_starttls(host, port)
                except (OSError, smtplib.SMTPConnectError) as net:      # port 587 blocked on some networks: try 465 once
                    try: via_ssl(host, 465)
                    except Exception: raise net
    except (EmailSendFailed, EmailNotConfigured): raise
    except Exception as e:
        raise EmailSendFailed(f"Could not send e-mail: {e}")

def wrap(title, body_html):
    return f"""<div style="font-family:Arial,sans-serif;background:#eef3f7;padding:24px"><div style="max-width:520px;margin:auto;background:#fff;border-radius:12px;overflow:hidden">
<div style="background:#0b3a53;color:#fff;padding:18px 24px;font-size:20px;font-weight:bold">Tideline</div>
<div style="padding:24px;color:#1b2b34"><h2 style="margin-top:0">{title}</h2>{body_html}</div>
<div style="padding:14px 24px;font-size:12px;color:#6b7c85;background:#f6f9fb">Tideline freight quotations. If you did not expect this e-mail you can ignore it.</div></div></div>"""

def send_decision_email(to, ref, decision, remarks, link, total=None, valid_until=None):
    ok = decision == "Approved"
    col = "#1a7f4b" if ok else "#b3261e"
    extra = f"<p>Total quote: <b>${total:,.2f}</b>. Valid until <b>{valid_until}</b>.</p>" if ok and total is not None else ""
    body = f"""<p>Your quotation <b>{ref}</b> was <b style="color:{col}">{decision}</b>.</p>{extra}
<p><b>Admin remarks:</b><br>{remarks or "No remarks."}</p>
<p><a href="{link}" style="background:#0b6e8f;color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none;display:inline-block">Track your quotation</a></p>"""
    send_email(to, f"Tideline quotation {ref}: {decision}", wrap(f"Quotation {decision.lower()}", body))


def _public_url(): return os.getenv("PUBLIC_URL", "http://localhost:5173").rstrip("/")

def send_notice(to, title, body, link=""):
    """E-mail a status notice (quote submitted, under review, price changed, shipment update...).
    Runs in the background so the app stays fast, never raises, and logs failures. Returns False if e-mail is not set up."""
    if not to or "@sample.tideline.test" in to or not is_configured(): return False
    href = f"{_public_url()}{link}" if link.startswith("/") else link
    btn = f'<p><a href="{href}" style="background:#0b6e8f;color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none;display:inline-block">Open in Tideline</a></p>' if href else ""
    html = wrap(_html.escape(title), f"<p>{_html.escape(body)}</p>{btn}")
    def run():
        try: send_email(to, f"Tideline: {title}", html, text=f"{title}\n{body}\n{href}")
        except Exception as e: log.warning("Notice e-mail to %s failed: %s", to, e)
    threading.Thread(target=run, daemon=True).start(); return True
