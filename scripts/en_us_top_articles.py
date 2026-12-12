# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Monthly and daily views of the top N en-US Thunderbird Desktop articles, with spike detection.

Usage: uv run scripts/en_us_top_articles.py INDEX_JSON OUT_DIR [--today YYYY-MM-DD] [--top 20] [--product thunderbird|thunderbird-android]

First bring raw/daily up to date, for example with scripts/kb_visits.py.
For --product thunderbird-android the file names contain "android" after "en-us-top-articles".
The script writes en-us-top-articles[-android]_<today>.png, en-us-top-articles[-android]-table_<today>.md,
and en_us_top_articles[_android]_<today>.json to OUT_DIR, and prints the spike days per article.
"""
import argparse, urllib.request, collections, datetime as dt, gzip, json, pathlib, re, statistics, urllib.parse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("index"); ap.add_argument("out")
ap.add_argument("--today", default=dt.date.today().isoformat())
ap.add_argument("--top", type=int, default=20)
ap.add_argument("--no-releases", action="store_true", help="do not draw Desktop release dates")
ap.add_argument("--product", default="thunderbird", choices=["thunderbird", "thunderbird-android"])
args = ap.parse_args()
repo = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(args.out); out.mkdir(exist_ok=True, parents=True); stamp = args.today
sfx = "-android" if args.product == "thunderbird-android" else ""; usfx = sfx.replace("-", "_")
plat = "Android" if sfx else "Desktop"
titles = {a["slug"]: a["title"] for a in json.loads(pathlib.Path(args.index).read_text())["articles"] if args.product in a.get("products", [])}
pat = re.compile(r"/en-US/kb/([^/]+)/?")
daily = collections.defaultdict(dict)  # slug -> day -> hits
alldays = []
for f in sorted((repo / "raw/daily").glob("*.json.gz")):
    day = dt.date.fromisoformat(f.name[:10])
    rows = json.load(gzip.open(f, "rt"))
    if not rows: continue
    alldays.append(day); c = collections.Counter()
    for r in rows:
        m = pat.fullmatch(urllib.parse.urlsplit(r.get("label", "")).path)
        if m and urllib.parse.unquote(m.group(1)) in titles: c[urllib.parse.unquote(m.group(1))] += int(r.get("nb_hits", 0))
    for s, n in c.items(): daily[s][day] = n
total = {s: sum(d.values()) for s, d in daily.items()}
top = sorted(total, key=total.get, reverse=True)[: args.top]
months = collections.OrderedDict()
for d in alldays: months.setdefault(d.strftime("%Y-%m"), []).append(d)
mk = list(months)
res = {}
for s in top:
    series = [daily[s].get(d, 0) for d in alldays]
    med = statistics.median(series); mad = statistics.median(abs(v - med) for v in series)
    thr = med + 3 * 1.4826 * max(mad, 1)
    spikes = [(d.isoformat(), daily[s].get(d, 0)) for d in alldays if daily[s].get(d, 0) > thr and daily[s].get(d, 0) > max(1.5 * med, 10)]
    mpd = {m: sum(daily[s].get(d, 0) for d in months[m]) / len(months[m]) for m in mk}
    res[s] = {"title": titles[s], "total": total[s], "median": med, "per_day": mpd, "spikes": spikes}
json.dump({"alldays": [d.isoformat() for d in alldays], "articles": res}, open(out / f"en_us_top_articles{usfx}_{stamp}.json", "w"))
# Release dates. Desktop: Mozilla product details. Android: stable THUNDERBIRD_* releases on GitHub.
releases = {"major": [], "stability": []}
lo, hi = alldays[0].isoformat(), alldays[-1].isoformat()
if args.product == "thunderbird-android" and not args.no_releases:
    try:
        for page in range(1, 6):
            url = f"https://api.github.com/repos/thunderbird/thunderbird-android/releases?per_page=100&page={page}"
            batch = json.load(urllib.request.urlopen(url, timeout=30))
            for r in batch:
                day = r["published_at"][:10]
                if lo <= day <= hi and not r["prerelease"] and not r["draft"] and r["tag_name"].startswith("THUNDERBIRD_"):
                    releases["major"].append(dt.date.fromisoformat(day))
            if not batch or batch[-1]["published_at"][:10] < lo: break
        releases["major"].sort()
    except Exception as e:
        print("no Android release dates:", e)
if args.product == "thunderbird" and not args.no_releases:
    for kind in releases:
        try:
            url = f"https://product-details.mozilla.org/1.0/thunderbird_history_{kind}_releases.json"
            data = json.load(urllib.request.urlopen(url, timeout=30))
            releases[kind] = sorted(dt.date.fromisoformat(v) for v in data.values() if alldays[0].isoformat() <= v <= alldays[-1].isoformat())
        except Exception as e:
            print("no", kind, "release dates:", e)
# graph: small multiples of daily views with spikes
n = len(top); cols = 4; rws = -(-n // cols)
fig, axes = plt.subplots(rws, cols, figsize=(16, 2.6 * rws), constrained_layout=True, sharex=True)
for ax, s in zip(axes.flat, top):
    ax.plot(alldays, [daily[s].get(d, 0) for d in alldays], color="#0a84ff", lw=0.8)
    for d in releases["stability"]: ax.axvline(d, color="#9a9a9a", lw=0.5, alpha=0.5, zorder=0)
    for d in releases["major"]: ax.axvline(d, color="#ff9500", lw=0.9, alpha=0.8, zorder=0)
    sp = res[s]["spikes"]
    if sp: ax.scatter([dt.date.fromisoformat(d) for d, _ in sp], [v for _, v in sp], color="#d70022", s=12, zorder=3)
    ax.set_title(f"{top.index(s) + 1}. {titles[s][:42]}", fontsize=8); ax.tick_params(labelsize=7); ax.set_ylim(bottom=0)
for ax in list(axes.flat)[n:]: ax.axis("off")
fig.suptitle(f"en-US Thunderbird {plat} KB: daily views of the top {n} articles (red = spike" + (("; orange = stable release)" if args.product == "thunderbird-android" else "; orange = major release, gray = stability release)") if releases["major"] else ")"))
fig.savefig(out / f"en-us-top-articles{sfx}_{stamp}.png", dpi=120)
# table
head = "| # | Article | Total | " + " | ".join(mk) + " | Change | Spikes |"
rows = [head, "| ---: | --- | ---: | " + " | ".join(["---:"] * len(mk)) + " | ---: | ---: |"]
for i, s in enumerate(top, 1):
    r = res[s]; fm = mk[1:-1] if len(mk) > 2 else mk  # full months only for the change
    a, b = r["per_day"][fm[0]], r["per_day"][fm[-1]]
    ch = f"{(b - a) / a * 100:+.0f}%" if a else "n/a"
    rows.append(f"| {i} | {r['title']} (`{s}`) | {r['total']:,} | " + " | ".join(f"{r['per_day'][m]:,.0f}" for m in mk) + f" | {ch} | {len(r['spikes'])} |")
(out / f"en-us-top-articles{sfx}-table_{stamp}.md").write_text("Views per day by month. Change compares the first and last full month.\n\n" + "\n".join(rows) + "\n")
for s in top:
    if res[s]["spikes"]: print(s, "median", res[s]["median"], res[s]["spikes"])
print("top", n, f"share of all en-US {plat} views:", f"{sum(total[s] for s in top) / sum(total.values()):.1%}", "months", mk)
