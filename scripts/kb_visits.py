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
  in_report        "no" if Matomo has no row for the article. Matomo keeps only the
                   busiest URLs in an archived report and puts the rest in an
                   "Others" row, so "no" means "unknown", not "zero".

The script also saves the full Matomo response for each period, with every
column and every page of the site, in DIR/<today>/<period>.json.gz (default
DIR: raw). manifest.json in the same folder records the requests, the article
index, and the size of the "Others" row. Future reports can use these files
without new API calls.
"""
import argparse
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

    for name, period, date, start, end in periods(dt.date.fromisoformat(a.today)):
        if date is None:
            date = f"{start.isoformat()},{end.isoformat()}"
        request = {"method": "Actions.getPageUrls", "period": period, "date": date, "flat": 1, "filter_limit": -1}
        rows = rows_of(api(token, **request))
        raw_path = raw / f"{name}.json.gz"
        with gzip.open(raw_path, "wt", encoding="utf-8") as f:
            json.dump(rows, f)
        others = sum(int(r.get("nb_visits", 0)) for r in rows if r.get("is_summary"))
        visits = {s: 0 for s in articles}
        main = {s: 0 for s in articles}
        views = {s: 0 for s in articles}
        seen = set()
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
                w.writerow([
                    i, articles[s], f"{SUMO}/{a.locale}/kb/{s}", a.locale,
                    visits[s], main[s], views[s], "yes" if s in seen else "no",
                ])
        missing = len(articles) - len(seen)
        print(f"{path}: {len(seen)} of {len(articles)} articles in the report, {sum(visits.values())} visits")
        manifest["periods"].append({
            "name": name, "start": start.isoformat(), "end": end.isoformat(), "request": request,
            "raw": raw_path.name, "rows": len(rows), "others_visits": others, "csv": path.name,
            "articles_in_report": len(seen),
        })
        if others:
            print(f"  warning: Matomo put {others} visits in an 'Others' row; {missing} articles have no row", file=sys.stderr)

    (raw / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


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
