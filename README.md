# GitHub Traffic History Reports

<!-- Zenodo DOI badge placeholder. After the first release, replace XXXXXXX with the concept DOI number and remove the comment markers:
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.XXXXXXX-blue)](https://doi.org/10.5281/zenodo.XXXXXXX)
-->

[![Export traffic](https://github.com/paulrekaris/github-traffic-history-reports/actions/workflows/traffic-export.yml/badge.svg)](https://github.com/paulrekaris/github-traffic-history-reports/actions/workflows/traffic-export.yml) [![GitHub last commit](https://img.shields.io/github/last-commit/paulrekaris/github-traffic-history-reports)](https://github.com/paulrekaris/github-traffic-history-reports/commits/main) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE) [![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](requirements.txt) [![ORCID](https://img.shields.io/badge/ORCID-0009--0000--1338--9578-green.svg)](https://orcid.org/0009-0000-1338-9578)

Keeps a daily record of your repository's traffic, so you can report on it beyond GitHub's 14-day limit.

See a [sample report](examples/sample-report.html), a [sample daily summary](examples/sample-summary.txt) and [screenshots](#what-the-output-looks-like). All sample figures are invented.

## Contents

- [Purpose](#purpose)
- [The problem](#the-problem)
- [The gap this fills](#the-gap-this-fills)
- [Benefits](#benefits)
- [Features](#features)
- [What the output looks like](#what-the-output-looks-like)
- [How it works](#how-it-works)
- [Repository outline](#repository-outline)
- [Setup](#setup)
- [Checking the first run](#checking-the-first-run)
- [Daily operation and what you do](#daily-operation-and-what-you-do)
- [Setting the frequency](#setting-the-frequency)
- [Renewing the token](#renewing-the-token)
- [Email by any SMTP provider](#email-by-any-smtp-provider)
- [Using the data](#using-the-data)
- [Testing](#testing)
- [Limitations](#limitations)
- [Licence and citation](#licence-and-citation)

## Purpose

GitHub shows traffic for the last 14 days and then discards it. This tool saves one day of figures each day. Over time you build a permanent history of views, clones, referrers and engagement for any repository you can push to.

## The problem

- GitHub's Traffic page and API cover only the last 14 days. Older data cannot be retrieved.
- Referrers and popular pages are limited to the top 10, and are 14-day totals, not daily figures.
- There is no export, no history, no trend over months and no alert when something changes.
- Anyone who needs to report on reach, such as a researcher, maintainer or open-source project, has no record to report from.

## The gap this fills

A daily, exportable record in plain CSV files, with a readable summary each day. You can make your own reports from it, such as monthly totals, page trends and referrer changes, which GitHub's own reports cannot give you.

For other tools that archive GitHub traffic, and where this one differs, see [COMPARISON.md](COMPARISON.md).

## Benefits

1. **A permanent history.** Figures are kept after GitHub drops them.
2. **Open, portable data.** CSV files open in Excel, R or Python, with no lock-in.
3. **Nothing to host or pay for.** It runs in GitHub Actions on your own account.

## Features

- Daily clones, views, unique visitors and unique cloners.
- Daily snapshot of stars, forks and watchers.
- Top referrers and most-viewed pages, with referrers grouped into categories you can edit.
- A daily text summary with 7- and 14-day averages, all-time totals, peaks and milestones ([sample](examples/sample-summary.txt)).
- Warnings in the summary when GitHub's data is missing or ends early.
- An optional email summary and failure alert, through any SMTP provider.
- A raw JSON backup of each day's API response.
- **Enhanced report** (`report.py`), built from your own history each day as a self-contained HTML page and a markdown file ([sample](examples/sample-report.html), [screenshots](#what-the-output-looks-like)):
  - Monthly and weekly totals with the change from the previous month.
  - 7-day averages, cumulative growth and day-of-the-week charts.
  - Spike flags, listing the days well above the recent median so you can match them to a post, release or citation.
  - Ratios such as views per unique visitor-day and clones per view. A high clones-per-view figure often points to automated clones.
  - Referrers first seen in the last 30 days, and the latest referrer and page rankings.
  - A completeness check that lists the days with no record.

## What the output looks like

All figures below are invented. They come from 80 days of generated sample data and are not real traffic. The sample includes a missed day, two spikes and two newly seen referrers, to show what the report flags.

**Charts.** Daily views and clones with 7-day averages, and cumulative growth.

![Sample report: daily and cumulative charts](docs/images/report-charts.png)

**Tables.** Monthly and weekly totals, with the change from the previous month.

![Sample report: monthly and weekly tables](docs/images/report-tables.png)

**Sources.** Referrers, referrers first seen in the last 30 days, and the most viewed pages.

![Sample report: referrers and pages](docs/images/report-sources.png)

The full sample report is `examples/sample-report.html`. Download it and open it in a browser. It is a single file with no scripts or external links.

**Daily summary.** This is the text that is saved each day and, if you switch email on, sent to you.

```
----------------------------------------------------------------------
EXAMPLE PROJECT TRAFFIC SUMMARY (SAMPLE DATA, NOT REAL TRAFFIC)
Tuesday, 22 December 2026
Report generated: 4:03 PM UTC | Data through: Sunday, 20 December 2026
Covers 12:00 AM Sun 20 Dec to 11:59 PM Sun 20 Dec (UTC)
----------------------------------------------------------------------

ACTIVITY FOR REPORTING PERIOD
   25 clones (12 unique)
   29 views (10 unique visitors)

CLONE TRENDS (from daily counts)
   7-day average: 38.0 clones/day (17.9 unique)
   7-day total: 266 clones
   14-day average: 36.2 clones/day (15.7 unique)

VIEW TRENDS (from daily counts)
   7-day average: 51.0 views/day (18.1 unique)
   7-day total: 357 views
   14-day average: 49.0 views/day (17.5 unique)

KEY OBSERVATIONS
   CATEGORISED REFERRERS: Social, Academic
   ENGAGEMENT ALERT: New stars/forks detected

INSTITUTIONAL TRAFFIC DETECTED

   Social:
      - news.ycombinator.com (24 views)
      - reddit.com (51 views)

   Academic:
      - zenodo.org (73 views)

ALL TRAFFIC SOURCES (Top 6)
   1. github.com (246 views)
   2. google.com (121 views)
   3. news.ycombinator.com (24 views)
   4. zenodo.org (73 views)
   5. reddit.com (51 views)
   6. duckduckgo.com (31 views)

MOST VIEWED CONTENT
   1. /example-owner/example-project (291 views)
   2. /example-owner/example-project/blob/main/README.md (154 views)
   3. /example-owner/example-project/tree/main/docs (84 views)
   4. /example-owner/example-project/releases (52 views)
----------------------------------------------------------------------

14-DAY WINDOW (GitHub's rolling window)
   Total clones: 506 | Unique: 1
   Total views: 665 | Unique: 1
   Note: This is GitHub's 14-day rolling window total

Repository Engagement
   Stars: 11 | Forks: 2 | Watchers: 6

All-Time Stats (from daily tracking)
   Days tracked: 80

   Total clones recorded: 2,241
   Total unique cloners recorded: 934
   Average daily clones: 28.0
   Average daily unique cloners: 11.7

   Total views recorded: 3,474
   Total unique views recorded: 1,149
   Average daily views: 43.4
   Average daily unique views: 14.4

   Peak clone day: 2026-12-05 (240 clones)
   Peak unique cloners day: 2026-12-05 (75 unique)
   Peak view day: 2026-11-08 (198 views)
   Peak unique views day: 2026-11-08 (45 unique)

   Note: Calculated from daily counts, not rolling windows.
   Unique totals are sums of daily uniques, so a returning visitor is counted each day.

----------------------------------------------------------------------
Manual check:
https://github.com/example-owner/example-project/graphs/traffic
```

**Opening your own report.** GitHub shows an `.html` file as source code, not as a page. To see your report as in the screenshots:

1. In the data repository, open `reports/latest.html`.
2. Select the download button (Download raw file).
3. Open the downloaded file in a browser.

The sample works the same way: download [`examples/sample-report.html`](examples/sample-report.html) and open it. The `report_YYYY-MM.md` file shows on GitHub without downloading, but it has tables only and no charts.

<!-- Rendered sample link placeholder. If you turn on GitHub Pages (Settings, Pages, deploy from the main branch, root folder), add this line:
A rendered copy of the sample is at https://paulrekaris.github.io/github-traffic-history-reports/examples/sample-report.html
-->

The sample files are rebuilt from invented data by `python examples/make_sample.py`. The three images were captured from `sample-report.html` in a browser.

## How it works

A scheduled workflow runs the collector (`export_traffic.py`) once a day. It reads the traffic API for the repository you track, adds one row to each CSV in a separate data repository and writes the summary. The workflow then runs the report builder (`report.py`) over the whole history and commits the result. Nothing runs outside GitHub.

```
Schedule  ->  workflow  ->  export_traffic.py  ->  report.py  ->  data repository
                                                       (CSV, summary, backups, reports)
                                                \->  optional email
```

Two repositories are used:

1. **This repository** (your copy), which holds the code and settings.
2. **A data repository**, which holds the collected data. It can be private.

## Repository outline

| File | What it is |
|---|---|
| [`README.md`](README.md) | This file |
| [`LICENSE`](LICENSE) | Licence |
| [`CITATION.cff`](CITATION.cff) | How to cite the tool |
| [`export_traffic.py`](export_traffic.py) | The collector: records one day of traffic and writes the daily summary |
| [`report.py`](report.py) | The report builder: reads the history and writes the enhanced report |
| [`config.json`](config.json) | Your settings: tracked repository, data repository, timezone, email and report options |
| [`domains.example.json`](domains.example.json) | Referrer categories to copy and edit |
| [`requirements.txt`](requirements.txt) | Python packages |
| [`.github/workflows/traffic-export.yml`](.github/workflows/traffic-export.yml) | The schedule and steps |
| [`examples/sample-report.html`](examples/sample-report.html) | A sample report built from invented data |
| [`examples/sample-summary.txt`](examples/sample-summary.txt) | A sample daily summary built from invented data |
| [`examples/make_sample.py`](examples/make_sample.py) | Rebuilds the two sample files from generated data |
| [`examples/sample-config.json`](examples/sample-config.json) | Neutral settings used to build the samples |
| [`docs/images/`](docs/images/) | Screenshots of the sample report, used in this file |
| [`tests/run_tests.py`](tests/run_tests.py) | The automated tests |
| [`tests/mock_github_api.py`](tests/mock_github_api.py) | A local stand-in for GitHub's traffic API, used by the tests |
| [`TEST-RESULTS.md`](TEST-RESULTS.md) | The results of the latest test run, with the defects found and what was not tested |
| [`COMPARISON.md`](COMPARISON.md) | Other GitHub traffic archiving tools, and where this tool differs |

## Setup

You need a GitHub account with push access to the repository you want to track.

1. **Create the data repository.** On GitHub, select New repository, give it a name (for example `my-project-traffic-data`), choose private or public, tick "Add a README" and create it. Put nothing else in it. The workflow creates the files on its first run.
2. **Create an access token.** Go to github.com/settings/tokens, select Generate new token, then Tokens (classic). Give it a name, set an expiration (1 year is a sensible choice), tick `repo` and `workflow`, and generate it. Copy the token. GitHub shows it only once. GitHub's traffic data is available only to users with push access, which is why a token is needed.
3. **Copy this repository.** Fork it, or create a new repository from these files, in your own account.
4. **Add the secret.** In your copy, go to Settings, Secrets and variables, Actions, New repository secret. Name it `TRAFFIC_TOKEN` and paste the token.
5. **Edit `config.json`.** In your copy on GitHub, select `config.json` in the file list, select the pencil icon at the top right, make the changes below, then select Commit changes and commit directly to the main branch. The settings are:
   - `tracked_repo`: the repository to track, as `owner/name`.
   - `data_repo`: the data repository from step 1, as `owner/name`.
   - `timezone`: for example `Australia/Melbourne`. This sets the times shown in the report. GitHub's days are UTC.
   - `report_title`: the heading of the summary.
   - `email_enabled`: `true` to send email (see below), otherwise `false`.
   - `settle_days`: how many days before the run date the recorded day is taken from. The default is 2, because GitHub's latest day is incomplete. Leave it at 2 unless you know your figures settle sooner.
   - `top_referrers` and `top_paths`: how many referrers and pages the daily summary lists (defaults 6 and 4).
   - `exclude_referrers`: referrer domains left out of the category matching. The default is `["github.com"]`.
   - `report_enabled`: `true` to build the enhanced report each run, otherwise `false`.
   - `spike_multiple`, `spike_min_count`, `spike_baseline_days`: how a spike is defined (see Enhanced report). The defaults are 2, 10 and 28.
   - `weeks_shown` and `new_referrer_days`: how many weeks the weekly table shows, and how far back "first seen" referrers are listed.
6. **Optional: set your referrer categories.** Copy `domains.example.json` to `domains.json` and edit it. Each category is a list of patterns that are matched against the referrer's domain. The first match wins.
7. **Run it once by hand.** Go to the Actions tab, select Export traffic, then Run workflow.

## Checking the first run

- The run shows a green tick.
- The data repository now holds `clones.csv`, `views.csv`, `engagement.csv`, `referrers.csv`, `paths.csv`, `LATEST_SUMMARY.txt`, `daily-summaries/`, `json-backups/` and `reports/`.
- Download `reports/latest.html` and open it in a browser (see [Opening your own report](#what-the-output-looks-like)). On the first day it has one row and no trends. It fills out over the following weeks.
- If you set up email, a summary arrives within a few minutes.
- If the run is red, open the log. A 403 or 404 on the first request means the token cannot access the tracked repository, or `tracked_repo` is misspelt.

## Daily operation and what you do

- The workflow runs once a day. It adds one row for the day two days earlier, because GitHub's figures for the latest day are not settled.
- If that date is already recorded, the run exits without changing anything.
- **Daily:** nothing, apart from reading the summary if you want to.
- **Weekly:** glance at the summary and check that no WARNING line appears at the top.
- **Monthly:** open the report and check the "Days recorded" column and the list of days with no record. A gap means a failed run.
- **Before the token expires:** renew it (below).

## Setting the frequency

The schedule is one line in `.github/workflows/traffic-export.yml`:

```
schedule:
  - cron: '5 11 * * *'
```

The five fields are minute, hour, day of month, month and day of week. The times are UTC. This runs at 11:05 UTC every day.

To change the time, change the minute and hour. For example, `30 20 * * *` runs at 20:30 UTC.

**Run it daily.** Each run records one day, so a weekly schedule such as `5 11 * * 1` keeps only one day in seven and leaves the other six empty. GitHub holds only 14 days, so a missing day cannot be recovered later.

GitHub can start scheduled runs late. Treat the time as approximate.

## Renewing the token

The workflow stops working when the token expires. Put the expiry date in your calendar a week before it. Days missed while the token is expired cannot be recovered, because the script records only one day per run.

1. **Delete the old token.** Go to github.com/settings/tokens, find the token you created for this tool, select Delete and confirm.
2. **Create a new token.** Select Generate new token, then Tokens (classic). Use the same name. Set the expiration. Tick `repo` and `workflow`. Generate the token and copy it.
3. **Update the secret.** In your copy of this repository, go to Settings, Secrets and variables, Actions. Select `TRAFFIC_TOKEN`, then Update. Paste the new token and save.
4. **Test.** Go to the Actions tab, run Export traffic by hand and check that it succeeds. Check that the email arrives if you use email.
5. **Set the next reminder** for a week before the new expiry date.

## Enhanced report

See the [sample report](examples/sample-report.html) and the [screenshots](#what-the-output-looks-like).

`report.py` reads the CSV files and writes three files to `reports/` in the data repository: `report_YYYY-MM.md`, `report_YYYY-MM.html` and `latest.html`. The HTML file is self-contained, so you can download it and open it in any browser. To run it by hand:

```
pip install -r requirements.txt
python report.py --data-dir path/to/data --config config.json
```

**What a spike is.** A day with a count of at least `spike_min_count` that is at least `spike_multiple` times the median of the previous `spike_baseline_days` days. At least 7 earlier days are needed. Change the three settings in `config.json` to make the flags stricter or looser.

**Referrers and pages.** GitHub gives these as 14-day rolling totals. Each run saves a dated snapshot to `referrers.csv` and `paths.csv`. The report shows the latest snapshot and the date each referrer was first seen. Snapshots overlap, so they are not added together.

## Email by any SMTP provider

Email is optional. Set `"email_enabled": true` in `config.json` and add these secrets in the same place as `TRAFFIC_TOKEN`:

| Secret | What to put |
|---|---|
| `SMTP_SERVER` | Your provider's outgoing mail server, for example `smtp.example.com` |
| `SMTP_PORT` | Usually `587` |
| `EMAIL_USERNAME` | The login for that provider |
| `EMAIL_PASSWORD` | The password, or the app password or SMTP token your provider requires |
| `EMAIL_FROM` | The sender address. Some providers accept only their own address |
| `EMAIL_TO` | The address that receives the summary |

Any provider that offers SMTP works. Some require an app password or a separate SMTP token when two-step verification is on, and some need a paid plan to send mail. Check your provider's SMTP settings page. If email is off, read `LATEST_SUMMARY.txt` in the data repository instead.

## Using the data

The CSV files are the permanent record.

| File | Columns |
|---|---|
| `clones.csv` | `date`, `daily_clones`, `daily_unique_cloners`, `data_date` |
| `views.csv` | `date`, `daily_views`, `daily_unique_visitors`, `data_date` |
| `engagement.csv` | `date`, `stars`, `forks`, `watchers` |
| `referrers.csv` | `date`, `referrer`, `count`, `uniques` (a 14-day snapshot for each run) |
| `paths.csv` | `date`, `path`, `title`, `count`, `uniques` (a 14-day snapshot for each run) |

`date` is the day the run happened (UTC). `data_date` is the day the figures describe. Open the files in Excel, R or Python and build your own monthly totals, trends or charts. Daily summaries, categorised-referrer logs, raw JSON backups and the reports are in the subfolders.

## Testing

The tests run against a local stand-in for GitHub's API, so they need no token and no network access. They cover the collector, the report builder, the settings and the documentation.

```
pip install -r requirements.txt pyyaml
python tests/run_tests.py
```

`TEST-RESULTS.md` lists every test with what was expected and what was observed. It also lists the defects the tests found, and what has not been tested.

## Limitations

**The problem with GitHub's own reports**

- Only 14 days are available. The archive cannot go back before your first run.
- Referrers and paths are the top 10 only, as 14-day totals.
- Days are UTC. The latest day is incomplete, so the script records the day two days earlier.
- Views and clones are not readers. Clones include archiving services, CI systems and mirrors. GitHub does not say how it treats automated traffic.
- A referrer shows where a click came from, not who clicked. Direct visits and privacy settings give no referrer.

**The problem with this tool's reports**

- **Unique counts.** The all-time unique totals are the sum of the daily unique counts, so a returning visitor is counted once for each day they return. They are not a count of distinct people.
- **Missed days.** A failed or skipped run leaves a permanent gap. Averages and totals are worked out from the days that were recorded.
- **Spike flags** are a rule of thumb, not a statistical test. They need at least a week of earlier data, and a few months before trends mean much. Early reports are thin.
- **Ratios** use summed daily uniques, so views per unique visitor-day is not views per person.
- **Referrer and page history** starts from the first run, because GitHub gives only 14-day snapshots. The "first seen" date is the first snapshot a referrer appeared in, not the first visit.
- **Referrer categories** come from a pattern list where the first match wins. Some domains will be miscategorised. Treat the categories as a guide.
- **Stars, forks and watchers** are a snapshot on the run day.
- **Traffic is not influence.** A view is not a read.

**How it runs**

- Scheduled runs can be late or skipped. In a public repository GitHub switches scheduled workflows off after 60 days without repository activity. If data stops arriving, check the Actions tab.
- The workflow allows one run at a time. A manual run started during a scheduled run waits for it to finish.
- The token has broad access. Treat it as a password and never commit it.
- The backup files grow every day, so the data repository gets larger over time.
- It tracks one repository, and it does not measure downloads from other sites.
- This version has been tested against a simulated GitHub API, not yet on a live repository. An earlier version of the workflow has run daily on the author's own repository. The email step has not been tested with every provider.

## Licence and citation

Released under the MIT licence (see `LICENSE`). To cite it, see `CITATION.cff`.

Author: Paul Rekaris, [ORCID 0009-0000-1338-9578](https://orcid.org/0009-0000-1338-9578).
