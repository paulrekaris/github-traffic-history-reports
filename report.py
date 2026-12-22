"""Build a traffic report from the CSV files kept by export_traffic.py.

Usage:
    python report.py --data-dir data --config config.json

Writes reports/report_YYYY-MM.md, reports/report_YYYY-MM.html and
reports/latest.html in the data directory. The HTML file is self-contained.
"""

import argparse
import base64
import html
import io
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

DEFAULTS = {
    "report_title": "GitHub Traffic Summary",
    "spike_multiple": 2.0,
    "spike_min_count": 10,
    "spike_baseline_days": 28,
    "weeks_shown": 8,
    "new_referrer_days": 30,
}

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def load_config(path):
    cfg = dict(DEFAULTS)
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def read_daily(data_dir):
    """Join clones and views on the day the figures describe."""
    def load(name, cols):
        p = os.path.join(data_dir, name)
        if not os.path.exists(p):
            return pd.DataFrame(columns=cols)
        try:
            return pd.read_csv(p)
        except pd.errors.EmptyDataError:
            return pd.DataFrame(columns=cols)

    clones = load("clones.csv", ["date", "daily_clones", "daily_unique_cloners", "data_date"])
    views = load("views.csv", ["date", "daily_views", "daily_unique_visitors", "data_date"])
    if len(clones) == 0 and len(views) == 0:
        return None
    for df in (clones, views):
        df["day"] = pd.to_datetime(df["data_date"])
    clones = clones.drop_duplicates("day", keep="last").set_index("day")
    views = views.drop_duplicates("day", keep="last").set_index("day")
    daily = pd.concat(
        [
            clones[["daily_clones", "daily_unique_cloners"]],
            views[["daily_views", "daily_unique_visitors"]],
        ],
        axis=1,
    ).sort_index()
    daily = daily.rename(
        columns={
            "daily_clones": "clones",
            "daily_unique_cloners": "unique_cloners",
            "daily_views": "views",
            "daily_unique_visitors": "unique_visitors",
        }
    )
    return daily


def full_calendar(daily):
    idx = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    return daily.reindex(idx)


def find_spikes(series, multiple, min_count, baseline_days):
    """Days at least `multiple` times the median of the previous days."""
    rows = []
    for i in range(len(series)):
        value = series.iloc[i]
        if pd.isna(value) or value < min_count:
            continue
        prior = series.iloc[max(0, i - baseline_days):i].dropna()
        if len(prior) < 7:
            continue
        median = prior.median()
        if median > 0 and value >= multiple * median:
            rows.append((series.index[i], int(value), float(median)))
    return rows


def pct_change(new, old):
    if old is None or pd.isna(old) or old == 0:
        return "n/a"
    return f"{(new - old) / old * 100:+.0f}%"


def monthly_table(cal):
    rows = []
    prev = {}
    for period, g in cal.groupby(cal.index.to_period("M")):
        days_in_month = period.days_in_month
        recorded = int(g["views"].notna().sum())
        row = {
            "Month": str(period),
            "Days recorded": f"{recorded} of {days_in_month}",
            "Views": int(g["views"].sum()),
            "Clones": int(g["clones"].sum()),
            "Views per recorded day": round(g["views"].mean(), 1) if recorded else 0,
            "Clones per recorded day": round(g["clones"].mean(), 1) if g["clones"].notna().any() else 0,
            "Peak views": int(g["views"].max()) if g["views"].notna().any() else 0,
            "Views vs previous month (per day)": pct_change(
                g["views"].mean(), prev.get("views_pd")
            ),
        }
        prev["views_pd"] = g["views"].mean()
        rows.append(row)
    return pd.DataFrame(rows)


def weekly_table(cal, weeks):
    wk = cal.resample("W-SUN").agg(
        {"views": "sum", "clones": "sum", "unique_visitors": "sum"}
    )
    counts = cal["views"].notna().resample("W-SUN").sum()
    wk["Days recorded"] = counts.astype(int)
    wk = wk.tail(weeks)
    wk.index = [f"Week ending {d.strftime('%d %b %Y')}" for d in wk.index]
    wk.index.name = "Week"
    wk = wk.rename(
        columns={"views": "Views", "clones": "Clones", "unique_visitors": "Sum of daily unique visitors"}
    )
    return wk.astype(int)


