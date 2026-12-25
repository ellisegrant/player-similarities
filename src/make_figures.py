# Generates the figures used in reports/paper.md.
#
# Every number here is read from the real processed data files -- nothing
# is simulated or mocked up. Re-run this whenever an earlier step's output
# changes, so the figures in the paper never go stale.

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # no display available / needed, just save PNGs
import matplotlib.pyplot as plt
import pandas as pd

from load_data import load_matches, load_players
from build_profiles import compute_minutes_played
from similarity_baseline import load_feature_matrix
from sklearn.decomposition import PCA

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

MIN_MINUTES = 900  # must match the cutoff used in build_profiles.py


def fig_matches_per_competition():
    matches = load_matches()
    counts = matches.groupby("competition_file")["wyId"].count().sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(counts.index, counts.values, color="#2b6cb0")
    ax.set_ylabel("Matches")
    ax.set_title("Matches per competition (2017/18 season, or 2016/2018 for cups)")
    ax.tick_params(axis="x", rotation=30)
    for i, v in enumerate(counts.values):
        ax.text(i, v + 5, str(v), ha="center")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig1_matches_per_competition.png", dpi=150)
    plt.close(fig)


def fig_players_per_role():
    players = load_players()
    counts = players["role_name"].value_counts()

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(counts.index, counts.values, color="#2f855a")
    ax.set_ylabel("Players")
    ax.set_title(f"All {len(players)} players by position group")
    for i, v in enumerate(counts.values):
        ax.text(i, v + 10, str(v), ha="center")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig2_players_per_role.png", dpi=150)
    plt.close(fig)


def fig_minutes_distribution():
    # player_profiles_midfielders.csv only contains players who already
    # passed the cutoff, so we recompute minutes for *all* midfielders here
    # (cheap -- only reads the small match files, not the events files) to
    # show the full before-the-cutoff picture.
    all_midfielders = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")
    minutes = compute_minutes_played(set(all_midfielders["wyId"]))
    # Players who never appear in any lineup/bench record played 0 minutes.
    minutes = all_midfielders[["wyId"]].merge(minutes, left_on="wyId", right_on="playerId", how="left")
    minutes["minutes_played"] = minutes["minutes_played"].fillna(0)

    kept = (minutes["minutes_played"] >= MIN_MINUTES).sum()

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(minutes["minutes_played"], bins=40, color="#805ad5", alpha=0.85)
    ax.axvline(MIN_MINUTES, color="#c53030", linestyle="--", linewidth=2)
    ax.text(
        MIN_MINUTES + 30, ax.get_ylim()[1] * 0.9,
        f"{MIN_MINUTES}-minute cutoff\n({kept} of {len(minutes)} midfielders kept)",
        color="#c53030",
    )
    ax.set_xlabel("Total minutes played (season)")
    ax.set_ylabel("Number of midfielders")
    ax.set_title(f"Minutes played across all {len(minutes)} midfielders")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig3_minutes_distribution.png", dpi=150)
    plt.close(fig)


def fig_feature_distributions():
    profiles = pd.read_csv(PROCESSED_DIR / "player_profiles_midfielders.csv")
    qualified = profiles[profiles["minutes_played"] >= MIN_MINUTES]

    features = ["passes_p90", "duels_p90", "key_passes_p90", "pass_accuracy_pct"]
    titles = ["Passes per 90", "Duels per 90", "Key passes per 90", "Pass accuracy (%)"]

    fig, axes = plt.subplots(2, 2, figsize=(9, 7))
    for ax, feat, title in zip(axes.flat, features, titles):
        ax.hist(qualified[feat], bins=25, color="#2b6cb0", alpha=0.85)
        ax.set_title(title)
        ax.set_ylabel("Players")
    fig.suptitle(f"Per-90 feature distributions ({len(qualified)} qualifying midfielders)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig4_feature_distributions.png", dpi=150)
    plt.close(fig)


def fig_similarity_example():
    top10 = pd.read_csv(PROCESSED_DIR / "similarity_baseline_top10.csv")
    names = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")[["wyId", "shortName"]]

    readable = top10.merge(names, left_on="playerId", right_on="wyId")
    readable = readable.merge(
        names, left_on="similar_playerId", right_on="wyId", suffixes=("", "_similar")
    )

    query_name = "C. Eriksen"
    subset = readable[readable["shortName"] == query_name].sort_values("rank").head(5)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(subset["shortName_similar"][::-1], subset["similarity"][::-1], color="#2f855a")
    ax.set_xlabel("Cosine similarity (standardised per-90 features)")
    ax.set_title(f"Top 5 most similar midfielders to {query_name} (baseline model)")
    ax.set_xlim(0, 1)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig5_similarity_example.png", dpi=150)
    plt.close(fig)


