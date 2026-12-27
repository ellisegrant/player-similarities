# Step 6: Stability experiments.
#
# This is the heart of the project's research question: holding the
# underlying match data fixed, how much does a player's top-10 "most
# similar" list change when we perturb one modelling choice at a time?
#
#   6a. Remove a random slice of matches and rebuild each player's profile
#       from what's left, repeated many times.
#   6b. Change the minimum-minutes threshold that decides who's eligible
#       to appear in the comparison at all.
#   6c. Drop one feature group at a time (passing / defensive / attacking
#       / other) from the baseline's 16 features.
#   6d. Compare the baseline (cosine) and alternative (PCA + Euclidean)
#       methods across every player, not just the two examples from Step 5.
#
# Each experiment is compared back to the Step 4 baseline using the
# Jaccard overlap of the two top-10 sets:
#   Jaccard(A, B) = |A intersect B| / |A union B|
# which is 1.0 for identical top-10 lists and 0.0 for completely
# different ones.
#
# Randomness is used only in 6a (which matches to drop), so we fix a seed
# there for reproducibility; nothing else in this file is random.

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

from build_profiles import (
    COUNT_FEATURES,
    build_profiles,
    count_actions,
    get_events_cached,
    get_minutes_long_cached,
)
from similarity_baseline import FEATURE_COLUMNS, top_n_similar

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

SEED = 42
N_RESAMPLE_REPEATS = 20
DROP_FRACTION = 0.2  # fraction of matches removed per repeat, in experiment 6a
BASELINE_MIN_MINUTES = 900
ALT_THRESHOLDS = [450, 600, 1200, 1500]

FEATURE_GROUPS = {
    "passing": ["passes_p90", "smart_passes_p90", "crosses_p90", "key_passes_p90", "pass_accuracy_pct"],
    "defensive": ["duels_p90", "air_duels_p90", "sliding_tackles_p90", "interceptions_p90", "clearances_p90", "duel_win_pct"],
    "attacking": ["shots_p90", "goals_p90"],
    "other": ["fouls_p90", "offsides_p90", "others_on_ball_p90"],
}


def jaccard_overlap(top10: pd.DataFrame, baseline_top10: pd.DataFrame) -> pd.DataFrame:
    """Per-player Jaccard overlap between two top-10 tables (same format as
    similarity_baseline.top_n_similar's output). Players missing from
    either side are skipped (can't compute an overlap for them)."""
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


def build_profiles_for_players(player_ids: set, excluded_match_ids: set = frozenset()) -> pd.DataFrame:
    """Rebuild the full per-90 profile table for player_ids, optionally as
    if excluded_match_ids had never been played. Reuses the Step 3 caches,
    so this does not re-read any raw JSON."""
    minutes_long = get_minutes_long_cached(player_ids)
    if excluded_match_ids:
        minutes_long = minutes_long[~minutes_long["matchId"].isin(excluded_match_ids)]
    minutes = minutes_long.groupby("playerId")["minutes_played"].sum().reset_index()

    events = get_events_cached(player_ids)
    if excluded_match_ids:
        events = events[~events["matchId"].isin(excluded_match_ids)]
    counts = count_actions(events, player_ids)

    return build_profiles(counts, minutes)


def experiment_resample_matches(baseline_profiles: pd.DataFrame, baseline_top10: pd.DataFrame) -> pd.DataFrame:
    """6a: drop a random 20% of matches, rebuild profiles for the same 602
    baseline players from what's left, and see how much their top-10
    changes -- repeated 20 times to get a distribution, not a one-off."""
    player_ids = set(baseline_profiles["playerId"])

    # All match IDs that appear anywhere in the cached minutes/events data.
    all_match_ids = get_minutes_long_cached(player_ids)["matchId"].unique()
    rng = np.random.default_rng(SEED)

    results = []
    for repeat in range(N_RESAMPLE_REPEATS):
        n_drop = int(len(all_match_ids) * DROP_FRACTION)
        dropped = set(rng.choice(all_match_ids, size=n_drop, replace=False))

        resampled_profiles = build_profiles_for_players(player_ids, excluded_match_ids=dropped)
        # Keep the same 602 players as the baseline, regardless of how
        # their minutes changed in this resample -- we're isolating the
        # effect of noisier per-90 estimates, not population turnover.
        resampled_profiles = resampled_profiles[resampled_profiles["playerId"].isin(player_ids)]
        resampled_profiles = resampled_profiles.set_index("playerId").loc[baseline_profiles["playerId"]].reset_index()

        sim_matrix = similarity_from_features(resampled_profiles, FEATURE_COLUMNS)
        top10 = top_n_similar(resampled_profiles, sim_matrix)

        overlap = jaccard_overlap(top10, baseline_top10)
        overlap["experiment"] = "6a_resample_matches"
        overlap["variant"] = f"repeat_{repeat}"
        results.append(overlap)
        print(f"  resample repeat {repeat + 1}/{N_RESAMPLE_REPEATS}: "
              f"mean Jaccard = {overlap['jaccard'].mean():.3f}")

    return pd.concat(results, ignore_index=True)


