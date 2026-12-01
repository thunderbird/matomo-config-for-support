# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl>=3.1"]
# ///
"""Combine the CSV files of kb_visits.py into one Excel workbook.

Usage: uv run scripts/make_workbook.py CSV_DIR OUTPUT.xlsx

The workbook has one tab for each locale. Each tab has one row for each
article and shows the three periods side by side. Rows are sorted by visits
in the last month. If CSV_DIR has more than one run for a locale and period,
the file with the latest end date is used.

To open the workbook in Google Sheets, use File > Import > Upload.
"""
import csv
import pathlib
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PERIODS = ["last-month", "last-year", "last-90-days"]
LOCALE_ORDER = ["en-US", "all", "de", "ja", "es", "fr", "it"]
NAME = re.compile(
    r"thunderbird-desktop-kb_(?P<locale>[^_]+)_(?P<period>[^_]+)_(?P<start>\d{4}-\d{2}-\d{2})_(?P<end>\d{4}-\d{2}-\d{2})\.csv"
)
METRICS = ["visits", "visits_main_url", "pageviews", "in_report"]
GREY = PatternFill("solid", fgColor="EEEEEE")
WARN = PatternFill("solid", fgColor="FFE699")


def latest_files(csv_dir):
    found = {}
    for path in sorted(pathlib.Path(csv_dir).glob("*.csv")):
        m = NAME.fullmatch(path.name)
        if not m or m["period"] not in PERIODS:
            continue
        key = (m["locale"], m["period"])
        if key not in found or m["end"] > found[key][1]:
            found[key] = (path, m["end"], m["start"])
    return found


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return {row["url"]: row for row in csv.DictReader(f)}


def locale_key(locale):
    return (LOCALE_ORDER.index(locale), "") if locale in LOCALE_ORDER else (len(LOCALE_ORDER), locale)


def add_tab(wb, locale, files):
    ws = wb.create_sheet(title=locale)
    periods = [p for p in PERIODS if (locale, p) in files]
    data = {p: read(files[(locale, p)][0]) for p in periods}
    urls = set().union(*(d.keys() for d in data.values()))

    # Row 1: period labels over their columns. Row 2: column names.
    ws.append(["", "", ""] + [x for p in periods for x in [f"{p} ({files[(locale, p)][2]} to {files[(locale, p)][1]})", "", "", ""]])
    ws.append(["rank", "title", "url"] + METRICS * len(periods))
    for i, p in enumerate(periods):
        col = 4 + i * len(METRICS)
        ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col + len(METRICS) - 1)
        for c in range(col, col + len(METRICS)):
            if i % 2 == 0:
                ws.cell(row=1, column=c).fill = GREY
                ws.cell(row=2, column=c).fill = GREY
    for c in ws[1] + ws[2]:
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center" if c.row == 1 else "left")

    first = periods[0]
    ordered = sorted(urls, key=lambda u: (-int(data[first].get(u, {}).get("visits", 0)), u))
    for rank, url in enumerate(ordered, 1):
        title = next(d[url]["title"] for d in data.values() if url in d)
        row = [rank, title, url]
        for p in periods:
            r = data[p].get(url)
            row += [int(r["visits"]), int(r["visits_main_url"]), int(r["pageviews"]), r["in_report"]] if r else ["", "", "", "no"]
        ws.append(row)
        n = ws.max_row
        ws.cell(row=n, column=3).hyperlink = url
        for i in range(len(periods)):
            c = ws.cell(row=n, column=4 + i * len(METRICS) + 3)
            if c.value == "no":
                c.fill = WARN

    ws.freeze_panes = "D3"
    ws.auto_filter.ref = f"A2:{get_column_letter(ws.max_column)}{ws.max_row}"
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 50
    ws.column_dimensions["C"].width = 60
    for c in range(4, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(c)].width = 14
    return len(ordered)


def add_notes(wb):
    ws = wb.create_sheet(title="notes")
    for line in [
        "Source: Matomo site 8 (SUMO), report Actions.getPageUrls. Articles: Thunderbird Desktop, from sumo-linter corpus/index.public.json.",
        "visits: sum of visits over all URLs of the article, with and without query strings. This is an upper bound.",
        "visits_main_url: visits to the URL without a query string. This is a lower bound.",
        "pageviews: sum of pageviews over all URLs of the article.",
        "in_report: 'no' means that Matomo has no row for the article, because it put low-traffic URLs in an 'Others' row. The visit count is unknown, not zero.",
        "Matomo has data for site 8 only from 2026-05-29, so 'last-year' contains less than one year of data.",
        "Raw data: https://github.com/thunderbird/matomo-config-for-support/releases",
    ]:
        ws.append([line])
    ws.column_dimensions["A"].width = 140


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    files = latest_files(sys.argv[1])
    if not files:
        raise SystemExit(f"No kb_visits.py CSV files in {sys.argv[1]}")
    wb = Workbook()
    wb.remove(wb.active)
    for locale in sorted({loc for loc, _ in files}, key=locale_key):
        n = add_tab(wb, locale, files)
        print(f"{locale}: {n} articles")
    add_notes(wb)
    out = pathlib.Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(out)


if __name__ == "__main__":
    main()
