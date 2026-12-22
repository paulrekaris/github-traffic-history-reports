# Test results

Run on 22 December 2026 against commit `d59a0af`. This file was added in the commit after it.

**29 of 29 tests passed in each of three environments.**

| Environment | Python | pandas | matplotlib | Result |
|---|---|---|---|---|
| Workflow version | 3.12.3 | 3.1.2 | 3.11.2 | 29 of 29 |
| Newest Python | 3.13.18 | 3.0.5 | 3.11.2 | 29 of 29 |
| Older libraries | 3.12.3 | 2.2.3 | 3.8.4 | 29 of 29 |

All runs were on Linux. The workflow uses Python 3.12. The older-library run uses the lowest versions that were tested, not the lowest the requirements file allows.

## How the tests work

- A local program (`tests/mock_github_api.py`) imitates GitHub's traffic API. It returns 14 days of clones and views, referrers, pages and repository counts, and can be set to leave out days, end early, return empty lists or refuse every request.
- The collector and report builder are run as a user would run them, as separate processes, and their files are checked.
- The report tests use 80 days of generated data with three days left out, one planted spike in views and one in clones.
- Monthly totals in the report (T18) are checked against a separate sum of the CSV file, not against the report's own code.
- Run the tests yourself with `python tests/run_tests.py`. They need `pandas`, `requests`, `matplotlib` and `pyyaml`, and no token or network access.

## Defects found

| Found by | Defect | Fix |
|---|---|---|
| T13 | An invalid `timezone` setting stopped the collector with a stack trace. | It now exits with a message naming the setting and giving valid examples. |
| T26 | Four settings in `config.json` (`settle_days`, `top_referrers`, `top_paths`, `exclude_referrers`) were not explained in the README. | They are now documented. |
| T28 | The content check flagged the test file itself, because it holds the patterns it searches for. | This was a fault in the test, not the tool. The test file is now skipped. |
| T27 | The file-list check flagged `.gitignore`, which the README outline does not list. | Also a fault in the test. That one housekeeping file is now skipped. |

Two further defects were found and fixed while the report builder was first being written, before the formal tests existed: a crash when listing newly seen referrers (a date type error), and table headings that read "index" in the weekly and day-of-week tables.

## Results (Python 3.12.3, pandas 3.1.2)