def weekday_table(cal):
    g = cal.groupby(cal.index.day_of_week)[["views", "clones"]].mean()
    g = g.reindex(range(7))
    g.index = DAY_NAMES
    g.index.name = "Day"
    g = g.rename(columns={"views": "Views", "clones": "Clones"})
    return g.round(1)


def referrer_tables(data_dir, new_days):
    p = os.path.join(data_dir, "referrers.csv")
    if not os.path.exists(p):
        return None, None, None
    try:
        df = pd.read_csv(p)
    except pd.errors.EmptyDataError:
        return None, None, None
    if len(df) == 0:
        return None, None, None
    df["date"] = pd.to_datetime(df["date"])
    latest_date = df["date"].max()
    latest = df[df["date"] == latest_date][["referrer", "count", "uniques"]].sort_values(
        "count", ascending=False
    )
    first = df.groupby("referrer")["date"].min()
    first_run = df["date"].min()
    cutoff = latest_date - pd.Timedelta(days=new_days)
    new = first[(first > first_run) & (first >= cutoff)].sort_values(ascending=False)
    return latest_date, latest, new


def path_table(data_dir):
    p = os.path.join(data_dir, "paths.csv")
    if not os.path.exists(p):
        return None
    try:
        df = pd.read_csv(p)
    except pd.errors.EmptyDataError:
        return None
    if len(df) == 0:
        return None
    df["date"] = pd.to_datetime(df["date"])
    latest = df[df["date"] == df["date"].max()]
    return latest[["path", "count", "uniques"]].sort_values("count", ascending=False)


def fig_to_b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def pad_axis(ax, cal):
    """Give a short history a readable date axis and visible points."""
    first, last = cal.index.min(), cal.index.max()
    if (last - first).days < 6:
        ax.set_xlim(first - pd.Timedelta(days=3), last + pd.Timedelta(days=3))
        ax.xaxis.set_major_locator(matplotlib.dates.DayLocator())
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))


def marker_for(cal):
    return "o" if len(cal) <= 14 else None


def chart_daily(cal):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    m = marker_for(cal)
    ax.plot(cal.index, cal["views"], color="#9ecae1", linewidth=1, marker=m, label="Views (daily)")
    ax.plot(cal.index, cal["clones"], color="#fdae6b", linewidth=1, marker=m, label="Clones (daily)")
    ax.plot(cal.index, cal["views"].rolling(7, min_periods=3).mean(), color="#08519c", linewidth=2, label="Views (7-day average)")
    ax.plot(cal.index, cal["clones"].rolling(7, min_periods=3).mean(), color="#d95f0e", linewidth=2, label="Clones (7-day average)")
    pad_axis(ax, cal)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Count per day")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    return fig


def chart_cumulative(cal):
    fig, ax = plt.subplots(figsize=(8, 3.0))
    m = marker_for(cal)
    ax.plot(cal.index, cal["views"].fillna(0).cumsum(), color="#08519c", linewidth=2, marker=m, label="Views")
    ax.plot(cal.index, cal["clones"].fillna(0).cumsum(), color="#d95f0e", linewidth=2, marker=m, label="Clones")
    pad_axis(ax, cal)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Cumulative count")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    return fig


def chart_weekday(wd):
    fig, ax = plt.subplots(figsize=(6, 3.0))
    x = range(7)
    ax.bar([i - 0.2 for i in x], wd["Views"].fillna(0), width=0.4, color="#08519c", label="Views")
    ax.bar([i + 0.2 for i in x], wd["Clones"].fillna(0), width=0.4, color="#d95f0e", label="Clones")
    ax.set_xticks(list(x))
    ax.set_xticklabels(DAY_NAMES)
    ax.set_ylabel("Average per day")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def md_table(df, index=True):
    if df is None or len(df) == 0:
        return "_No data._\n"
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in d.iterrows():
        out.append("| " + " | ".join(str(v) for v in r.tolist()) + " |")
    return "\n".join(out) + "\n"


