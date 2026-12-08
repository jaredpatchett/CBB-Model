"""
Context for the Player Props page (12/2026, Rod: "a college basketball version
of the CFB dashboard, down to the smallest detail"): game logs, hit rates,
defense vs position, line/price history.

Everything here is read from data the model already pulls (CBBD player box
scores, the prop archive); nothing here changes which props are official.

  player_logs()  every game this season (plus last season's games against
                 this week's opponents) for each player with a prop today,
                 compact rows so the page can work out hit rates at any line
  dvp()          what each defense gives up to guards / forwards / centers:
                 per game, vs league average, vs what those offenses usually
                 get, and a national rank (1 = gives up the most)
  matchup_score() 0-100 read of a prop's matchup from the DvP numbers, on
                 the side of the bet (100 = best possible spot), with a letter
  price_history() every line/price the model saw for a prop, from the archive
"""
import numpy as np
import pandas as pd

STAT_COLS = ["points", "rebounds", "assists", "threes"]
STAT_OF = {"Points": "points", "Rebounds": "rebounds", "Assists": "assists", "Threes": "threes"}
POS_NAME = {"G": "guards", "F": "forwards", "C": "centers"}


def pos_bucket(p):
    """CBBD positions come as G, F, C, or combos (G-F, F-C, PG, SG, SF, PF).
    First listed role wins; PG/SG are guards, SF/PF forwards."""
    s = str(p or "").upper().strip()
    if not s or s == "NAN":
        return None
    s = s.replace("PG", "G").replace("SG", "G").replace("SF", "F").replace("PF", "F")
    for ch in s:
        if ch in "GFC":
            return ch
    return None


def infer_positions(players: pd.DataFrame) -> dict:
    """athleteId -> G/F/C for players CBBD lists with no position (~1 in 6 prop players, 12/2026).
    From the season's per-40 rates: big assist numbers = guard, big rebound numbers with few
    assists = center, everyone else forward. Only used when the listed position is missing."""
    if players is None or players.empty:
        return {}
    d = _clean(players)
    d = d[d["minutes"].fillna(0) > 0]
    a = d.groupby("athleteId").agg(m=("minutes", "sum"), r=("rebounds", "sum"), a=("assists", "sum"), t=("threes", "sum"))
    a = a[a["m"] >= 30]
    out = {}
    for aid, r in a.iterrows():
        reb40, ast40, thr40 = 40 * r["r"] / r["m"], 40 * r["a"] / r["m"], 40 * r["t"] / r["m"]
        out[int(aid)] = "G" if (ast40 >= 3.8 or (ast40 >= 2.8 and reb40 < 6.5)) else ("C" if reb40 >= 10.5 and thr40 < 0.6 else "F")
    return out


def _clean(players: pd.DataFrame) -> pd.DataFrame:
    d = players.copy()
    d["start"] = pd.to_datetime(d["startDate"], utc=True, errors="coerce")
    for c in ["minutes"] + STAT_COLS + ["threes_att"]:
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    d["pos"] = d["position"].map(pos_bucket) if "position" in d else None
    return d


def player_logs(players_two: pd.DataFrame, season: int, athlete_ids, opponents=None) -> dict:
    """athleteId -> {name, team, pos, g: [[date, opp, home, min, pts, reb, ast, 3pm, 3pa, starter], ...] newest
    first (this season, games he played), prev: last season per-game averages, vs: last season's games
    against this week's opponent(s) in the same row shape}. Only players with a prop today."""
    ids = {int(a) for a in athlete_ids if a is not None and not pd.isna(a)}
    if not ids or players_two is None or players_two.empty:
        return {}
    d = _clean(players_two)
    d = d[d["athleteId"].isin(ids)]
    out = {}
    for aid, g in d.groupby("athleteId"):
        cur = g[(g["season"] == season) & (g["minutes"].fillna(0) > 0)].sort_values("start", ascending=False)
        prev = g[(g["season"] == season - 1) & (g["minutes"].fillna(0) > 0)]
        last = (cur if len(cur) else g.sort_values("start")).iloc[0]

        def row(r):
            return [r["start"].strftime("%Y-%m-%d") if pd.notna(r["start"]) else None, r.get("opponent"),
                    1 if bool(r.get("isHome")) else 0, _r(r.get("minutes")), _i(r.get("points")), _i(r.get("rebounds")),
                    _i(r.get("assists")), _i(r.get("threes")), _i(r.get("threes_att")), 1 if bool(r.get("starter")) else 0]
        rec = {"name": last.get("name"), "team": last.get("team"), "pos": last.get("pos"),
               "g": [row(r) for _, r in cur.iterrows()]}
        if len(prev):
            rec["prev"] = {"n": int(len(prev)), "min": _r(prev["minutes"].mean()),
                           **{c: _r(prev[c].mean()) for c in STAT_COLS}}
            opps = (opponents or {}).get(int(aid)) or []
            vs = prev[prev["opponent"].isin(opps)].sort_values("start", ascending=False)
            if len(vs):
                rec["vs"] = [row(r) for _, r in vs.iterrows()]
        out[str(int(aid))] = rec
    return out


