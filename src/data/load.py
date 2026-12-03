"""Load the saved raw files (real or demo) for a list of seasons."""
import glob
import json
import os

import pandas as pd

import config
from src.data.cbbd_client import lines_to_dataframe


def _cat(pattern, seasons):
    frames = []
    for s in seasons:
        p = f"{config.DATA_RAW_DIR}/{pattern}_{s}.csv"
        if os.path.exists(p) and os.path.getsize(p) > 2:
            frames.append(pd.read_csv(p, low_memory=False))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def games(seasons):
    return _cat("games", seasons)


def game_teams(seasons):
    return _cat("game_teams", seasons)


def players(seasons):
    return _cat("players", seasons)


def adjusted(seasons):
    return _cat("adjusted", seasons)


def _with_odds_openers(df, season):
    """Use The Odds API openers (scripts/fetch_historical_openers.py) in place
    of CBBD's for a season that has them, so every past season's vs-open test
    uses one source. Games the pull missed keep no opener rather than mixing
    in CBBD's. Seasons without the file keep CBBD's openers."""
    df["open_source"] = "cbbd"
    p = f"{config.DATA_RAW_DIR}/odds_openers_{season}.csv"
    if not os.path.exists(p) or df.empty:
        return df
    op = pd.read_csv(p)[["id", "spread_open", "total_open"]]
    df = df.drop(columns=["market_spread_open_home", "market_total_open"]).merge(op, on="id", how="left")
    df = df.rename(columns={"spread_open": "market_spread_open_home", "total_open": "market_total_open"})
    df["open_source"] = "odds_api"
    return df


def lines(seasons):
    frames = []
    for s in seasons:
        p = f"{config.DATA_RAW_DIR}/lines_raw_{s}.json"
        if os.path.exists(p):
            df = lines_to_dataframe(json.load(open(p)))
            df["season"] = s
            frames.append(_with_odds_openers(df, s))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def saved_seasons():
    return sorted(int(os.path.basename(p)[6:10]) for p in glob.glob(f"{config.DATA_RAW_DIR}/games_*.csv"))
