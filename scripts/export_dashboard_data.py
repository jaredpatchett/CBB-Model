#!/usr/bin/env python3
"""
Score today's slate and write docs/data/latest.json for the dashboard -- the
CBB version of the CFB export. For every game with a posted line:
  spread   model margin vs the market spread -> side, edge, official, grade
  total    model total vs the market total   -> side, edge, official, grade
  ML       model win % vs the price (shown, never official)
  breakdown each team's numbers, the matchup, and what moves the model
For every prop: projection, hit chance, edge (EV%), matchup, official, grade.
Every official play goes into docs/data/play_log.json, which grades finished
games and builds the record by market and grade.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import numpy as np
import pandas as pd
from scipy.stats import norm

import config
from src.analysis import play_log, prop_archive, prop_context, rules, team_context
from src.data import injury_report
from src.data import load
from src.features import player_features as pf, team_features as tf
from src.models.gbm import GBMModel

GROUPS = {
    "Efficiency (per 100 poss)": ["net_diff", "r_adj_off_diff", "r_adj_def_diff", "exp_margin", "exp_total",
                                  "home_r_adj_off", "home_r_adj_def", "away_r_adj_off", "away_r_adj_def"],
    "Tempo": ["r_tempo_diff", "exp_poss", "home_r_tempo", "away_r_tempo"],
    "Four factors": [c for c in tf.MARGIN_FEATURES + tf.TOTAL_FEATURES if "matchup" in c or c.startswith(("home_r_", "away_r_")) and
                     any(f in c for f in ("efg", "tov", "orb", "ftr", "three"))],
    "Elo": ["elo_diff"],
    "Last season": ["prior_net_diff", "home_prior_off", "home_prior_def", "away_prior_off", "away_prior_def"],
    "Rest": ["rest_days_diff", "back_to_back_diff", "home_rest_days", "away_rest_days"],
    "Home court": ["home_court"],
}


def read_csv_safe(path):
    """Missing or empty file (e.g. no games with props left tonight) -> empty frame, not a crash."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


# Odds API names that a prefix match would send to the wrong CBBD school
# ("Florida Int'l" -> Florida, "Texas A&M-CC" -> Texas). Checked before the prefix match.
ODDS_ALIASES = {
    "florida intl": "Florida International",
    "fiu": "Florida International",
    "texas aandmcc": "Texas A&M-Corpus Christi",
    "texas aandm corpus christi": "Texas A&M-Corpus Christi",
    "texas aandmcommerce": "East Texas A&M",
    "appalachian state": "App State",
    "miss valley state": "Mississippi Valley State",     # 12/15: "Miss Valley St Delta Devils" never matched
    "mississippi valley state": "Mississippi Valley State",
}


def norm_name(s):
    s = str(s).lower().replace("&", "and").replace(".", "").replace("'", "")
    s = re.sub(r"\bst\b", "state", s)
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def matcher(cbbd_names):
    names = sorted({n for n in cbbd_names if isinstance(n, str)}, key=lambda n: -len(norm_name(n)))
    normed = [(n, norm_name(n)) for n in names]

    def match(odds_name):
        o = norm_name(odds_name)
        for alias, school in ODDS_ALIASES.items():
            if (o == alias or o.startswith(alias + " ")) and school in names:
                return school
        for n, nn in normed:          # longest CBBD school name that starts the Odds API name
            if o == nn or o.startswith(nn + " "):
                return n
        return None
    return match


def explain(model, row: pd.DataFrame, base: float):
    out = []
    for name, cols in GROUPS.items():
        cols = [c for c in cols if c in model.feature_columns]
        if not cols:
            continue
        r2 = row.copy()
        for c in cols:
            r2[c] = model.medians.get(c)
        d = base - float(model.predict(r2)[0])
        if abs(d) >= 0.1:
            out.append([name, round(d, 1)])
    return sorted(out, key=lambda x: -abs(x[1]))


def ev_pct(p, price):
    try:
        price = float(price)
    except (TypeError, ValueError):
        return None
    pay = price / 100 if price > 0 else 100 / abs(price)
    return round((p * pay - (1 - p)) * 100, 1)


def r1(x, n=1):
    try:
        return None if x is None or pd.isna(x) else round(float(x), n)
    except (TypeError, ValueError):
        return None