def fig_pca_variance():
    _, X_scaled = load_feature_matrix()
    pca = PCA(svd_solver="full").fit(X_scaled)
    cumulative = pca.explained_variance_ratio_.cumsum() * 100

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(range(1, len(cumulative) + 1), cumulative, marker="o", color="#2b6cb0")
    ax.axhline(90, color="#c53030", linestyle="--", linewidth=1.5, label="90% target")
    ax.axvline(10, color="#805ad5", linestyle=":", linewidth=1.5, label="10 components chosen")
    ax.set_xlabel("Number of principal components")
    ax.set_ylabel("Cumulative variance explained (%)")
    ax.set_title("How many components does the alternative method need?")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig6_pca_variance.png", dpi=150)
    plt.close(fig)


def fig_method_comparison():
    baseline = pd.read_csv(PROCESSED_DIR / "similarity_baseline_top10.csv")
    pca = pd.read_csv(PROCESSED_DIR / "similarity_pca_euclidean_top10.csv")
    names = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")[["wyId", "shortName"]]
    name_lookup = dict(zip(names["wyId"], names["shortName"]))

    query_players = ["C. Eriksen", "K. Strootman"]
    id_lookup = {v: k for k, v in name_lookup.items()}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, query_name in zip(axes, query_players):
        pid = id_lookup[query_name]
        base_top5 = set(baseline[baseline["playerId"] == pid].sort_values("rank").head(5)["similar_playerId"])
        pca_top5 = set(pca[pca["playerId"] == pid].sort_values("rank").head(5)["similar_playerId"])
        overlap = len(base_top5 & pca_top5)

        ax.bar(["Baseline\n(cosine)", "Alternative\n(PCA+Euclidean)"], [5, 5], color="#cbd5e0")
        ax.bar(["Baseline\n(cosine)", "Alternative\n(PCA+Euclidean)"], [overlap, overlap], color="#2f855a")
        ax.set_ylim(0, 5)
        ax.set_ylabel("Players in top-5")
        ax.set_title(f"{query_name}: {overlap}/5 shared between methods")
    fig.suptitle("How much does the top-5 change when only the similarity method changes?")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig7_method_comparison.png", dpi=150)
    plt.close(fig)


def fig_stability_overview():
    results = pd.read_csv(PROCESSED_DIR / "stability_results.csv")

    # One box per experiment variant, grouped and ordered by experiment type
    # so related variants sit next to each other.
    order = [
        ("6a_resample_matches", None, "Drop 20% of\nmatches (x20)"),
        ("6b_minutes_threshold", "450min", "Threshold\n450 min"),
        ("6b_minutes_threshold", "600min", "Threshold\n600 min"),
        ("6b_minutes_threshold", "1200min", "Threshold\n1200 min"),
        ("6b_minutes_threshold", "1500min", "Threshold\n1500 min"),
        ("6c_drop_feature_group", "drop_passing", "Drop passing\nfeatures"),
        ("6c_drop_feature_group", "drop_defensive", "Drop defensive\nfeatures"),
        ("6c_drop_feature_group", "drop_attacking", "Drop attacking\nfeatures"),
        ("6c_drop_feature_group", "drop_other", "Drop other\nfeatures"),
        ("6d_method_comparison", "pca_euclidean_vs_cosine", "Switch method\n(cosine to PCA)"),
    ]

    data, labels = [], []
    for experiment, variant, label in order:
        if variant is None:  # 6a: pool every repeat together
            subset = results[results["experiment"] == experiment]
        else:
            subset = results[(results["experiment"] == experiment) & (results["variant"] == variant)]
        data.append(subset["jaccard"].values)
        labels.append(label)

    fig, ax = plt.subplots(figsize=(12, 5))
    bp = ax.boxplot(data, tick_labels=labels, showfliers=False, patch_artist=True)
    for patch in bp["boxes"]:
        patch.set_facecolor("#90cdf4")
    ax.axhline(1.0, color="gray", linestyle=":", linewidth=1)
    ax.set_ylabel("Jaccard overlap with the baseline top-10\n(1.0 = identical, 0.0 = no players in common)")
    ax.set_title("How much does each kind of perturbation change the top-10 similar-player list?")
    ax.set_ylim(-0.05, 1.05)
    plt.setp(ax.get_xticklabels(), fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig8_stability_overview.png", dpi=150)
    plt.close(fig)


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig_matches_per_competition()
    fig_players_per_role()
    fig_minutes_distribution()
    fig_feature_distributions()
    fig_similarity_example()
    fig_pca_variance()
    fig_method_comparison()
    fig_stability_overview()
    print(f"Saved 8 figures to {FIGURES_DIR}")


if __name__ == "__main__":
    main()
