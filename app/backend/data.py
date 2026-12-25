# Loads every precomputed result from src/ once at startup and keeps it in
# memory, so the API endpoints in main.py are just quick lookups -- nothing
# here re-reads the raw JSON or re-runs the hour-scale pipeline.
#
# Reuses the actual Steps 3-6 code in src/ (rather than reimplementing any
# of it) so the app can never drift from what the paper reports.

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from similarity_baseline import FEATURE_COLUMNS  # noqa: E402
from stability import build_profiles_for_players  # noqa: E402

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

BASELINE_MIN_MINUTES = 900


class Store:
    """A plain holder for everything the API serves -- built once in load()."""

    def __init__(self):
        self.profiles: pd.DataFrame = None  # the 602 qualifying midfielders (Step 3/4 output)
        self.all_profiles: pd.DataFrame = None  # all 1,257, pre-cutoff (for the threshold slider)
        self.players: pd.DataFrame = None  # names etc, indexed by playerId
        self.teams: dict = None  # teamId -> team name
        self.baseline_top10: pd.DataFrame = None
        self.pca_top10: pd.DataFrame = None
        self.stability: pd.DataFrame = None
        self.X_scaled: np.ndarray = None  # standardised 16-feature matrix, row order == self.profiles
        self.pca_2d: np.ndarray = None  # 2D projection of X_scaled, for the scatter plot only
        self.sim_matrix: np.ndarray = None  # baseline cosine similarity matrix


store = Store()


def player_label(row) -> str:
    name = row["shortName"]
    return name if isinstance(name, str) and name else f"Player {row['wyId']}"


def load():
    store.profiles = pd.read_csv(PROCESSED_DIR / "player_profiles_midfielders.csv")
    store.players = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv").set_index("wyId")

    with open(RAW_DIR / "teams.json") as f:
        teams = json.load(f)
    store.teams = {t["wyId"]: t["name"] for t in teams}

    store.baseline_top10 = pd.read_csv(PROCESSED_DIR / "similarity_baseline_top10.csv")
    store.pca_top10 = pd.read_csv(PROCESSED_DIR / "similarity_pca_euclidean_top10.csv")
    store.stability = pd.read_csv(PROCESSED_DIR / "stability_results.csv")

    # Same standardisation + similarity matrix as Step 4's baseline model.
    X = store.profiles[FEATURE_COLUMNS].values
    store.X_scaled = StandardScaler().fit_transform(X)
    store.sim_matrix = cosine_similarity(store.X_scaled)

    # A *separate*, 2-component PCA used only to place players on a 2D
    # scatter plot for the UI. This is not the Step 5 alternative similarity
    # method (which keeps 10 components to actually rank players) -- two
    # components would lose too much information to rank players fairly,
    # but is exactly what a 2D plot needs.
    store.pca_2d = PCA(n_components=2, svd_solver="full").fit_transform(store.X_scaled)

    # Pre-cutoff profiles for every midfielder, for the live threshold slider.
    all_midfielders = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")
    store.all_profiles = build_profiles_for_players(set(all_midfielders["wyId"]))

    print(f"Loaded {len(store.profiles)} qualifying player profiles "
          f"({len(store.all_profiles)} total midfielders).")
