# Other GitHub traffic archiving tools

GitHub keeps a repository's traffic for only 14 days. Several open-source projects archive it for longer. This page describes this tool and some of the others, so you can choose the one that suits you.

Descriptions come from each project's own page. Projects change, so check the project itself before relying on a description here. The page covers tools I found that keep GitHub traffic history over time. It is not a complete list of GitHub analytics products.

Last checked: 26 December 2026.

## Contents

- [This tool](#this-tool)
- [At a glance](#at-a-glance)
- [The other tools](#the-other-tools)
  - [github-repo-stats](#github-repo-stats-jgehrcke)
  - [github-traffic-archiver](#github-traffic-archiver-groda)
  - [repostats](#repostats-wumphlett)
  - [github-traffic-tracker](#github-traffic-tracker-djdarcy)
  - [github-traffic-dashboard](#github-traffic-dashboard-soul-traveller)
  - [metrics](#metrics-ccp-nc)
  - [GTH](#gth-betabison)
  - [ghstats](#ghstats-vladkens)
- [Where this tool differs](#where-this-tool-differs)
- [What this tool does not do](#what-this-tool-does-not-do)
- [Interpreting GitHub traffic data](#interpreting-github-traffic-data)
- [Choosing](#choosing)
- [Corrections](#corrections)

## This tool

GitHub Traffic History Reports records one day of traffic each day in GitHub Actions. It keeps the history as plain CSV files in a separate data repository, and builds a daily text summary, an HTML report and a markdown report from the whole history. It can also email the summary. It tracks one repository. It has no server, database or dashboard.

See the [README](README.md) for setup.

## At a glance

| Tool | Type | Runs as | Where the history is kept | Data recorded | Output |
|---|---|---|---|---|---|
| [This tool](README.md) | Archive and reporting | GitHub Actions | CSV files in a separate data repository | Views, clones, referrers, pages, stars, forks, watchers | Daily text summary, HTML and markdown reports, optional email |
| [github-repo-stats](https://github.com/jgehrcke/github-repo-stats) (jgehrcke) | Archive and reporting | GitHub Action | Git, on a data branch | Views, clones, referrers | HTML and PDF reports |
| [github-traffic-archiver](https://github.com/groda/github-traffic-archiver) (groda) | Archive, multiple repositories | GitHub Action | A central private repository, as CSV files | Clones, views | CSV files |
| [repostats](https://github.com/wumphlett/repostats) (wumphlett) | Archive with README charts | GitHub Action, or run locally | Your repository, in a folder you choose | Views, clones | ASCII charts in your README |
| [github-traffic-tracker](https://pypi.org/project/github-traffic-tracker/) (djdarcy) | Dashboard | GitHub Actions | A gist | Clones, views, downloads, stars, forks, referrers, popular paths | Dashboard and badges |
| [github-traffic-dashboard](https://soul-traveller.github.io/github-traffic-dashboard/) (soul-traveller) | Dashboard, multiple repositories | GitHub Actions | A `history.json` file in the dashboard repository | Clones, views, referrers | Graphs and statistics in the README |
| [metrics](https://github.com/ccp-nc/metrics) (ccp-nc) | Archive | GitHub Actions | JSON files, with a CSV summary | Views, clones, referrers, popular paths | Summary CSV |
| [GTH](https://gth.readthedocs.io/) (betaBison) | Archive, analysis and email | Python modules you run | Per-repository history logs | Traffic history, with star and fork changes | Plots and automatic emails |
| [ghstats](https://github.com/vladkens/ghstats) (vladkens) | Self-hosted dashboard | Docker app | A SQLite database | Views, clones, stars, forks, issues, pull requests | Dashboard and JSON API |

A missing item in a column does not mean the project lacks the feature. It means the project's page did not say, or I did not check.

## The other tools

### github-repo-stats (jgehrcke)

[github.com/jgehrcke/github-repo-stats](https://github.com/jgehrcke/github-repo-stats)

A GitHub Action that takes a snapshot of traffic each day and keeps the history in git. Each run analyses all the snapshots and builds a report covering the whole period. Its author describes careful data analysis, including avoiding traps in how the GitHub traffic API's data can be aggregated. Reports cover views, clones and top referrers, as HTML and PDF. Suited to people who want a thorough report from an Action with little setup. It is the closest established project to this one, and it also analyses the accumulated data.

### github-traffic-archiver (groda)

[github.com/groda/github-traffic-archiver](https://github.com/groda/github-traffic-archiver)

A GitHub Action that archives clones and views to a central private repository as CSV files. One central repository can collect from many tracked repositories. It uses a fine-grained access token. Its page does not mention referrers or popular paths. It has no dashboard in the action, and links to a separate dashboard template. Suited to people who manage several repositories and want one central archive.

### repostats (wumphlett)

[github.com/wumphlett/repostats](https://github.com/wumphlett/repostats)

Stores traffic data in your repository, in a folder you choose, and can insert ASCII charts of views and clones into a README. It can also be run locally. Suited to people who want traffic charts on a README.

### github-traffic-tracker (djdarcy)

[pypi.org/project/github-traffic-tracker](https://pypi.org/project/github-traffic-tracker/)

Collects traffic daily through GitHub Actions and keeps the history in a gist, with a dashboard and badges. It records referrers and popular paths as well as clones, views, downloads, stars and forks, and separates CI clones from other clones. Its page describes it as early alpha. Suited to people who want a dashboard on a web page.

### github-traffic-dashboard (soul-traveller)

[soul-traveller.github.io/github-traffic-dashboard](https://soul-traveller.github.io/github-traffic-dashboard/)

Collects clones, views and referrers each day for a list of repositories, and keeps the history in a `history.json` file. It builds daily, weekly, bi-weekly and cumulative graphs, and shows total and unique counts over 30 days, 90 days and the lifetime, with repeat and new visitors and clones. It lists the top 10 referrers. Its page documents its limitations. It uses a classic access token with `repo` scope. Suited to people who want graphs and statistics generated into a README for several repositories.

### metrics (ccp-nc)

[github.com/ccp-nc/metrics](https://github.com/ccp-nc/metrics)

Gathers views, clones, referrers and popular paths on a schedule in GitHub Actions. It keeps raw daily data as JSON, with a daily summary in a CSV file. Suited to people who want the raw data and a simple summary file.

### GTH (betaBison)

[gth.readthedocs.io](https://gth.readthedocs.io/)

Logs traffic history for your repositories, and can analyse it, plot it and send automatic emails with recent trends. It is split into modules for requesting, analysing, plotting and emailing, and the modules can be run independently. Its analysis checks changes in stars and forks. It overlaps with this tool in analysis and email. Suited to people who want plots and email summaries and are happy to run Python modules themselves.

### ghstats (vladkens)

[github.com/vladkens/ghstats](https://github.com/vladkens/ghstats)

A self-hosted dashboard written in Rust. It runs as a Docker image and keeps views, clones, stars, forks, issues and pull requests in a SQLite database. It has a JSON API. It needs somewhere to run continuously. Suited to people who want a full dashboard on their own server.

## Where this tool differs

Several of the tools above also analyse the accumulated data. The points below are the ones that could be confirmed from each project's page. A feature not listed for another tool may still exist.

**Data completeness and reliability**

- It records the day two days earlier, because GitHub's latest day is not settled.
- The report lists days with no record, and the daily summary warns when GitHub's data is missing or ends early. A gap is shown as a gap, not as zero traffic.
- The tests run against a local stand-in for GitHub's API. [TEST-RESULTS.md](TEST-RESULTS.md) lists every test, the defects the tests found and what was not tested. This version has been tested against that simulated API and on a live repository over several days.
- The README lists the limits of the tool's own reports, such as summed daily unique counts.

**Analysis of the history**

- Referrers are grouped into categories that you can edit, such as social, academic or search.
- The report flags spike days against a recent baseline, and lists referrers first seen in the last 30 days.
- It shows clones-per-view ratios. An unusually high ratio can indicate cloning that is out of proportion to recorded views, but the ratio cannot show whether the clones are automated, because clones and views are separate measurements.
- It shows monthly and weekly totals, with the change from the previous month.

**Delivery**

- A daily email summary and a failure alert work with any SMTP provider.
- The report is a single HTML file with no scripts or external links.
- The sample output is built from invented data.

## What this tool does not do

- It does not make badges or a dashboard.
- It tracks one repository.
- It cannot recover traffic from before its first run, because GitHub does not keep it.
- It does not identify who visited or why.

## Interpreting GitHub traffic data

GitHub traffic statistics are not the same as unique human visitors, software adoption or research impact. Views and clones are separate measurements. Unique counts are reported per day, so adding them up counts a returning visitor once for each day they return. A referrer shows where a click came from, not who clicked, and direct visits and privacy settings give no referrer. GitHub gives referrers and popular pages as top-10 lists over a 14-day window. Archiving preserves what GitHub makes available. It does not remove these limits, and a missing day should not be read as zero traffic.

## Choosing

- If you want badges or an online dashboard, look at github-traffic-tracker, github-traffic-dashboard or ghstats.
- If you manage several repositories and want one central archive, look at github-traffic-archiver or github-traffic-dashboard.
- If you want charts on your README, look at repostats.
- If you want a thorough report built from an Action with little setup, look at github-repo-stats.
- If you want plots and email summaries from modules you run yourself, look at GTH.
- If you want a plain CSV record, a daily text summary, and a report that flags spikes and gaps, this tool may suit you.

## Corrections

If you maintain one of these projects and a description is wrong or out of date, please open an issue and it will be corrected.