def dvp(players_cur: pd.DataFrame, min_games: int = 3, d1: set = None) -> dict:
    """{team: {pos: {stat: [allowed_per_game, rank, vs_avg_pct, vs_usual_pct], 'n': games}}, '_avg': {...}, '_teams': n}
    rank 1 = gives up the MOST of that stat to that position (good for overs, bad for unders).
    vs_avg: allowed vs the league average for that position (+12 = 12% more).
    vs_usual: allowed vs what those same offenses get on average in their other games."""
    if players_cur is None or players_cur.empty or "opponent" not in players_cur:
        return {}
    d = _clean(players_cur)
    d = d[d["pos"].notna() & (d["minutes"].fillna(0) > 0)]
    if d1 and len(d1) > 200:          # D1 vs D1 games only, so ranks and averages are D1 numbers
        d = d[d["team"].isin(d1) & d["opponent"].isin(d1)]
    if d.empty:
        return {}
    # one row per (game, offense team, position): what that position group produced
    grp = d.groupby(["gameId", "team", "opponent", "pos"])[STAT_COLS].sum().reset_index()
    # the offense's own average for that position group (its usual output)
    usual = grp.groupby(["team", "pos"])[STAT_COLS].mean().add_prefix("u_").reset_index()
    grp = grp.merge(usual, on=["team", "pos"], how="left")
    allowed = grp.groupby(["opponent", "pos"]).agg(n=("gameId", "nunique"), **{c: (c, "mean") for c in STAT_COLS},
                                                   **{f"u_{c}": (f"u_{c}", "mean") for c in STAT_COLS}).reset_index()
    allowed = allowed[allowed["n"] >= min_games]
    if allowed.empty:
        return {}
    league = grp.groupby("pos")[STAT_COLS].mean()
    out = {"_avg": {p: {c: _r(league.loc[p, c]) for c in STAT_COLS} for p in league.index}}
    teams = set()
    for p, a in allowed.groupby("pos"):
        for c in STAT_COLS:
            a = a.assign(**{f"rk_{c}": a[c].rank(ascending=False, method="average").round().astype(int)})
            allowed.loc[a.index, f"rk_{c}"] = a[f"rk_{c}"]
        out.setdefault("_n", {})[p] = int(len(a))
    for _, r in allowed.iterrows():
        t, p = r["opponent"], r["pos"]
        teams.add(t)
        lg = league.loc[p]
        e = out.setdefault(t, {}).setdefault(p, {"n": int(r["n"])})
        for c in STAT_COLS:
            vs_avg = (r[c] / lg[c] - 1) * 100 if lg[c] else None
            vs_usual = (r[c] / r[f"u_{c}"] - 1) * 100 if r[f"u_{c}"] else None
            e[c] = [_r(r[c]), int(r[f"rk_{c}"]), _r(vs_avg, 0), _r(vs_usual, 0)]
    out["_teams"] = len(teams)
    return out


