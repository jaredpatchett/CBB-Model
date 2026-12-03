#!/usr/bin/env python3
"""
Past opening lines (spreads + totals) from The Odds API's historical endpoint,
for the backtest's vs-open test. CBBD has no openers for 2023-24, very few for
2024-25, and the vs-open sample was mostly one season (decided 12/3/2026: pull
2023-24, 2024-25 and 2025-26 so every season comes from one source).

How it works
  - Two snapshots a day (02:00 and 15:00 UTC = evening before / next morning
    ET), only on days with CBBD games that day or the next.
  - One snapshot = every game on the board, 10 credits x 2 markets x 1 region
    = 20 credits. About 300 snapshots a season, so about 6,000 credits.
  - Each snapshot is saved as soon as it comes back (data/raw/odds_hist/), so
    a rerun skips what's already saved and spends nothing twice.
  - Stops at --max-credits spent this run, or when the account would drop
    below --keep-at-least.
  - Opener for a game = its line in the first snapshot that has it (median
    across US books, so one stale book can't set it). Matched to CBBD games by
    school names and date. Written to data/raw/odds_openers_<season>.csv,
    which src/data/load.lines() uses in place of CBBD's openers.

Raw odds stay in the Actions cache (data/raw), off the public repo: The Odds
API's terms don't allow redistributing its data.
"""
import argparse
import glob
import gzip
import json
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import pandas as pd
import requests

import config

HOURS_UTC = (2, 15)
CREDITS_PER_SNAPSHOT = 20
SNAP_DIR = f"{config.DATA_RAW_DIR}/odds_hist"


def snapshot_times(season):
    """Snapshot times for days with CBBD games that day or the next."""
    g = pd.read_csv(f"{config.DATA_RAW_DIR}/games_{season}.csv", usecols=["startDate"], low_memory=False)
    # game days in US Eastern (a 9pm ET tip is the next day in UTC)
    days = set(pd.to_datetime(g["startDate"], utc=True, errors="coerce").dropna().dt.tz_convert("America/New_York").dt.date)
    out = []
    for d in sorted(days):
        prev = pd.Timestamp(d, tz="UTC")
        # evening before (02:00 UTC on day d = ~9pm ET day d-1) and morning of (15:00 UTC = 10am ET)
        out += [prev + pd.Timedelta(hours=HOURS_UTC[0]), prev + pd.Timedelta(hours=HOURS_UTC[1])]
    return sorted(set(out))


def snap_path(season, t):
    return f"{SNAP_DIR}/{season}/{t.strftime('%Y%m%dT%H%M')}.json.gz"


def fetch_snapshot(t):
    config.require_keys("ODDS_API_KEY")
    for attempt in range(4):
        try:
            r = requests.get(f"{config.ODDS_API_BASE_URL}/historical/sports/{config.ODDS_API_SPORT}/odds",
                             params={"apiKey": config.ODDS_API_KEY, "regions": "us", "markets": "spreads,totals",
                                     "oddsFormat": "american", "date": t.strftime("%Y-%m-%dT%H:%M:%SZ")}, timeout=60)
        except requests.RequestException as e:
            print(f"  [retry] {t}: {e}")
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json(), int(r.headers.get("x-requests-last") or CREDITS_PER_SNAPSHOT), r.headers.get("x-requests-remaining")
    raise RuntimeError(f"historical snapshot {t} failed 4 times")


