"""Record one day of GitHub repository traffic.

Reads the traffic API for the tracked repository, appends one row per day to
CSV files in the data directory, and writes a text summary.

Usage:
    python export_traffic.py --config config.json --data-dir data

The access token is read from the TRAFFIC_TOKEN environment variable.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd
import requests

DEFAULTS = {
    "tracked_repo": "",
    "report_title": "GitHub Traffic Summary",
    "timezone": "UTC",
    "settle_days": 2,
    "top_referrers": 6,
    "top_paths": 4,
    "exclude_referrers": ["github.com"],
}

SEP = "-" * 70


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def categorise(referrer, domains, excluded):
    """Return a category name for a referrer domain, or None if excluded."""
    if not referrer or referrer.lower() in excluded:
        return None
    ref = referrer.lower()
    for category, patterns in domains.items():
        for pattern in patterns:
            if re.search(pattern, ref):
                return category
    return "Other"


def read_csv(path, columns):
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=columns)


def day_entry(entries, day):
    for entry in entries:
        if entry.get("timestamp", "")[:10] == day:
            return entry
    return None


def window_mean(df, column, days):
    if len(df) == 0:
        return 0.0
    value = df.tail(days)[column].mean()
    return 0.0 if pd.isna(value) else float(value)


def column_sum(df, column):
    return float(df[column].sum()) if len(df) > 0 else 0.0


def peak(df, column):
    values = df[column].dropna()
    if len(values) == 0:
        return 0, "N/A"
    idx = values.idxmax()
    return int(df.loc[idx, column]), df.loc[idx, "date"]


def prior_peak(df, column):
    values = df[column].dropna() if len(df) > 0 else []
    return int(max(values)) if len(values) > 0 else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--domains", default=None)
    args = parser.parse_args()

    cfg = dict(DEFAULTS)
    cfg.update(load_json(args.config))
    if not cfg["tracked_repo"] or "/" not in cfg["tracked_repo"]:
        print("config.json: tracked_repo must be set as owner/name")
        sys.exit(1)

    token = os.environ.get("TRAFFIC_TOKEN")
    if not token:
        print("TRAFFIC_TOKEN is not set")
        sys.exit(1)

    domains_path = args.domains
    if domains_path is None:
        here = os.path.dirname(os.path.abspath(args.config))
        custom = os.path.join(here, "domains.json")
        example = os.path.join(here, "domains.example.json")
        domains_path = custom if os.path.exists(custom) else example
    domains = load_json(domains_path)
    excluded = {r.lower() for r in cfg["exclude_referrers"]}

    api_base = os.environ.get("TRAFFIC_API_BASE", "https://api.github.com")
    base_url = f"{api_base}/repos/{cfg['tracked_repo']}"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    data_dir = args.data_dir
    os.makedirs(data_dir, exist_ok=True)

    def path(name):
        return os.path.join(data_dir, name)

    try:
        tz = ZoneInfo(cfg["timezone"])
    except (ZoneInfoNotFoundError, ValueError):
        print(f"config.json: timezone '{cfg['timezone']}' is not a valid time zone name, for example Australia/Melbourne or UTC")
        sys.exit(1)
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    now_local = now.astimezone(tz)
    time_str = now_local.strftime("%-I:%M %p") + " " + now_local.strftime("%Z")

    # GitHub's daily lists end at the previous UTC day and the latest entry
    # can be incomplete, so the day recorded is settle_days before the run.
    data_dt = (now - timedelta(days=cfg["settle_days"])).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    data_date = data_dt.strftime("%Y-%m-%d")
    data_through = data_dt.strftime("%A, %d %B %Y")
    start_utc = datetime(data_dt.year, data_dt.month, data_dt.day, tzinfo=timezone.utc)
    end_utc = start_utc + timedelta(days=1) - timedelta(minutes=1)
    fmt = lambda t: t.astimezone(tz).strftime("%-I:%M %p %a %-d %b")
    window_str = f"Covers {fmt(start_utc)} to {fmt(end_utc)} ({cfg['timezone']})"

    print("Fetching traffic data...")
    try:
        responses = {}
        for key, url in (
            ("clones", f"{base_url}/traffic/clones"),
            ("views", f"{base_url}/traffic/views"),
            ("referrers", f"{base_url}/traffic/popular/referrers"),
            ("paths", f"{base_url}/traffic/popular/paths"),
            ("repo", base_url),
        ):
            r = requests.get(url, headers=headers, timeout=30)
            r.raise_for_status()
            responses[key] = r.json()
    except requests.exceptions.RequestException as e:
        print(f"API request failed: {e}")
        sys.exit(1)

    clones_data = responses["clones"]
    views_data = responses["views"]
    referrers_data = responses["referrers"]
    paths_data = responses["paths"]
    repo_data = responses["repo"]

    stars = repo_data.get("stargazers_count", 0)
    forks = repo_data.get("forks_count", 0)
    watchers = repo_data.get("subscribers_count", 0)

    clones_df = read_csv(path("clones.csv"), ["date", "daily_clones", "daily_unique_cloners", "data_date"])
    views_df = read_csv(path("views.csv"), ["date", "daily_views", "daily_unique_visitors", "data_date"])
    engagement_df = read_csv(path("engagement.csv"), ["date", "stars", "forks", "watchers"])

    if date_str in clones_df["date"].values:
        print(f"Data for {date_str} already exists. Exiting.")
        sys.exit(0)

    warnings = []
    clones_day = day_entry(clones_data.get("clones", []), data_date)
    views_day = day_entry(views_data.get("views", []), data_date)
    day_clones = day_unique_cloners = day_views = day_unique_visitors = 0

    if clones_day is not None:
        day_clones = clones_day.get("count", 0)
        day_unique_cloners = clones_day.get("uniques", 0)
    else:
        warnings.append(f"WARNING: no clones entry for {data_date}; clone figures not available")
    if views_day is not None:
        day_views = views_day.get("count", 0)
        day_unique_visitors = views_day.get("uniques", 0)
    else:
        warnings.append(f"WARNING: no views entry for {data_date}; view figures not available")

    expected_last = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    ends = {}
    for name, entries in (("clones", clones_data.get("clones", [])), ("views", views_data.get("views", []))):
        last = entries[-1].get("timestamp", "")[:10] if entries else ""
        if last != expected_last:
            ends.setdefault(last or "empty", []).append(name)
    if ends:
        detail = ", ".join(f"{'/'.join(n)} {d}" for d, n in ends.items())
        warnings.append(f"WARNING: traffic data ends {detail}, expected {expected_last}")

    prev_peak_clones = prior_peak(clones_df, "daily_clones")
    prev_peak_views = prior_peak(views_df, "daily_views")
    prev_peak_unique_cloners = prior_peak(clones_df, "daily_unique_cloners")
    prev_peak_unique_views = prior_peak(views_df, "daily_unique_visitors")
    prev_total_clones = column_sum(clones_df, "daily_clones")
    prev_total_views = column_sum(views_df, "daily_views")
    prev_stars = engagement_df["stars"].iloc[-1] if len(engagement_df) > 0 else 0
    prev_forks = engagement_df["forks"].iloc[-1] if len(engagement_df) > 0 else 0
    new_stars = stars - prev_stars
    new_forks = forks - prev_forks

    clones_df = pd.concat([clones_df, pd.DataFrame([{
        "date": date_str,
        "daily_clones": day_clones if clones_day is not None else None,
        "daily_unique_cloners": day_unique_cloners if clones_day is not None else None,
        "data_date": data_date,
    }])], ignore_index=True)
    views_df = pd.concat([views_df, pd.DataFrame([{
        "date": date_str,
        "daily_views": day_views if views_day is not None else None,
        "daily_unique_visitors": day_unique_visitors if views_day is not None else None,
        "data_date": data_date,
    }])], ignore_index=True)
    engagement_df = pd.concat([engagement_df, pd.DataFrame([{
        "date": date_str, "stars": stars, "forks": forks, "watchers": watchers,
    }])], ignore_index=True)

    clones_df.to_csv(path("clones.csv"), index=False)
    views_df.to_csv(path("views.csv"), index=False)
    engagement_df.to_csv(path("engagement.csv"), index=False)

    # Referrers and paths come from GitHub as 14-day rolling totals, so each
    # run saves a dated snapshot. Snapshots overlap and must not be summed.
    snapshot_rows = [
        {"date": date_str, "referrer": r["referrer"], "count": r["count"], "uniques": r.get("uniques", 0)}
        for r in (referrers_data or [])
    ]
    if snapshot_rows:
        old = read_csv(path("referrers.csv"), ["date", "referrer", "count", "uniques"])
        pd.concat([old, pd.DataFrame(snapshot_rows)], ignore_index=True).to_csv(path("referrers.csv"), index=False)
    path_rows = [
        {"date": date_str, "path": p["path"], "title": p.get("title", ""), "count": p["count"], "uniques": p.get("uniques", 0)}
        for p in (paths_data or [])
    ]
    if path_rows:
        old = read_csv(path("paths.csv"), ["date", "path", "title", "count", "uniques"])
        pd.concat([old, pd.DataFrame(path_rows)], ignore_index=True).to_csv(path("paths.csv"), index=False)

    days_tracked = len(clones_df)
    total_clones = column_sum(clones_df, "daily_clones")
    total_unique_cloners = column_sum(clones_df, "daily_unique_cloners")
    total_views = column_sum(views_df, "daily_views")
    total_unique_views = column_sum(views_df, "daily_unique_visitors")

    def per_day(total):
        return total / days_tracked if days_tracked > 0 else 0.0

    peak_clones, peak_clones_date = peak(clones_df, "daily_clones")
    peak_uc, peak_uc_date = peak(clones_df, "daily_unique_cloners")
    peak_views, peak_views_date = peak(views_df, "daily_views")
    peak_uv, peak_uv_date = peak(views_df, "daily_unique_visitors")

    institutional = {}
    for ref in referrers_data or []:
        category = categorise(ref["referrer"], domains, excluded)
        if category and category != "Other":
            institutional.setdefault(category, []).append(
                {"referrer": ref["referrer"], "count": ref["count"]}
            )

    if institutional:
        institutional_text = "INSTITUTIONAL TRAFFIC DETECTED\n"
        for category, refs in institutional.items():
            institutional_text += f"\n   {category}:\n"
            for ref in refs:
                institutional_text += f"      - {ref['referrer']} ({ref['count']} views)\n"
    else:
        institutional_text = "INSTITUTIONAL TRAFFIC\n   No categorised domains detected in past 14 days\n"

    referrers_text = ""
    if referrers_data:
        for i, ref in enumerate(referrers_data[: cfg["top_referrers"]], 1):
            referrers_text += f"   {i}. {ref['referrer']} ({ref['count']} views)\n"
    else:
        referrers_text = "   No external referrers in past 14 days\n"

    paths_text = ""
    if paths_data:
        for i, p in enumerate(paths_data[: cfg["top_paths"]], 1):
            title = p["path"] if p["path"] != "/" else "Main page"
            paths_text += f"   {i}. {title} ({p['count']} views)\n"
    else:
        paths_text = "   No path data available\n"

    notes = []
    if institutional:
        notes.append("CATEGORISED REFERRERS: " + ", ".join(institutional.keys()))
    if new_stars > 0 or new_forks > 0:
        notes.append("ENGAGEMENT ALERT: New stars/forks detected")
    if clones_day is not None and day_clones > prev_peak_clones > 0:
        notes.append(f"NEW PEAK: All-time clone record ({day_clones:,} clones, prev: {prev_peak_clones:,})")
    if views_day is not None and day_views > prev_peak_views > 0:
        notes.append(f"NEW PEAK: All-time view record ({day_views:,} views, prev: {prev_peak_views:,})")
    if clones_day is not None and day_unique_cloners > prev_peak_unique_cloners > 0:
        notes.append(f"NEW PEAK: All-time unique cloners record ({day_unique_cloners:,} unique)")
    if views_day is not None and day_unique_visitors > prev_peak_unique_views > 0:
        notes.append(f"NEW PEAK: All-time unique views record ({day_unique_visitors:,} unique)")
    for m in (1000, 2500, 5000, 7500, 10000, 25000, 50000, 100000):
        if total_clones >= m > prev_total_clones:
            notes.append(f"MILESTONE: Passed {m:,} total clones")
        if total_views >= m > prev_total_views:
            notes.append(f"MILESTONE: Passed {m:,} total views")
    for m in (50, 100, 150, 200, 365):
        if days_tracked == m:
            notes.append(f"MILESTONE: {m} days of tracking")
    if not notes:
        notes.append("No notable events")
    notes_text = "\n   ".join(notes)

    lines = [
        SEP,
        cfg["report_title"].upper(),
        now_local.strftime("%A, %d %B %Y"),
        f"Report generated: {time_str} | Data through: {data_through}",
        window_str,
    ]
    lines += warnings
    lines += [SEP, "", "ACTIVITY FOR REPORTING PERIOD"]
    lines.append(
        f"   {day_clones} clones ({day_unique_cloners} unique)"
        if clones_day is not None else "   clones: data not available"
    )
    lines.append(
        f"   {day_views} views ({day_unique_visitors} unique visitors)"
        if views_day is not None else "   views: data not available"
    )
    lines += [
        "",
        "CLONE TRENDS (from daily counts)",
        f"   7-day average: {window_mean(clones_df, 'daily_clones', 7):.1f} clones/day "
        f"({window_mean(clones_df, 'daily_unique_cloners', 7):.1f} unique)",
        f"   7-day total: {int(clones_df.tail(7)['daily_clones'].sum()):,} clones",
        f"   14-day average: {window_mean(clones_df, 'daily_clones', 14):.1f} clones/day "
        f"({window_mean(clones_df, 'daily_unique_cloners', 14):.1f} unique)",
        "",
        "VIEW TRENDS (from daily counts)",
        f"   7-day average: {window_mean(views_df, 'daily_views', 7):.1f} views/day "
        f"({window_mean(views_df, 'daily_unique_visitors', 7):.1f} unique)",
        f"   7-day total: {int(views_df.tail(7)['daily_views'].sum()):,} views",
        f"   14-day average: {window_mean(views_df, 'daily_views', 14):.1f} views/day "
        f"({window_mean(views_df, 'daily_unique_visitors', 14):.1f} unique)",
        "",
        "KEY OBSERVATIONS",
        f"   {notes_text}",
        "",
        institutional_text.rstrip(),
        "",
        f"ALL TRAFFIC SOURCES (Top {cfg['top_referrers']})",
        referrers_text.rstrip(),
        "",
        "MOST VIEWED CONTENT",
        paths_text.rstrip(),
        SEP,
        "",
        "14-DAY WINDOW (GitHub's rolling window)",
        f"   Total clones: {clones_data.get('count', 0):,} | Unique: {clones_data.get('uniques', 0)}",
        f"   Total views: {views_data.get('count', 0):,} | Unique: {views_data.get('uniques', 0)}",
        "   Note: This is GitHub's 14-day rolling window total",
        "",
        "Repository Engagement",
        f"   Stars: {stars} | Forks: {forks} | Watchers: {watchers}",
        "",
        "All-Time Stats (from daily tracking)",
        f"   Days tracked: {days_tracked}",
        "",
        f"   Total clones recorded: {total_clones:,.0f}",
        f"   Total unique cloners recorded: {total_unique_cloners:,.0f}",
        f"   Average daily clones: {per_day(total_clones):.1f}",
        f"   Average daily unique cloners: {per_day(total_unique_cloners):.1f}",
        "",
        f"   Total views recorded: {total_views:,.0f}",
        f"   Total unique views recorded: {total_unique_views:,.0f}",
        f"   Average daily views: {per_day(total_views):.1f}",
        f"   Average daily unique views: {per_day(total_unique_views):.1f}",
        "",
        f"   Peak clone day: {peak_clones_date} ({peak_clones:,} clones)",
        f"   Peak unique cloners day: {peak_uc_date} ({peak_uc:,} unique)",
        f"   Peak view day: {peak_views_date} ({peak_views:,} views)",
        f"   Peak unique views day: {peak_uv_date} ({peak_uv:,} unique)",
        "",
        "   Note: Calculated from daily counts, not rolling windows.",
        "   Unique totals are sums of daily uniques, so a returning visitor is counted each day.",
        "",
        SEP,
        "Manual check:",
        f"https://github.com/{cfg['tracked_repo']}/graphs/traffic",
    ]
    summary = "\n".join(lines)

    with open(path("LATEST_SUMMARY.txt"), "w", encoding="utf-8") as f:
        f.write(summary)
    os.makedirs(path("daily-summaries"), exist_ok=True)
    with open(path(f"daily-summaries/summary_{date_str}.txt"), "w", encoding="utf-8") as f:
        f.write(summary)
    if institutional:
        os.makedirs(path("institutional-logs"), exist_ok=True)
        with open(path(f"institutional-logs/institutional_{date_str}.json"), "w", encoding="utf-8") as f:
            json.dump(institutional, f, indent=2)
    os.makedirs(path("json-backups"), exist_ok=True)
    for name, payload in (("clones", clones_data), ("views", views_data), ("referrers", referrers_data)):
        with open(path(f"json-backups/{name}_{date_str}.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    print("Traffic data exported successfully!")
    print(summary)


if __name__ == "__main__":
    main()
