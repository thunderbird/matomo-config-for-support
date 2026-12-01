# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write CSV files of SUMO KB articles ordered by Matomo visits.

Usage: uv run scripts/kb_visits.py ARTICLE_INDEX OUTDIR [--locale en-US] [--today YYYY-MM-DD]

ARTICLE_INDEX is a sumo-linter index JSON file (for example
sumo-linter/corpus/index.public.json). Only articles whose products include
"thunderbird" (Thunderbird Desktop) are kept. The Matomo token is read from
~/.matomo_token and sent in the POST body, never in the URL.
"""
import argparse
import csv
import datetime as dt
import json
import pathlib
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
    path = urllib.parse.urlsplit(label).path
    prefix = f"/{locale}/kb/"
    if not path.startswith(prefix):
        return None
    return urllib.parse.unquote(path[len(prefix):].strip("/").split("/")[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index")
    ap.add_argument("outdir")
    ap.add_argument("--locale", default="en-US")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    a = ap.parse_args()

    token = (pathlib.Path.home() / ".matomo_token").read_text().strip()
    index = json.loads(pathlib.Path(a.index).read_text())
    articles = {
        x["slug"]: x["title"]
        for x in index["articles"]
        if "thunderbird" in x.get("products", []) and x.get("locale", a.locale) == a.locale
    }
    out = pathlib.Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)

    for name, period, date, start, end in periods(dt.date.fromisoformat(a.today)):
        if date is None:
            date = f"{start.isoformat()},{end.isoformat()}"
        rows = api(
            token,
            method="Actions.getPageUrls",
            period=period,
            date=date,
            flat=1,
            filter_limit=-1,
            filter_pattern=f"^/{a.locale}/kb/",
            showColumns="nb_visits,nb_hits",
        )
        visits = {s: 0 for s in articles}
        views = {s: 0 for s in articles}
        for r in rows:
            s = slug_of(r["label"], a.locale)
            if s in visits:
                visits[s] += int(r.get("nb_visits", 0))
                views[s] += int(r.get("nb_hits", 0))
        ordered = sorted(articles, key=lambda s: (-visits[s], s))
        path = out / f"thunderbird-desktop-kb_{a.locale}_{name}_{start}_{end}.csv"
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rank", "title", "url", "locale", "visits", "pageviews"])
            for i, s in enumerate(ordered, 1):
                w.writerow([i, articles[s], f"{SUMO}/{a.locale}/kb/{s}", a.locale, visits[s], views[s]])
        print(f"{path}: {len(ordered)} articles, {sum(visits.values())} visits")


if __name__ == "__main__":
    main()
