# pbpstats reference set

A comparison set, **never read by any page or command**. CourtSketch, the Discord bot and the data repos
(player_sheets, site_data) take every play-by-play number from our own engine since December 2026 (the pbpstats
retirement). This folder keeps pbpstats' own numbers for the same four families, so the two can be compared when
something looks off, and as a check on drift in either one.

Written weekly, Mondays, by `pbpstats_reference.py` (`.github/workflows/actionscript.yaml`). The current season is
overwritten each run; git keeps every earlier pull.

| File | pbpstats request |
|---|---|
| `<end year>[ps]/team.csv` | `get-totals` Type=Team |
| `<end year>[ps]/opponent.csv` | `get-totals` Type=Opponent |
| `<end year>[ps]/players.csv` | `get-totals` Type=Player, league-wide (capped at 500 players) |
| `<end year>[ps]/players_by_team.csv` | `get-totals` Type=Player per TeamId (every player, one row per team) |
| `<end year>[ps]/game_logs/<team_id>.csv` | `get-game-logs` EntityType=Team |
| `<end year>[ps]/lineups/<team_id>.csv`, `_vs.csv` | `get-wowy-stats` Type=Team / Opponent (five-man lineups) |
| `<end year>[ps]/_pull.json` | what the last run wrote, and what it kept because pbpstats didn't answer |

## Past seasons

The last daily pbpstats copies of every past season are in git history, at the commit just before each family moved to
the engine:

| Family | Repo | Commit (last pbpstats version) |
|---|---|---|
| Team per-game files (`teamgame_report/`) | player_sheets | `ff9c0090cd` |
| Team season totals (`team_totals/`) | player_sheets | `a8f617a17f` |
| Player season totals (`gen_totals/*_pbp.csv`, `year_totals/`) | player_sheets | `5e6688b003` |
| Five-man lineups (`lineups/data/`) | player_sheets | `b9530b9f87` |
| Team game logs (`game_report/team/`) | player_sheets | the current files (the pull stopped 2026-12-10) |
| Shot zones, possessions, passing, team shot zones, WOWY player files | site_data | `1c74eba4` |

## Reading it

pbpstats is a reference, not the truth. Known differences, so only new drift stands out:
- 2025-26 DefPoss is one too high in about 75% of games.
- 2026-27 possessions run about 0.43 per team-game high, and putbacks about 70% low.
- Heaves count as threes from 2025-26.
- Technical free-throw trips lost their label in 2026-27.
- Its 2021-22 box score is off by one on about 7% of team-games.

The full list is in CourtSketch's `docs/pbpstats_retirement_scope.md` (D11).

The per-player on/off files in `data/` were this repo's old output (several pulls a night until 2026-12-10). They fed
CourtSketch's Player Shift, Teammate Shift and Rating Shift pages, which now open Player WOWY. They are no longer updated.
