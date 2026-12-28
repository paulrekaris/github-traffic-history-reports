# Test results

Automated tests were run on 22 and 23 December 2026 against commit `c577054`. Two live runs on GitHub were made the same evening. This file was updated in the commit after the tests.

**35 of 36 automated tests passed in each of three environments.** The one failure (T28) is expected for now and is explained below. Both live runs on GitHub succeeded.

**Update, 28 December 2026.** `config.json` was reset to neutral values (commit `dc8b526`) and the tests were run again in one environment (Linux, Python 3.13). All 36 of 36 passed, including T28. The three-environment results below are from 22 and 23 December and are kept as the record of that run.

| Environment | Python | pandas | matplotlib | Result |
|---|---|---|---|---|
| Workflow version | 3.12.3 | 3.1.2 | 3.11.2 | 35 of 36 |
| Newest Python | 3.13.18 | 3.0.5 | 3.11.2 | 35 of 36 |
| Older libraries | 3.12.3 | 2.2.3 | 3.8.4 | 35 of 36 |

All automated runs were on Linux. The workflow uses Python 3.12. The older-library run uses the lowest versions that were tested, not the lowest the requirements file allows.

## Live run on GitHub

| Item | Detail |
|---|---|
| When | 22 December 2026, 11:48 UTC (10:48 pm Melbourne time) |
| How | Started by hand (workflow_dispatch) in a private copy of the tool |
| Code | Commit `e028513`: the tool at `6e8fcae` plus a commit changing the settings |
| Tracked repository | The author's audit repository, which has real traffic |
| Data repository | A private, new repository holding only the output |
| Result | Success, in 40 seconds |
| Files created | `clones.csv`, `views.csv`, `engagement.csv`, `referrers.csv`, `paths.csv`, `LATEST_SUMMARY.txt`, `daily-summaries/`, `json-backups/` (3 files), `reports/` (3 files). The commit was made by `github-actions`. |
| Day recorded | 20 December 2026 (two days before the run, as set by `settle_days`) |
| Figures recorded | 360 clones (130 unique), 110 views (3 unique visitors), 0 stars, 0 forks, 1 watcher; 3 referrers; 10 pages |

**Second run, with a renewed token and the latest code**

| Item | Detail |
|---|---|
| When | 22 December 2026, about 12:10 UTC (11:10 pm Melbourne time) |
| How | Started by hand, from the Actions tab, at commit `5ba429b` |
| Token | The access token had been regenerated with a 30-day expiry and the `TRAFFIC_TOKEN` secret updated, following the renewal steps |
| Result | Success. The collector called the API, found the day already recorded and exited without changing the CSVs. The report builder then rebuilt the report, which now reads "1 day recorded", and the run committed it to the data repository. |

An earlier re-run of the first run (`e028513`, old code) also succeeded after the token change, but a re-run repeats the old commit. A fresh "Run workflow" uses the latest code.

**Checks made on the live output**

1. **The recorded figures equal GitHub's raw response.** The 20 December entry in the saved API response (`json-backups`) is 360 clones, 130 unique, and 110 views, 3 unique. The row written to the CSV is the same.
2. **They also equal an earlier record.** The author's older traffic workflow saved the API response on 21 December. Its 20 December entry is the same: 360 clones, 130 unique, 110 views, 3 unique. Both records come from the same GitHub API, so this shows the new tool agrees with the old one. It is not a check against the figures on GitHub's Traffic page, which has not yet been done.
3. **They match GitHub's own Traffic page.** On the evening of 22 December the author read the 20 December bars on the audit repository's Insights, Traffic page. The clone and visitor figures matched the recorded 360 clones (130 unique) and 110 views (3 unique). This was a manual check, made by hand on that page and reported as matching.
4. **The report opens and reads correctly** with one day of data, after the chart fix below.

**Defect found by the live run**

With one day of data, the two line charts in the report were blank and their date axes ran across four years. A single point has no line to draw. The charts now mark points, pad the date axis for short histories, and start the vertical axis at zero. Three tests (T30 to T32) cover this. The report also said "1 days recorded", which now reads "1 day recorded".

**Gap in the instructions found by the live run**

The setup step said to edit `config.json` but not where to do that on GitHub. The person following the steps had to ask. The README now says to select the file, select the pencil icon and commit to the main branch.

## How the automated tests work

- A local program (`tests/mock_github_api.py`) imitates GitHub's traffic API. It returns 14 days of clones and views, referrers, pages and repository counts, and can be set to leave out days, end early, return empty lists or refuse every request.
- The collector and report builder are run as a user would run them, as separate processes, and their files are checked.
- The report tests use 80 days of generated data with three days left out, one planted spike in views and one in clones.
- Monthly totals in the report (T18) are checked against a separate sum of the CSV file, not against the report's own code.
- Four further tests (T33 to T36) check the sample report, the sample summary, the README screenshots and that every link in the README resolves. The sample files are built from invented data and contain no real repository names. T35 rebuilds them in a temporary copy of the repository.
- Run the tests yourself with `python tests/run_tests.py`. They need `pandas`, `requests`, `matplotlib` and `pyyaml`, and no token or network access.

