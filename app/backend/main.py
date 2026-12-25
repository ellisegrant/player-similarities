# Step 7: API backend for the interactive interface.
#
# Serves everything Steps 1-6 already computed (player profiles, both
# similarity models, the stability experiment results) to the Next.js
# frontend in app/frontend. Also exposes one *live* computation -- the
# minutes-threshold slider -- which reruns the real Step 6b logic on
# demand (fast: standardising and comparing at most ~1,250 players by 16
# features takes a fraction of a second).

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from similarity_baseline import FEATURE_COLUMNS, top_n_similar  # noqa: E402
from stability import jaccard_overlap, similarity_from_features  # noqa: E402

from data import BASELINE_MIN_MINUTES, player_label, store, load  # noqa: E402

FEATURE_LABELS = {
    "passes_p90": "Passes /90",
    "duels_p90": "Duels /90",
    "fouls_p90": "Fouls /90",
    "shots_p90": "Shots /90",
    "offsides_p90": "Offsides /90",
    "others_on_ball_p90": "Ball-carries /90",
    "crosses_p90": "Crosses /90",
    "air_duels_p90": "Aerial duels /90",
    "clearances_p90": "Clearances /90",
    "smart_passes_p90": "Through balls /90",
    "key_passes_p90": "Key passes /90",
    "goals_p90": "Goals /90",
    "sliding_tackles_p90": "Sliding tackles /90",
    "interceptions_p90": "Interceptions /90",
    "pass_accuracy_pct": "Pass accuracy %",
    "duel_win_pct": "Duel win %",
}

app = FastAPI(title="Player Similarity API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    load()


def team_name(current_team_id) -> str:
    if current_team_id is None or (isinstance(current_team_id, float) and current_team_id != current_team_id):
        return "Unknown"
    return store.teams.get(int(current_team_id), "Unknown")


def player_row_to_dict(row) -> dict:
    meta = store.players.loc[row["playerId"]]
    return {
        "playerId": int(row["playerId"]),
        "name": player_label(meta),
        "team": team_name(meta["currentTeamId"]),
        "minutesPlayed": round(float(row["minutes_played"])),
        "role": meta["role_name"],
    }


@app.get("/api/players")
def list_players():
    return [player_row_to_dict(row) for _, row in store.profiles.iterrows()]


@app.get("/api/players/{player_id}")
def player_detail(player_id: int):
    rows = store.profiles[store.profiles["playerId"] == player_id]
    if rows.empty:
        raise HTTPException(404, "Player not found or below the minutes threshold")
    row = rows.iloc[0]
    detail = player_row_to_dict(row)
    detail["features"] = {col: round(float(row[col]), 3) for col in FEATURE_COLUMNS}
    return detail


@app.get("/api/players/{player_id}/similar")
def similar_players(player_id: int, method: str = "baseline", n: int = 10):
    table = store.baseline_top10 if method == "baseline" else store.pca_top10
    rows = table[(table["playerId"] == player_id) & (table["rank"] <= n)].sort_values("rank")
    if rows.empty:
        raise HTTPException(404, "Player not found or below the minutes threshold")

    score_col = "similarity" if "similarity" in rows.columns else "distance"
    results = []
    for _, r in rows.iterrows():
        sim_row = store.profiles[store.profiles["playerId"] == r["similar_playerId"]].iloc[0]
        entry = player_row_to_dict(sim_row)
        entry["rank"] = int(r["rank"])
        entry["score"] = round(float(r[score_col]), 4)
        results.append(entry)
    return {"method": method, "scoreType": score_col, "results": results}


@app.get("/api/compare/{player_id}/{other_id}")
def compare_players(player_id: int, other_id: int):
    """The 'why are they similar' data: both players' per-90 values and
    standardised (z-score) values for every feature, side by side."""
    ids = list(store.profiles["playerId"].values)
    try:
        i, j = ids.index(player_id), ids.index(other_id)
    except ValueError:
        raise HTTPException(404, "One or both players not found or below the minutes threshold")

    row_a = store.profiles.iloc[i]
    row_b = store.profiles.iloc[j]
    comparisons = []
    for k, col in enumerate(FEATURE_COLUMNS):
        comparisons.append({
            "feature": col,
            "label": FEATURE_LABELS.get(col, col),
            "valueA": round(float(row_a[col]), 3),
            "valueB": round(float(row_b[col]), 3),
            "zA": round(float(store.X_scaled[i, k]), 3),
            "zB": round(float(store.X_scaled[j, k]), 3),
        })
    return {
        "playerA": player_row_to_dict(row_a),
        "playerB": player_row_to_dict(row_b),
        "comparisons": comparisons,
    }


@app.get("/api/pca")
def pca_scatter():
    points = []
    for idx, row in store.profiles.iterrows():
        meta = store.players.loc[row["playerId"]]
        points.append({
            "playerId": int(row["playerId"]),
            "name": player_label(meta),
            "team": team_name(meta["currentTeamId"]),
            "x": round(float(store.pca_2d[idx, 0]), 3),
            "y": round(float(store.pca_2d[idx, 1]), 3),
        })
    return points


@app.get("/api/stability/summary")
def stability_summary():
    """Five-number summary per experiment variant, for a boxplot."""
    groups = []
    for (experiment, variant), g in store.stability.groupby(["experiment", "variant"]):
        values = g["jaccard"]
        groups.append({
            "experiment": experiment,
            "variant": variant,
            "min": round(float(values.min()), 3),
            "q1": round(float(values.quantile(0.25)), 3),
            "median": round(float(values.quantile(0.5)), 3),
            "q3": round(float(values.quantile(0.75)), 3),
            "max": round(float(values.max()), 3),
            "mean": round(float(values.mean()), 3),
            "n": int(len(values)),
        })
    return groups


@app.get("/api/stability/threshold")
def stability_threshold(value: int, player_id: int | None = None):
    """Live version of Step 6b: recompute the whole similarity model at an
    arbitrary minutes threshold and report how much it agrees with the
    900-minute baseline -- overall, and optionally for one specific player."""
    pool = store.all_profiles[store.all_profiles["minutes_played"] >= value].reset_index(drop=True)
    if len(pool) < 2:
        raise HTTPException(400, "Threshold too high -- fewer than 2 players would qualify")

    sim_matrix = similarity_from_features(pool, FEATURE_COLUMNS)
    top10 = top_n_similar(pool, sim_matrix)
    overlap = jaccard_overlap(top10, store.baseline_top10)

    response = {
        "threshold": value,
        "playersEligible": len(pool),
        "meanJaccard": round(float(overlap["jaccard"].mean()), 3),
        "comparablePlayers": len(overlap),
    }

    if player_id is not None:
        player_rows = pool[pool["playerId"] == player_id]
        player_overlap = overlap[overlap["playerId"] == player_id]
        if not player_rows.empty and not player_overlap.empty:
            player_top10 = top10[top10["playerId"] == player_id].sort_values("rank")
            names = []
            for _, r in player_top10.iterrows():
                meta = store.players.loc[r["similar_playerId"]]
                names.append(player_label(meta))
            response["player"] = {
                "playerId": player_id,
                "jaccard": round(float(player_overlap["jaccard"].iloc[0]), 3),
                "top10Names": names,
            }
        else:
            response["player"] = None

    return response


@app.get("/api/meta")
def meta():
    return {
        "baselineMinMinutes": BASELINE_MIN_MINUTES,
        "qualifyingPlayers": len(store.profiles),
        "totalMidfielders": len(store.all_profiles),
        "features": [{"column": c, "label": FEATURE_LABELS.get(c, c)} for c in FEATURE_COLUMNS],
    }
