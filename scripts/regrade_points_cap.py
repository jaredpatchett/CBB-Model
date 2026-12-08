#!/usr/bin/env python3
"""
One-off (12/8/2026, Rod's OK): regrade the props the Points cap knocked from A to B.

From 11/25 to 12/3 no Points prop could be an A ('no_a_markets': Points). The cap was removed 12/3;
graded since, the Points props it capped went 34-10 (+19.7u). Each Points prop flagged in that window
is regraded with today's rules (edge tier + matchup + line move against, A = 2+, the -150 price cap
still applies), using the matchup read the prop archive saved for its last line before tip. Plays
that come out A get final_grade 'A' and a 'regraded' note; nothing else changes (result, units, line).
"""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.analysis import play_log

WINDOW = ("2026-11-25", "2026-12-03")
NOTE = "12/8: regraded B->A (Points cap 11/25-12/2 removed)"


def main(dry=False):
    log = play_log.load()
    a = pd.read_csv("logs/prop_archive.csv", low_memory=False)
    a["k"] = a["player"].astype(str) + "|" + a["prop_market"].astype(str) + "|" + a["kickoff"].astype(str)
    a = a.sort_values("run_at")
    last = {}
    for r in a.itertuples():
        if str(r.run_at) < str(r.kickoff).replace("Z", "+00:00"):
            last[(r.k, float(r.line), r.side)] = r
    n = 0
    for p in log["plays"].values():
        if p["market"] != "prop" or p.get("prop_market") != "Points" or p.get("final_grade") != "B" or p.get("regraded"):
            continue
        first = (p.get("first") or {}).get("at", "")[:10]
        if not (WINDOW[0] <= first < WINDOW[1]) or p.get("result") not in ("W", "L", "P"):
            continue
        f = play_log._final(p)
        x = last.get((f"{p['player']}|{p['prop_market']}|{p['kickoff']}", float(p["final_line"]), p["side"]))
        if x is None or f is None:
            continue
        mu = str(x.matchup)
        m = 1 if (p["side"] == "over" and mu == "soft D") or (p["side"] == "under" and mu == "tough D") else \
            (-1 if (p["side"] == "over" and mu == "tough D") or (p["side"] == "under" and mu == "soft D") else 0)
        l0, l1 = p["first"]["line"], p["final_line"]
        mv = 0 if l0 == l1 else ((1 if l1 < l0 else -1) if p["side"] == "under" else (1 if l1 > l0 else -1))
        score = (0 if (f[3] or 0) < 20 else 1) + max(m, 0) - (1 if m < 0 else 0) + min(mv, 0)
        price = f[6] if len(f) > 6 and f[6] is not None else -110
        if score >= 2 and float(price) > -150:
            p["final_grade"], p["regraded"] = "A", NOTE
            n += 1
    print(f"regraded {n} plays B -> A")
    if not dry:
        play_log.save(log)


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
