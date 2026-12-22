"""A small stand-in for the GitHub traffic API, used by run_tests.py.

Modes:
  ok          14 days of clones and views ending yesterday (UTC)
  gap         as ok, but the entry for the day the collector records is missing
  stale       as ok, but the last two days are missing
  empty       as ok, but no referrers and no paths
  forbidden   every request returns 403
"""
import json
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer


def _days(n=14, drop_last=0):
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return [today - timedelta(days=i) for i in range(n + drop_last, drop_last, -1)]


def make_server(mode="ok", settle_days=2):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body):
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            if mode == "forbidden":
                return self._send(403, {"message": "Resource not accessible"})
            drop = 2 if mode == "stale" else 0
            days = _days(14, drop)
            if mode == "gap":
                target = (datetime.now(timezone.utc) - timedelta(days=settle_days)).strftime("%Y-%m-%d")
                days = [d for d in days if d.strftime("%Y-%m-%d") != target]
            p = self.path
            if p.endswith("/traffic/clones"):
                e = [{"timestamp": d.strftime("%Y-%m-%dT00:00:00Z"), "count": 10 + i, "uniques": 3 + i % 3} for i, d in enumerate(days)]
                return self._send(200, {"count": sum(x["count"] for x in e), "uniques": 20, "clones": e})
            if p.endswith("/traffic/views"):
                e = [{"timestamp": d.strftime("%Y-%m-%dT00:00:00Z"), "count": 50 + i, "uniques": 9 + i % 4} for i, d in enumerate(days)]
                return self._send(200, {"count": sum(x["count"] for x in e), "uniques": 40, "views": e})
            if p.endswith("/popular/referrers"):
                if mode == "empty":
                    return self._send(200, [])
                return self._send(200, [
                    {"referrer": "github.com", "count": 5, "uniques": 2},
                    {"referrer": "zenodo.org", "count": 4, "uniques": 2},
                    {"referrer": "www.example.gov.au", "count": 3, "uniques": 1},
                    {"referrer": "google.com", "count": 2, "uniques": 1},
                ])
            if p.endswith("/popular/paths"):
                if mode == "empty":
                    return self._send(200, [])
                return self._send(200, [{"path": "/o/r", "title": "t", "count": 9, "uniques": 4}])
            return self._send(200, {"stargazers_count": 3, "forks_count": 1, "subscribers_count": 2})

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
