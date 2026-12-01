# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write CSV files of SUMO KB articles ordered by Matomo visits.

Usage: uv run scripts/kb_visits.py ARTICLE_INDEX OUTDIR [--locale en-US] [--today YYYY-MM-DD] [--raw DIR]

ARTICLE_INDEX is a sumo-linter index JSON file (for example
sumo-linter/corpus/index.public.json). Only articles whose products include
"thunderbird" (Thunderbird Desktop) are kept. The Matomo token is read from
~/.matomo_token and sent in the POST body, never in the URL.

Columns:
  visits           Sum of visits over all URL rows of the article (the plain URL
                   and URLs with query strings). One visit that opens two of these
                   URLs counts twice, so this is an upper bound.
  visits_main_url  Visits of the URL without a query string. This is a lower bound.
  pageviews        Sum of pageviews over all URL rows. Pageviews do not double count.
  in_report        "no" if the article has no visits and Matomo put some rows in an
                   "Others" row on at least one day. Then the count is unknown,
                   not zero. Daily reports normally have no "Others" row.

The script adds up daily reports, because Matomo puts low-traffic URLs of
monthly and range reports in an "Others" row. It saves each full daily report,
with every column and every page of the site, in DIR/daily/<date>.json.gz
(default DIR: raw), and reuses the files that exist. DIR/<today>/manifest-<locale>.json
records the requests, the article index, and the size of any "Others" row.
Future reports can use these files without new API calls.
"""
import argparse
import concurrent.futures
import csv
import gzip
import subprocess
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

MATOMO = "https://thunderbird.innocraft.cloud/index.php"
SITE = 8
SUMO = "https://support.mozilla.org"


def api(token, **params):
    body = urllib.parse.urlencode(
        {"module": "API", "format": "json", "idSite": SITE, "token_auth": token, **params}
    ).encode()
    with urllib.request.urlopen(urllib.request.Request(MATOMO, data=body), timeout=600) as r:
        data = json.load(r)
    if isinstance(data, dict) and data.get("result") == "error":
        raise SystemExit(f"Matomo error: {data.get('message')}")
    return data


def rows_of(data):
    if not isinstance(data, list) or not all(isinstance(r, dict) and "label" in r for r in data):
        raise SystemExit(f"Unexpected Matomo response: {str(data)[:200]}")
    return data


def periods(today):
    yesterday = today - dt.timedelta(days=1)
    first_this_month = today.replace(day=1)
    last_month_end = first_this_month - dt.timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)
    return [
        ("last-month", "month", last_month_start.isoformat(), last_month_start, last_month_end),
        ("last-90-days", "range", None, yesterday - dt.timedelta(days=89), yesterday),
        ("last-year", "range", None, yesterday - dt.timedelta(days=364), yesterday),
    ]


def slug_of(label, locale):
    """Return (slug, is_main_url) for an article URL, or None.

    Only /<locale>/kb/<slug> with an optional trailing slash counts. Subpages
    such as /history or /edit are not article views.
    """
    parts = urllib.parse.urlsplit(label)
    m = re.fullmatch(rf"/{re.escape(locale)}/kb/([^/]+)/?", parts.path)
    if not m:
        return None
    return urllib.parse.unquote(m.group(1)), not parts.query


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index")
    ap.add_argument("outdir")
    ap.add_argument("--locale", default="en-US")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--raw", default="raw")
    a = ap.parse_args()

    token = (pathlib.Path.home() / ".matomo_token").read_text(encoding="utf-8").strip()
    index = json.loads(pathlib.Path(a.index).read_text(encoding="utf-8"))
    articles = {
        x["slug"]: x["title"]
        for x in index["articles"]
        if "thunderbird" in x.get("products", []) and x.get("locale", "en-US") == a.locale
    }
    if not articles:
        raise SystemExit(f"{a.index} has no Thunderbird Desktop articles for locale {a.locale}")
    out = pathlib.Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    raw = pathlib.Path(a.raw) / a.today
    raw.mkdir(parents=True, exist_ok=True)
    manifest = {
        "matomo": MATOMO,
        "idSite": SITE,
        "today": a.today,
        "locale": a.locale,
        "article_index": {"path": a.index, "git_commit": git_commit(a.index), "articles": len(articles)},
        "periods": [],
    }

    plan = periods(dt.date.fromisoformat(a.today))
    first = min(p[3] for p in plan)
    last = max(p[4] for p in plan)
    days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
    daily_dir = pathlib.Path(a.raw) / "daily"
    daily_dir.mkdir(parents=True, exist_ok=True)
    fetch_days(token, days, daily_dir)

    for name, _period, _date, start, end in plan:
        visits = {s: 0 for s in articles}
        main = {s: 0 for s in articles}
        views = {s: 0 for s in articles}
        seen = set()
        others = 0
        others_days = 0
        n_days = (end - start).days + 1
        for day in (start + dt.timedelta(days=i) for i in range(n_days)):
            rows = load_day(daily_dir, day)
            day_others = sum(int(r.get("nb_visits", 0)) for r in rows if r.get("is_summary"))
            others += day_others
            others_days += bool(day_others)
            for r in rows:
                hit = slug_of(r["label"], a.locale)
                if not hit or hit[0] not in visits:
                    continue
                s, is_main = hit
                seen.add(s)
                visits[s] += int(r.get("nb_visits", 0))
                views[s] += int(r.get("nb_hits", 0))
                if is_main:
                    main[s] += int(r.get("nb_visits", 0))
        ordered = sorted(articles, key=lambda s: (-visits[s], s))
        path = out / f"thunderbird-desktop-kb_{a.locale}_{name}_{start}_{end}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["rank", "title", "url", "locale", "visits", "visits_main_url", "pageviews", "in_report"])
            for i, s in enumerate(ordered, 1):
                # Without an "Others" row on any day, no row means zero visits.
                known = s in seen or others_days == 0
                w.writerow([
                    i, articles[s], f"{SUMO}/{a.locale}/kb/{s}", a.locale,
                    visits[s], main[s], views[s], "yes" if known else "no",
                ])
        print(f"{path}: {len(seen)} of {len(articles)} articles have visits, {sum(visits.values())} visits")
        manifest["periods"].append({
            "name": name, "start": start.isoformat(), "end": end.isoformat(),
            "request": {"method": "Actions.getPageUrls", "period": "day", "flat": 1, "filter_limit": -1},
            "raw": f"daily/{start}..{end}", "others_visits": others, "others_days": others_days,
            "csv": path.name, "articles_with_visits": len(seen),
        })
        if others:
            print(f"  warning: on {others_days} days, Matomo put {others} visits in an 'Others' row", file=sys.stderr)

    (raw / f"manifest-{a.locale}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def day_path(daily_dir, day):
    return daily_dir / f"{day.isoformat()}.json.gz"


def fetch_days(token, days, daily_dir, workers=3):
    """Download the daily page reports that are not in the cache yet.

    A day that has ended does not change in Matomo, so each day is downloaded
    once and reused by every later run and locale.
    """
    todo = [d for d in days if not day_path(daily_dir, d).exists()]
    if not todo:
        return
    print(f"downloading {len(todo)} daily reports", file=sys.stderr)

    def one(day):
        rows = rows_of(api(token, method="Actions.getPageUrls", period="day",
                           date=day.isoformat(), flat=1, filter_limit=-1))
        tmp = day_path(daily_dir, day).with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(rows, f)
        tmp.rename(day_path(daily_dir, day))
        return day

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for n, _ in enumerate(pool.map(one, todo), 1):
            if n % 25 == 0:
                print(f"  {n} of {len(todo)}", file=sys.stderr)


def load_day(daily_dir, day):
    with gzip.open(day_path(daily_dir, day), "rt", encoding="utf-8") as f:
        return rows_of(json.load(f))


def git_commit(path):
    """Commit of the repository that holds the article index, if any."""
    try:
        return subprocess.run(
            ["git", "-C", str(pathlib.Path(path).resolve().parent), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


if __name__ == "__main__":
    main()