def pull(seasons, max_credits, keep_at_least):
    spent = 0
    for season in seasons:
        times = snapshot_times(season)
        todo = [t for t in times if not os.path.exists(snap_path(season, t))]
        print(f"--- {season}: {len(times)} snapshots, {len(todo)} to pull (~{len(todo) * CREDITS_PER_SNAPSHOT:,} credits)")
        os.makedirs(f"{SNAP_DIR}/{season}", exist_ok=True)
        for i, t in enumerate(todo):
            if spent + CREDITS_PER_SNAPSHOT > max_credits:
                print(f"  stop: credit cap reached ({spent:,} spent this run). Rerun to continue.")
                return spent, False
            data, cost, remaining = fetch_snapshot(t)
            spent += cost
            with gzip.open(snap_path(season, t), "wt") as f:
                json.dump(data, f)
            if i % 25 == 0:
                print(f"  {t:%Y-%m-%d %H:%M} games {len(data.get('data') or [])}  spent {spent:,}  remaining {remaining}")
            if remaining is not None and int(float(remaining)) < keep_at_least:
                print(f"  stop: account down to {remaining} credits (keeping at least {keep_at_least:,})")
                return spent, False
            time.sleep(0.25)
    return spent, True


def _median(vals):
    vals = [v for v in vals if v is not None]
    return float(pd.Series(vals).median()) if vals else None


def lines_in(game):
    """Median home spread and total across US books in one snapshot."""
    sp, tot = [], []
    for b in game.get("bookmakers") or []:
        for m in b.get("markets") or []:
            for o in m.get("outcomes") or []:
                if m["key"] == "spreads" and o.get("name") == game.get("home_team"):
                    sp.append(o.get("point"))
                elif m["key"] == "totals" and o.get("name") == "Over":
                    tot.append(o.get("point"))
    return _median(sp), _median(tot), len(game.get("bookmakers") or [])


EXPAND = {"csu": "cal state", "liu": "long island university", "tenn": "tennessee", "se": "southeast",
          "miss": "mississippi", "univ": "university", "u": "university", "intl": "international"}


def _fuzzy(odds_name, school):
    """How well an Odds API name ("Miss Valley St Delta Devils") fits a CBBD
    school ("Mississippi Valley State"): share of the school's words found at
    the front of the Odds API name, allowing abbreviations (St, Univ, Miss)."""
    from export_dashboard_data import norm_name
    def words(x):
        out = []
        for w in norm_name(str(x).replace("-", " ").replace("(", " ").replace(")", " ")).split():
            out += EXPAND.get(w, w).split()
        return out
    o, sw = words(odds_name), words(school)
    if not sw:
        return 0.0
    hit = 0
    for w in sw:
        if any(x == w or (len(x) >= 2 and (w.startswith(x) or x.startswith(w))) for x in o[:len(sw) + 2]):
            hit += 1
    return hit / len(sw)


def match_game(g, start, home, away, home_cbbd, away_cbbd):
    """CBBD game id for an Odds API game: (id, flipped, how). Tries exact
    names both ways round; then one exact team plus the only game it has that
    day; then the best fuzzy fit for both teams among that day's games."""
    near = g[(g._start - start).abs() < pd.Timedelta(hours=18)]
    if near.empty:
        return None, False, "none"
    for hc, ac, f in ((home_cbbd, away_cbbd, False), (away_cbbd, home_cbbd, True)):
        m = near[(near.homeTeam == hc) & (near.awayTeam == ac)]
        if hc and ac and len(m):
            return int(m.iloc[0]["id"]), f, "exact"
    for team, odds_side in ((home_cbbd, "home"), (away_cbbd, "away")):
        if not team:
            continue
        m = near[(near.homeTeam == team) | (near.awayTeam == team)]
        if len(m) == 1:
            row = m.iloc[0]
            other_odds = away if odds_side == "home" else home
            other_cbbd = row.awayTeam if row.homeTeam == team else row.homeTeam
            if _fuzzy(other_odds, other_cbbd) >= 0.5:      # the other name has to fit too
                f = (row.homeTeam == team) != (odds_side == "home")
                return int(row["id"]), f, "one_team"
    best, score = None, 0.0
    for row in near.itertuples():
        for f, (hc, ac) in ((False, (row.homeTeam, row.awayTeam)), (True, (row.awayTeam, row.homeTeam))):
            sc = min(_fuzzy(home, hc), _fuzzy(away, ac))
            if sc > score:
                best, score = (int(row.id), f), sc
    if best and score >= 0.67:
        return best[0], best[1], "fuzzy"
    return None, False, "none"


