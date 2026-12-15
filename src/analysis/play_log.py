"""
Play log for every official play (spreads, totals, props) -- the CBB version
of the CFB model's totals_log / prop grade tracker in one file.

docs/data/play_log.json:
  plays[key] = {market, game, side, (player), first: {at, line}, h: [[at, line, model, edge, grade, official]],
                result, units, final_grade, final_line}
Each run appends one entry per play still live. A play's bet is its last
entry before tip-off; it is graded from final scores (spreads, totals) or
the box score (props) once the game is over. 1 unit at -110 for spreads and
totals; props at the price logged.
"""
import json
import os

import pandas as pd

LOG_PATH = "docs/data/play_log.json"
KEEP_DAYS = 200


def load(path=LOG_PATH):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {"plays": {}, "updated": None}


def save(log, path=LOG_PATH):
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=KEEP_DAYS)
    keep = {}
    for k, v in log.get("plays", {}).items():
        t = pd.to_datetime(v.get("kickoff"), utc=True, errors="coerce")
        if pd.isna(t) or t >= cutoff:
            keep[k] = v
    log["plays"] = keep
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(log, f, indent=1, default=str)


def key_of(row):
    parts = [row["market"], row["home"], row["away"], str(row["kickoff"]), row["side"]]
    if row.get("player"):
        parts += [row["player"], row.get("prop_market", "")]
    return "|".join(parts)


def first_line(log, row):
    p = log.get("plays", {}).get(key_of(row))
    return p["first"]["line"] if p else None


def record_run(log, rows, now_iso):
    """rows: every evaluated play this run (official or not). Only official
    plays start an entry; a logged play that stops being official gets an
    entry marked 0 (dropped at this line)."""
    plays = log.setdefault("plays", {})
    for r in rows:
        k = key_of(r)
        p = plays.get(k)
        if p is None and not r["official"]:
            continue
        if p is None:
            p = plays[k] = {"market": r["market"], "home": r["home"], "away": r["away"], "kickoff": r["kickoff"],
                            "side": r["side"], "player": r.get("player"), "prop_market": r.get("prop_market"),
                            "athleteId": r.get("athleteId"), "home_cbbd": r.get("home_cbbd"), "away_cbbd": r.get("away_cbbd"),
                            "first": {"at": now_iso, "line": r["line"]}, "h": []}
        p["h"].append([now_iso, r["line"], r.get("model"), r["edge"], r["grade"], 1 if r["official"] else 0, r.get("price")])
        # 12/2026: what the page needs to grade later -- matchup grade (props), Model favorite, model win % (spreads)
        if r.get("mu_letter"):
            p["mu"] = r["mu_letter"] if not p.get("mu") or r["official"] else p["mu"]
        if r.get("fav") and r["official"]:
            p["fav"] = 1
        if r.get("win_prob") is not None and r["official"]:
            p["wp"] = r["win_prob"]
        r["new"] = len(p["h"]) == 1
    log["updated"] = now_iso


def _final(p):
    k = pd.to_datetime(p.get("kickoff"), utc=True, errors="coerce")
    h = [x for x in p.get("h") or [] if pd.isna(k) or pd.to_datetime(x[0], utc=True) < k]
    return h[-1] if h else None


def _units(result, price):
    if result == "P":
        return 0.0
    if result == "L":
        return -1.0
    try:
        price = float(price)
    except (TypeError, ValueError):
        price = -110.0
    return round(price / 100 if price > 0 else 100 / abs(price), 4)


VOID_AFTER = pd.Timedelta(hours=18)   # a player missing from a final box this long after tip = did not play
NO_GAME_AFTER = pd.Timedelta(days=3)  # 12/15: a listed game CBBD never shows (that day's schedule is in) = never played


def _find_game(g, p, k):
    """The finished game for a play. CBBD sometimes lists neutral-site games
    with home/away the other way round from the odds feed, so both
    orientations are tried; `flipped` says the scores need swapping."""
    h, a = p.get("home_cbbd") or p["home"], p.get("away_cbbd") or p["away"]
    near = g[(g._start - k).abs() < pd.Timedelta(days=1)]
    m = near[(near.homeTeam == h) & (near.awayTeam == a)]
    if len(m):
        return m.iloc[0], False
    m = near[(near.homeTeam == a) & (near.awayTeam == h)]
    if len(m):
        return m.iloc[0], True
    return None, False