def experiment_minutes_threshold(all_midfielder_profiles: pd.DataFrame, baseline_top10: pd.DataFrame) -> pd.DataFrame:
    """6b: change which players are eligible to be compared at all, by
    raising or lowering the minimum-minutes cutoff."""
    results = []
    for threshold in ALT_THRESHOLDS:
        pool = all_midfielder_profiles[all_midfielder_profiles["minutes_played"] >= threshold].reset_index(drop=True)

        sim_matrix = similarity_from_features(pool, FEATURE_COLUMNS)
        top10 = top_n_similar(pool, sim_matrix)

        overlap = jaccard_overlap(top10, baseline_top10)
        overlap["experiment"] = "6b_minutes_threshold"
        overlap["variant"] = f"{threshold}min"
        results.append(overlap)
        print(f"  threshold {threshold} min ({len(pool)} players eligible): "
              f"mean Jaccard = {overlap['jaccard'].mean():.3f} (n={len(overlap)} comparable players)")

    return pd.concat(results, ignore_index=True)


def experiment_feature_groups(baseline_profiles: pd.DataFrame, baseline_top10: pd.DataFrame) -> pd.DataFrame:
    """6c: drop one feature group at a time and see how much the top-10
    list depends on that group being included."""
    results = []
    for group_name, group_cols in FEATURE_GROUPS.items():
        remaining_cols = [c for c in FEATURE_COLUMNS if c not in group_cols]

        sim_matrix = similarity_from_features(baseline_profiles, remaining_cols)
        top10 = top_n_similar(baseline_profiles, sim_matrix)

        overlap = jaccard_overlap(top10, baseline_top10)
        overlap["experiment"] = "6c_drop_feature_group"
        overlap["variant"] = f"drop_{group_name}"
        results.append(overlap)
        print(f"  drop '{group_name}' ({len(group_cols)} features): "
              f"mean Jaccard = {overlap['jaccard'].mean():.3f}")

    return pd.concat(results, ignore_index=True)


def experiment_method_comparison(baseline_top10: pd.DataFrame) -> pd.DataFrame:
    """6d: formal, dataset-wide version of the Step 5 spot-check -- how
    much do the baseline (cosine) and alternative (PCA+Euclidean) methods
    agree across all 602 players, not just two examples?"""
    pca_top10 = pd.read_csv(PROCESSED_DIR / "similarity_pca_euclidean_top10.csv")

    overlap = jaccard_overlap(pca_top10, baseline_top10)
    overlap["experiment"] = "6d_method_comparison"
    overlap["variant"] = "pca_euclidean_vs_cosine"
    print(f"  baseline vs. alternative method: mean Jaccard = {overlap['jaccard'].mean():.3f}")
    return overlap


def main():
    baseline_profiles = pd.read_csv(PROCESSED_DIR / "player_profiles_midfielders.csv")
    baseline_top10 = pd.read_csv(PROCESSED_DIR / "similarity_baseline_top10.csv")

    all_midfielders = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")
    all_player_ids = set(all_midfielders["wyId"])

    print("Rebuilding full (pre-cutoff) profiles for all midfielders, for the threshold experiment...")
    all_profiles = build_profiles_for_players(all_player_ids)
    # Persisted as a small CSV so the backend API (app/backend/) can serve the
    # live threshold slider without needing the ~900MB of raw JSON or the
    # large events cache -- just this one pre-cutoff table.
    all_profiles.to_csv(PROCESSED_DIR / "player_profiles_all_midfielders.csv", index=False)

    print("\n=== 6a: resampling matches (20 repeats, dropping 20% of matches each time) ===")
    resample_results = experiment_resample_matches(baseline_profiles, baseline_top10)

    print("\n=== 6b: varying the minimum-minutes threshold ===")
    threshold_results = experiment_minutes_threshold(all_profiles, baseline_top10)

    print("\n=== 6c: dropping one feature group at a time ===")
    feature_results = experiment_feature_groups(baseline_profiles, baseline_top10)

    print("\n=== 6d: baseline vs. alternative method, all 602 players ===")
    method_results = experiment_method_comparison(baseline_top10)

    all_results = pd.concat(
        [resample_results, threshold_results, feature_results, method_results],
        ignore_index=True,
    )
    out_path = PROCESSED_DIR / "stability_results.csv"
    all_results.to_csv(out_path, index=False)

    print("\n=== Summary: mean Jaccard overlap by experiment variant ===")
    summary = all_results.groupby(["experiment", "variant"])["jaccard"].agg(["mean", "std", "count"])
    print(summary.to_string())
    print(f"\nSaved {len(all_results)} rows to {out_path}")


if __name__ == "__main__":
    main()
