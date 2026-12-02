"""Run in a notebook: %run mock_draft.py
Uses saved BPC rankings; this is a draft board, not a prediction model.
Both reliability groups are included and ranked strictly by BPC.
Players without a current-season BPC cannot be ranked by this script.
"""
from pathlib import Path
import pandas as pd

DATA_FOLDER = Path("bpc_results")
NUMBER_OF_PICKS = None  # None = everyone; change to 120, for example.


def build_draft_board(more_reliable, less_reliable, number_of_picks=None):                   #For if the you set how many rounds the draft lasts
    if number_of_picks is not None and (
        not isinstance(number_of_picks, int) or number_of_picks < 1
    ):
        raise ValueError("NUMBER_OF_PICKS must be a positive integer or None.")
    frames = [more_reliable, less_reliable]
    for frame in frames:
        missing = {"Player_ID", "Player", "BPC"} - set(frame.columns)
        if missing:
            raise ValueError(f"Missing columns in rankings: {sorted(missing)}")
    players = pd.concat(frames, ignore_index=True)
    if players.empty:
        raise ValueError("No players found in the saved rankings.")
    if players[["Player_ID", "Player", "BPC"]].isna().any().any():
        raise ValueError("Some players have missing IDs, names, or BPC values.")
    if players["Player_ID"].duplicated().any():
        raise ValueError("Duplicate player IDs: rerun the original ranking script to refresh both lists.")
    players["BPC"] = pd.to_numeric(players["BPC"], errors="raise")
    if not players["BPC"].map(lambda x: float('-inf') < x < float('inf')).all():
        raise ValueError("BPC values must be finite numbers.")
    # Exact BPC ties are ordered alphabetically, then by ID, for repeatability.
    players = players.sort_values(
        ["BPC", "Player", "Player_ID"], ascending=[False, True, True]                              #Sorts the players with the bpc calculation
    )
    if number_of_picks is not None:
        players = players.head(number_of_picks)
    board = players[["Player"]].reset_index(drop=True)
    board.insert(0, "Pick", range(1, len(board) + 1))
    return board


def main():
    paths = [DATA_FOLDER / "more_reliable.csv", DATA_FOLDER / "less_reliable.csv"] #Seperates and saves the more and less reliable based on the BPC
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(
                f"Missing {path}. Run fantasy_basketball_bpc.py successfully first, "
                "then run this script from the same notebook folder."
            )
    board = build_draft_board(*(pd.read_csv(path) for path in paths), NUMBER_OF_PICKS)
    print("NEXT-SEASON DRAFT BOARD — based on saved BPC")                              #Shows the draft board
    print("Both reliability groups included; no future-performance adjustment.\n")
    print(board.to_string(index=False))
    destination = DATA_FOLDER / "mock_draft.csv"
    board.to_csv(destination, index=False)
    print(f"\nSaved to {destination}")


if __name__ == "__main__":
    main()
