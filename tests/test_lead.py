"""Run: python -m unittest discover tests"""
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from api import lead  # noqa: E402

sent, auth = [], []
EMAIL = {"RESEND_API_KEY": "key", "LEAD_EMAIL": "owner@example.com"}


class FakeTelegram(BaseHTTPRequestHandler):
    fail = ()  # paths that answer with an error

    def do_POST(self):
        sent.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        auth.append(self.headers.get("Authorization"))
        self.send_response(500 if self.path in FakeTelegram.fail else 200)
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *args):
        pass


def start(cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


class LeadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lead.handler.log_message = lambda *args: None
        cls.url = start(lead.handler)
        os.environ["TELEGRAM_API"] = os.environ["RESEND_API"] = start(FakeTelegram)

    def setUp(self):
        sent.clear()
        lead._recent.clear()
        auth.clear()
        FakeTelegram.fail = ()
        for name in (*EMAIL, "MAIL_FROM"):
            os.environ.pop(name, None)
        os.environ.update(BOT_TOKEN="test", CHAT_ID="42")

    def post(self, **changes):
        data = dict(name="Ivan", phone="+380 67 123 45 67", service="3", barber="2",
                    date=date.today().isoformat(), time="12:00", lang="en") | changes
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url, json.dumps(data).encode())) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_sends_message(self):
        self.assertEqual(self.post(), (200, {"ok": True}))
        path, body = sent[0]
        self.assertEqual((path, body["chat_id"]), ("/bottest/sendMessage", "42"))
        for part in ("Haircut + beard, $35", "Max", "12:00", "Ivan, +380 67 123 45 67"):
            self.assertIn(part, body["text"])

    def test_ukrainian_and_html_is_escaped(self):
        self.post(lang="uk", name="<b>Іван</b>")
        self.assertIn("Стрижка + борода", sent[0][1]["text"])
        self.assertIn("&lt;b&gt;Іван", sent[0][1]["text"])

    def test_bad_input_is_rejected(self):
        for bad in (dict(name=" "), dict(phone="123"), dict(service="9"), dict(time="03:00"),
                    dict(date="2020-01-01"), dict(date="x"), dict(name="a" * 500)):
            self.assertEqual(self.post(**bad)[0], 400, bad)
        self.assertEqual(sent, [])

    def test_spam_trap(self):
        self.assertEqual(self.post(website="spam")[0], 200)
        self.assertEqual(sent, [])

    def test_demo_mode(self):
        del os.environ["BOT_TOKEN"]
        self.assertEqual(self.post(), (200, {"ok": True, "demo": True}))

    def test_telegram_failure_is_reported(self):
        FakeTelegram.fail = ("/bottest/sendMessage",)
        self.assertEqual(self.post()[0], 502)

    def test_email_only(self):
        del os.environ["BOT_TOKEN"]
        os.environ.update(EMAIL)
        self.assertEqual(self.post(name="<b>A & B</b>"), (200, {"ok": True}))
        [(path, body)] = sent
        self.assertEqual((path, body["to"], auth), ("/emails", ["owner@example.com"], ["Bearer key"]))
        self.assertIn("New booking request: Haircut + beard, $35", body["subject"])
        self.assertIn("&lt;b&gt;A &amp; B&lt;/b&gt;", body["html"])
        self.assertIn("<b>A & B</b>, +380 67 123 45 67", body["text"])

    def test_email_and_telegram(self):
        os.environ.update(EMAIL)
        self.post()
        self.assertEqual([path for path, _ in sent], ["/emails", "/bottest/sendMessage"])

    def test_one_failed_channel_is_not_an_error_for_the_client(self):
        os.environ.update(EMAIL)
        FakeTelegram.fail = ("/emails",)
        self.assertEqual(self.post()[0], 200)
        FakeTelegram.fail = ("/emails", "/bottest/sendMessage")
        self.assertEqual(self.post()[0], 502)

    def test_key_without_address_is_demo_mode(self):
        del os.environ["BOT_TOKEN"]
        os.environ["RESEND_API_KEY"] = "key"
        self.assertEqual(self.post(), (200, {"ok": True, "demo": True}))

    def test_rate_limit(self):
        self.assertEqual([self.post()[0] for _ in range(6)], [200] * 5 + [429])


if __name__ == "__main__":
    unittest.main()
