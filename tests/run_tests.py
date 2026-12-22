"""Run the tests and print or write the results.

Usage (from the repository root):
    python tests/run_tests.py
    python tests/run_tests.py --write-results TEST-RESULTS.md

The tests use a local stand-in for the GitHub API (tests/mock_github_api.py).
They need no token and no network access.
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mock_github_api import make_server  # noqa: E402

RESULTS = []
TMP = [""]


def record(tid, name, expected, observed, ok, detail=""):
    RESULTS.append({"id": tid, "name": name, "expected": expected, "observed": observed,
                    "status": "PASS" if ok else "FAIL", "detail": detail})


def run(cmd, env_extra=None, cwd=None):
    env = dict(os.environ)
    env.pop("TRAFFIC_TOKEN", None)
    env.pop("TRAFFIC_API_BASE", None)
    env.update(env_extra or {})
    p = subprocess.run([sys.executable, "-I"] + cmd, capture_output=True, text=True, env=env, cwd=cwd or ROOT)
    return p.returncode, (p.stdout + p.stderr)


def write_config(path, **over):
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    cfg.update({"tracked_repo": "o/r", "data_repo": "o/d", "timezone": "Australia/Melbourne"})
    cfg.update(over)
    json.dump(cfg, open(path, "w"), indent=2)


def digest(folder):
    h = {}
    for dp, _, fs in os.walk(folder):
        for f in fs:
            p = os.path.join(dp, f)
            h[os.path.relpath(p, folder)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return h


def collect(tmp, server, data, cfg, token="x"):
    env = {"TRAFFIC_API_BASE": f"http://127.0.0.1:{server.server_port}"}
    if token:
        env["TRAFFIC_TOKEN"] = token
    return run([os.path.join(ROOT, "export_traffic.py"), "--config", cfg, "--data-dir", data,
                "--domains", os.path.join(ROOT, "domains.example.json")], env)


def test_collector(tmp):
    cfg = os.path.join(tmp, "config.json")
    write_config(cfg)
    settle = 2
    data_date = (datetime.now(timezone.utc) - timedelta(days=settle)).strftime("%Y-%m-%d")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    srv = make_server("ok")
    data = os.path.join(tmp, "d1")
    rc, out = collect(tmp, srv, data, cfg)
    files = sorted(os.listdir(data)) if os.path.isdir(data) else []
    need = {"clones.csv", "views.csv", "engagement.csv", "referrers.csv", "paths.csv", "LATEST_SUMMARY.txt",
            "daily-summaries", "json-backups", "institutional-logs"}
    record("T01", "Collector, first run", "Exit 0; all data files created", f"exit {rc}; files: {', '.join(files)}",
           rc == 0 and need <= set(files))

    c = pd.read_csv(os.path.join(data, "clones.csv"))
    v = pd.read_csv(os.path.join(data, "views.csv"))
    # In the stand-in API the entry for the recorded day is index 14 - settle, counting from the oldest day
    idx = 14 - settle
    exp_c, exp_v = 10 + idx, 50 + idx
    ok = (len(c) == 1 and c.loc[0, "date"] == today and c.loc[0, "data_date"] == data_date
          and c.loc[0, "daily_clones"] == exp_c and v.loc[0, "daily_views"] == exp_v)
    record("T02", "Recorded figures match the API entry for the right day",
           f"date {today}, data_date {data_date}, clones {exp_c}, views {exp_v}",
           f"date {c.loc[0,'date']}, data_date {c.loc[0,'data_date']}, clones {c.loc[0,'daily_clones']}, views {v.loc[0,'daily_views']}", ok)

    before = digest(data)
    rc2, out2 = collect(tmp, srv, data, cfg)
    record("T03", "Second run on the same day changes nothing", "Exit 0; message 'already exists'; no file changed",
           f"exit {rc2}; message shown: {'already exists' in out2}; files unchanged: {digest(data) == before}",
           rc2 == 0 and "already exists" in out2 and digest(data) == before)

    for name in ("clones.csv", "views.csv", "engagement.csv"):
        p = os.path.join(data, name)
        t = pd.read_csv(p)
        t["date"] = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        t.to_csv(p, index=False)
    rc3, out3 = collect(tmp, srv, data, cfg)
    c3 = pd.read_csv(os.path.join(data, "clones.csv"))
    summ = open(os.path.join(data, "LATEST_SUMMARY.txt")).read()
    record("T04", "Next day appends a row and updates totals", "2 rows; 'Days tracked: 2'",
           f"{len(c3)} rows; days tracked line present: {'Days tracked: 2' in summ}", rc3 == 0 and len(c3) == 2 and "Days tracked: 2" in summ)
    srv.shutdown()

    rc, out = collect(tmp, make_server("ok"), os.path.join(tmp, "d2"), cfg, token=None)
    record("T05", "Missing token", "Exit 1; message names TRAFFIC_TOKEN", f"exit {rc}; {out.strip()[:80]}",
           rc == 1 and "TRAFFIC_TOKEN" in out)

    srv = make_server("forbidden")
    d3 = os.path.join(tmp, "d3")
    rc, out = collect(tmp, srv, d3, cfg)
    wrote = [f for f in (os.listdir(d3) if os.path.isdir(d3) else []) if f.endswith(".csv")]
    record("T06", "API refuses the token (403)", "Exit 1; clear message; no CSV written",
           f"exit {rc}; {out.strip().splitlines()[-1][:90]}; CSV files: {wrote or 'none'}",
           rc == 1 and "403" in out and not wrote)
    srv.shutdown()

    bad = os.path.join(tmp, "bad.json")
    write_config(bad, tracked_repo="not-a-repo")
    rc, out = collect(tmp, make_server("ok"), os.path.join(tmp, "d4"), bad)
    record("T07", "tracked_repo not in owner/name form", "Exit 1; message names tracked_repo",
           f"exit {rc}; {out.strip()[:80]}", rc == 1 and "tracked_repo" in out)

    srv = make_server("gap")
    d5 = os.path.join(tmp, "d5")
    rc, out = collect(tmp, srv, d5, cfg)
    c5 = pd.read_csv(os.path.join(d5, "clones.csv"))
    s5 = open(os.path.join(d5, "LATEST_SUMMARY.txt")).read()
    record("T08", "API has no entry for the day to record", "Exit 0; row written with blank figures; WARNING in summary",
           f"exit {rc}; blank figure: {pd.isna(c5.loc[0,'daily_clones'])}; warning: {'WARNING: no clones entry' in s5}",
           rc == 0 and pd.isna(c5.loc[0, "daily_clones"]) and "WARNING: no clones entry" in s5)
    srv.shutdown()

    srv = make_server("stale")
    d6 = os.path.join(tmp, "d6")
    rc, out = collect(tmp, srv, d6, cfg)
    s6 = open(os.path.join(d6, "LATEST_SUMMARY.txt")).read()
    record("T09", "API data ends earlier than expected", "WARNING 'traffic data ends' in summary",
           f"exit {rc}; warning: {'traffic data ends' in s6}", rc == 0 and "traffic data ends" in s6)
    srv.shutdown()

    srv = make_server("empty")
    d7 = os.path.join(tmp, "d7")
    rc, out = collect(tmp, srv, d7, cfg)
    ok = rc == 0 and not os.path.exists(os.path.join(d7, "referrers.csv")) and not os.path.exists(os.path.join(d7, "paths.csv"))
    record("T10", "No referrers and no pages", "Exit 0; referrers.csv and paths.csv not created",
           f"exit {rc}; referrers.csv exists: {os.path.exists(os.path.join(d7,'referrers.csv'))}", ok)
    srv.shutdown()

    srv = make_server("ok")
    d8 = os.path.join(tmp, "d8")
    collect(tmp, srv, d8, cfg)
    log = json.load(open(os.path.join(d8, "institutional-logs", f"institutional_{today}.json")))
    cats = {k: [r["referrer"] for r in v] for k, v in log.items()}
    record("T11", "Referrer categories (example list)",
           "zenodo.org Academic; www.example.gov.au Government; github.com excluded; google.com uncategorised",
           json.dumps(cats), cats == {"Academic": ["zenodo.org"], "Government": ["www.example.gov.au"]})

    custom = os.path.join(tmp, "custom_domains.json")
    json.dump({"Search": ["google\\.com"]}, open(custom, "w"))
    d9 = os.path.join(tmp, "d9")
    env = {"TRAFFIC_API_BASE": f"http://127.0.0.1:{srv.server_port}", "TRAFFIC_TOKEN": "x"}
    run([os.path.join(ROOT, "export_traffic.py"), "--config", cfg, "--data-dir", d9, "--domains", custom], env)
    log = json.load(open(os.path.join(d9, "institutional-logs", f"institutional_{today}.json")))
    record("T12", "Custom referrer list replaces the example", "Only Search: google.com", json.dumps(log),
           list(log.keys()) == ["Search"])

    bad_tz = os.path.join(tmp, "tz.json")
    write_config(bad_tz, timezone="Not/AZone")
    rc, out = collect(tmp, srv, os.path.join(tmp, "d10"), bad_tz)
    record("T13", "Invalid timezone in config", "Exit 1 with a readable message (not a stack trace)",
           f"exit {rc}; stack trace shown: {'Traceback' in out}; last line: {out.strip().splitlines()[-1][:90]}",
           rc == 1 and "Traceback" not in out)
    srv.shutdown()


def synthetic(folder):
    import random
    random.seed(1)
    os.makedirs(folder, exist_ok=True)
    start = datetime(2026, 10, 1).date()
    c, v, r, p = [], [], [], []
    skipped = {20, 21, 45}
    for i in range(80):
        d = start + timedelta(days=i)
        if i in skipped:
            continue
        run_day = d + timedelta(days=2)
        c.append((run_day, random.randint(5, 15) + (60 if i == 33 else 0), random.randint(2, 5), d))
        v.append((run_day, random.randint(20, 40) + (100 if i == 60 else 0), random.randint(8, 15), d))
        refs = [("zenodo.org", 5), ("google.com", 3)] + ([("news.example.com", 4)] if i >= 50 else [])
        for a, b in refs:
            r.append((run_day, a, b, 2))
        p.append((run_day, "/o/r", "t", 30, 10))
    pd.DataFrame(c, columns=["date", "daily_clones", "daily_unique_cloners", "data_date"]).to_csv(f"{folder}/clones.csv", index=False)
    pd.DataFrame(v, columns=["date", "daily_views", "daily_unique_visitors", "data_date"]).to_csv(f"{folder}/views.csv", index=False)
    pd.DataFrame(r, columns=["date", "referrer", "count", "uniques"]).to_csv(f"{folder}/referrers.csv", index=False)
    pd.DataFrame(p, columns=["date", "path", "title", "count", "uniques"]).to_csv(f"{folder}/paths.csv", index=False)
    return [(start + timedelta(days=i)).strftime("%Y-%m-%d") for i in sorted(skipped)]


def test_report(tmp):
    cfg = os.path.join(tmp, "config.json")
    write_config(cfg)
    script = os.path.join(ROOT, "report.py")

    rc, out = run([script, "--data-dir", os.path.join(tmp, "none"), "--config", cfg])
    record("T14", "Report with no data", "Exit 0; message 'No traffic data yet'", f"exit {rc}; {out.strip()[:60]}",
           rc == 0 and "No traffic data yet" in out)

    data = os.path.join(tmp, "synth")
    skipped = synthetic(data)
    rc, out = run([script, "--data-dir", data, "--config", cfg])
    rep = os.path.join(data, "reports")
    md = open(os.path.join(rep, [f for f in os.listdir(rep) if f.endswith(".md")][0])).read()
    htm = open(os.path.join(rep, "latest.html")).read()
    record("T15", "Report on 80 days of test data", "Exit 0; .md, .html and latest.html written; '77 of 80 days'",
           f"exit {rc}; files: {', '.join(sorted(os.listdir(rep)))}; {out.strip()}",
           rc == 0 and "77 of 80" in out and len(os.listdir(rep)) == 3)

    record("T16", "Spikes found on the planted days", "Views spike Mon 30 Nov 2026; clones spike Tue 03 Nov 2026",
           f"views spike listed: {'Mon 30 Nov 2026' in md}; clones spike listed: {'Tue 03 Nov 2026' in md}",
           "Mon 30 Nov 2026" in md and "Tue 03 Nov 2026" in md)

    record("T17", "Missing days listed exactly", ", ".join(skipped),
           re.search(r"Days with no record: ([\d\-, ]+)", md).group(1).strip(),
           all(d in md for d in skipped) and "Days with no record: " + ", ".join(skipped) in md)

    views = pd.read_csv(os.path.join(data, "views.csv"))
    views["m"] = pd.to_datetime(views["data_date"]).dt.to_period("M").astype(str)
    expect = views.groupby("m")["daily_views"].sum().to_dict()
    got = {}
    for line in md.splitlines():
        m = re.match(r"\| (\d{4}-\d{2}) \| [^|]+ \| (\d+) \|", line)
        if m:
            got[m.group(1)] = int(m.group(2))
    record("T18", "Monthly view totals equal an independent sum of the CSV", json.dumps(expect), json.dumps(got), expect == got)

    imgs = len(re.findall(r"src='data:image/png;base64,", htm))
    external = re.findall(r"(?:src|href)=['\"]https?://", htm)
    record("T19", "HTML report is self-contained", "3 embedded charts; no external links or scripts",
           f"{imgs} charts; external references: {len(external)}; script tags: {htm.count('<script')}",
           imgs == 3 and not external and "<script" not in htm)

    seen = "| news.example.com | 2026-11-22 |" in md
    record("T20", "Referrer first seen", "news.example.com first seen 2026-11-22",
           "news.example.com first seen 2026-11-22" if seen else "not listed", seen)

    cfg2 = os.path.join(tmp, "config2.json")
    write_config(cfg2, spike_multiple=10)
    data2 = os.path.join(tmp, "synth2")
    synthetic(data2)
    run([script, "--data-dir", data2, "--config", cfg2])
    md2 = open(os.path.join(data2, "reports", [f for f in os.listdir(os.path.join(data2, "reports")) if f.endswith(".md")][0])).read()
    record("T21", "Spike setting changes the result", "With spike_multiple 10, no spikes listed",
           f"views spike listed: {'Mon 30 Nov 2026' in md2}", "Mon 30 Nov 2026" not in md2)

    one = os.path.join(tmp, "one")
    os.makedirs(one)
    pd.DataFrame([("2026-12-22", 5, 2, "2026-12-20")], columns=["date", "daily_clones", "daily_unique_cloners", "data_date"]).to_csv(f"{one}/clones.csv", index=False)
    pd.DataFrame([("2026-12-22", 9, 4, "2026-12-20")], columns=["date", "daily_views", "daily_unique_visitors", "data_date"]).to_csv(f"{one}/views.csv", index=False)
    rc, out = run([script, "--data-dir", one, "--config", cfg])
    record("T22", "Report on a single day of data", "Exit 0; '1 of 1 days recorded'", f"exit {rc}; {out.strip()}", rc == 0 and "1 of 1" in out)

    gap = os.path.join(tmp, "gapday")
    os.makedirs(gap)
    pd.DataFrame([("2026-12-22", None, None, "2026-12-20")], columns=["date", "daily_clones", "daily_unique_cloners", "data_date"]).to_csv(f"{gap}/clones.csv", index=False)
    pd.DataFrame([("2026-12-22", None, None, "2026-12-20")], columns=["date", "daily_views", "daily_unique_visitors", "data_date"]).to_csv(f"{gap}/views.csv", index=False)
    rc, out = run([script, "--data-dir", gap, "--config", cfg])
    record("T23", "Report when the only row has blank figures", "Exit 0 (no crash)", f"exit {rc}; {out.strip().splitlines()[-1][:80]}", rc == 0)


def test_charts():
    import importlib.util
    spec = importlib.util.spec_from_file_location("report", os.path.join(ROOT, "report.py"))
    rep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rep)

    def frame(days):
        idx = pd.date_range("2026-12-20", periods=days, freq="D")
        return pd.DataFrame({"clones": [5] * days, "unique_cloners": [2] * days,
                             "views": [9] * days, "unique_visitors": [3] * days}, index=idx)

    for tid, label, days, want_marker, max_span in (
            ("T30", "one day", 1, "o", 10), ("T31", "five days", 5, "o", 10)):
        fig = rep.chart_daily(frame(days))
        ax = fig.axes[0]
        lo, hi = ax.get_xlim()
        markers = {ln.get_marker() for ln in ax.lines if len(ln.get_xdata()) > 0}
        fig2 = rep.chart_cumulative(frame(days))
        lo2, hi2 = fig2.axes[0].get_xlim()
        ok = (hi - lo) <= max_span and (hi2 - lo2) <= max_span and want_marker in markers
        record(tid, f"Line charts are readable with {label} of data",
               f"Date axis spans {max_span} days or fewer; points are marked",
               f"daily chart spans {hi - lo:.0f} days, cumulative chart {hi2 - lo2:.0f} days; markers: {sorted(markers)}", ok)
        import matplotlib.pyplot as plt
        plt.close("all")

    fig = rep.chart_daily(frame(60))
    lo, hi = fig.axes[0].get_xlim()
    record("T32", "Line charts with 60 days of data are drawn as plain lines",
           "Axis spans about the data (60 to 70 days); no point markers",
           f"axis spans {hi - lo:.0f} days; markers: {sorted({ln.get_marker() for ln in fig.axes[0].lines})}",
           55 <= hi - lo <= 70 and all(ln.get_marker() in ("None", None, "") for ln in fig.axes[0].lines))


def test_files():
    import yaml
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/traffic-export.yml")))
    cron = wf[True]["schedule"][0]["cron"] if True in wf else wf["on"]["schedule"][0]["cron"]
    record("T24", "Workflow file is valid YAML with a five-field schedule", "Parses; 5 cron fields", f"cron '{cron}'", len(cron.split()) == 5)

    wf_text = open(os.path.join(ROOT, ".github/workflows/traffic-export.yml")).read()
    readme = open(os.path.join(ROOT, "README.md")).read()
    secrets = sorted(set(re.findall(r"secrets\.([A-Z_]+)", wf_text)))
    missing = [s for s in secrets if s not in readme]
    record("T25", "Every secret the workflow uses is documented in the README", "No secret missing", f"secrets: {', '.join(secrets)}; missing: {missing or 'none'}", not missing)

    cfgkeys = list(json.load(open(os.path.join(ROOT, "config.json"))).keys())
    undoc = [k for k in cfgkeys if f"`{k}`" not in readme]
    record("T26", "Every setting in config.json is documented in the README", "No setting missing", f"settings: {len(cfgkeys)}; missing: {undoc or 'none'}", not undoc)

    tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=ROOT).stdout.split()
    top = [f for f in tracked if "/" not in f or f.startswith(".github")]
    unlisted = [f for f in top if os.path.basename(f) not in readme and f != ".gitignore"]
    record("T27", "Every top-level file is named in the README outline", "No file unlisted", f"files: {len(top)}; unlisted: {unlisted or 'none'}", not unlisted)

    bad = []
    for f in tracked:
        if f == "tests/run_tests.py":
            continue  # this file holds the patterns it searches for
        if f.endswith((".md", ".py", ".json", ".yml", ".cff", ".txt")) or f == "LICENSE":
            t = open(os.path.join(ROOT, f), encoding="utf-8").read()
            if "\u2014" in t:
                bad.append(f + " (em dash)")
            if re.search(r"@gmail|@protonmail|\bTGA\b", t):
                bad.append(f + " (personal or project-specific text)")
    record("T28", "No em dashes, email addresses or project-specific text in tracked files (other than this test file)", "None found", f"{bad or 'none found'}", not bad)


    # README links: every relative link resolves, and every in-page link matches a heading
    links = re.findall(r"\]\(([^)\s]+)\)", readme)
    heads = {re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", readme, re.M)}
    broken = []
    for l in links:
        if l.startswith(("http://", "https://", "mailto:")):
            continue
        if l.startswith("#"):
            if l[1:] not in heads:
                broken.append(l)
        elif not os.path.exists(os.path.join(ROOT, l.split("#")[0])):
            broken.append(l)
    record("T36", "Every relative link and in-page link in the README resolves",
           "No broken link", f"links checked: {sum(1 for l in links if not l.startswith('http'))}; broken: {broken or 'none'}", not broken)

def test_samples(tmp):
    ex = os.path.join(ROOT, "examples")
    rep = open(os.path.join(ex, "sample-report.html"), encoding="utf-8").read()
    summ = open(os.path.join(ex, "sample-summary.txt"), encoding="utf-8").read()
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    rep_text = re.sub(r"base64,[A-Za-z0-9+/=]+", "", rep)  # chart data can contain any letters
    bad = [w for w in ("paulrekaris", "TGA", "@") if w in rep_text or w in summ]
    ok = ("sample data, not real traffic" in rep.lower() and "sample data, not real traffic" in summ.lower()
          and "<script" not in rep and "src='http" not in rep and not bad)
    record("T33", "Sample report and summary are labelled as sample data and contain no real names",
           "Label present in both; no script or external image; no real repository, project or email text",
           f"label in report: {'sample data, not real traffic' in rep.lower()}; scripts: {'<script' in rep}; real text found: {bad or 'none'}", ok)

    names = ["report-charts.png", "report-tables.png", "report-sources.png"]
    magic = []
    for n in names:
        pth = os.path.join(ROOT, "docs", "images", n)
        magic.append(os.path.exists(pth) and open(pth, "rb").read(8) == b"\x89PNG\r\n\x1a\n" and f"docs/images/{n}" in readme)
    in_block = summ.rstrip("\n") in readme
    record("T34", "README shows the three screenshots and the sample summary text",
           "Three PNG files exist and are linked; the summary block in the README matches examples/sample-summary.txt",
           f"images ok: {magic}; summary block matches: {in_block}", all(magic) and in_block)

    work = os.path.join(tmp, "sample_repo")
    os.makedirs(work)
    for f in ("export_traffic.py", "report.py", "domains.example.json"):
        shutil.copy(os.path.join(ROOT, f), work)
    shutil.copytree(ex, os.path.join(work, "examples"))
    for f in ("sample-report.html", "sample-summary.txt"):
        os.remove(os.path.join(work, "examples", f))
    rc, out = run([os.path.join(work, "examples", "make_sample.py")], cwd=work)
    r2 = os.path.join(work, "examples", "sample-report.html")
    s2 = os.path.join(work, "examples", "sample-summary.txt")
    good = rc == 0 and os.path.exists(r2) and os.path.exists(s2)
    txt = open(r2, encoding="utf-8").read() if good else ""
    good = good and "Spikes in views" in txt and "Days with no record" in txt and "Referrers first seen" in txt
    record("T35", "make_sample.py rebuilds the sample report and summary from generated data",
           "Exit 0; both files written; report lists spikes, a missing day and new referrers",
           f"exit {rc}; files: {os.path.exists(r2) and os.path.exists(s2)}; sections found: {good}", good, out[-300:] if not good else "")


def test_live_refusal(tmp):
    cfg = os.path.join(tmp, "config.json")
    write_config(cfg, tracked_repo="octocat/Hello-World")
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not tok:
        record("T29", "Real GitHub API, token without traffic access", "Skipped: no token in this environment", "skipped", True,
               "skipped")
        return
    rc, out = run([os.path.join(ROOT, "export_traffic.py"), "--config", cfg, "--data-dir", os.path.join(tmp, "live"),
                   "--domains", os.path.join(ROOT, "domains.example.json")], {"TRAFFIC_TOKEN": tok})
    record("T29", "Real GitHub API (api.github.com) with a token that has no traffic access to the repository",
           "Exit 1; GitHub's 403 is reported clearly; nothing written",
           f"exit {rc}; {out.strip().splitlines()[-1][:110]}",
           rc == 1 and "403" in out and not os.path.exists(os.path.join(tmp, "live", "clones.csv")))


def render(env_note):
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    lines = ["# Test results", "",
             f"Run: {datetime.now(timezone.utc).strftime('%d %B %Y, %H:%M UTC')}  ",
             f"Commit tested: {env_note['commit']}  ",
             f"Python {platform.python_version()}, pandas {pd.__version__}, {platform.system()} {platform.release()}", "",
             f"**{passed} of {len(RESULTS)} tests passed.**", "",
             "Reproduce with `python tests/run_tests.py` from the repository root.", "",
             "| ID | Test | Expected | Observed | Result |", "|---|---|---|---|---|"]
    for r in RESULTS:
        esc = lambda s: str(s).replace(TMP[0], "<tmp>").replace(ROOT, "<repo>").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {r['id']} | {esc(r['name'])} | {esc(r['expected'])} | {esc(r['observed'])} | {r['status']} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-results", default=None)
    args = ap.parse_args()
    tmp = tempfile.mkdtemp()
    TMP[0] = tmp
    try:
        test_collector(tmp)
        test_report(tmp)
        test_charts()
        test_files()
        test_samples(tmp)
        test_live_refusal(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    text = render({"commit": commit})
    if args.write_results:
        open(args.write_results, "w", encoding="utf-8").write(text)
    print(text)
    return 0 if all(r["status"] == "PASS" for r in RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
