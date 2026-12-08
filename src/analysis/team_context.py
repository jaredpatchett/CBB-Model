"""
Team context for the Matchups workspace and Power Ratings page (12/2026, Rod:
"a college basketball version of the CFB dashboard, down to the smallest detail").

team_table(): every D1 team the model has a read on -- the model's own rolling
numbers going into its next game (same values the spread/total models use),
a national rank in every category (1 = best for that unit), record, points
for/against, last-5 form, last games, conference, and its main players.
Descriptive only: nothing here changes a play.
"""
import numpy as np
import pandas as pd

# key, label, unit, higher_is_better (None = style stat, ranked by most)
CATS = [
    ("net", "Net rating (pts/100)", "all", True),
    ("r_adj_off", "Adj. offense (pts/100)", "off", True),
    ("r_efg_o", "Effective FG%", "off", True),
    ("r_tov_o", "Turnover rate", "off", False),
    ("r_orb_o", "Off. rebound %", "off", True),
    ("r_ftr_o", "Free-throw rate", "off", True),
    ("r_three_pct_o", "3-point %", "off", True),
    ("r_three_rate_o", "3-point rate (share of shots)", "off", None),
    ("r_adj_def", "Adj. defense (pts/100 allowed)", "def", False),
    ("r_efg_d", "Effective FG% allowed", "def", False),
    ("r_tov_d", "Turnovers forced", "def", True),
    ("r_orb_d", "Off. rebound % allowed", "def", False),
    ("r_ftr_d", "Free-throw rate allowed", "def", False),
    ("r_three_pct_d", "3-point % allowed", "def", False),
    ("r_three_rate_d", "3-point rate allowed", "def", False),
    ("r_tempo", "Tempo (poss/40)", "pace", None),
    ("prior_net", "Last season net", "all", True),
]


def _r(x, n=1):
    try:
        return None if x is None or pd.isna(x) or np.isinf(x) else round(float(x), n)
    except (TypeError, ValueError):
        return None


def _clean(x):
    return None if x is None or (isinstance(x, float) and pd.isna(x)) or str(x).strip() in ("", "nan") else str(x).strip()


def team_logo(r):
    """Logo URL for a CBBD /teams row (12/2026, Rod asked for logos like CFB). CFB takes CFBD's 'logos'
    (ESPN-hosted); CBBD's team rows carry ESPN's id as sourceId, so the same ESPN image is built from it.
    Linked, not copied. None if neither is there (the page draws a color badge instead)."""
    for k in ("logo", "logos", "logos[0]"):
        v = r.get(k) if hasattr(r, "get") else None
        if isinstance(v, list) and v:
            return str(v[0])
        if isinstance(v, str) and v.startswith("http"):
            return v.strip("[]'\" ")
    sid = r.get("sourceId") if hasattr(r, "get") else None
    try:
        sid = int(float(sid))
    except (TypeError, ValueError):
        return None
    return f"https://a.espncdn.com/i/teamlogos/ncaa/500/{sid}.png"


