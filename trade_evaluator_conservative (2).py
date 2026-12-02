"""Standalone conservative fantasy trade evaluator.
Install: pip install nba_api pandas
Jupyter: %run trade_evaluator_conservative.py
Trade value = BPC minus population SD of ALL games.
Matches NBA_Fantasy_BPC_Custom_Scoring.py, including stacked bonuses,
keeping games exactly 10 above the raw average, and rounding to 2 decimals.
"""
from pathlib import Path
import pandas as pd
from nba_api.stats.endpoints import leaguegamelog

SEASON = "2026-27"
PREVIOUS_SEASON = "2025-26"
MIN_PARTICIPATION = 0.60
OUTLIER_MARGIN = 10
INJURY_FILE = Path("injuries.csv")


def fetch_logs(season, kind):
    """Fetch regular-season game logs; kind is 'P' (players) or 'T' (teams)."""
    return leaguegamelog.LeagueGameLog(                                                          #Gets the data from nba_apt.stats
        season=season,
        season_type_all_star="Regular Season",
        player_or_team_abbreviation=kind,
        timeout=60,
    ).league_game_log.get_data_frame()


SCORING_DEFAULTS = [                                                  #sets the legues default scoring setting the (most common one)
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


def ask_scoring():                                                                           #Input your legues settings if different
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


def score_games(df, scoring):                                                           #Converts the players fantasy score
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


def calculate_bpc(logs, scoring):                                              #sets up the BPC
    """Compute each player's BPC after removing unusually high games."""
    if logs.empty:
        return pd.DataFrame(columns=["PLAYER_ID", "PLAYER_NAME", "TEAM_ID",
                                     "games_played", "raw_average", "BPC",
                                     "games_used", "games_removed", "standard_deviation", "conservative_projection"])
    required = {"PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "GAME_ID"}
    if not required.issubset(logs.columns):
        raise ValueError(f"Missing player-log columns: {required - set(logs.columns)}")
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


import difflib
import json
import re
import unicodedata
from datetime import datetime, timezone


def normalize_name(value):                                                                         #For spelling and capitals to make it easyier to input
    value = unicodedata.normalize("NFKD", str(value))
    return "".join(c for c in value.casefold() if c.isalnum() and not unicodedata.combining(c))


def minutes_number(value):                                                         #For minutes played       
    """Accept numeric minutes or MM:SS; preserve missing minutes as NaN."""
    if isinstance(value, str) and ":" in value:
        try:
            minutes, seconds = value.split(":")
            return float(minutes) + float(seconds) / 60
        except ValueError:
            return float("nan")
    return pd.to_numeric(value, errors="coerce")


def prepare_data(players, teams, scoring):                                      #Sets up the evaluation for each players stats
    players = players.copy().drop_duplicates(["PLAYER_ID", "GAME_ID"])
    players["GAME_DATE"] = pd.to_datetime(players["GAME_DATE"], errors="raise")
    summary = calculate_bpc(players, scoring).merge(team_game_counts(teams), on="TEAM_ID", how="left")
    summary["participation"] = summary["games_played"] / summary["team_games"]
    summary["reliability"] = summary["participation"].map(
        lambda p: "Unknown" if pd.isna(p) else "More reliable" if p >= MIN_PARTICIPATION else "Less reliable")
    players["minutes_numeric"] = players["MIN"].map(minutes_number)
    minutes = players.groupby("PLAYER_ID")["minutes_numeric"].mean().rename("avg_minutes")
    summary = summary.merge(minutes, on="PLAYER_ID", how="left")
    summary["name_key"] = summary["PLAYER_NAME"].map(normalize_name)
    games = score_games(players, scoring)
    return summary, games


def choose_player(query, summary):                                                                              #Asking what player
    key = normalize_name(query)
    if not key:
        return None
    matches = summary[summary["name_key"] == key]
    if len(matches) == 1:
        return matches.iloc[0]["PLAYER_ID"]
    if matches.empty:
        matches = summary[summary["name_key"].str.contains(key, regex=False)]
    if matches.empty:
        suggestions = difflib.get_close_matches(key, summary["name_key"].tolist(), n=8, cutoff=0.45)
        matches = summary[summary["name_key"].isin(suggestions)]
    matches = matches.sort_values("PLAYER_NAME").head(15)
    if matches.empty:
        print("No matching player with games in this season. Check the spelling or season.")
        return None
    print("Choose a player (suggestions are never selected automatically):")
    for i, (_, row) in enumerate(matches.iterrows(), 1):
        print(f"  {i}. {row['PLAYER_NAME']} (ID {row['PLAYER_ID']})")
    while True:
        answer = input("Player number, or Enter to retype the name: ").strip()
        if not answer:
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(matches):
            return matches.iloc[int(answer)-1]["PLAYER_ID"]
        print("Enter a displayed number.")


def ask_side(label, summary, blocked=()):
    selected = []
    print(f"\n{label}: enter up to 3 players, ONE NAME AT A TIME.")
    while len(selected) < 3:
        query = input(f"Player {len(selected)+1} (Enter when finished): ").strip()
        if not query:
            if selected:
                break
            print("Enter at least one player.")
            continue
        player_id = choose_player(query, summary)
        if player_id is None:
            continue
        if player_id in selected or player_id in blocked:
            print("That player is already included in this trade. Choose someone else.")
            continue
        selected.append(player_id)
        name = summary.loc[summary["PLAYER_ID"] == player_id, "PLAYER_NAME"].iloc[0]
        print(f"Added: {name}")
    return selected


def show_side(label, ids, summary, games):
    selected = summary.set_index("PLAYER_ID").loc[ids].reset_index()
    selected = selected.sort_values("conservative_projection", ascending=False)
    print(f"\n=== {label} ===")
    columns = ["PLAYER_NAME", "conservative_projection", "BPC", "standard_deviation",
               "avg_minutes", "games_played", "games_removed", "reliability"]
    print(selected[columns].rename(columns={
        "PLAYER_NAME": "Player", "conservative_projection": "Trade value",
        "standard_deviation": "SD", "avg_minutes": "Avg minutes",
        "games_played": "GP", "games_removed": "Excluded", "reliability": "Reliability"
    }).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    recent_tables = []
    for _, player in selected.iterrows():
        recent = games[games["PLAYER_ID"] == player["PLAYER_ID"]].sort_values("GAME_DATE", ascending=False).head(5).copy()
        recent["GAME_DATE"] = recent["GAME_DATE"].dt.strftime("%Y-%m-%d")
        recent["side"] = label
        recent_tables.append(recent)
        print(f"\n{player['PLAYER_NAME']}: last {len(recent)} games, newest first (including high games)")
        print(recent[["GAME_DATE", "MATCHUP", "fantasy_points"]].to_string(
            index=False, float_format=lambda x: f"{x:.2f}"))
    selected["side"] = label
    return selected, pd.concat(recent_tables, ignore_index=True)


def trade_totals(sending, receiving):                                                #Shows what the points your sending and reciving is based on BPC
    sent = round(float(sending["conservative_projection"].sum()), 2)
    received = round(float(receiving["conservative_projection"].sum()), 2)
    return sent, received, round(received - sent, 2)


def main():                                  #Compares the players stats from last 5 games, their BPC and shows the difference for the user to compare and judge
    print("CONSERVATIVE FANTASY TRADE EVALUATOR")
    print("Trade value = filtered fantasy average (BPC) minus SD of ALL games.")
    print("DD, TD and QD bonuses stack, matching your BPC program.")
    while True:
        season = input(f"Season [{SEASON}]: ").strip() or SEASON
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}", season) and int(season[-2:]) == (int(season[:4])+1) % 100:
            break
        print("Use a season such as 2026-27.")
    scoring = ask_scoring()
    try:
        print(f"Downloading {season} player games (up to 60 seconds)...", flush=True)
        players = fetch_logs(season, "P")
        print("Downloading team games (up to 60 seconds)...", flush=True)
        teams = fetch_logs(season, "T")
    except Exception as exc:
        print(f"\nNBA download failed: {type(exc).__name__}: {exc}")
        print("No trade evaluated. Try again later; NBA access can fail even on a working kernel.")
        return
    if players.empty or teams.empty:
        print("No games returned. Check the season; no trade evaluated.")
        return
    fetched_at = datetime.now(timezone.utc).isoformat()
    summary, games = prepare_data(players, teams, scoring)
    print(f"Loaded {len(summary)} players through {games['GAME_DATE'].max():%Y-%m-%d}.")
    while True:
        sending_ids = ask_side("SENDING", summary)
        receiving_ids = ask_side("RECEIVING", summary, sending_ids)
        sending, sent_games = show_side("SENDING", sending_ids, summary, games)
        receiving, received_games = show_side("RECEIVING", receiving_ids, summary, games)
        sent, received, difference = trade_totals(sending, receiving)
        print("\n=== TRADE COMPARISON ===")
        print(f"Sending total:   {sent:.2f}")
        print(f"Receiving total: {received:.2f}")
        print(f"Net value received: {difference:+.2f}")
        if difference > 0:
            print("The receiving side has the higher total conservative value.")
        elif difference < 0:
            print("The sending side has the higher total conservative value.")
        else:
            print("The two sides have equal conservative value at displayed precision.")
        print("\nThese are sums of player per-game values, not predicted weekly totals.")
        print("BPC - SD is a cautious rating, not a confidence bound or guaranteed minimum.")
        print("The model does not adjust for future injuries, schedules, roles or roster replacements.")
        print("Reliability uses games played / latest team's games, matching your BPC code;")
        print("this is approximate for traded players. One game's SD is zero, not proof of consistency.")
        if len(sending_ids) != len(receiving_ids):
            print("UNEQUAL PLAYER COUNTS: account for the player you would add/drop for the extra roster slot.")
        if any(pd.concat([sending, receiving])["reliability"] != "More reliable"):
            print("At least one selected player has limited or unknown participation; treat their value cautiously.")
        folder = Path("trade_results") / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        folder.mkdir(parents=True, exist_ok=True)
        pd.concat([sending, receiving]).drop(columns="name_key").to_csv(folder / "trade_summary.csv", index=False)
        pd.concat([sent_games, received_games]).to_csv(folder / "last_five_games.csv", index=False)
        players.to_csv(folder / "source_player_logs.csv", index=False)
        teams.to_csv(folder / "source_team_logs.csv", index=False)
        settings = {"season": season, "scoring": scoring, "source": "stats.nba.com/stats/leaguegamelog via swar/nba_api",
                    "fetched_at_utc": fetched_at, "outlier_margin": OUTLIER_MARGIN,
                    "outlier_rule": "exclude fantasy_points > raw_average + 10",
                    "sd_ddof": 0, "min_participation": MIN_PARTICIPATION,
                    "bonuses_stack": True, "ejection_scoring_applied": False,
                    "sending_total": sent, "receiving_total": received, "net_received": difference}
        (folder / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
        print(f"\nSaved results, scoring settings and source data to: {folder.resolve()}")
        if input("\nEvaluate another trade with the same data/settings? [y/N]: ").strip().lower() not in {"y", "yes"}:
            break


if __name__ == "__main__":
    main()