def html_table(df, index=True):
    if df is None or len(df) == 0:
        return "<p><em>No data.</em></p>"
    d = df.reset_index() if index else df
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in d.columns)
    body = ""
    for _, r in d.iterrows():
        body += "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in r.tolist()) + "</tr>"
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--config", default="config.json")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    cfg = load_config(args.config)
    daily = read_daily(args.data_dir)
    if daily is None or len(daily) == 0:
        print("No traffic data yet. Nothing to report.")
        return 0

    cal = full_calendar(daily)
    out_dir = args.out_dir or os.path.join(args.data_dir, "reports")
    os.makedirs(out_dir, exist_ok=True)

    first_day, last_day = cal.index.min(), cal.index.max()
    total_days = len(cal)
    recorded = int(cal["views"].notna().sum())
    missing = [d.strftime("%Y-%m-%d") for d in cal.index[cal["views"].isna()]]

    monthly = monthly_table(cal)
    weekly = weekly_table(cal, cfg["weeks_shown"])
    weekday = weekday_table(cal)
    spikes_views = find_spikes(cal["views"], cfg["spike_multiple"], cfg["spike_min_count"], cfg["spike_baseline_days"])
    spikes_clones = find_spikes(cal["clones"], cfg["spike_multiple"], cfg["spike_min_count"], cfg["spike_baseline_days"])

    ratios = {}
    uv = cal["unique_visitors"].sum()
    if uv > 0:
        ratios["Views per unique visitor-day"] = round(cal["views"].sum() / uv, 2)
    if cal["views"].sum() > 0:
        ratios["Clones per view"] = round(cal["clones"].sum() / cal["views"].sum(), 2)

    ref_date, ref_latest, ref_new = referrer_tables(args.data_dir, cfg["new_referrer_days"])
    paths_latest = path_table(args.data_dir)

    charts = {
        "Daily views and clones with 7-day averages": fig_to_b64(chart_daily(cal)),
        "Cumulative views and clones": fig_to_b64(chart_cumulative(cal)),
        "Average by day of the week": fig_to_b64(chart_weekday(weekday)),
    }

    def spike_rows(spikes, label):
        return [
            {
                "Day": d.strftime("%a %d %b %Y"),
                label: v,
                "Median of previous days": round(m, 1),
                "Multiple": round(v / m, 1),
            }
            for d, v, m in spikes[-15:]
        ]

    sv = pd.DataFrame(spike_rows(spikes_views, "Views"))
    sc = pd.DataFrame(spike_rows(spikes_clones, "Clones"))
    ref_new_df = None
    if ref_new is not None:
        ref_new_df = pd.DataFrame(
            {"Referrer": ref_new.index, "First seen": [pd.Timestamp(d).strftime("%Y-%m-%d") for d in ref_new.values]}
        )

    title = cfg["report_title"]
    period = last_day.strftime("%Y-%m")
    scope = (
        f"{first_day.strftime('%d %b %Y')} to {last_day.strftime('%d %b %Y')} "
        f"(days the figures describe, UTC). {recorded} of {total_days} {'day' if total_days == 1 else 'days'} recorded."
    )
    notes = [
        "Views and clones are GitHub's counts, not readers. Clones include automated clones.",
        "Unique figures are sums of daily uniques, so a returning visitor is counted on each day they return.",
        f"A spike is a day at least {cfg['spike_multiple']:g} times the median of the previous {cfg['spike_baseline_days']} days, "
        f"with a count of at least {cfg['spike_min_count']}. This is a rule of thumb, not a statistical test.",
        "Referrers and pages are 14-day rolling totals saved as dated snapshots. They overlap and are not summed.",
    ]
    if missing:
        notes.append("Days with no record: " + ", ".join(missing[:30]) + (" ..." if len(missing) > 30 else ""))

    # Markdown
    md = [f"# {title}: report to {last_day.strftime('%d %B %Y')}", "", scope, ""]
    md += ["## Months", md_table(monthly, index=False)]
    md += [f"## Last {cfg['weeks_shown']} weeks", md_table(weekly)]
    md += ["## Average by day of the week", md_table(weekday)]
    md += ["## Ratios", md_table(pd.DataFrame(list(ratios.items()), columns=["Measure", "Value"]), index=False)]
    md += ["## Spikes in views (latest 15)", md_table(sv, index=False)]
    md += ["## Spikes in clones (latest 15)", md_table(sc, index=False)]
    if ref_latest is not None:
        md += [f"## Referrers, 14 days to {ref_date.strftime('%Y-%m-%d')}", md_table(ref_latest, index=False)]
        md += [f"## Referrers first seen in the last {cfg['new_referrer_days']} days", md_table(ref_new_df, index=False)]
    if paths_latest is not None:
        md += ["## Pages, latest 14-day snapshot", md_table(paths_latest, index=False)]
    md += ["## Notes", "\n".join(f"- {n}" for n in notes), ""]
    md_text = "\n".join(md)

    # HTML
    css = (
        "body{font-family:Arial,Helvetica,sans-serif;max-width:900px;margin:2em auto;padding:0 1em;color:#222;line-height:1.45}"
        "h1{font-size:1.5em}h2{font-size:1.15em;margin-top:1.8em;border-bottom:1px solid #ccc;padding-bottom:.2em}"
        "table{border-collapse:collapse;font-size:.9em;margin:.6em 0}"
        "th,td{border:1px solid #ccc;padding:.3em .6em;text-align:left}th{background:#f2f2f2}"
        "img{max-width:100%;height:auto}.note{font-size:.9em;color:#444}"
    )
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>{html.escape(title)} report</title><style>{css}</style></head><body>"]
    parts.append(f"<h1>{html.escape(title)}: report to {last_day.strftime('%d %B %Y')}</h1><p>{html.escape(scope)}</p>")
    for name, b64 in charts.items():
        parts.append(f"<h2>{html.escape(name)}</h2><img alt='{html.escape(name)}' src='data:image/png;base64,{b64}'>")
    parts.append("<h2>Months</h2>" + html_table(monthly, index=False))
    parts.append(f"<h2>Last {cfg['weeks_shown']} weeks</h2>" + html_table(weekly))
    parts.append("<h2>Average by day of the week</h2>" + html_table(weekday))
    parts.append("<h2>Ratios</h2>" + html_table(pd.DataFrame(list(ratios.items()), columns=["Measure", "Value"]), index=False))
    parts.append("<h2>Spikes in views (latest 15)</h2>" + html_table(sv, index=False))
    parts.append("<h2>Spikes in clones (latest 15)</h2>" + html_table(sc, index=False))
    if ref_latest is not None:
        parts.append(f"<h2>Referrers, 14 days to {ref_date.strftime('%Y-%m-%d')}</h2>" + html_table(ref_latest, index=False))
        parts.append(f"<h2>Referrers first seen in the last {cfg['new_referrer_days']} days</h2>" + html_table(ref_new_df, index=False))
    if paths_latest is not None:
        parts.append("<h2>Pages, latest 14-day snapshot</h2>" + html_table(paths_latest, index=False))
    parts.append("<h2>Notes</h2><ul class='note'>" + "".join(f"<li>{html.escape(n)}</li>" for n in notes) + "</ul></body></html>")
    html_text = "".join(parts)

    with open(os.path.join(out_dir, f"report_{period}.md"), "w", encoding="utf-8") as f:
        f.write(md_text)
    with open(os.path.join(out_dir, f"report_{period}.html"), "w", encoding="utf-8") as f:
        f.write(html_text)
    with open(os.path.join(out_dir, "latest.html"), "w", encoding="utf-8") as f:
        f.write(html_text)
    print(f"Report written to {out_dir} ({recorded} of {total_days} {'day' if total_days == 1 else 'days'} recorded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
