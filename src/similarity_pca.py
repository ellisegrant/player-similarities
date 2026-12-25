# Step 5: Alternative similarity model -- Euclidean distance on PCA
# components.
#
# This is deliberately a *different* modelling choice from Step 4's cosine
# similarity, so that Step 6 can compare the two and see how much the
# "top 10 similar players" list depends on which method you pick:
#   - Step 4: cosine similarity directly on all 16 standardised features.
#   - Step 5 (here): compress the 16 features down to a handful of
#     principal components first, then measure plain straight-line
#     (Euclidean) distance between players in that compressed space.
#
# PCA with the default solver is deterministic for data this small (it
# falls back to a full, exact SVD rather than a randomised approximation),
# so there is no random seed to set here either.

from pathlib import Path

import pandas as pd
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import euclidean_distances

from similarity_baseline import load_feature_matrix, top_n_similar

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

TOP_N = 10
VARIANCE_TARGET = 0.90  # keep enough components to explain 90% of the variance


def choose_n_components(X_scaled, target: float = VARIANCE_TARGET) -> int:
    """Run PCA with every component first, then report how many are needed
    to reach the variance target -- printed, not assumed."""
    full_pca = PCA(svd_solver="full").fit(X_scaled)
    cumulative = full_pca.explained_variance_ratio_.cumsum()
    n_components = int((cumulative < target).sum() + 1)

    print("Cumulative variance explained by component count:")
    for i, c in enumerate(cumulative, start=1):
        marker = "  <- chosen" if i == n_components else ""
        print(f"  {i:2d} components: {c * 100:5.1f}%{marker}")

    return n_components


def main():
    profiles, X_scaled = load_feature_matrix()

    n_components = choose_n_components(X_scaled)
    pca = PCA(n_components=n_components, svd_solver="full")
    X_pca = pca.fit_transform(X_scaled)
    print(f"\nUsing {n_components} principal components "
          f"({pca.explained_variance_ratio_.sum() * 100:.1f}% of variance retained).")

    # Smaller distance = more similar, so negate it before reusing
    # top_n_similar (which expects "higher score = more similar", matching
    # Step 4's cosine similarity convention).
    distances = euclidean_distances(X_pca)
    similarity_scores = -distances

    top10 = top_n_similar(profiles, similarity_scores, TOP_N)
    top10["distance"] = -top10["similarity"]
    top10 = top10.drop(columns="similarity")

    out_path = PROCESSED_DIR / "similarity_pca_euclidean_top10.csv"
    top10.to_csv(out_path, index=False)
    print(f"\nComputed top-{TOP_N} similar players (PCA + Euclidean) for {len(profiles)} midfielders.")
    print(f"Saved to {out_path}")

    # Same sanity-check players as Step 4, so the two methods can be
    # compared side by side.
    names = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")[["wyId", "shortName"]]
    readable = top10.merge(names, left_on="playerId", right_on="wyId")
    readable = readable.merge(
        names, left_on="similar_playerId", right_on="wyId", suffixes=("", "_similar")
    )

    for query_name in ["C. Eriksen", "D. Tadić", "K. Strootman"]:
        subset = readable[readable["shortName"] == query_name].sort_values("rank").head(5)
        if subset.empty:
            continue
        print(f"\n=== Most similar to {query_name} (PCA + Euclidean) ===")
        print(subset[["rank", "shortName_similar", "distance"]].to_string(index=False))


if __name__ == "__main__":
    main()
