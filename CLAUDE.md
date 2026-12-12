# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) for work on the code in this repository.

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
- For en-US, use the sumo-linter index. For other locales, `article-lists/<locale>.json` holds the public Thunderbird articles. To make a new list, run `node scrape.mjs --base https://support.mozilla.org --products thunderbird --locale XX --list-only --profile /tmp/anon-profile` in `sumo-linter/tools/scrape`. It needs no login and no source scrape. The Android lists in `article-lists/android/<locale>.json` use `--products thunderbird-android` in the same way. A locale without translated Android articles has no file. For en-US, the file comes from the sumo-linter index.
- Do not call the SUMO API with `curl`. A Fastly client challenge blocks it. Use the sumo-linter scraper, which runs in a real browser.
- Matomo has data for site 8 only from 2026-06-15. Until 2027-06-15, a "last year" report contains less than one year of data.
- Matomo page URLs that are not in the index (old or renamed slugs) are not in the CSV files.
- Matomo keeps only the busiest URLs in an archived report and puts the rest in an "Others" row. For this reason, the script adds up daily reports, which have fewer hidden rows. It keeps them in `raw/daily/` (about 0.5 MB to 2.2 MB per day) and downloads only the days that are missing. An article with `in_report` set to `no` has an unknown visit count, not zero.
- Italian (`it`) KB pages have almost no visits in Matomo (111 since October), but other Italian pages have 36,060. On 2026-12-11 a browser check showed that the Italian Thunderbird article does not load the Matomo tag. The en-US and de articles load it. Until the SUMO team fixes this, the Italian numbers are too low. Issue #6 tracks the follow-up.
- Other locales have the same problem. On 2026-12-11 a browser check with Playwright looked at one Thunderbird article in each locale. After 8 seconds, the page had no Matomo script, no `_paq` or `Matomo` global, and no request to `thunderbird.innocraft.cloud`. Four of the locales are `ru`, `sk`, `el`, and `pt-PT`. The other seven are `fi`, `dsb`, `hsb`, `sl`, `pt-BR`, `zh-CN`, and `ca`. The visit counts for these locales, and for `it`, are too low. Some of them (`ca`, `zh-CN`, `pt-BR`) still have a few hundred visits, so the tag loads on some pages. The check covered one article for each locale. Issue #6 tracks this.
- The tag is missing on many single translated articles, also in the large locales (fr, nl, ja, de, pl, es). A sample of 63 zero-view pages on 2026-12-12 had no tag. Every article with many views had it. All 14 en-US Android articles and 181 of 184 en-US Desktop articles load the tag. All Matomo counts for translations are therefore too low.
- The likely cause is in the SUMO source (`mozilla/kitsune`). The tag check reads `document.products.all()`, which is empty for many translation documents. This includes documents from SUMO's AI translation (SuMo Bot), which creates them with the English slug and no products. The page uses `get_products()`, which inherits the products from the English parent. The cause is not proven, and no fix was tested. Issue #6 has the details and the proposed fix.
- Many translation views in Matomo are views of the English article. SUMO shows the English article at `/<locale>/kb/<slug>` while no translation exists, and this page has the tag. The views stop about 7 days after SuMo Bot creates the translation. Locale counts, and the Android counts in particular, can therefore decline without a change in real traffic.
- Ad hoc segments (filters that you send with an API call) return 0 on this Matomo instance, because it does not process them.

## Repeat the monthly views report

To repeat the en-US monthly views report, first download the missing days. Run `uv run scripts/kb_visits.py ../sumo-linter/corpus/index.public.json csv --locale en-US --today <date>`. Then run `uv run scripts/en_us_monthly.py ../sumo-linter/corpus/index.public.json reports --today <date>`. The second command writes `en-us-monthly-views_<date>.png`, `en-us-monthly-table_<date>.md`, and a JSON file with the daily views, and it prints the spike days. Copy the table and the spike days into a new `reports/en-us-monthly-views_<date>.md`, using the 2026-12-11 report as the model. Update the sumo-linter index first, so that new articles are counted.

## Repeat the top 20 articles report

To repeat the report on the top 20 en-US articles, update `raw/daily` as in the monthly views report. Then run `uv run scripts/en_us_top_articles.py ../sumo-linter/corpus/index.public.json reports --today <date> --top 20`. The script writes `en-us-top-articles_<date>.png`, `en-us-top-articles-table_<date>.md`, and a JSON file with the daily views per article, and it prints the spike days. Copy the table and the spikes into a new `reports/en-us-top-articles_<date>.md`, using the 2026-12-11 report as the model. The Desktop graph draws release dates from Mozilla product details, and `--no-releases` turns this off. For the Android report, add `--product thunderbird-android`, which draws the stable `THUNDERBIRD_*` releases from the GitHub API of thunderbird-android. SUMO has only 14 en-US Android articles, so the report covers all 14.

## Project rules

- License: Mozilla Public License 2.0 (`LICENSE`).
- `README.md` states that participants must agree to and follow the [Mozilla Community Participation Guidelines](https://www.mozilla.org/about/governance/policies/participation/).
