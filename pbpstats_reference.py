"""Weekly pbpstats reference pull (pbpstats retirement, D11; started 2026-12-10).

CourtSketch, the Discord bot and the data repos no longer read pbpstats: their numbers come from our own play-by-play
engine. This keeps pbpstats' numbers for the same four families as a comparison set, never read by any page:

    reference/pbpstats/<end year>[ps]/team.csv            get-totals Type=Team (one row per team)
    reference/pbpstats/<end year>[ps]/opponent.csv        get-totals Type=Opponent
    reference/pbpstats/<end year>[ps]/players.csv         get-totals Type=Player, league-wide (pbpstats caps it at 500)
    reference/pbpstats/<end year>[ps]/players_by_team.csv get-totals Type=Player per TeamId (every player; a traded
                                                          player has one row per team)
    reference/pbpstats/<end year>[ps]/game_logs/<team_id>.csv      get-game-logs EntityType=Team
    reference/pbpstats/<end year>[ps]/lineups/<team_id>.csv        get-wowy-stats Type=Team (five-man lineups)
    reference/pbpstats/<end year>[ps]/lineups/<team_id>_vs.csv     get-wowy-stats Type=Opponent

The current season is overwritten each run (git keeps the history). A request that fails or comes back empty leaves the
saved file as it was. _pull.json records what was fetched. About 123 requests per season type, 2 s apart.

    python pbpstats_reference.py              # this season (and its playoffs, once pbpstats has them)
    python pbpstats_reference.py 2026         # a given season, by end year
"""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

API = "https://api.pbpstats.com"
OUT = Path("reference/pbpstats")
PAUSE = 2.0
# The header set that works with pbpstats (player_sheets' pbp_gamelogs.py, which pulled these logs daily until 2026-12-10).
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36 Edg/115.0.1901.183",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Cache-Control": "max-age=0",
}


def current_end_year(today=None):
    """The season's end year; rolls over on October 1 (as ~/basketball/season.sh does)."""
    today = today or datetime.now(timezone.utc)
    return today.year + 1 if today.month >= 10 else today.year


def season_label(end_year):
    return f"{end_year - 1}-{str(end_year)[-2:]}"


def get_rows(session, path, params):
    """multi_row_table_data for one request, or None after three tries. pbpstats sometimes answers with an empty
    body or a 5xx that a retry a few seconds later fixes."""
    for attempt in range(3):
        try:
            resp = session.get(f"{API}{path}", params=params, timeout=(10, 90))
            if resp.status_code == 200 and resp.text.strip():
                return resp.json().get("multi_row_table_data") or []
            print(f"  {path} {params}: HTTP {resp.status_code}, {len(resp.text)} bytes")
        except (requests.RequestException, ValueError) as e:
            print(f"  {path} {params}: {e}")
        time.sleep(5 * (attempt + 1))
    return None


def write(rows, path, log, key):
    """Write a non-empty answer; keep the saved file otherwise."""
    if not rows:
        log["kept"].append(key)
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)
    log["written"].append(key)
    return True


def pull(session, end_year, playoffs):
    season, stype = season_label(end_year), ("Playoffs" if playoffs else "Regular Season")
    folder = OUT / f"{end_year}{'ps' if playoffs else ''}"
    log = {"season": season, "season_type": stype, "written": [], "kept": []}
    base = {"Season": season, "SeasonType": stype}

    def fetch(path, **extra):
        rows = get_rows(session, path, {**base, **extra})
        time.sleep(PAUSE)
        return rows

    team = fetch("/get-totals/nba", Type="Team")
    if not team:
        # Nothing played yet (playoffs before April) or pbpstats is down: leave everything as it is.
        print(f"{season} {stype}: no team totals, nothing pulled")
        return None
    write(team, folder / "team.csv", log, "team")
    write(fetch("/get-totals/nba", Type="Opponent"), folder / "opponent.csv", log, "opponent")
    write(fetch("/get-totals/nba", Type="Player"), folder / "players.csv", log, "players")

    by_team = []
    team_ids = sorted({int(r["TeamId"]) for r in team})
    for tid in team_ids:
        rows = fetch("/get-totals/nba", Type="Player", TeamId=str(tid))
        if rows:
            by_team += [{**r, "TeamId": tid} for r in rows]
        else:
            log["kept"].append(f"players_by_team:{tid}")
        logs = get_rows(session, "/get-game-logs/nba", {**base, "EntityType": "Team", "EntityId": str(tid)})
        time.sleep(PAUSE)
        write(logs, folder / "game_logs" / f"{tid}.csv", log, f"game_logs:{tid}")
        for kind, suffix in (("Team", ""), ("Opponent", "_vs")):
            rows = fetch("/get-wowy-stats/nba", TeamId=str(tid), Type=kind)
            write(rows, folder / "lineups" / f"{tid}{suffix}.csv", log, f"lineups{suffix}:{tid}")
    # Only replace the by-team file when every team answered, so it never mixes two pull dates.
    if len({r["TeamId"] for r in by_team}) == len(team_ids):
        write(by_team, folder / "players_by_team.csv", log, "players_by_team")
    else:
        log["kept"].append("players_by_team")

    log["pulled_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (folder / "_pull.json").write_text(json.dumps(log, indent=1) + "\n")
    print(f"{season} {stype}: {len(log['written'])} files written, {len(log['kept'])} kept as saved")
    return log


def main():
    end_year = int(sys.argv[1]) if len(sys.argv) > 1 else current_end_year()
    session = requests.Session()
    session.headers.update(HEADERS)
    results = [pull(session, end_year, False), pull(session, end_year, True)]
    if results[0] is None:
        sys.exit(1)  # the regular season should always answer: fail the run so it shows in Actions


if __name__ == "__main__":
    main()
