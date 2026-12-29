"""POST /api/lead: checks a booking request and sends it to the owner by email, Telegram or both.

Runs as a Vercel Python function and, through dev.py, on a local computer.
Environment variables:
  RESEND_API_KEY  key from resend.com
  LEAD_EMAIL      address that receives the requests
  MAIL_FROM       sender, optional: needs your own domain in Resend
  BOT_TOKEN       token from @BotFather
  CHAT_ID         Telegram chat that receives the requests
Without a full pair (key and address, or token and chat) the form works in demo mode: data is checked but not sent or stored.
"""
import json
import os
import re
import time
import urllib.request
from datetime import date, timedelta
from html import escape, unescape
from http.server import BaseHTTPRequestHandler

SERVICES = {
    "1": ("Men's haircut", "Чоловіча стрижка", 25),
    "2": ("Beard trim", "Стрижка бороди", 15),
    "3": ("Haircut + beard", "Стрижка + борода", 35),
    "4": ("Kids haircut", "Дитяча стрижка", 20),
}
BARBERS = {
    "0": ("Any barber", "Будь-який майстер"),
    "1": ("Alex", "Олександр"),
    "2": ("Max", "Максим"),
    "3": ("Daniel", "Данило"),
}
TIMES = {f"{hour:02d}:00" for hour in range(10, 20)}
MAX_BODY = 4096
LIMIT, WINDOW = 5, 60  # requests per IP address, seconds
_recent: dict[str, list[float]] = {}


def build_message(data: dict) -> str:
    """Return the message text. Raises ValueError if a field is not valid."""

    def get(key: str) -> str:
        return str(data.get(key, "")).strip()

    name, phone = " ".join(get("name").split()), get("phone")
    if not 1 <= len(name) <= 60:
        raise ValueError("name")
    if not re.fullmatch(r"[+\d\s().-]{9,24}", phone) or not 9 <= len(re.sub(r"\D", "", phone)) <= 15:
        raise ValueError("phone")
    if get("service") not in SERVICES or get("barber") not in BARBERS or get("time") not in TIMES:
        raise ValueError("booking")
    day = date.fromisoformat(get("date"))
    # One day of slack: the server and the client may be in different time zones.
    if not date.today() - timedelta(days=1) <= day <= date.today() + timedelta(days=15):
        raise ValueError("date")

    uk = get("lang") == "uk"
    service, barber = SERVICES[get("service")], BARBERS[get("barber")]
    title = "Нова заявка на запис" if uk else "New booking request"
    return (
        f"✂️ <b>{title}</b>\n\n{escape(service[uk])}, ${service[2]}\n💈 {barber[uk]}\n"
        f"📅 {day:%d.%m.%Y}, {get('time')}\n👤 {escape(name)}, {escape(phone)}"
    )


def send_to_telegram(text: str, token: str, chat_id: str) -> None:
    base = os.getenv("TELEGRAM_API", "https://api.telegram.org")
    body = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode()
    request = urllib.request.Request(
        f"{base}/bot{token}/sendMessage", body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        if not json.load(response).get("ok"):
            raise RuntimeError("Telegram rejected the message")


def send_email(text: str, key: str, to: str) -> None:
    """Send the request through resend.com. `text` is the Telegram text: escaped, with <b> tags."""
    plain = unescape(re.sub(r"</?b>", "", text))
    lines = [line for line in plain.split("\n") if line]
    body = json.dumps({
        "from": os.getenv("MAIL_FROM") or "Website <onboarding@resend.dev>",
        "to": [to],
        "subject": f"{lines[0]}: {lines[1]}",
        "text": plain,
        "html": '<div style="font:16px/1.6 sans-serif">' + text.replace("\n", "<br>") + "</div>",
    }).encode()
    request = urllib.request.Request(
        os.getenv("RESEND_API", "https://api.resend.com") + "/emails",
        body,
        {"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "landing-form/1.0"},
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        response.read()


def too_many(ip: str) -> bool:
    """Basic per-instance limit. For a busy site use a shared store."""
    now = time.time()
    if len(_recent) > 5000:
        _recent.clear()
    hits = [moment for moment in _recent.get(ip, []) if now - moment < WINDOW]
    if len(hits) >= LIMIT:
        return True
    _recent[ip] = hits + [now]
    return False


class handler(BaseHTTPRequestHandler):
    def reply(self, status: int, data: dict) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BODY:
                raise ValueError("size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("format")
            if data.get("website"):  # hidden field, only spam bots fill it in
                return self.reply(200, {"ok": True})
            text = build_message(data)
        except ValueError:
            return self.reply(400, {"ok": False, "error": "invalid"})

        if too_many(self.headers.get("x-real-ip") or self.client_address[0]):
            return self.reply(429, {"ok": False, "error": "limit"})

        channels = [
            ("Email", send_email, os.getenv("RESEND_API_KEY"), os.getenv("LEAD_EMAIL")),
            ("Telegram", send_to_telegram, os.getenv("BOT_TOKEN"), os.getenv("CHAT_ID")),
        ]
        channels = [channel for channel in channels if channel[2] and channel[3]]
        if not channels:
            return self.reply(200, {"ok": True, "demo": True})
        delivered = False
        for label, send, secret, target in channels:
            try:
                send(text, secret, target)
                delivered = True
            except Exception as error:  # the error text can contain a secret, so log only the type
                print(f"{label} error:", type(error).__name__, getattr(error, "code", ""))
        # One delivered copy is enough: the client should not have to send it again.
        if not delivered:
            return self.reply(502, {"ok": False, "error": "delivery"})
        self.reply(200, {"ok": True})
