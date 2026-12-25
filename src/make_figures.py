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


def main():
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig_matches_per_competition()
    fig_players_per_role()
    fig_minutes_distribution()
    fig_feature_distributions()
    fig_similarity_example()
    print(f"Saved 5 figures to {FIGURES_DIR}")


if __name__ == "__main__":
    main()