def grade_results(log, games: pd.DataFrame, players: pd.DataFrame = None, now=None):
    """games: CBBD /games rows (homeTeam, awayTeam, homePoints, awayPoints,
    startDate). players: flattened /games/players rows for props.
    Results: W / L / P, V = void (player did not play, 0 units).
    A play whose last entry before tip was no longer official is marked
    dropped (never bet, never graded)."""
    if games is None or games.empty:
        return 0
    now = now or pd.Timestamp.now(tz="UTC")
    g = games.dropna(subset=["homePoints", "awayPoints"]).copy()
    # CBBD lists games not played yet with a 0-0 score (not blank): only grade finished games
    g = g[(pd.to_numeric(g["homePoints"], errors="coerce") + pd.to_numeric(g["awayPoints"], errors="coerce")) > 0]
    if "status" in g.columns:
        g = g[~g["status"].astype(str).str.lower().isin(["scheduled", "in_progress", "inprogress", "live", "postponed", "canceled", "cancelled"])]
    g["_start"] = pd.to_datetime(g["startDate"], utc=True, errors="coerce")
    have_box = players is not None and not players.empty
    if have_box:
        players = players.copy()
        players["_start"] = pd.to_datetime(players["startDate"], utc=True, errors="coerce")
    n = 0
    for p in log.get("plays", {}).values():
        if p.get("result") or p.get("dropped"):
            continue
        k = pd.to_datetime(p["kickoff"], utc=True)
        f = _final(p)
        if not f or not f[5]:
            if k < now and f is not None:
                p["dropped"] = True              # pulled before tip: not a bet
            continue
        game, flipped = _find_game(g, p, k)
        if game is None:
            # One book listed a game that never happened (a placeholder bracket game, a wrong date):
            # if CBBD has finished games that day and this one isn't among them 3+ days later, void it.
            if now - k > NO_GAME_AFTER and ((g._start - k).abs() < pd.Timedelta(hours=12)).sum() >= 5:
                p["result"], p["units"] = "V", 0.0
                p["final_grade"], p["final_line"] = f[4], float(f[1])
                p["void_why"] = "game not found in CBBD (never played or listed under another date)"
                n += 1
            continue                             # not final yet, or not in the schedule pull
        hp, ap = float(game.homePoints), float(game.awayPoints)
        if flipped:
            hp, ap = ap, hp
        line = float(f[1])
        if p["market"] == "spread":
            cover = (hp - ap) + line                     # home spread
            diff = cover if p["side"] == "home" else -cover
        elif p["market"] == "total":
            diff = (hp + ap - line) * (1 if p["side"] == "over" else -1)
        elif p["market"] == "prop" and have_box:
            stat = {"Points": "points", "Rebounds": "rebounds", "Assists": "assists", "Threes": "threes"}.get(p.get("prop_market"))
            box = players[(players["_start"] - game._start).abs() < pd.Timedelta(hours=12)]
            if "gameId" in box.columns and "id" in game.index and pd.notna(game.get("id")):
                box = box[box["gameId"] == game["id"]] if (box["gameId"] == game["id"]).any() else box.iloc[0:0]
            pm = box[box["athleteId"] == p.get("athleteId")] if p.get("athleteId") is not None else box.iloc[0:0]
            if pm.empty:
                # box score for this game is in, he isn't in it, and the game is long over: did not play
                if len(box) and now - k > VOID_AFTER and p.get("athleteId") is not None:
                    p["result"], p["units"] = "V", 0.0
                    p["final_grade"], p["final_line"] = f[4], line
                    p["final_score"] = f"{int(ap)}-{int(hp)}"
                    n += 1
                continue
            val = float(pm.iloc[0][stat])
            p["actual"] = val
            diff = (val - line) * (1 if p["side"] == "over" else -1)
        else:
            continue
        p["result"] = "P" if diff == 0 else ("W" if diff > 0 else "L")
        p["units"] = _units(p["result"], f[6] if len(f) > 6 and p["market"] == "prop" else -110)
        p["final_grade"], p["final_line"] = f[4], line
        p["final_score"] = f"{int(ap)}-{int(hp)}"
        n += 1
    return n


