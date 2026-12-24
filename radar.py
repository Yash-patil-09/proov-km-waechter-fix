# radar.py
# Fleet Radar server: one page + one JSON endpoint, built on Python's standard library only.
#   python radar.py          then open http://127.0.0.1:8000
#   python radar.py 8080     to use another port
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from radar_data import HISTORY_FILE, build_radar, load_csv_text
from slot_planner import plan_week

PAGE = Path(__file__).parent / "radar.html"
MAX_UPLOAD_BYTES = 2_000_000
MAX_SLOTS = 500


class RadarHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def _slots(self, query: str) -> int | None:
        """Read ?slots=N from the URL. Sends a 400 and returns None if it is not a sensible number."""
        raw = parse_qs(query).get("slots", ["12"])[0]
        if not raw.isdigit() or int(raw) > MAX_SLOTS:
            self._send_json(400, {"error": f"slots must be a whole number from 0 to {MAX_SLOTS}."})
            return None
        return int(raw)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/radar":
            self._send_json(200, build_radar(pd.read_csv(HISTORY_FILE)))
        elif url.path == "/api/plan":
            slots = self._slots(url.query)
            if slots is not None:
                self._send_json(200, plan_week(build_radar(pd.read_csv(HISTORY_FILE)), slots))
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        """Score or plan an uploaded CSV (the request body is the raw CSV text)."""
        url = urlparse(self.path)
        if url.path not in ("/api/radar", "/api/plan"):
            self._send_json(404, {"error": "not found"})
            return
        slots = self._slots(url.query) if url.path == "/api/plan" else 0
        if slots is None:
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_UPLOAD_BYTES:
            self._send_json(413, {"error": "File too large (limit 2 MB)."})
            return
        try:
            radar = load_csv_text(self.rfile.read(length).decode("utf-8"))
            self._send_json(200, plan_week(radar, slots) if url.path == "/api/plan" else radar)
        except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as error:
            self._send_json(400, {"error": f"Could not read this file: {error}"})

    def log_message(self, format: str, *args) -> None:
        print(f"[radar] {self.address_string()} {format % args}")


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = HTTPServer(("127.0.0.1", port), RadarHandler)
    print(f"Fleet Radar running at http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
