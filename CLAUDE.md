# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

This repository makes CSV reports of SUMO Knowledge Base (KB) visits for Thunderbird Desktop. The visit data comes from Matomo site 8 ("SUMO") at https://thunderbird.innocraft.cloud. Issue #1 describes the full set of reports.

## Commands

To make the CSV files for one locale, run this command:

```sh
uv run scripts/kb_visits.py ../sumo-linter/corpus/index.public.json csv --locale en-US --today 2026-12-01
```

The script writes one file for each period: the last month, the last 90 days, and the last year. If you do not give `--today`, the script uses the current date.

To combine the CSV files into one Excel workbook with one tab for each locale, run `uv run scripts/make_workbook.py csv reports/thunderbird-desktop-kb-visits_<today>.xlsx`. To open it in Google Sheets, use File, then Import, then Upload.

The script also saves the full Matomo responses in `raw/<today>/`, which git ignores. To publish them, attach them to a release with the tag `data-<today>`, for example https://github.com/thunderbird/matomo-config-for-support/releases/tag/data-2026-12-01.

## How the data fits together

- The Matomo token is in `~/.matomo_token`. The script sends it in the POST body. Never put the token in a URL, a file in this repository, or the chat.
- Matomo does not know which product an article belongs to. The list of Thunderbird Desktop articles comes from the sumo-linter repository (`corpus/index.public.json`). The script keeps articles whose `products` include `thunderbird`.
- The sumo-linter index has only en-US. Other locales need sumo-linter issue #64. Snapshot updates are sumo-linter issue #65.
- Do not call the SUMO API with `curl`. A Fastly client challenge blocks it. Use the sumo-linter scraper, which runs in a real browser.
- Matomo has data for site 8 only from 2026-05-29. Until 2027-05-29, a "last year" report contains less than one year of data.
- Matomo page URLs that are not in the index (old or renamed slugs) are not in the CSV files.
- Matomo keeps only the busiest URLs in an archived report and puts the rest in an "Others" row. An article with `in_report` set to `no` has an unknown visit count, not zero.
- Ad hoc segments (filters that you send with an API call) return 0 on this Matomo instance, because it does not process them.

## Project rules

- License: Mozilla Public License 2.0 (`LICENSE`).
- `README.md` states that participants must agree to and follow the [Mozilla Community Participation Guidelines](https://www.mozilla.org/about/governance/policies/participation/).