def record(log):
    done = [p for p in log.get("plays", {}).values() if p.get("result") in ("W", "L", "P")]   # voids (V) don't count

    def summ(lst):
        w = sum(p["result"] == "W" for p in lst)
        l = sum(p["result"] == "L" for p in lst)
        u = sum(float(p.get("units") or 0) for p in lst)
        return {"w": w, "l": l, "p": len(lst) - w - l, "units": round(u, 2), "roi": round(u / len(lst) * 100, 1) if lst else None}
    out = {"all": summ(done), "markets": {}, "since": None}
    for m in ("spread", "total", "prop"):
        lst = [p for p in done if p["market"] == m]
        out["markets"][m] = {"all": summ(lst), "grades": {g: summ([p for p in lst if p.get("final_grade") == g]) for g in "ABC"}}
    firsts = [p["first"]["at"] for p in log.get("plays", {}).values() if p.get("first")]
    out["since"] = min(firsts) if firsts else None
    out["history"] = sorted(({k: p.get(k) for k in ("market", "home", "away", "kickoff", "side", "player", "prop_market",
                                                     "final_line", "final_grade", "result", "units", "final_score", "actual")}
                             for p in done), key=lambda r: r["kickoff"], reverse=True)
    return out


def tracker(log, provisional=None):
    """Every play the model has made official, for the site's Tracker (12/2026):
    pending, graded, voided and dropped, newest first, compact keys. `id` matches
    the dashboard's own play id (market|home|away|kickoff|side|player|prop_market) so a bet
    tracked with +TRK can be graded from it. Pre-launch plays (Nov 17-19) come
    along flagged pre=1 and are never in the record."""
    rows = []
    for src, pre in ((log, 0), (provisional or {}, 1)):
        for p in (src.get("plays") or {}).values():
            h = p.get("h") or []
            if not h:
                continue
            f = _final(p) or h[-1]
            dropped = bool(p.get("dropped")) or (not p.get("result") and f[5] == 0)
            r = p.get("result")
            st = "void" if r == "V" else ("graded" if r in ("W", "L", "P") else ("dropped" if dropped else "pending"))
            rows.append({
                "id": "|".join([p["market"], p["home"], p["away"], str(p["kickoff"]), p["side"], p.get("player") or "", p.get("prop_market") or ""]),
                "m": p["market"], "home": p["home"], "away": p["away"], "ko": p["kickoff"], "side": p["side"],
                "pl": p.get("player"), "pm": p.get("prop_market"),
                "l0": h[0][1], "l1": p.get("final_line", f[1]), "g0": h[0][4], "g": p.get("final_grade") or f[4],
                "md": f[2], "ed": f[3], "pr": f[6] if len(f) > 6 else None,
                "r": r, "u": p.get("units"), "sc": p.get("final_score"), "act": p.get("actual"),
                "st": st, "pre": pre, "at": (p.get("first") or {}).get("at"),
                "mu": p.get("mu"), "fav": p.get("fav"), "wp": p.get("wp"), "rg": p.get("regraded"),
            })
    rows.sort(key=lambda x: (x["ko"], x["at"] or ""), reverse=True)
    return rows


def changes(log, run_at: str, prev_at: str = None):
    """What changed at the latest run for plays still to tip (12/2026, CFB's 'since the last model
    run'): new official plays, plays dropped, line moves and grade changes, vs the run before."""
    out = []
    now = run_at
    for p in (log.get("plays") or {}).values():
        h = p.get("h") or []
        if not h or str(p.get("kickoff")) <= now[:19] or h[-1][0] != run_at:
            continue
        cur, prev = h[-1], (h[-2] if len(h) > 1 else None)
        base = {k: p.get(k) for k in ("market", "home", "away", "kickoff", "side", "player", "prop_market")}
        if prev is None:
            if cur[5]:
                out.append({**base, "what": "new", "line": cur[1], "grade": cur[4], "edge": cur[3]})
            continue
        if prev[5] and not cur[5]:
            out.append({**base, "what": "dropped", "line": cur[1], "was": prev[1], "grade": prev[4]})
        elif not prev[5] and cur[5]:
            out.append({**base, "what": "back", "line": cur[1], "grade": cur[4], "edge": cur[3]})
        elif cur[5]:
            if cur[1] != prev[1]:
                out.append({**base, "what": "line", "line": cur[1], "was": prev[1], "grade": cur[4], "was_grade": prev[4]})
            elif cur[4] != prev[4]:
                out.append({**base, "what": "grade", "line": cur[1], "grade": cur[4], "was_grade": prev[4]})
    return out