def matchup_score(dv: dict, opp: str, pos: str, stat: str, side: str):
    """0-100 on the bet's side (100 = the best spot in the country for this bet) and a letter:
    A+ 90+, A 80+, B 60+, C 40+, D below. From the opponent's rank in what it allows to the player's
    position; an under wants a defense that allows little. None when there's no read."""
    e = ((dv or {}).get(opp) or {}).get(pos) or {}
    v = e.get(stat)
    n = ((dv or {}).get("_n") or {}).get(pos)
    if not v or not n or n < 2:
        return None, None
    rank = v[1]
    allows_most = 1 - (rank - 1) / (n - 1)          # 1 = gives up the most
    score = allows_most if side == "over" else 1 - allows_most
    score = int(round(score * 100))
    letter = "A+" if score >= 90 else "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D"
    return score, letter


def price_history(archive: pd.DataFrame, keys: set) -> dict:
    """'player|market|kickoff' -> [[run_at, line, over, under, book], ...] oldest first, one row per run
    and line (the archive logs every line the model scored)."""
    if archive is None or archive.empty or not keys:
        return {}
    a = archive.copy()
    a["k"] = a["player"].astype(str) + "|" + a["prop_market"].astype(str) + "|" + a["kickoff"].astype(str)
    a = a[a["k"].isin(keys)]
    out = {}
    for k, g in a.sort_values("run_at").groupby("k"):
        out[k] = [[str(r["run_at"])[:16], _r(r["line"]), _i(r["over_price"]), _i(r["under_price"]), r.get("book")]
                  for _, r in g.iterrows()]
    return out


def _r(x, n=1):
    try:
        return None if x is None or pd.isna(x) or np.isinf(x) else round(float(x), n)
    except (TypeError, ValueError):
        return None


def _i(x):
    try:
        return None if x is None or pd.isna(x) else int(round(float(x)))
    except (TypeError, ValueError):
        return None


def team_boxes(players_cur: pd.DataFrame, games_cur: pd.DataFrame, teams: set, game_teams: pd.DataFrame = None) -> dict:
    """On/Off tool (12/2026, Rod: "how certain players perform and their minutes with a certain player
    injured"). For each team in `teams` (today's slate): every game this season and every player's line in
    it, compact, so the page can split any teammate's numbers by whether a chosen player played.
    {team: {"g": [[gameId, date, opp, H/A/N, pts, opp_pts, poss]], "p": {aid: [name, pos]},
            "s": [[game_index, aid, min, pts, reb, ast, 3pm, starter]]}}
    A player 'missed' a game when the team played and he has no line (or 0 minutes)."""
    if players_cur is None or players_cur.empty or games_cur is None or games_cur.empty or not teams:
        return {}
    d = _clean(players_cur)
    d = d[d["team"].isin(teams)]
    g = games_cur.copy()
    g["hp"] = pd.to_numeric(g["homePoints"], errors="coerce")
    g["ap"] = pd.to_numeric(g["awayPoints"], errors="coerce")
    g = g[(g["hp"].fillna(0) + g["ap"].fillna(0)) > 0]
    poss = {}
    if game_teams is not None and len(game_teams) and "teamStats.possessions" in game_teams:
        for _, r in game_teams.iterrows():
            poss[(r["gameId"], r["team"])] = _r(r.get("teamStats.possessions"))
    out = {}
    for t in teams:
        tg = g[(g["homeTeam"] == t) | (g["awayTeam"] == t)].sort_values("startDate")
        if tg.empty:
            continue
        games, idx = [], {}
        for _, r in tg.iterrows():
            home = r["homeTeam"] == t
            idx[r["id"]] = len(games)
            games.append([int(r["id"]), str(r["startDate"])[:10], r["awayTeam"] if home else r["homeTeam"],
                          "N" if bool(r.get("neutralSite")) else ("H" if home else "A"),
                          int(r["hp"] if home else r["ap"]), int(r["ap"] if home else r["hp"]), poss.get((r["id"], t))])
        pt = d[(d["team"] == t) & d["gameId"].isin(idx)]
        pt = pt[pt["minutes"].fillna(0) > 0]
        players = {}
        rows = []
        for _, r in pt.iterrows():
            aid = str(int(r["athleteId"]))
            players.setdefault(aid, [r.get("name"), r.get("pos")])
            rows.append([idx[r["gameId"]], aid, _r(r["minutes"]), _i(r["points"]), _i(r["rebounds"]), _i(r["assists"]),
                         _i(r["threes"]), 1 if bool(r.get("starter")) else 0])
        out[t] = {"g": games, "p": players, "s": rows}
    return out
