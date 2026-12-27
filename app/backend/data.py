# Loads every precomputed result once at startup and keeps it in memory, so
# the API endpoints in main.py are just quick lookups -- nothing here
# re-reads the raw JSON or re-runs the hour-scale analysis pipeline.
#
# Reads only the small CSVs in app/backend/data_files/ (a few MB total),
# never the ~900MB raw dataset or the large intermediate caches that the
# full src/ pipeline uses locally. This keeps the deployed backend fully
# self-contained within app/backend/, with no dependency on files elsewhere
# in the repo. data_files/ is a snapshot of data/processed/ -- re-copy it
# (see the project README for the exact files) whenever the upstream
# analysis in src/ is re-run with different results.

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity

from logic import FEATURE_COLUMNS

DATA_DIR = Path(__file__).resolve().parent / "data_files"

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
    store.profiles = pd.read_csv(DATA_DIR / "player_profiles_midfielders.csv")
    store.players = pd.read_csv(DATA_DIR / "players_midfielders.csv").set_index("wyId")

    teams_df = pd.read_csv(DATA_DIR / "teams.csv")
    store.teams = dict(zip(teams_df["wyId"], teams_df["name"]))

    store.baseline_top10 = pd.read_csv(DATA_DIR / "similarity_baseline_top10.csv")
    store.pca_top10 = pd.read_csv(DATA_DIR / "similarity_pca_euclidean_top10.csv")
    store.stability = pd.read_csv(DATA_DIR / "stability_results.csv")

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
    store.all_profiles = pd.read_csv(DATA_DIR / "player_profiles_all_midfielders.csv")

    print(f"Loaded {len(store.profiles)} qualifying player profiles "
          f"({len(store.all_profiles)} total midfielders).")
