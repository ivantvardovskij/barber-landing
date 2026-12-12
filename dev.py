"""Local server: python dev.py, then open http://localhost:8765"""
import functools
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from api.lead import handler as Lead

ROOT = Path(__file__).parent


class Dev(Lead, SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/api/lead":
            return super().do_POST()
        self.send_error(404)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


if __name__ == "__main__":
    load_env(ROOT / ".env")
    print("http://localhost:8765", flush=True)
    site = functools.partial(Dev, directory=str(ROOT / "public"))
    ThreadingHTTPServer(("127.0.0.1", 8765), site).serve_forever()
