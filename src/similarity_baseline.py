# Step 4: Baseline similarity model -- cosine similarity on standardised
# per-90 features.
#
# Why standardise first: cosine similarity compares the *direction* of two
# players' feature vectors, but it still gets dominated by whichever
# feature has the largest raw numbers. passes_p90 ranges roughly 0-100
# while goals_p90 ranges roughly 0-0.6, so without standardising, passing
# volume alone would decide who looks "similar" to whom. Standardising
# (subtract mean, divide by standard deviation) puts every feature on the
# same footing first.
#
# No randomness is involved in this step, so there's no seed to set.

from pathlib import Path

import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

COUNT_FEATURES = [
    "passes", "duels", "fouls", "shots", "offsides", "others_on_ball",
    "crosses", "air_duels", "clearances", "smart_passes", "key_passes",
    "goals", "sliding_tackles", "interceptions",
]
FEATURE_COLUMNS = [f"{c}_p90" for c in COUNT_FEATURES] + ["pass_accuracy_pct", "duel_win_pct"]

TOP_N = 10


def load_feature_matrix():
    """Load the player profiles and return (profiles_df, standardised feature matrix)."""
    profiles = pd.read_csv(PROCESSED_DIR / "player_profiles_midfielders.csv")
    X = profiles[FEATURE_COLUMNS].values
    X_scaled = StandardScaler().fit_transform(X)
    return profiles, X_scaled


def top_n_similar(profiles: pd.DataFrame, sim_matrix, n: int = TOP_N) -> pd.DataFrame:
    """For every player, find the n most similar other players."""
    player_ids = profiles["playerId"].values
    rows = []
    for i, player_id in enumerate(player_ids):
        # Sort this player's row by similarity, highest first, skipping itself.
        order = sim_matrix[i].argsort()[::-1]
        order = order[order != i][:n]
        for rank, j in enumerate(order, start=1):
            rows.append(
                {
                    "playerId": player_id,
                    "rank": rank,
                    "similar_playerId": player_ids[j],
                    "similarity": sim_matrix[i, j],
                }
            )
    return pd.DataFrame(rows)


def main():
    profiles, X_scaled = load_feature_matrix()
    sim_matrix = cosine_similarity(X_scaled)

    top10 = top_n_similar(profiles, sim_matrix, TOP_N)

    out_path = PROCESSED_DIR / "similarity_baseline_top10.csv"
    top10.to_csv(out_path, index=False)
    print(f"Computed top-{TOP_N} similar players for {len(profiles)} midfielders.")
    print(f"Saved to {out_path}")

    # Sanity check: print a few well-known players' top-5 so the results
    # can be eyeballed for whether they make football sense.
    names = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")[["wyId", "shortName"]]
    readable = top10.merge(names, left_on="playerId", right_on="wyId")
    readable = readable.merge(
        names, left_on="similar_playerId", right_on="wyId", suffixes=("", "_similar")
    )

    for query_name in ["C. Eriksen", "D. Tadić", "K. Strootman"]:
        subset = readable[readable["shortName"] == query_name].sort_values("rank").head(5)
        if subset.empty:
            continue
        print(f"\n=== Most similar to {query_name} ===")
        print(subset[["rank", "shortName_similar", "similarity"]].to_string(index=False))


if __name__ == "__main__":
    main()
