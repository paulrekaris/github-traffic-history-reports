#!/usr/bin/env python3
"""Builds the sample report and summary from invented data.

Run from the repository root:  python examples/make_sample.py
Writes examples/sample-report.html and examples/sample-summary.txt.
Every figure is generated from a fixed random seed. No real traffic is used.
The sample ends on the day you run it, so the dates move each time.
"""
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY_DAYS = 80
random.seed(20261)

REFERRERS = [
    ("github.com", 0.34, 0.20),
    ("google.com", 0.18, 0.30),
    ("news.ycombinator.com", 0.00, 0.0),
    ("zenodo.org", 0.12, 0.15),
    ("reddit.com", 0.08, 0.10),
    ("duckduckgo.com", 0.05, 0.10),
    ("example-blog.org", 0.00, 0.0),
]
PATHS = [
    ("/example-owner/example-project", "example-owner/example-project", 0.46),
    ("/example-owner/example-project/blob/main/README.md", "README.md", 0.22),
    ("/example-owner/example-project/tree/main/docs", "docs", 0.12),
    ("/example-owner/example-project/releases", "Releases", 0.08),
    ("/example-owner/example-project/issues", "Issues", 0.06),
]


def daily_series(n):
    """Views and clones with a weekday pattern, slow growth, two spikes and one missing day."""
    end = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    days = [end - timedelta(days=n - 1 - i) for i in range(n)]
    rows = []
    for i, d in enumerate(days):
        wk = 1.0 if d.weekday() < 5 else 0.55
        growth = 1 + i / n * 0.8
        views = max(0, int(random.gauss(34, 6) * wk * growth))
        uniq_v = max(1, int(views * random.uniform(0.28, 0.42)))
        clones = max(0, int(random.gauss(22, 5) * wk * growth))
        uniq_c = max(1, int(clones * random.uniform(0.35, 0.55)))
        if i == int(n * 0.45):
            views, uniq_v = views * 6, int(uniq_v * 3.5)
        if i == int(n * 0.78):
            clones, uniq_c = clones * 5, int(uniq_c * 3)
            views = int(views * 2.4)
        rows.append([d, views, uniq_v, clones, uniq_c])
    return end, rows


def write_csv(path, header, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def main():
    work = Path(tempfile.mkdtemp())
    data = work / "data"
    data.mkdir()
    end, rows = daily_series(HISTORY_DAYS + 2)
    missing_idx = int(HISTORY_DAYS * 0.3)
    hist = rows[:-2]  # the last two days are not yet recorded; the collector run below records the first of them
    clones_rows, views_rows, eng_rows = [], [], []
    stars = 2
    for i, (d, v, uv, c, uc) in enumerate(hist):
        if i == missing_idx:
            continue  # one missed day, to show the missing-day list
        run_date = (d + timedelta(days=2)).strftime("%Y-%m-%d")
        clones_rows.append([run_date, c, uc, d.strftime("%Y-%m-%d")])
        views_rows.append([run_date, v, uv, d.strftime("%Y-%m-%d")])
        if i % 9 == 0:
            stars += random.randint(0, 2)
        eng_rows.append([run_date, stars, max(0, stars // 4), 3 + i // 25])
    write_csv(data / "clones.csv", ["date", "daily_clones", "daily_unique_cloners", "data_date"], clones_rows)
    write_csv(data / "views.csv", ["date", "daily_views", "daily_unique_visitors", "data_date"], views_rows)
    write_csv(data / "engagement.csv", ["date", "stars", "forks", "watchers"], eng_rows)

    # referrer and path snapshots: weekly, so first-seen referrers show up
    ref_rows, path_rows = [], []
    for i, (d, v, uv, c, uc) in enumerate(hist):
        if i % 7 != 0 or i == missing_idx:
            continue
        run_date = (d + timedelta(days=2)).strftime("%Y-%m-%d")
        total = v * 14
        for name, share, _ in REFERRERS:
            if name == "news.ycombinator.com" and i < 55:
                continue
            if name == "example-blog.org" and i < 70:
                continue
            s = share if share > 0 else 0.04
            cnt = int(total * s * random.uniform(0.8, 1.2))
            ref_rows.append([run_date, name, cnt, max(1, cnt // 3)])
        for p, t, share in PATHS:
            cnt = int(total * share * random.uniform(0.85, 1.15))
            path_rows.append([run_date, p, t, cnt, max(1, cnt // 4)])
    write_csv(data / "referrers.csv", ["date", "referrer", "count", "uniques"], ref_rows)
    write_csv(data / "paths.csv", ["date", "path", "title", "count", "uniques"], path_rows)

    # stand-in API for the final collector run
    window = rows[-14:]
    clones = [{"timestamp": r[0].strftime("%Y-%m-%dT00:00:00Z"), "count": r[3], "uniques": r[4]} for r in window]
    views = [{"timestamp": r[0].strftime("%Y-%m-%dT00:00:00Z"), "count": r[1], "uniques": r[2]} for r in window]
    tot_v = sum(r[1] for r in window)
    ref_api = []
    for name, share, _ in REFERRERS:
        s = share if share > 0 else 0.04
        cnt = int(tot_v * s * random.uniform(0.9, 1.1))
        ref_api.append({"referrer": name, "count": cnt, "uniques": max(1, cnt // 3)})
    path_api = [{"path": p, "title": t, "count": int(tot_v * s * random.uniform(0.9, 1.1)), "uniques": 5} for p, t, s in PATHS]

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            p = self.path
            if p.endswith("/traffic/clones"):
                body = {"count": sum(x["count"] for x in clones), "uniques": 1, "clones": clones}
            elif p.endswith("/traffic/views"):
                body = {"count": sum(x["count"] for x in views), "uniques": 1, "views": views}
            elif p.endswith("/popular/referrers"):
                body = ref_api
            elif p.endswith("/popular/paths"):
                body = path_api
            else:
                body = {"stargazers_count": stars + 1, "forks_count": max(0, stars // 4), "subscribers_count": 3 + HISTORY_DAYS // 25}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    env = dict(os.environ, TRAFFIC_TOKEN="sample", TRAFFIC_API_BASE=f"http://127.0.0.1:{srv.server_address[1]}")
    cfg = str(ROOT / "examples" / "sample-config.json")
    dom = str(ROOT / "domains.example.json")
    r = subprocess.run([sys.executable, str(ROOT / "export_traffic.py"), "--config", cfg, "--data-dir", str(data), "--domains", dom],
                       env=env, capture_output=True, text=True)
    srv.shutdown()
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        sys.exit(1)
    r = subprocess.run([sys.executable, str(ROOT / "report.py"), "--config", cfg, "--data-dir", str(data)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        sys.exit(1)
    shutil.copy(data / "reports" / "latest.html", ROOT / "examples" / "sample-report.html")
    shutil.copy(data / "LATEST_SUMMARY.txt", ROOT / "examples" / "sample-summary.txt")
    print("Wrote examples/sample-report.html and examples/sample-summary.txt")
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
