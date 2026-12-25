"""Read only the dedicated metrics snapshot. No host port is published."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import math
import time

SNAPSHOT = Path("/metrics-data/live.prom")


def read_snapshot(path=SNAPSHOT):
    try:
        if path.is_symlink() or path.stat().st_size > 65536:
            return None
        body = path.read_bytes()
        name, value = body.split(b"\n", 1)[0].split()
        age = time.time() - float(value)
        if name != b"risk_live_snapshot_unixtime" or not math.isfinite(age) or not -10 <= age <= 45:
            return None
        return body
    except (ValueError, OSError, IndexError):
        return None


class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_error(404)
            return
        payload = read_snapshot()
        if not payload:
            self.send_error(503, "Waiting for a fresh Windows metrics snapshot")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9120), MetricsHandler).serve_forever()
