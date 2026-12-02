"""Conservative NBA fantasy rankings using swar/nba_api.

Includes original BPC rankings and separate BPC - 1 x SD rankings.
Standard deviation uses ALL player games, including excluded high games.

Install: pip install nba_api pandas
Run: python NBA_Fantasy_BPC_Custom_Scoring.py
Optional injury input: injuries.csv with player_id,player_name,status,expected_return
"""
from pathlib import Path
import pandas as pd
from nba_api.stats.endpoints import leaguegamelog

SEASON = "2026-27"
PREVIOUS_SEASON = "2025-26"
MIN_PARTICIPATION = 0.60
OUTLIER_MARGIN = 10
INJURY_FILE = Path("injuries.csv")


def fetch_logs(season, kind):                                                             #Gets the game log data from the api
    """Fetch regular-season game logs; kind is 'P' (players) or 'T' (teams)."""
    return leaguegamelog.LeagueGameLog(
        season=season,
        season_type_all_star="Regular Season",
        player_or_team_abbreviation=kind,
        timeout=60,
    ).league_game_log.get_data_frame()


SCORING_DEFAULTS = [                                     #Sets the scoring defaults
    ("FGM", "Field goals made", 2),
    ("FGA", "Field goals attempted", -1),
    ("FTM", "Free throws made", 1),
    ("FTA", "Free throws attempted", -1),
    ("FG3M", "Three-pointers made", 1),
    ("REB", "Rebounds", 1),
    ("AST", "Assists", 2),
    ("STL", "Steals", 4),
    ("BLK", "Blocks", 4),
    ("TOV", "Turnovers", -2),
    ("EJECTION", "Ejections", -1),
    ("DD", "Double-doubles", 5),
    ("TD", "Triple-doubles", 15),
    ("QD", "Quadruple-doubles", 15),
    ("PTS", "Points", 1),
]

                      
def ask_scoring():                                                                           #Import your legue scoring settings
    """Ask once per run; pressing Enter keeps the displayed default."""
    print("\nENTER YOUR FANTASY SCORING SETTINGS")
    print("Press Enter to keep a default. Use negative numbers for penalties.\n")
    scoring = {}
    for stat, label, default in SCORING_DEFAULTS:
        while True:
            try:
                answer = input(f"{label} ({stat}) [{default}]: ").strip()
                value = float(answer) if answer else float(default)
                if not __import__("math").isfinite(value):
                    raise ValueError("Value must be finite")
                scoring[stat] = value
                break
            except ValueError:
                print("Please enter a valid number, such as 2, -1, or 0.5.")
    print("\nScoring settings saved for this run.\n")
    if scoring["EJECTION"] != 0:
        print("NOTE: Basic NBA game logs do not identify ejections, so the ejection penalty")
        print("cannot be applied from this data source. Other categories are calculated.\n")
    return scoring


def score_games(df, scoring):                                                                 #Converts to fanatasy points
    """Calculate custom fantasy scores from NBA game-log statistics."""
    df = df.copy()
    stats = ["PTS", "FGM", "FGA", "FTM", "FTA", "FG3M",
             "REB", "AST", "STL", "BLK", "TOV"]
    for stat in stats:
        df[stat] = pd.to_numeric(df[stat], errors="coerce").fillna(0)
    doubles = (df[["PTS", "REB", "AST", "STL", "BLK"]] >= 10).sum(axis=1)
    df["fantasy_points"] = sum(df[stat] * scoring[stat] for stat in stats)
    # Bonuses stack, matching the previous program's behavior.
    df["fantasy_points"] += (
        scoring["DD"] * (doubles >= 2).astype(int)
        + scoring["TD"] * (doubles >= 3).astype(int)
        + scoring["QD"] * (doubles >= 4).astype(int)
    )
    # Ejection data is unavailable from LeagueGameLog: no fabricated penalty.
    return df


