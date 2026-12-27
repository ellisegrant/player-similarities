# Deliberately self-contained: this mirrors a few small, pure functions from
# src/similarity_baseline.py and src/stability.py (FEATURE_COLUMNS,
# top_n_similar, jaccard_overlap, similarity_from_features).
#
# Why duplicated instead of imported: this backend is deployed on its own
# (see app/backend/ in the deployment setup), and a deployed function's
# filesystem can't reliably be assumed to include files from outside its
# project root in a monorepo. Keeping these few functions local removes
# that risk entirely. They must stay identical to src/ -- if either
# similarity_baseline.py or stability.py changes these functions, mirror
# the change here too.

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

COUNT_FEATURES = [
    "passes", "duels", "fouls", "shots", "offsides", "others_on_ball",
    "crosses", "air_duels", "clearances", "smart_passes", "key_passes",
    "goals", "sliding_tackles", "interceptions",
]
FEATURE_COLUMNS = [f"{c}_p90" for c in COUNT_FEATURES] + ["pass_accuracy_pct", "duel_win_pct"]


def top_n_similar(profiles: pd.DataFrame, sim_matrix, n: int = 10) -> pd.DataFrame:
    player_ids = profiles["playerId"].values
    rows = []
    for i, player_id in enumerate(player_ids):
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


def jaccard_overlap(top10: pd.DataFrame, baseline_top10: pd.DataFrame) -> pd.DataFrame:
    a = top10.groupby("playerId")["similar_playerId"].apply(set)
    b = baseline_top10.groupby("playerId")["similar_playerId"].apply(set)
    common_players = a.index.intersection(b.index)

    rows = []
    for player_id in common_players:
        set_a, set_b = a[player_id], b[player_id]
        overlap = len(set_a & set_b) / len(set_a | set_b)
        rows.append({"playerId": player_id, "jaccard": overlap})
    return pd.DataFrame(rows)


def similarity_from_features(profiles: pd.DataFrame, feature_cols: list) -> np.ndarray:
    X = profiles[feature_cols].values
    X_scaled = StandardScaler().fit_transform(X)
    return cosine_similarity(X_scaled)
