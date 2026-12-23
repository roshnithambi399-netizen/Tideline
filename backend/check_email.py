"""Test your e-mail settings:   python check_email.py your.address@gmail.com
Sends one test message and prints the exact reason if it fails."""
import os, sys
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.services import email_service as es
print("Setup:", es.status())
to = sys.argv[1] if len(sys.argv) > 1 else os.getenv("SMTP_USER", "")
if not es.is_configured(): sys.exit("Fix backend/.env first (the file must be named exactly .env, in the backend folder), then run this again.")
try:
    es.send_email(to, "Tideline test e-mail", es.wrap("It works", "<p>Your Tideline e-mail settings are correct.</p>"), text="Your Tideline e-mail settings are correct.")
    print(f"SUCCESS: test e-mail sent to {to}. Check the inbox (and Spam).")
except Exception as e:
    print("FAILED:", e)
    m = str(e).lower()
    if "username and password not accepted" in m or "535" in m or "application-specific" in m: print("-> Gmail rejected the login. Use a 16-letter APP PASSWORD (not your Gmail password) and make sure SMTP_USER is the same Gmail account.")
    elif "timed out" in m or "unreachable" in m or "refused" in m or "getaddrinfo" in m: print("-> Cannot reach the mail server. Check internet/firewall/VPN; try SMTP_PORT=465.")
