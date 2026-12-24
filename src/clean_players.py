# Step 2: Clean the player roster and keep one position group (midfielders).
#
# What "clean" means here:
#   - height/weight are stored as 0 when unknown, which would silently skew
#     any later averages -- we turn those into real missing values (NaN).
#   - we keep only players whose role is "Midfielder", since the project
#     builds its first similarity model on one position group at a time.
#
# This does not yet touch playing time or on-ball actions -- that happens in
# Step 3, once we have a position group to build profiles for.

from pathlib import Path

import pandas as pd

from load_data import load_players

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def clean_players(players: pd.DataFrame) -> pd.DataFrame:
    df = players.copy()

    # 0 is not a real height/weight -- it means "unknown" in this dataset.
    df.loc[df["height"] == 0, "height"] = pd.NA
    df.loc[df["weight"] == 0, "weight"] = pd.NA

    df["birthDate"] = pd.to_datetime(df["birthDate"])

    return df


def main():
    players = load_players()
    cleaned = clean_players(players)

    midfielders = cleaned[cleaned["role_name"] == "Midfielder"].reset_index(drop=True)

    print("=== Cleaning report ===")
    print(f"Players before cleaning: {len(players)}")
    print(f"Height missing (was 0), set to NaN: {(players['height'] == 0).sum()}")
    print(f"Weight missing (was 0), set to NaN: {(players['weight'] == 0).sum()}")

    print("\n=== Position filter ===")
    print(cleaned["role_name"].value_counts().to_string())
    print(f"\nKeeping role_name == 'Midfielder': {len(midfielders)} players")

    print("\n=== Midfielders: missing data after cleaning ===")
    print(midfielders[["height", "weight"]].isna().sum().to_string())

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PROCESSED_DIR / "players_midfielders.csv"
    midfielders.to_csv(out_path, index=False)
    print(f"\nSaved {len(midfielders)} midfielders to {out_path}")


if __name__ == "__main__":
    main()