def espn_logos(resolve) -> dict:
    """CBBD school -> {logo, color, color2, abbr} from ESPN's public college basketball team list
    (the same ESPN-hosted images CFB gets via CFBD). resolve: 'School Mascot' -> CBBD school."""
    import requests
    r = requests.get("https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/teams",
                     params={"limit": 1000}, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    out = {}
    for lg in (r.json().get("sports") or [{}])[0].get("leagues") or []:
        for t in lg.get("teams") or []:
            t = t.get("team") or {}
            school = resolve(t.get("displayName") or "") or resolve(t.get("location") or "")
            if not school or school in out:
                continue
            logos = t.get("logos") or []
            out[school] = {"logo": logos[0].get("href") if logos else None, "color": t.get("color"),
                           "color2": t.get("alternateColor"), "abbr": t.get("abbreviation")}
    return out


def team_table(states: dict, games: pd.DataFrame, teams: pd.DataFrame = None, players: pd.DataFrame = None) -> dict:
    """{'cats': [[key, label, unit, hib], ...], 'n': teams ranked, 'T': {school: {...}}}"""
    if not states:
        return {}
    df = pd.DataFrame.from_dict(states, orient="index")
    df["net"] = df["r_adj_off"] - df["r_adj_def"]
    if teams is not None and len(teams) and "conference" in teams:     # D1 only (non-D1 opponents have games too)
        d1 = set(teams.loc[teams["conference"].notna(), "school"])
        if len(d1) > 200:
            df = df[df.index.isin(d1)]
    df = df[df["games_prior"].fillna(0) >= 1]
    ranks = {}
    for k, _, _, hib in CATS:
        if k not in df:
            continue
        ranks[k] = df[k].rank(ascending=not (hib is None or hib), method="min")
    conf, color, color2, logo, abbr = {}, {}, {}, {}, {}
    if teams is not None and len(teams):
        for _, r in teams.iterrows():
            s = r.get("school")
            conf[s] = r.get("conference")
            color[s] = r.get("primaryColor")
            color2[s] = r.get("secondaryColor")
            abbr[s] = r.get("abbreviation")
            logo[s] = team_logo(r)
    # results
    res = {}
    if games is not None and len(games):
        g = games.copy()
        g["hp"] = pd.to_numeric(g["homePoints"], errors="coerce")
        g["ap"] = pd.to_numeric(g["awayPoints"], errors="coerce")
        g = g[(g["hp"].fillna(0) + g["ap"].fillna(0)) > 0].sort_values("startDate")
        for _, r in g.iterrows():
            n = bool(r.get("neutralSite"))
            for t, o, pf, pa, ha in ((r["homeTeam"], r["awayTeam"], r["hp"], r["ap"], "N" if n else "H"),
                                     (r["awayTeam"], r["homeTeam"], r["ap"], r["hp"], "N" if n else "A")):
                res.setdefault(t, []).append([str(r["startDate"])[:10], o, ha, int(pf), int(pa)])
    leaders = {}
    if players is not None and len(players):
        p = players.copy()
        for c in ("minutes", "points", "rebounds", "assists", "threes"):
            p[c] = pd.to_numeric(p[c], errors="coerce")
        p = p[p["minutes"].fillna(0) > 0]
        agg = p.groupby(["team", "athleteId", "name"]).agg(pos=("position", "last"), g=("gameId", "nunique"), min=("minutes", "mean"),
                                                           pts=("points", "mean"), reb=("rebounds", "mean"), ast=("assists", "mean"),
                                                           tpm=("threes", "mean")).reset_index()
        for t, a in agg.groupby("team"):
            a = a[a["g"] >= max(1, a["g"].max() // 3)].sort_values("min", ascending=False).head(7)
            leaders[t] = [[r["name"], (str(r["pos"]) if pd.notna(r["pos"]) else ""), int(r["g"]), _r(r["min"]), _r(r["pts"]), _r(r["reb"]),
                           _r(r["ast"]), _r(r["tpm"])] for _, r in a.iterrows()]
    T = {}
    for t, r in df.iterrows():
        gl = res.get(t, [])
        w = sum(1 for x in gl if x[3] > x[4])
        last5 = gl[-5:]
        e = {"s": {k: _r(r.get(k), 3 if (r.get(k) is not None and not pd.isna(r.get(k)) and abs(r.get(k)) < 2) else 1) for k, *_ in CATS if k in df},
             "rk": {k: int(ranks[k][t]) for k in ranks if not pd.isna(ranks[k][t])},
             "rec": [w, len(gl) - w], "conf": conf.get(t), "color": _clean(color.get(t)), "color2": _clean(color2.get(t)),
             "logo": logo.get(t), "abbr": _clean(abbr.get(t)), "games": int(r.get("games_prior") or 0),
             "ppg": _r(np.mean([x[3] for x in gl])) if gl else None, "opp": _r(np.mean([x[4] for x in gl])) if gl else None,
             "last": gl[-8:][::-1], "l5": [sum(1 for x in last5 if x[3] > x[4]), sum(1 for x in last5 if x[3] < x[4])],
             "l5m": _r(np.mean([x[3] - x[4] for x in last5])) if last5 else None,
             "lead": leaders.get(t, [])}
        T[t] = e
    return {"cats": [list(c) for c in CATS], "n": int(len(df)), "T": T}
