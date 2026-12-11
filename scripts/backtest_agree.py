#!/usr/bin/env python3
"""
Spreads and totals: do the games where every formula agrees do best? (12/2026, Rod)

Walk-forward by season (each season predicted only from earlier seasons), the same
games, lines and -110 grading as run_backtest.py. For every game, several formulas
each predict the home margin and the total:

  Spreads (5)                                   Totals (4)
  v2   the live model (gradient boosted, v2)    v2   the live model
  base the original model (no v2 inputs)        base the original model
  eff  this season's adjusted efficiency x      eff  this season's efficiency x tempo
       tempo (+3 home court), luck-adjusted          (luck-adjusted), calibrated
  elo  CBBD's pre-game Elo, calibrated          prior last season's ratings x tempo,
  prior last season's net rating, calibrated          calibrated

"Calibrated" = a straight-line fit of the result on that formula, using earlier seasons only.
A formula agrees when it lands on the same side of the line as the live model by 1+ point.
Also: line move (open -> close) for the vs-close test, which is known at bet time there.

Writes docs/data/agree_lab.json.
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import numpy as np
import pandas as pd

import config
from src.data import load
from run_backtest import walk

MIN_GAP = 1.0     # a formula must clear the line by this much (points) to count as agreeing
OUT = f"{config.DOCS_DATA_DIR}/agree_lab.json"


def calibrated(g, te_index, x_col, y_col, s, extra=None):
    """Straight-line fit y ~ x (+ extra) on seasons before s, applied to the test rows."""
    cols = [x_col] + (extra or [])
    tr = g[(g.season < s)].dropna(subset=cols + [y_col])
    if len(tr) < 300:
        return pd.Series(np.nan, index=te_index)
    X = np.column_stack([np.ones(len(tr))] + [tr[c].astype(float) for c in cols])
    beta = np.linalg.lstsq(X, tr[y_col].astype(float), rcond=None)[0]
    te = g.loc[te_index]
    Xt = np.column_stack([np.ones(len(te))] + [te[c].astype(float) for c in cols])
    return pd.Series(Xt @ beta, index=te_index)


def summ(d):
    if d.empty:
        return {"n": 0}
    w, l = int((d.result == "W").sum()), int((d.result == "L").sum())
    by = {str(int(k)): round(float(v.units.mean()) * 100, 1) for k, v in d.groupby("season")}
    return {"n": int(len(d)), "w": w, "l": l, "units": round(float(d.units.sum()), 1),
            "roi": round(float(d.units.mean()) * 100, 1), "seasons": by,
            "every": bool(by) and all(v >= 0 for v in by.values())}


def grade_market(sc, market, line_col, open_col, formulas, vs):
    d = sc.dropna(subset=[line_col, "pf_v2"]).copy()
    d["line"] = d[line_col].astype(float)
    if market == "spread":
        d = d[d["line"].abs() < 20]
        edge = {f: d[f"pf_{f}"] + d["line"] for f in formulas}            # >0: home covers by this much
        res = d["margin"] + d["line"]
    else:
        edge = {f: d[f"pf_{f}"] - d["line"] for f in formulas}            # >0: over by this much
        res = d["total"] - d["line"]
    sgn = np.sign(edge["v2"])
    d = d[sgn != 0]
    sgn = sgn.loc[d.index]
    d["side"] = np.where(sgn > 0, "home" if market == "spread" else "over", "away" if market == "spread" else "under")
    d["edge"] = edge["v2"].loc[d.index].abs()
    for f in formulas:
        d[f"ag_{f}"] = (edge[f].loc[d.index] * sgn >= MIN_GAP) if f != "v2" else True
    d["agree"] = d[[f"ag_{f}" for f in formulas]].sum(axis=1)
    r = res.loc[d.index] * sgn
    d["result"] = np.where(r == 0, "P", np.where(r > 0, "W", "L"))
    d["units"] = d["result"].map({"W": 100 / 110, "L": -1.0, "P": 0.0})
    if vs == "close" and open_col in d:
        mv = (d[line_col] - d[open_col]).astype(float)
        # spread: home line getting more negative = market moved toward home. total: line dropping = toward the under.
        toward = -mv * sgn if market == "spread" else mv * sgn
        d["move"] = np.where(d[open_col].isna() | (mv == 0), "none", np.where(np.asarray(toward) > 0, "with", "against"))
    return d


def tables(d, formulas, tiers):
    n = len(formulas)
    out = {"every_game": summ(d), "by_agree": [], "by_agree_and_edge": {}, "each_formula": {}, "all_but": {}}
    for k in range(n, 0, -1):
        out["by_agree"].append({"agree": k, "of": n, **summ(d[d.agree == k])})
    for lo, hi in tiers:
        lab = f"{lo}-{hi}" if hi < 99 else f"{lo}+"
        e = d[(d.edge >= lo) & (d.edge < hi)]
        out["by_agree_and_edge"][lab] = [{"agree": k, "of": n, **summ(e[e.agree == k])} for k in range(n, 0, -1)] + \
            [{"agree": "all", **summ(e)}]
    for f in formulas:
        if f == "v2":
            continue
        out["each_formula"][f] = {"agrees": summ(d[d[f"ag_{f}"]]), "disagrees": summ(d[~d[f"ag_{f}"]])}
        out["all_but"][f] = summ(d[(d.agree == n - 1) & ~d[f"ag_{f}"]])
    if "move" in d:
        out["by_move"] = {m: summ(d[d.move == m]) for m in ("with", "none", "against")}
        out["all_agree_by_move"] = {m: summ(d[(d.agree == n) & (d.move == m)]) for m in ("with", "none", "against")}
    return out


def main():
    seasons = load.saved_seasons()
    cur = config.current_season()
    g = pd.read_csv(f"{config.DATA_PROCESSED_DIR}/game_features.csv", low_memory=False)
    lines = load.lines(seasons)
    j = g.merge(lines[["id", "market_spread_home", "market_spread_open_home", "market_total", "market_total_open"]], on="id", how="inner")
    j = j[j["home_games_prior"].fillna(0) + j["away_games_prior"].fillna(0) >= 2]
    for c in ("market_spread_home", "market_spread_open_home", "market_total", "market_total_open"):
        j[c] = pd.to_numeric(j[c], errors="coerce")
    test_seasons = [s for s in seasons[1:] if s <= cur]

    v2 = walk(g, j, test_seasons, "v2", False)
    base = walk(g, j, test_seasons, "base", False)[["id", "p_margin", "p_total"]].rename(
        columns={"p_margin": "pf_base_m", "p_total": "pf_base_t"})
    sc = v2.merge(base, on="id", how="left")

    # calibrated simple formulas, fit on earlier seasons only
    gg = g.copy()
    n = lambda c: pd.to_numeric(gg[c], errors="coerce") if c in gg else pd.Series(np.nan, index=gg.index)
    gg["f_eff_m"] = n("exp_margin_x").fillna(n("exp_margin"))
    gg["f_eff_t"] = n("exp_total_x").fillna(n("exp_total"))
    gg["f_elo"] = n("elo_diff")
    gg["f_prior_m"] = n("home_prior_net") - n("away_prior_net") if "home_prior_net" in gg else n("prior_net_diff")
    gg["f_prior_t"] = n("exp_poss") * ((n("home_prior_off") + n("away_prior_def")) / 2 + (n("away_prior_off") + n("home_prior_def")) / 2) / 100
    gg["home_court"] = n("home_court").fillna(1)
    gg = gg.set_index("id")
    cal = {k: [] for k in ("eff_m", "elo", "prior_m", "eff_t", "prior_t")}
    for s in test_seasons:
        idx = gg.index[gg.season == s]
        cal["eff_m"].append(calibrated(gg, idx, "f_eff_m", "margin", s))
        cal["elo"].append(calibrated(gg, idx, "f_elo", "margin", s, ["home_court"]))
        cal["prior_m"].append(calibrated(gg, idx, "f_prior_m", "margin", s, ["home_court"]))
        cal["eff_t"].append(calibrated(gg, idx, "f_eff_t", "total", s))
        cal["prior_t"].append(calibrated(gg, idx, "f_prior_t", "total", s))
    for k, parts in cal.items():
        sc[f"c_{k}"] = sc["id"].map(pd.concat(parts))
    print("formula coverage:", {k: round(float(sc[f"c_{k}"].notna().mean()), 2) for k in cal})

    res = {"generated_at": datetime.now(timezone.utc).isoformat(), "seasons": test_seasons, "min_gap": MIN_GAP,
           "method": "walk-forward by season, -110; a formula agrees when it is on the live model's side of the line by 1+ pt",
           "formulas": {"spread": {"v2": "Live model (v2)", "base": "Original model", "eff": "This season's efficiency x tempo",
                                   "elo": "CBBD pre-game Elo", "prior": "Last season's net rating"},
                        "total": {"v2": "Live model (v2)", "base": "Original model", "eff": "This season's efficiency x tempo",
                                  "prior": "Last season's ratings x tempo"}}}
    sp_f, tt_f = ["v2", "base", "eff", "elo", "prior"], ["v2", "base", "eff", "prior"]
    for vs, sl, tl_, so, to in (("open", "market_spread_open_home", "market_total_open", None, None),
                               ("close", "market_spread_home", "market_total", "market_spread_open_home", "market_total_open")):
        s2 = sc.assign(pf_v2=sc[f"p_margin_{vs}"], pf_base=sc["pf_base_m"], pf_eff=sc["c_eff_m"], pf_elo=sc["c_elo"], pf_prior=sc["c_prior_m"])
        s2 = s2.dropna(subset=["pf_base"])          # a formula with no number (e.g. no last-season rating) counts as not agreeing
        sp = grade_market(s2, "spread", sl, so, sp_f, vs)
        t2 = sc.assign(pf_v2=sc[f"p_total_{vs}"], pf_base=sc["pf_base_t"], pf_eff=sc["c_eff_t"], pf_prior=sc["c_prior_t"])
        t2 = t2.dropna(subset=["pf_base"])
        tt = grade_market(t2, "total", tl_, to, tt_f, vs)
        res[f"spread_vs_{vs}"] = tables(sp, sp_f, [(0, 3), (3, 7), (7, 10), (10, 99)])
        res[f"total_vs_{vs}"] = tables(tt, tt_f, [(0, 5), (5, 10), (10, 99)])
        res[f"total_vs_{vs}"]["unders"] = tables(tt[tt.side == "under"], tt_f, [(0, 5), (5, 10), (10, 99)])
        res[f"total_vs_{vs}"]["overs"] = tables(tt[tt.side == "over"], tt_f, [(0, 5), (5, 10), (10, 99)])
        for m, d in (("spread", sp), ("total", tt)):
            print(f"\n{m.upper()} vs {vs}: {len(d)} games")
            for r in res[f"{m}_vs_{vs}"]["by_agree"]:
                print(f"  {r['agree']}/{r['of']} agree: {r.get('w')}-{r.get('l')} {r.get('units')}u {r.get('roi')}% seasons {r.get('seasons')}")
    os.makedirs(config.DOCS_DATA_DIR, exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