## The T28 failure (resolved)

T28 failed in the 22 and 23 December runs because `config.json` held the settings of the live test, which named the author's audit repository. It was reset to neutral values on 28 December 2026 (commit `dc8b526`), before the repository was made public, and T28 now passes.

## Defects found

| Found by | Defect | Fix |
|---|---|---|
| Live run | Line charts blank, and date axis spanning four years, with one day of data | Points marked, axis padded and starting at zero (tests T30 to T32) |
| Live run | "1 days recorded" in the report | Singular form used |
| Live run | README did not say where to edit `config.json` on GitHub | Instruction added |
| T13 | An invalid `timezone` setting stopped the collector with a stack trace. | It now exits with a message naming the setting and giving valid examples. |
| T26 | Four settings in `config.json` (`settle_days`, `top_referrers`, `top_paths`, `exclude_referrers`) were not explained in the README. | They are now documented. |
| T15, T22 | pandas 3.1 printed a deprecation warning for `DatetimeIndex.dayofweek` in the report builder. It did not fail the tests, but a later pandas release will remove it. | Changed to `day_of_week`, which also works in pandas 2.2.3. |
| T27 | The file-list check flagged `.gitignore`, which the README outline does not list. | A fault in the test. That one housekeeping file is now skipped. |
| T28 (first run) | The content check flagged the test file itself, because it holds the patterns it searches for. | A fault in the test. The test file is now skipped. |

Two further defects were found and fixed while the report builder was first being written, before the formal tests existed: a crash when listing newly seen referrers (a date type error), and table headings that read "index" in the weekly and day-of-week tables.

## Automated results (Python 3.12.3, pandas 3.1.2)