| ID | Test | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Collector, first run | Exit 0; all data files created | exit 0; files: LATEST_SUMMARY.txt, clones.csv, daily-summaries, engagement.csv, institutional-logs, json-backups, paths.csv, referrers.csv, views.csv | PASS |
| T02 | Recorded figures match the API entry for the right day | date 2026-12-22, data_date 2026-12-20, clones 22, views 62 | date 2026-12-22, data_date 2026-12-20, clones 22, views 62 | PASS |
| T03 | Second run on the same day changes nothing | Exit 0; message 'already exists'; no file changed | exit 0; message shown: True; files unchanged: True | PASS |
| T04 | Next day appends a row and updates totals | 2 rows; 'Days tracked: 2' | 2 rows; days tracked line present: True | PASS |
| T05 | Missing token | Exit 1; message names TRAFFIC_TOKEN | exit 1; TRAFFIC_TOKEN is not set | PASS |
| T06 | API refuses the token (403) | Exit 1; clear message; no CSV written | exit 1; API request failed: 403 Client Error: Forbidden for url: http://127.0.0.1:37237/repos/o/r/; CSV files: none | PASS |
| T07 | tracked_repo not in owner/name form | Exit 1; message names tracked_repo | exit 1; config.json: tracked_repo must be set as owner/name | PASS |
| T08 | API has no entry for the day to record | Exit 0; row written with blank figures; WARNING in summary | exit 0; blank figure: True; warning: True | PASS |
| T09 | API data ends earlier than expected | WARNING 'traffic data ends' in summary | exit 0; warning: True | PASS |
| T10 | No referrers and no pages | Exit 0; referrers.csv and paths.csv not created | exit 0; referrers.csv exists: False | PASS |
| T11 | Referrer categories (example list) | zenodo.org Academic; www.example.gov.au Government; github.com excluded; google.com uncategorised | {"Academic": ["zenodo.org"], "Government": ["www.example.gov.au"]} | PASS |
| T12 | Custom referrer list replaces the example | Only Search: google.com | {"Search": [{"referrer": "google.com", "count": 2}]} | PASS |
| T13 | Invalid timezone in config | Exit 1 with a readable message (not a stack trace) | exit 1; stack trace shown: False; last line: config.json: timezone 'Not/AZone' is not a valid time zone name, for example Australia/Mel | PASS |
| T14 | Report with no data | Exit 0; message 'No traffic data yet' | exit 0; No traffic data yet. Nothing to report. | PASS |
| T15 | Report on 80 days of test data | Exit 0; .md, .html and latest.html written; '77 of 80 days' | exit 0; files: latest.html, report_2026-12.html, report_2026-12.md; Report written to <tmp>/synth/reports (77 of 80 days recorded) /home/claude/github-traffic-long-term-history/report.py:147: Pandas4Warning: DatetimeIndex.dayofweek is deprecated and will be removed in a future version. Use DatetimeIndex.day_of_week instead.   g = cal.groupby(cal.index.dayofweek)[["views", "clones"]].mean() | PASS |
| T16 | Spikes found on the planted days | Views spike Mon 30 Nov 2026; clones spike Tue 03 Nov 2026 | views spike listed: True; clones spike listed: True | PASS |
| T17 | Missing days listed exactly | 2026-10-21, 2026-10-22, 2026-11-15 | 2026-10-21, 2026-10-22, 2026-11-15 | PASS |
| T18 | Monthly view totals equal an independent sum of the CSV | {"2026-10": 919, "2026-11": 984, "2026-12": 519} | {"2026-10": 919, "2026-11": 984, "2026-12": 519} | PASS |
| T19 | HTML report is self-contained | 3 embedded charts; no external links or scripts | 3 charts; external references: 0; script tags: 0 | PASS |
| T20 | Referrer first seen | news.example.com first seen 2026-11-22 | news.example.com first seen 2026-11-22 | PASS |
| T21 | Spike setting changes the result | With spike_multiple 10, no spikes listed | views spike listed: False | PASS |
| T22 | Report on a single day of data | Exit 0; '1 of 1 days recorded' | exit 0; Report written to <tmp>/one/reports (1 of 1 days recorded) /home/claude/github-traffic-long-term-history/report.py:147: Pandas4Warning: DatetimeIndex.dayofweek is deprecated and will be removed in a future version. Use DatetimeIndex.day_of_week instead.   g = cal.groupby(cal.index.dayofweek)[["views", "clones"]].mean() | PASS |
| T23 | Report when the only row has blank figures | Exit 0 (no crash) | exit 0;   g = cal.groupby(cal.index.dayofweek)[["views", "clones"]].mean() | PASS |
| T24 | Workflow file is valid YAML with a five-field schedule | Parses; 5 cron fields | cron '5 11 * * *' | PASS |
| T25 | Every secret the workflow uses is documented in the README | No secret missing | secrets: EMAIL_FROM, EMAIL_PASSWORD, EMAIL_TO, EMAIL_USERNAME, SMTP_PORT, SMTP_SERVER, TRAFFIC_TOKEN; missing: none | PASS |
| T26 | Every setting in config.json is documented in the README | No setting missing | settings: 15; missing: none | PASS |
| T27 | Every top-level file is named in the README outline | No file unlisted | files: 10; unlisted: none | PASS |
| T28 | No em dashes, email addresses or project-specific text in tracked files (other than this test file) | None found | none found | PASS |
| T29 | Real GitHub API (api.github.com) with a token that has no traffic access to the repository | Exit 1; GitHub's 403 is reported clearly; nothing written | exit 1; API request failed: 403 Client Error: Forbidden for url: https://api.github.com/repos/octocat/Hello-World/traf | PASS |

## What has not been tested

These are untested, so none of them should be assumed to work.

1. **A full run in GitHub Actions.** The schedule, the checkout of the data repository, the commit and push to it, and the report step have not run on GitHub. The workflow file has been checked only for valid YAML and a five-field schedule.
2. **The success path against real GitHub traffic data.** Test T29 reached the real GitHub API and confirmed that a refusal (403) is reported clearly. The token available for the test had no traffic access, so it could not return traffic data. The tests rely on GitHub's documented response format, and on an earlier version of the workflow that has run daily on the author's own repository.
3. **Email.** No message has been sent through any provider. The email steps use the `dawidd6/action-send-mail` action and have not been run in this version.
4. **Token creation and renewal.** The steps in the README were taken from the author's own renewal notes and have not been followed by someone new to the tool. The README tells users to tick `workflow` as well as `repo`, and it has not been checked that `workflow` is needed.
5. **Other systems and versions.** Windows and macOS, Python versions other than 3.12 and 3.13, and libraries older than pandas 2.2.3 and matplotlib 3.8.4.
6. **Long histories.** Nothing longer than 80 days of data, and nothing across a year boundary.
7. **Daylight saving.** Report times are labelled in the configured timezone. Behaviour across a daylight saving change has not been checked.
8. **GitHub behaviour over time.** The 60-day switch-off of scheduled workflows in inactive public repositories, late or skipped scheduled runs, and any change GitHub makes to the API.
9. **The one-run-at-a-time setting** in the workflow.
10. **The instructions as a whole.** No one other than the author has set the tool up from the README.

## Next step

The remaining items need a live run: a private data repository, a copy of the tool, and an access token that can read traffic on a repository the owner can push to. Results of that run should be added to this file.