def build_openers(season):
    from export_dashboard_data import matcher        # same Odds API -> CBBD name matching as the live run
    files = sorted(glob.glob(f"{SNAP_DIR}/{season}/*.json.gz"))
    if not files:
        return None
    first = {}                                       # odds game id -> opener info
    for fp in files:
        with gzip.open(fp, "rt") as f:
            snap = json.load(f)
        ts = snap.get("timestamp")
        for gm in snap.get("data") or []:
            if pd.to_datetime(gm["commence_time"], utc=True) <= pd.to_datetime(ts, utc=True):
                continue                                 # already started: not an opener
            sp, tot, nb = lines_in(gm)
            cur = first.setdefault(gm["id"], {"odds_id": gm["id"], "commence_time": gm["commence_time"],
                                              "home": gm["home_team"], "away": gm["away_team"]})
            if sp is not None and "spread_open" not in cur:
                cur.update(spread_open=sp, spread_open_at=ts, spread_books=nb)
            if tot is not None and "total_open" not in cur:
                cur.update(total_open=tot, total_open_at=ts, total_books=nb)
    op = pd.DataFrame(first.values())
    if op.empty:
        return op
    g = pd.read_csv(f"{config.DATA_RAW_DIR}/games_{season}.csv", low_memory=False)
    g["_start"] = pd.to_datetime(g["startDate"], utc=True, errors="coerce")
    match = matcher(pd.concat([g.homeTeam, g.awayTeam]).unique())
    op["home_cbbd"], op["away_cbbd"] = op.home.map(match), op.away.map(match)
    op["start_ts"] = pd.to_datetime(op.commence_time, utc=True)
    ids, flipped, how = [], [], []
    for r in op.itertuples():
        gid, f, h = match_game(g, r.start_ts, r.home, r.away, r.home_cbbd, r.away_cbbd)
        ids.append(gid); flipped.append(f); how.append(h)
    op["match"] = how
    op["id"], op["flipped"] = ids, flipped
    # spreads are the Odds API home team's; flip the sign when CBBD lists the other team at home
    if "spread_open" in op:
        op.loc[op.flipped, "spread_open"] = -op.loc[op.flipped, "spread_open"]
    op["season"] = season
    out = op.dropna(subset=["id"]).drop(columns=["start_ts"])
    out["id"] = out["id"].astype(int)
    out = out.drop_duplicates("id")
    out.to_csv(f"{config.DATA_RAW_DIR}/odds_openers_{season}.csv", index=False)
    return {"season": season, "odds_games": len(op), "matched": len(out),
            "unmatched": int(op["id"].isna().sum()), "with_spread": int(out.get("spread_open", pd.Series()).notna().sum()),
            "with_total": int(out.get("total_open", pd.Series()).notna().sum()),
            "cbbd_games": len(g), "snapshots": len(files),
            "match_types": op["match"].value_counts().to_dict(),
            "unmatched_examples": op[op["id"].isna()][["away", "home", "commence_time"]].head(25).values.tolist()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", type=int, nargs="+", required=True)
    ap.add_argument("--max-credits", type=int, default=20000)
    ap.add_argument("--keep-at-least", type=int, default=50000)
    ap.add_argument("--build-only", action="store_true", help="skip the API; rebuild openers from saved snapshots")
    a = ap.parse_args()
    spent, done = (0, True) if a.build_only else pull(a.seasons, a.max_credits, a.keep_at_least)
    summary = {"generated_at": pd.Timestamp.now(tz="UTC").isoformat(), "credits_spent_this_run": spent,
               "all_snapshots_pulled": done, "seasons": [build_openers(s) for s in a.seasons]}
    print(json.dumps(summary, indent=1, default=str))
    os.makedirs("logs", exist_ok=True)
    json.dump(summary, open("logs/openers_summary.json", "w"), indent=1, default=str)