| ID | Test | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Collector, first run | Exit 0; all data files created | exit 0; files: LATEST_SUMMARY.txt, clones.csv, daily-summaries, engagement.csv, institutional-logs, json-backups, paths.csv, referrers.csv, views.csv | PASS |
| T02 | Recorded figures match the API entry for the right day | date 2026-12-22, data_date 2026-12-20, clones 22, views 62 | date 2026-12-22, data_date 2026-12-20, clones 22, views 62 | PASS |
| T03 | Second run on the same day changes nothing | Exit 0; message 'already exists'; no file changed | exit 0; message shown: True; files unchanged: True | PASS |
| T04 | Next day appends a row and updates totals | 2 rows; 'Days tracked: 2' | 2 rows; days tracked line present: True | PASS |
| T05 | Missing token | Exit 1; message names TRAFFIC_TOKEN | exit 1; TRAFFIC_TOKEN is not set | PASS |
| T06 | API refuses the token (403) | Exit 1; clear message; no CSV written | exit 1; API request failed: 403 Client Error: Forbidden for url: http://127.0.0.1:44663/repos/o/r/; CSV files: none | PASS |
| T07 | tracked_repo not in owner/name form | Exit 1; message names tracked_repo | exit 1; config.json: tracked_repo must be set as owner/name | PASS |
| T08 | API has no entry for the day to record | Exit 0; row written with blank figures; WARNING in summary | exit 0; blank figure: True; warning: True | PASS |
| T09 | API data ends earlier than expected | WARNING 'traffic data ends' in summary | exit 0; warning: True | PASS |
| T10 | No referrers and no pages | Exit 0; referrers.csv and paths.csv not created | exit 0; referrers.csv exists: False | PASS |
| T11 | Referrer categories (example list) | zenodo.org Academic; www.example.gov.au Government; github.com excluded; google.com uncategorised | {"Academic": ["zenodo.org"], "Government": ["www.example.gov.au"]} | PASS |
| T12 | Custom referrer list replaces the example | Only Search: google.com | {"Search": [{"referrer": "google.com", "count": 2}]} | PASS |
| T13 | Invalid timezone in config | Exit 1 with a readable message (not a stack trace) | exit 1; stack trace shown: False; last line: config.json: timezone 'Not/AZone' is not a valid time zone name, for example Australia/Mel | PASS |
| T14 | Report with no data | Exit 0; message 'No traffic data yet' | exit 0; No traffic data yet. Nothing to report. | PASS |
| T15 | Report on 80 days of test data | Exit 0; .md, .html and latest.html written; '77 of 80 days' | exit 0; files: latest.html, report_2026-12.html, report_2026-12.md; Report written to <tmp>/synth/reports (77 of 80 days recorded) | PASS |
| T16 | Spikes found on the planted days | Views spike Mon 30 Nov 2026; clones spike Tue 03 Nov 2026 | views spike listed: True; clones spike listed: True | PASS |
| T17 | Missing days listed exactly | 2026-10-21, 2026-10-22, 2026-11-15 | 2026-10-21, 2026-10-22, 2026-11-15 | PASS |
| T18 | Monthly view totals equal an independent sum of the CSV | {"2026-10": 919, "2026-11": 984, "2026-12": 519} | {"2026-10": 919, "2026-11": 984, "2026-12": 519} | PASS |
| T19 | HTML report is self-contained | 3 embedded charts; no external links or scripts | 3 charts; external references: 0; script tags: 0 | PASS |
| T20 | Referrer first seen | news.example.com first seen 2026-11-22 | news.example.com first seen 2026-11-22 | PASS |
| T21 | Spike setting changes the result | With spike_multiple 10, no spikes listed | views spike listed: False | PASS |
| T22 | Report on a single day of data | Exit 0; '1 of 1 days recorded' | exit 0; Report written to <tmp>/one/reports (1 of 1 day recorded) | PASS |
| T23 | Report when the only row has blank figures | Exit 0 (no crash) | exit 0; Report written to <tmp>/gapday/reports (0 of 1 day recorded) | PASS |
| T30 | Line charts are readable with one day of data | Date axis spans 10 days or fewer; points are marked | daily chart spans 6 days, cumulative chart 6 days; markers: ['None', 'o'] | PASS |
| T31 | Line charts are readable with five days of data | Date axis spans 10 days or fewer; points are marked | daily chart spans 10 days, cumulative chart 10 days; markers: ['None', 'o'] | PASS |
| T32 | Line charts with 60 days of data are drawn as plain lines | Axis spans about the data (60 to 70 days); no point markers | axis spans 65 days; markers: ['None'] | PASS |
| T33 | Sample report and summary are labelled as sample data and contain no real names | Label present in both; no script or external image; no real repository, project or email text | label in report: True; scripts: False; real text found: none | PASS |
| T34 | README shows the three screenshots and the sample summary text | Three PNG files exist and are linked; the summary block in the README matches examples/sample-summary.txt | images ok: [True, True, True]; summary block matches: True | PASS |
| T35 | make_sample.py rebuilds the sample report and summary from generated data | Exit 0; both files written; report lists spikes, a missing day and new referrers | exit 0; files: True; sections found: True | PASS |
| T36 | Every relative link and in-page link in the README resolves | No broken link | links checked: 52; broken: none | PASS |
| T24 | Workflow file is valid YAML with a five-field schedule | Parses; 5 cron fields | cron '5 11 * * *' | PASS |
| T25 | Every secret the workflow uses is documented in the README | No secret missing | secrets: EMAIL_FROM, EMAIL_PASSWORD, EMAIL_TO, EMAIL_USERNAME, SMTP_PORT, SMTP_SERVER, TRAFFIC_TOKEN; missing: none | PASS |
| T26 | Every setting in config.json is documented in the README | No setting missing | settings: 15; missing: none | PASS |
| T27 | Every top-level file is named in the README outline | No file unlisted | files: 12; unlisted: none | PASS |
| T28 | No em dashes, email addresses or project-specific text in tracked files (other than this test file) | None found | ['config.json (personal or project-specific text)'] | FAIL |
| T29 | Real GitHub API (api.github.com) with a token that has no traffic access to the repository | Exit 1; GitHub's 403 is reported clearly; nothing written | exit 1; API request failed: 403 Client Error: Forbidden for url: https://api.github.com/repos/octocat/Hello-World/traf | PASS |

## Scheduled runs

The daily schedule fired on 23, 24, 25, 26 and 27 December 2026, and every run succeeded. By 28 December the data repository held six days (data dates 20 to 25 December), with no missing days and no warnings in the summary.

The six days were compared with a separate, long-running archive of the same repository's traffic. Daily clones, unique cloners, views and unique visitors matched exactly for every day. The scheduled test was then switched off on 28 December 2026, so that the repository could be made public with neutral settings.

## What has not been tested

These are untested, so none of them should be assumed to work.

1. **Email.** No message has been sent through any provider. The email steps use the `dawidd6/action-send-mail` action and have not been run in this version.
2. **Token renewal, as the README words it.** The token was renewed by regenerating it, which is quicker than the README's delete-and-create steps, and the run passed afterwards. The README's own steps have not been followed. The setup steps were followed once, with a classic token that had `repo` and `workflow` ticked. It has not been checked whether `workflow` is needed.
3. **A new user.** The setup was followed by the author, with guidance. Nobody unfamiliar with the tool has used the README alone.
4. **Other systems and versions.** Windows and macOS, Python versions other than 3.12 and 3.13, and libraries older than pandas 2.2.3 and matplotlib 3.8.4.
5. **Long histories.** Nothing longer than 80 days of data, and nothing across a year boundary.
6. **Daylight saving.** Report times are labelled in the configured timezone. Behaviour across a daylight saving change has not been checked.
7. **GitHub behaviour over time.** The 60-day switch-off of scheduled workflows in inactive public repositories, late or skipped scheduled runs, and any change GitHub makes to the API.
8. **The one-run-at-a-time setting** in the workflow.

## Next steps

Test email if it is wanted, follow the README's token renewal steps the next time a token expires, and ask someone unfamiliar with the tool to set it up from the README alone.
