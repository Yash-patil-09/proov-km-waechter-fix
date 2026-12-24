# radar.py
# Fleet Radar server: one page + one JSON endpoint, built on Python's standard library only.
#   python radar.py          then open http://127.0.0.1:8000
#   python radar.py 8080     to use another port
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pandas as pd

from radar_data import HISTORY_FILE, build_radar, load_csv_text

PAGE = Path(__file__).parent / "radar.html"
MAX_UPLOAD_BYTES = 2_000_000


class RadarHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/radar":
            self._send_json(200, build_radar(pd.read_csv(HISTORY_FILE)))
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        """Score an uploaded CSV (the request body is the raw CSV text)."""
        if self.path != "/api/radar":
            self._send_json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_UPLOAD_BYTES:
            self._send_json(413, {"error": "File too large (limit 2 MB)."})
            return
        try:
            self._send_json(200, load_csv_text(self.rfile.read(length).decode("utf-8")))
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
