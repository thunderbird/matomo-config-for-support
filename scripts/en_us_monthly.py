# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Monthly and daily en-US Thunderbird Desktop KB views, with spike detection.

Usage: uv run scripts/en_us_monthly.py INDEX_JSON OUT_DIR [--today YYYY-MM-DD]

First bring raw/daily up to date, for example with scripts/kb_visits.py.
The script reads every file in raw/daily and skips empty days.
It writes en-us-monthly-views_<today>.png, en-us-monthly-table_<today>.md,
and en_us_daily_<today>.json to OUT_DIR, and prints the spike days.
"""
import argparse
import collections, datetime as dt, gzip, json, pathlib, re, statistics, sys, urllib.parse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("index"); ap.add_argument("out")
ap.add_argument("--today", default=dt.date.today().isoformat())
args = ap.parse_args()
repo = pathlib.Path(__file__).resolve().parent.parent
idx = pathlib.Path(args.index); out = pathlib.Path(args.out); out.mkdir(exist_ok=True, parents=True)
stamp = args.today
titles = {a["slug"]: a["title"] for a in json.loads(idx.read_text())["articles"] if "thunderbird" in a.get("products", [])}
pat = re.compile(r"/en-US/kb/([^/]+)/?")
daily = {}; per_day_art = {}
for f in sorted((repo / "raw/daily").glob("*.json.gz")):
    day = dt.date.fromisoformat(f.name[:10])
    rows = json.load(gzip.open(f, "rt"))
    if not rows: continue
    art = collections.Counter()
    for r in rows:
        m = pat.fullmatch(urllib.parse.urlsplit(r.get("label", "")).path)
        if m:
            s = urllib.parse.unquote(m.group(1))
            if s in titles: art[s] += int(r.get("nb_hits", 0))
    daily[day] = sum(art.values()); per_day_art[day] = art
days = sorted(daily)
months = collections.OrderedDict()
for d in days: months.setdefault(d.strftime("%Y-%m"), []).append(d)
med = statistics.median(daily.values())
mad = statistics.median(abs(v - med) for v in daily.values())
spikes = [(d, daily[d]) for d in days if daily[d] > med + 3 * 1.4826 * mad]
json.dump({"daily": {d.isoformat(): v for d, v in daily.items()},
           "spikes": [[d.isoformat(), v, per_day_art[d].most_common(3)] for d, v in spikes],
           "median": med}, open(out / f"en_us_daily_{stamp}.json", "w"))
fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 8), constrained_layout=True)
mk = list(months); mv = [sum(daily[d] for d in months[m]) for m in mk]
mavg = [mv[i] / len(months[m]) for i, m in enumerate(mk)]
a1.bar(mk, mavg, color="#0a84ff")
for i, m in enumerate(mk): a1.text(i, mavg[i], f"{mavg[i]:,.0f}", ha="center", va="bottom", fontsize=9)
a1.set_title("en-US Thunderbird Desktop KB: average views per day, by month"); a1.set_ylabel("views per day")
a2.plot(days, [daily[d] for d in days], color="#0a84ff", lw=1)
a2.axhline(med, color="gray", ls="--", lw=1, label=f"median {med:,.0f}")
a2.scatter([d for d, _ in spikes], [v for _, v in spikes], color="#d70022", zorder=3, label="spike")
a2.set_title("Daily views"); a2.set_ylabel("views"); a2.legend()
fig.savefig(out / f"en-us-monthly-views_{stamp}.png", dpi=130)
for m in mk:
    ds = months[m]; print(m, len(ds), sum(daily[d] for d in ds), round(sum(daily[d] for d in ds) / len(ds)), max(ds, key=daily.get), max(daily[d] for d in ds))
print("median", med, "spikes", len(spikes))
for d, v in spikes: print(d, v, per_day_art[d].most_common(3))

rows = ["| Month | Days with data | Views | Views per day |", "| --- | ---: | ---: | ---: |"]
for m, v in zip(mk, mv):
    rows.append(f"| {m} | {len(months[m])} | {v:,} | {v // len(months[m]):,} |")
(out / f"en-us-monthly-table_{stamp}.md").write_text("\n".join(rows) + "\n")