def main():
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    cur = config.current_season(now)
    R = rules.load()
    games_cur = load.games([cur])
    gt_cur = load.game_teams([cur])
    pl_cur = load.players([cur])
    adj_prev = load.adjusted([cur - 1])
    pl_two = pd.concat([load.players([cur - 1]), pl_cur], ignore_index=True)   # last season feeds the roster/prop priors
    states = tf.current_team_states(gt_cur, adj_prev, cur, pl_two) if len(gt_cur) else {}
    pstates = pf.current_player_states(pl_two, cur) if len(pl_cur) else {}
    models = {k: GBMModel.load(f"{config.MODELS_DIR}/{k}.joblib") for k in ("margin", "total")}
    pmodels = {s: GBMModel.load(f"{config.MODELS_DIR}/props_{s}.joblib") for s in pf.STATS.values()
               if os.path.exists(f"{config.MODELS_DIR}/props_{s}.joblib")}
    match = matcher(list(states) + list(games_cur.get("homeTeam", [])) + list(games_cur.get("awayTeam", [])))
    log = play_log.load()
    defs = sorted(v["r_adj_def"] for v in states.values() if v.get("r_adj_def") is not None)
    cut_lo, cut_hi = (np.percentile(defs, 33), np.percentile(defs, 67)) if defs else (None, None)

    lines = read_csv_safe(f"{config.DATA_CURRENT_DIR}/game_lines.csv")
    games_out, plays, unmatched = [], [], []
    for _, g in lines.iterrows():
        k = pd.to_datetime(g["commence_time"], utc=True)
        if k <= now:
            continue
        hs, as_ = match(g["home_team"]), match(g["away_team"])
        if not hs or not as_:
            unmatched.append(f"{g['away_team']} at {g['home_team']}")
            continue
        sched = games_cur[(games_cur.homeTeam == hs) & (games_cur.awayTeam == as_)] if len(games_cur) else pd.DataFrame()
        srow = sched.iloc[0] if len(sched) else {}
        neutral = bool(srow.get("neutralSite", False)) if len(sched) else False
        row = tf.live_game_row(hs, as_, states, k, neutral, srow.get("homeTeamEloStart") if len(sched) else None,
                               srow.get("awayTeamEloStart") if len(sched) else None)
        enough = all((states.get(t) or {}).get("games_prior", 0) >= 2 for t in (hs, as_))
        X = tf.finish_features(pd.DataFrame([row]))
        gm = {"home": g["home_team"], "away": g["away_team"], "home_school": hs, "away_school": as_,
              "kickoff": g["commence_time"], "book": g.get("book_used"), "neutral": neutral,
              "market_spread": r1(g.get("spread_home")), "market_total": r1(g.get("total")),
              "ml_home": r1(g.get("ml_home"), 0), "ml_away": r1(g.get("ml_away"), 0), "enough_games": enough}
        if enough:
            m = float(models["margin"].predict(X)[0])
            t = float(models["total"].predict(X)[0])
            sd = models["margin"].residual_std
            gm.update({"model_margin": round(m, 1), "model_spread": round(-m, 1), "model_total": round(t, 1),
                       "home_win_prob": round(float(norm.cdf(m / sd)), 3),
                       "drivers_spread": explain(models["margin"], X, m), "drivers_total": explain(models["total"], X, t)})
            for side in ("home", "away"):
                s = states.get(hs if side == "home" else as_) or {}
                gm[f"{side}_stats"] = {c: r1(s.get(c), 3 if c.startswith("r_") and c not in ("r_adj_off", "r_adj_def", "r_tempo") else 1)
                                       for c in ["r_adj_off", "r_adj_def", "r_tempo", "r_efg_o", "r_efg_d", "r_tov_o", "r_tov_d",
                                                 "r_orb_o", "r_orb_d", "r_ftr_o", "r_ftr_d", "r_three_rate_o", "prior_net", "games_prior"]}
                gm[f"{side}_rest"] = r1(row.get(f"{side}_rest_days"))
            # Spread
            ev = rules.evaluate_spread(m, gm["market_spread"], R["spread"])
            if ev:
                base = {"market": "spread", "home": gm["home"], "away": gm["away"], "home_cbbd": hs, "away_cbbd": as_,
                        "kickoff": gm["kickoff"], "side": ev["side"], "line": gm["market_spread"], "model": round(-m, 1)}
                mv = rules.line_move(ev["side"], gm["market_spread"], play_log.first_line(log, base))
                ev.update({"grade": rules.grade(ev["tier_pts"], mv), "move": mv})
                gm["spread_play"] = ev
                wp = float(norm.cdf(m / sd))
                plays.append({**base, **ev, "cover_prob": round(float(norm.cdf(ev["edge"] / sd)), 3),
                              "win_prob": round(wp if ev["side"] == "home" else 1 - wp, 3)})
            # Total
            ev = rules.evaluate_total(t, gm["market_total"], R["total"])
            if ev:
                base = {"market": "total", "home": gm["home"], "away": gm["away"], "home_cbbd": hs, "away_cbbd": as_,
                        "kickoff": gm["kickoff"], "side": ev["side"], "line": gm["market_total"], "model": round(t, 1)}
                mv = rules.line_move(ev["side"], gm["market_total"], play_log.first_line(log, base))
                ev.update({"grade": rules.grade(ev["tier_pts"], mv), "move": mv})
                gm["total_play"] = ev
                plays.append({**base, **ev})
        games_out.append(gm)

    # ---- Injuries (12/2026, ported from CFB): Covers' NCAAB page, never fatal. A filter and warning
    # layer, never a model input (no injury history to learn from).
    injuries = []
    if not config.DEMO:
        try:
            injuries = injury_report.fetch_injuries(match)
            print(f"injuries: {len(injuries)} players listed")
        except Exception as e:
            print(f"injuries: skipped ({e})")
    if config.DEMO and len(pl_cur):   # demo only: a few made-up injuries so the page and warnings can be previewed
        _d = pl_cur.assign(_m=pd.to_numeric(pl_cur["minutes"], errors="coerce")).sort_values("_m", ascending=False).drop_duplicates("name").head(120).sample(12, random_state=3)
        injuries = [{"school": r["team"], "player": r["name"], "pos": str(r.get("position") or ""), "status": st, "injury": inj,
                     "reported": "Mon, Dec 7", "note": None} for (_, r), st, inj in zip(_d.iterrows(), ["Out", "Questionable", "Doubtful", "Out For Season"] * 3,
                                                                                       ["Knee", "Ankle", "Illness", "Undisclosed"] * 3)]
    injuries = injury_report.apply_overrides(injuries)
    inj_idx = injury_report.build_injury_index(injuries)
    # each team's main players (top 5 by minutes this season) to say whether an injury matters
    key_players = {}
    if len(pl_cur):
        _k = pl_cur.assign(minutes=pd.to_numeric(pl_cur["minutes"], errors="coerce"))
        _k = _k[_k["minutes"].fillna(0) > 0].groupby(["team", "name"]).agg(mn=("minutes", "mean"), g=("gameId", "nunique"),
                                                                           pts=("points", "mean")).reset_index()
        for t, a in _k.groupby("team"):
            a = a[a["g"] >= max(1, a["g"].max() // 3)].sort_values("mn", ascending=False).head(5)
            key_players[t] = {str(r["name"]): [round(float(r["mn"]), 1), round(float(r["pts"]), 1)] for _, r in a.iterrows()}

    def team_inj(school):
        out = []
        for i in injuries:
            if i["school"] != school or i["status"] not in (injury_report.BLOCKING_STATUSES | injury_report.WARNING_STATUSES):
                continue
            kp = None
            for nm, v in (key_players.get(school) or {}).items():
                k1, k2 = injury_report._initial_last(nm), injury_report._initial_last(i["player"])
                if k1 and k1 == k2:
                    kp = [nm] + v
            out.append({"player": i["player"], "pos": i["pos"], "status": i["status"], "injury": i["injury"],
                        "reported": i["reported"], "key": kp})
        out.sort(key=lambda x: (x["key"] is None, x["status"] not in injury_report.BLOCKING_STATUSES))
        return out
    for gm in games_out:
        gm["inj_home"], gm["inj_away"] = team_inj(gm.get("home_school")), team_inj(gm.get("away_school"))

    # ---- Props
    props_out, archive_rows = [], []
    props = read_csv_safe(f"{config.DATA_CURRENT_DIR}/props.csv")
    # 12/2026: defense vs position (what each D gives up to guards/forwards/centers) and each player's position
    _teams_df = read_csv_safe(f"{config.DATA_RAW_DIR}/teams_{cur}.csv")
    d1_set = set(_teams_df.loc[_teams_df["conference"].notna(), "school"]) if len(_teams_df) and "conference" in _teams_df else None
    dvp = prop_context.dvp(pl_cur, d1=d1_set)
    # 12/11/2026 fix: the soft/tough D thirds were cut across every team with games, non-D1 schools included,
    # so ~83% of D1 opponents came out "tough D" (unders got the matchup point almost always, overs never).
    # Cut across D1 teams only, so soft / average / tough are real thirds.
    if d1_set and len(d1_set) > 200:
        _d1defs = [v["r_adj_def"] for t, v in states.items() if t in d1_set and v.get("r_adj_def") is not None]
        if len(_d1defs) > 200:
            cut_lo, cut_hi = np.percentile(_d1defs, 33), np.percentile(_d1defs, 67)
            print(f"matchup thirds (D1 only, {len(_d1defs)} teams): tough <= {cut_lo:.1f}, soft >= {cut_hi:.1f} "
                  f"(all teams: {np.percentile(defs, 33):.1f} / {np.percentile(defs, 67):.1f})")
    pos_of = {}
    if len(pl_cur) and "position" in pl_cur:
        _pp = pl_cur.sort_values("startDate").dropna(subset=["athleteId"])
        pos_of = {int(a): prop_context.pos_bucket(p) for a, p in zip(_pp["athleteId"], _pp["position"]) if prop_context.pos_bucket(p)}
    pos_guess = {a: p for a, p in prop_context.infer_positions(pl_cur).items() if a not in pos_of}
    for _, p in props.iterrows():
        stat = pf.STATS.get(p["market_name"])
        if stat not in pmodels:
            continue
        hs, as_ = match(p["home_team"]), match(p["away_team"])
        team = st = None
        for t in (hs, as_):
            st = pstates.get((t, str(p["player_name"]).lower()))
            if st:
                team = t
                break
        if not st:
            continue
        opp = as_ if team == hs else hs
        ts, os_ = states.get(team) or {}, states.get(opp) or {}
        feat = {**{k: v for k, v in st.items() if k.startswith("p_")}, "team_tempo": ts.get("r_tempo"),
                "opp_tempo": os_.get("r_tempo"), "opp_adj_def": os_.get("r_adj_def"), "is_home": 1.0 if team == hs else 0.0,
                "team_out_last": ts.get("out_last")}
        mdl = pmodels[stat]
        mu = float(mdl.predict(pd.DataFrame([feat]))[0])
        p_over = float(1 - norm.cdf((float(p["line"]) - mu) / mdl.residual_std))
        evo, evu = ev_pct(p_over, p["over_price"]), ev_pct(1 - p_over, p["under_price"])
        side = "over" if (evo or -99) >= (evu or -99) else "under"
        evv = evo if side == "over" else evu
        if evv is None:
            continue
        d = os_.get("r_adj_def")
        soft = d is not None and cut_hi is not None and d >= cut_hi
        tough = d is not None and cut_lo is not None and d <= cut_lo
        mu_grade = 1 if ((side == "over" and soft) or (side == "under" and tough)) else (-1 if ((side == "over" and tough) or (side == "under" and soft)) else 0)
        ev = rules.evaluate_prop(p["market_name"], p["line"], evv, side, int(st.get("p_games") or 0), R["prop"],
                                 price=p["over_price"] if side == "over" else p["under_price"])
        base = {"market": "prop", "home": p["home_team"], "away": p["away_team"], "home_cbbd": hs, "away_cbbd": as_,
                "kickoff": p["start_time"], "side": side, "line": float(p["line"]), "player": p["player_name"],
                "prop_market": p["market_name"], "athleteId": st.get("athleteId"), "model": round(mu, 1),
                "price": p["over_price"] if side == "over" else p["under_price"]}
        mv = rules.line_move(side, float(p["line"]), play_log.first_line(log, base))
        g, cap = rules.cap_prop_grade(rules.grade(ev["tier_pts"], mv, extra=rules.prop_matchup_pts(mu_grade, R["prop"])),
                                      p["market_name"], base["price"], R["prop"])
        top = bool(ev["official"] and g == "A" and R["prop"].get("top_play_edge") is not None and evv >= R["prop"]["top_play_edge"])
        ev.update({"grade": g, "cap": cap, "move": mv, "top": top,
                   "matchup": "soft D" if soft else ("tough D" if tough else "average D"), "mu_pts": mu_grade})
        aid = st.get("athleteId")
        pos = (pos_of.get(int(aid)) or pos_guess.get(int(aid))) if aid is not None and not pd.isna(aid) else None
        mus, mul = prop_context.matchup_score(dvp, opp, pos, stat, side)
        try:
            books = json.loads(p.get("books")) if isinstance(p.get("books"), str) and p.get("books") else {}
        except ValueError:
            books = {}
        row = {**base, **ev, "team": team, "opponent": opp, "hit_prob": round(p_over if side == "over" else 1 - p_over, 3),
               "minutes": r1(st.get("p_minutes")), "avg": r1(st.get(f"p_{stat}")), "games": int(st.get("p_games") or 0),
               "book": p.get("book_used"), "pos": pos, "pos_est": bool(aid is not None and not pd.isna(aid) and int(aid) not in pos_of and pos), "mu_score": mus, "mu_letter": mul, "sd": round(float(mdl.residual_std), 3),
               "p_over": round(p_over, 3), "over_price": r1(p["over_price"], 0), "under_price": r1(p["under_price"], 0),
               "books": books, "usage": r1(st.get("p_usage")), "per40": r1(st.get(f"p_{stat}_per40"))}
        # injuries: a player listed Out/Doubtful can't be an official play (CFB rule); teammates out = more work for him
        inj = injury_report.match_player(inj_idx, team, p["player_name"])
        if inj:
            row["inj"] = {k: inj.get(k) for k in ("status", "injury", "reported")}
            if inj["status"] in injury_report.BLOCKING_STATUSES and row["official"]:
                row["official"], row["why_not"] = False, f"listed {inj['status']} on the injury report"
        mates = [i["player"] + " (" + i["status"] + ")" for i in team_inj(team)
                 if i["key"] and i["status"] in injury_report.BLOCKING_STATUSES and injury_report._initial_last(i["player"]) != injury_report._initial_last(p["player_name"])]
        if mates:
            row["mates_out"] = mates
        # Model favorites (logged so their record can be graded): official A, matchup A/A+, better than -150
        try:
            row["fav"] = bool(row["official"] and row["grade"] == "A" and (mus or 0) >= 80 and float(row["price"]) > -150)
        except (TypeError, ValueError):
            row["fav"] = False
        props_out.append(row)
        plays.append(row)
        archive_rows.append({**row, "over_price": p["over_price"], "under_price": p["under_price"], "p_over": round(p_over, 3)})

    play_log.record_run(log, plays, now_iso)
    # fill CBBD names that failed to match when a play was logged (new aliases), so it can be graded
    for _p in log.get("plays", {}).values():
        for _s in ("home", "away"):
            if not _p.get(f"{_s}_cbbd") and _p.get(_s):
                _m = match(_p[_s])
                if _m:
                    _p[f"{_s}_cbbd"] = _m
    n = play_log.grade_results(log, games_cur, pl_cur)
    play_log.save(log)
    # every game line each run, with the model's numbers: shows line movement and
    # whether the model beats the closing line (spreads/totals CLV)
    arch = pd.DataFrame([{"run_at": now_iso, "kickoff": gm["kickoff"], "home": gm["home_school"], "away": gm["away_school"],
                          "book": gm.get("book"), "spread": gm.get("market_spread"), "total": gm.get("market_total"),
                          "ml_home": gm.get("ml_home"), "ml_away": gm.get("ml_away"),
                          "model_spread": gm.get("model_spread"), "model_total": gm.get("model_total")} for gm in games_out])
    if len(arch):
        lp = "logs/line_archive.csv"   # raw odds: kept off the public site
        os.makedirs("logs", exist_ok=True)
        arch.to_csv(lp, mode="a", header=not os.path.exists(lp), index=False)
    rec = play_log.record(log)
    # plays flagged before the official rules were set (Nov 17-19): still graded, shown separately, never in the record
    prov_path = f"{config.DOCS_DATA_DIR}/play_log_provisional_nov17-19.json"
    prelaunch = None
    if os.path.exists(prov_path):
        prov = play_log.load(prov_path)
        if play_log.grade_results(prov, games_cur, pl_cur):
            play_log.save(prov, prov_path)
        prelaunch = {"label": "Pre-launch, Nov 17-19 (provisional rules: spreads 7+ = A)", **play_log.record(prov)}
    # every scored prop line, graded later from the box score (props backtest builds itself)
    prop_archive.append(archive_rows, now_iso)
    n_arch = prop_archive.grade(pl_cur)
    plab = prop_archive.lab()
    lab = json.load(open(f"{config.DOCS_DATA_DIR}/lab.json")) if os.path.exists(f"{config.DOCS_DATA_DIR}/lab.json") else {}
    diag = json.load(open(f"{config.DOCS_DATA_DIR}/model_diagnostics.json")) if os.path.exists(f"{config.DOCS_DATA_DIR}/model_diagnostics.json") else {}
    # 12/2026 Props page context: game logs (hit rates at any line), last season, vs this opponent, price history
    opps = {}
    for r in props_out:
        if r.get("athleteId") is not None:
            opps.setdefault(int(r["athleteId"]), set()).add(r.get("opponent"))
    # On/Off (12/2026): box scores for every team on today's slate
    slate_teams = {gm.get("home_school") for gm in games_out} | {gm.get("away_school") for gm in games_out} | {r.get("team") for r in props_out}
    boxes = prop_context.team_boxes(pl_cur, games_cur, {t for t in slate_teams if t}, gt_cur)
    plogs = prop_context.player_logs(pl_two, cur, list(opps), {k: list(v) for k, v in opps.items()})
    phist = prop_context.price_history(prop_archive.load(), {f"{r['player']}|{r['prop_market']}|{r['kickoff']}" for r in props_out})
    # 12/2026 Matchups / Power Ratings: every team's categories with national ranks, results, main players
    tp = f"{config.DATA_RAW_DIR}/teams_{cur}.csv"
    teams_df = read_csv_safe(tp)
    tteams = team_context.team_table(states, games_cur, teams_df, pl_cur)
    # logos (Rod 12/8): ESPN's team list, matched by 'School Mascot' like the odds feed; never fatal
    if tteams and not config.DEMO:
        try:
            got = team_context.espn_logos(match)
            for sch, v in got.items():
                e = tteams["T"].get(sch)
                if e:
                    e["logo"] = e.get("logo") or v.get("logo")
                    e["color"] = e.get("color") or v.get("color")
                    e["color2"] = e.get("color2") or v.get("color2")
                    e["abbr"] = e.get("abbr") or v.get("abbr")
            print(f"logos: {sum(1 for e in tteams['T'].values() if e.get('logo'))} of {len(tteams['T'])} teams")
        except Exception as e:
            print(f"logos: skipped ({e})")
    order = {"A": 0, "B": 1, "C": 2}
    official = [p for p in plays if p["official"]]
    out = {"meta": {"generated_at": now_iso, "season": cur, "demo": config.DEMO, "rules": R, "unmatched": unmatched,
                    "spread_sd": round(models["margin"].residual_std, 2)},
           "games": games_out,
           "spreads": sorted([p for p in official if p["market"] == "spread"], key=lambda p: (order[p["grade"]], -p["edge"]))[:R["spread"]["card_size"]],
           "totals": sorted([p for p in official if p["market"] == "total"], key=lambda p: (order[p["grade"]], -p["edge"])),
           "props": sorted(props_out, key=lambda p: (not p["official"], order[p["grade"]], -p["edge"])),
           "record": rec, "prelaunch": prelaunch, "lab": lab, "prop_lab": plab, "diagnostics": diag,
           "players": plogs, "dvp": dvp, "prop_hist": phist, "teams": tteams, "boxes": boxes,
           "injuries": injuries, "injuries_at": now_iso if injuries else None,
           "prop_sd": {s: round(float(m.residual_std), 3) for s, m in pmodels.items()}}
    os.makedirs(config.DOCS_DATA_DIR, exist_ok=True)
    json.dump(out, open(f"{config.DOCS_DATA_DIR}/latest.json", "w"), indent=1, default=str)
    print(f"slate: {len(games_out)} games | official: {len(out['spreads'])} spreads, {len(out['totals'])} totals, "
          f"{sum(p['official'] for p in props_out)} props | graded {n} | unmatched {len(unmatched)}")
    print(f"prop archive: +{len(archive_rows)} lines, graded {n_arch}, {plab.get('graded', 0)} props graded so far")


if __name__ == "__main__":
    main()
