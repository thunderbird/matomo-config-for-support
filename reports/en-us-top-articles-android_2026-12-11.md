# en-US Thunderbird Android articles: views by month

This report covers all 14 en-US Thunderbird Android articles, not 20, because SUMO has only 14. The data comes from Matomo site 8, from 2026-06-15 to 2026-12-10. A view is one Matomo page hit. The 14 articles have 18,954 views, which is about 106 views per day.

![Daily views of the 14 Android articles, with spike days in red](en-us-top-articles-android_2026-12-11.png)

## Answer

No Android article has a monthly spike, and the monthly averages of the three largest articles are flat. The three largest articles, import, push email, and Gmail, have 69 percent of all views. Spikes exist only as single days or short runs. The largest run is the Thundermail article, with 5 spike days of 17 to 30 views between 2026-07-17 and 2026-07-23, against a median of 3 views per day.

## Views per day by month

| # | Article | Total | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 | 2026-12 | Change | Spikes |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Import settings and data into Thunderbird for Android (`thunderbird-android-import`) | 5,279 | 30 | 35 | 25 | 29 | 28 | 29 | 33 | -16% | 3 |
| 2 | Configure push email for Thunderbird for Android (`configure-push-email-thunderbird-android`) | 4,671 | 22 | 25 | 26 | 28 | 25 | 26 | 33 | +5% | 3 |
| 3 | Gmail and Thunderbird for Android (`gmail-thunderbird-android`) | 3,167 | 17 | 17 | 18 | 23 | 16 | 15 | 13 | -12% | 2 |
| 4 | Getting started with Thunderbird for Android (`getting-started-thunderbird-android`) | 1,517 | 8 | 8 | 8 | 8 | 9 | 9 | 9 | +4% | 0 |
| 5 | Getting Started with Thunderbird Pro (`getting-started-thunderbird-pro`) | 1,302 | 9 | 9 | 5 | 6 | 8 | 8 | 8 | -8% | 0 |
| 6 | Thundermail and Thunderbird for Android (`thundermail-and-thunderbird-android`) | 719 | 3 | 6 | 3 | 4 | 5 | 3 | 4 | -58% | 7 |
| 7 | Thunderbird for Android 8 FAQ (`thunderbird-android-8-faq`) | 567 | 4 | 4 | 2 | 1 | 5 | 3 | 4 | -35% | 6 |
| 8 | How Thunderbird for Android avoids leaking your IP address to SMTP servers (`thunderbird-smtp-ehlo`) | 519 | 4 | 2 | 2 | 3 | 5 | 3 | 3 | +33% | 8 |
| 9 | Thunderbird release notes - What's new and known issues (`thunderbird-release-notes-whats-new-and-known-issu`) | 312 | 0 | 0 | 1 | 2 | 4 | 2 | 2 | +830% | 2 |
| 10 | OpenPGP in Thunderbird for Android - How To (`openpgp-thunderbird-android-howto`) | 310 | 0 | 1 | 1 | 1 | 2 | 3 | 6 | +335% | 2 |
| 11 | New in Thunderbird for Android (`new-thunderbird-android`) | 236 | 0 | 1 | 0 | 1 | 3 | 2 | 2 | +356% | 2 |
| 12 | Thunderbird Mobile Telemetry (`thunderbird-mobile-telemetry`) | 178 | 2 | 0 | 0 | 1 | 2 | 2 | 2 | +709% | 0 |
| 13 | Stop screen brightness from dimming in Thunderbird for Android (`stop-screen-brightness-dimming-thunderbird-android`) | 111 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | +193% | 1 |
| 14 | New in Thunderbird for Android version 8 (`new-thunderbird-android-version-8`) | 66 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | n/a | 0 |

Change compares the daily average of July with the daily average of November. June and December are partial months. A spike is a day with at least 10 views that is more than three robust standard deviations above the article median and more than 1.5 times the median.

## Trends

- The import article (`thunderbird-android-import`) has 30 views per day and no trend. It has three single-day spikes of 56 to 59 views, on 2026-07-08, 2026-09-10, and 2026-11-10.
- The push email article (`configure-push-email-thunderbird-android`) has 25 views per day, and it reached 52 views on 2026-12-10, the last day of data. The Gmail article (`gmail-thunderbird-android`) has 17 views per day, with a spike of 39 views on 2026-09-16.
- The Thundermail article (`thundermail-and-thunderbird-android`) has the only multi-day surge. It had 5 spike days between 2026-07-17 and 2026-07-23, and its July average of 6 views per day is the highest month. The first spike day, 2026-07-22, follows release 21.0, but the other spike days do not. The cause is unknown.
- Six articles have almost no views before September: the release notes, OpenPGP, new in Thunderbird for Android, mobile telemetry, screen brightness, and version 8 articles. Their percent changes in the table are large because the starting values are 0 or 1 views per day, so ignore them. The cause is unknown. The articles may be new, or the Matomo tag may have been added later.
- The spike days of the small articles have 10 to 23 views and are weak evidence. The largest is 23 views for the SMTP EHLO article (`thunderbird-smtp-ehlo`) on 2026-10-26.

## Release dates

The release dates come from the GitHub releases of https://github.com/thunderbird/thunderbird-android. The test uses the 10 stable `THUNDERBIRD_*` releases from 2026-06-23 to 2026-12-01. Beta releases are not included, and the K-9 Mail releases come out on the same days. A spike day counts as release-related if it falls 0 to 2 days after a stable release. The report has 34 spike days. 10 of them (29 percent) are release-related. 17 percent of all days in the period are within 0 to 2 days after a release, so the link is stronger than for Desktop but still modest.

| Spike day | Article | Release |
| --- | --- | --- |
| 2026-07-07 | Version 8 FAQ | 20.1 on 07-06 |
| 2026-07-08 | Import | 20.1 on 07-06 |
| 2026-07-22 | Thundermail | 21.0 on 07-20 |
| 2026-08-04 | Push email | 21.1 on 08-03 |
| 2026-08-12 | Push email, version 8 FAQ | 22.0 on 08-11 |
| 2026-08-13 | Thundermail | 22.0 on 08-11 |
| 2026-09-10 | Import, screen brightness | 23.0 on 09-09 |
| 2026-09-24 | Release notes | 23.1 on 09-22 |
| 2026-10-06 | Release notes | 24.0 on 10-05 |
| 2026-11-10 | Import | 25.0 on 11-10 |

The other 24 spike days have no release in the 2 days before them. They include the Thundermail run on 2026-07-17 to 07-19, which starts before release 21.0 on 07-20, and most spikes of the SMTP EHLO article. The report does not show that releases cause spikes.

## Notes

- Matomo has data for site 8 only from 2026-06-15, so June and December are partial months.
- All 14 en-US Android articles load the Matomo tag. The Android translations do not, and some translation views are English fallback views. This report covers en-US only. See `CLAUDE.md`.
- Matomo keeps the busiest URLs in its archived reports. The script adds up daily reports, which hide fewer rows. Small articles can have days with 0 views because of a hidden row.
- To make this report again, follow the steps under "Repeat the top 20 articles report" in `CLAUDE.md`, and add `--product thunderbird-android`.