def calculate_bpc(logs, scoring):                                                                  #the function for the BPC
    """Compute each player's BPC after removing unusually high games."""
    if logs.empty:
        return pd.DataFrame(columns=["PLAYER_ID", "PLAYER_NAME", "TEAM_ID",
                                     "games_played", "raw_average", "BPC",
                                     "games_used", "games_removed", "standard_deviation", "conservative_projection"])
    required = {"PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "GAME_ID"}
    if not required.issubset(logs.columns):
        raise ValueError(f"Missing player-log columns: {required - set(logs.columns)}")         #For players who don't have game logs
    logs = score_games(logs, scoring).drop_duplicates(["PLAYER_ID", "GAME_ID"])
    results = []
    for player_id, group in logs.groupby("PLAYER_ID"):
        # Latest team handles players traded during the season.
        group = group.sort_values("GAME_DATE")
        raw_avg = group["fantasy_points"].mean()
        kept = group[group["fantasy_points"] <= raw_avg + OUTLIER_MARGIN]
        results.append({
            "PLAYER_ID": player_id,
            "PLAYER_NAME": group.iloc[-1]["PLAYER_NAME"],
            "TEAM_ID": group.iloc[-1]["TEAM_ID"],
            "games_played": len(group),
            "raw_average": round(raw_avg, 2),
            "BPC": round(kept["fantasy_points"].mean(), 2),
            "games_used": len(kept),
            "games_removed": len(group) - len(kept),
            # SD uses every game, including those excluded from BPC.
            # Population SD is 0 for a player with one game.
            "standard_deviation": round(group["fantasy_points"].std(ddof=0), 2),
            "conservative_projection": round(kept["fantasy_points"].mean() - group["fantasy_points"].std(ddof=0), 2),
        })
    return pd.DataFrame(results)


def team_game_counts(team_logs):
    return team_logs.groupby("TEAM_ID")["GAME_ID"].nunique().rename("team_games")


def ranked(df):
    df = df.sort_values(["BPC", "games_played"], ascending=[False, False]).reset_index(drop=True) #Ranks the players
    df.insert(0, "rank", range(1, len(df) + 1))
    return df


def ranked_conservative(df):                                                                      #A more conserivatve calculation based on the games player
    """Rank by BPC minus one population SD; preserve original BPC ranks separately."""
    df = df.sort_values(["conservative_projection", "BPC", "games_played"],
                        ascending=[False, False, False]).reset_index(drop=True)
    df.insert(0, "rank", range(1, len(df) + 1))
    return df


def main():
    scoring = ask_scoring()
    print(f"Fetching {SEASON} NBA player and team games...")
    players = fetch_logs(SEASON, "P")
    teams = fetch_logs(SEASON, "T")
    if players.empty or teams.empty:
        raise RuntimeError("No current-season logs returned. Check season and NBA API access.")

    current = calculate_bpc(players, scoring).merge(team_game_counts(teams), on="TEAM_ID", how="left")
    current["participation"] = current["games_played"] / current["team_games"]
    reliable = ranked(current[current["participation"] >= MIN_PARTICIPATION].copy())        #Checks there minutes played
    less_reliable = ranked(current[current["participation"] < MIN_PARTICIPATION].copy())
    reliable_conservative = ranked_conservative(current[current["participation"] >= MIN_PARTICIPATION].copy()) #S2 seperates the players who play more from players who play less. Judges them as safer picks
    less_reliable_conservative = ranked_conservative(current[current["participation"] < MIN_PARTICIPATION].copy()) #S2 seperates the players who play less but maybe have more upside though unreliable.
    reliable_conservative.to_csv("reliable_conservative_rankings.csv", index=False) #saves files
    less_reliable_conservative.to_csv("less_reliable_conservative_rankings.csv", index=False) #saves files
    reliable.to_csv("reliable_players.csv", index=False)
    less_reliable.to_csv("less_reliable_players.csv", index=False)

    columns = ["rank", "PLAYER_NAME", "BPC", "raw_average", "games_played",         #How the list is displayed
               "team_games", "participation", "games_removed",
               "standard_deviation", "conservative_projection"]
    print("\n=== RELIABLE PLAYERS (60%+ OF TEAM GAMES) ===")
    print(reliable[columns].to_string(index=False))
    print("\n=== LESS RELIABLE PLAYERS (UNDER 60%) ===")
    print(less_reliable[columns].to_string(index=False))

    print("\n=== RELIABLE PLAYERS: CONSERVATIVE PROJECTION RANKING (BPC - 1 x SD) ===")
    print(reliable_conservative[columns].to_string(index=False))
    print("\n=== LESS RELIABLE PLAYERS: CONSERVATIVE PROJECTION RANKING (BPC - 1 x SD) ===")
    print(less_reliable_conservative[columns].to_string(index=False))

    if INJURY_FILE.exists():                                                            #checks for injuryed players you upload
        injuries = pd.read_csv(INJURY_FILE)
        needed = {"player_id", "player_name", "status", "expected_return"}
        if not needed.issubset(injuries.columns):
            raise ValueError(f"injuries.csv missing columns: {needed - set(injuries.columns)}")
        print(f"\nFetching {PREVIOUS_SEASON} player logs for injured players...")
        previous = calculate_bpc(fetch_logs(PREVIOUS_SEASON, "P"), scoring)
        injured = injuries.merge(previous, left_on="player_id", right_on="PLAYER_ID", how="left")
        injured = injured.sort_values("BPC", ascending=False, na_position="last").reset_index(drop=True)
        injured.insert(0, "rank", range(1, len(injured) + 1))
        injured.to_csv("injured_players.csv", index=False)
        print("\n=== INJURED PLAYERS (PREVIOUS SEASON BPC) ===")
        print(injured[["rank", "player_name", "status", "expected_return", "BPC", "games_played"]].to_string(index=False))
    else:
        print("\nNo injuries.csv found: injury rankings skipped (no return dates invented).")

    print("\nFour ranking CSV files saved in the current folder (plus injured_players.csv if supplied).")


if __name__ == "__main__":
    main()

