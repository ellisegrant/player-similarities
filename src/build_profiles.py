# Step 3: Build one profile per midfielder from on-ball actions,
# normalised per 90 minutes.
#
# This has two parts:
#   1. Work out how many minutes each player actually played, match by
#      match, from the lineup/bench/substitution data.
#   2. Count each player's on-ball actions (passes, shots, duels, etc.)
#      from the events files, and divide by minutes played / 90 so that
#      a player who played every minute is compared fairly with one who
#      only played half the games.
#
# Simplifications, stated plainly:
#   - We assume every match is 90 minutes long. Only 10 of the 1941
#     matches (0.5%) went to extra time or penalties, so this slightly
#     undercounts available minutes in a handful of knockout games.
#   - A player sent off has their minutes cut short at the red-card
#     minute; a player who comes on as a substitute starts counting from
#     their substitution minute.
#   - The minimum-minutes cutoff below (900) is a provisional choice,
#     not a finding -- Step 6b of the project plan tests how sensitive
#     the results are to this choice.

import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

COMPETITION_FILES = [
    "England",
    "France",
    "Germany",
    "Italy",
    "Spain",
    "World_Cup",
    "European_Championship",
]

MIN_MINUTES = 900  # roughly 10 full matches; revisited in Step 6b

# Wyscout tag IDs we care about (from the dataset's published tag legend).
TAG_ACCURATE = 1801
TAG_KEY_PASS = 302
TAG_GOAL = 101
TAG_SLIDING_TACKLE = 1601
TAG_INTERCEPTION = 1401
TAG_DUEL_WON = 703


def compute_minutes_played_long(player_ids: set) -> pd.DataFrame:
    """One row per (match, player) with minutes played, for players in player_ids.

    Kept separate from the summed version below so that Step 6's
    match-resampling experiment can drop specific matchIds and re-sum,
    without re-reading any JSON files.
    """
    rows = []
    for comp_file in COMPETITION_FILES:
        path = RAW_DIR / "matches" / f"matches_{comp_file}.json"
        with open(path) as f:
            matches = json.load(f)

        for match in matches:
            match_id = match["wyId"]
            for team in match["teamsData"].values():
                formation = team["formation"]
                # A handful of matches store "null" (a string) here instead of an
                # empty list when no substitutions were recorded.
                substitutions = formation["substitutions"]
                if not isinstance(substitutions, list):
                    substitutions = []
                sub_in_minute = {s["playerIn"]: s["minute"] for s in substitutions}
                sub_out_minute = {s["playerOut"]: s["minute"] for s in substitutions}

                # Players who started the match: play from minute 0.
                for p in formation["lineup"]:
                    if p["playerId"] not in player_ids:
                        continue
                    end = sub_out_minute.get(p["playerId"], 90)
                    if p["redCards"] != "0":
                        end = min(end, int(p["redCards"]))
                    rows.append(
                        {"matchId": match_id, "playerId": p["playerId"], "minutes_played": max(0, end)}
                    )

                # Bench players who actually came on: play from their sub-in minute.
                for p in formation["bench"]:
                    if p["playerId"] not in player_ids or p["playerId"] not in sub_in_minute:
                        continue
                    start = sub_in_minute[p["playerId"]]
                    end = sub_out_minute.get(p["playerId"], 90)
                    if p["redCards"] != "0":
                        end = min(end, int(p["redCards"]))
                    rows.append(
                        {"matchId": match_id, "playerId": p["playerId"], "minutes_played": max(0, end - start)}
                    )

    return pd.DataFrame(rows)


def minutes_cache_path() -> Path:
    # Caches assume player_ids is always "all midfielders" (1257 players),
    # which is the only population this project ever passes in.
    return PROCESSED_DIR / "minutes_long_midfielders.pkl"


def get_minutes_long_cached(player_ids: set) -> pd.DataFrame:
    """Same as compute_minutes_played_long, but only parses the match JSON
    once -- later calls (e.g. repeated resampling in Step 6) reuse the cache."""
    path = minutes_cache_path()
    if path.exists():
        return pd.read_pickle(path)
    minutes_long = compute_minutes_played_long(player_ids)
    minutes_long.to_pickle(path)
    return minutes_long


def compute_minutes_played(player_ids: set, excluded_match_ids: set = frozenset()) -> pd.DataFrame:
    """Total minutes played per player, optionally ignoring some matches."""
    minutes_long = get_minutes_long_cached(player_ids)
    if excluded_match_ids:
        minutes_long = minutes_long[~minutes_long["matchId"].isin(excluded_match_ids)]
    return minutes_long.groupby("playerId")["minutes_played"].sum().reset_index()


def load_filtered_events(player_ids: set) -> pd.DataFrame:
    """Load every competition's events file and keep only rows for player_ids."""
    frames = []
    for comp_file in COMPETITION_FILES:
        path = RAW_DIR / "events" / f"events_{comp_file}.json"
        with open(path) as f:
            events = json.load(f)

        df = pd.DataFrame(events)
        df = df[df["playerId"].isin(player_ids)].copy()
        del events  # free the raw list before loading the next (large) file

        df["is_accurate"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_ACCURATE for t in tags))
        df["is_key_pass"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_KEY_PASS for t in tags))
        df["is_goal"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_GOAL for t in tags))
        df["is_sliding_tackle"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_SLIDING_TACKLE for t in tags))
        df["is_interception"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_INTERCEPTION for t in tags))
        df["is_duel_won"] = df["tags"].apply(lambda tags: any(t["id"] == TAG_DUEL_WON for t in tags))

        keep_cols = [
            "matchId", "playerId", "eventName", "subEventName",
            "is_accurate", "is_key_pass", "is_goal",
            "is_sliding_tackle", "is_interception", "is_duel_won",
        ]
        frames.append(df[keep_cols])

    return pd.concat(frames, ignore_index=True)


def events_cache_path() -> Path:
    # Same population assumption as minutes_cache_path() above.
    return PROCESSED_DIR / "events_midfielders.pkl"


def get_events_cached(player_ids: set) -> pd.DataFrame:
    """Same as load_filtered_events, but only parses the ~900MB of raw JSON
    once -- Step 6's repeated resampling and feature-group experiments
    reuse this cache instead of re-reading every event file each time."""
    path = events_cache_path()
    if path.exists():
        return pd.read_pickle(path)
    events = load_filtered_events(player_ids)
    events.to_pickle(path)
    return events


def count_actions(events: pd.DataFrame, player_ids: set) -> pd.DataFrame:
    """Turn the filtered events table into one row of raw action counts per player."""
    counts = pd.DataFrame(index=sorted(player_ids))

    def count_where(mask):
        return events[mask].groupby("playerId").size()

    counts["passes"] = count_where(events["eventName"] == "Pass")
    counts["duels"] = count_where(events["eventName"] == "Duel")
    counts["fouls"] = count_where(events["eventName"] == "Foul")
    counts["shots"] = count_where(events["eventName"] == "Shot")
    counts["offsides"] = count_where(events["eventName"] == "Offside")
    counts["others_on_ball"] = count_where(events["eventName"] == "Others on the ball")
    counts["crosses"] = count_where(events["subEventName"] == "Cross")
    counts["air_duels"] = count_where(events["subEventName"] == "Air duel")
    counts["clearances"] = count_where(events["subEventName"] == "Clearance")
    counts["smart_passes"] = count_where(events["subEventName"] == "Smart pass")
    counts["key_passes"] = count_where(events["is_key_pass"])
    counts["goals"] = count_where(events["is_goal"])
    counts["sliding_tackles"] = count_where(events["is_sliding_tackle"])
    counts["interceptions"] = count_where(events["is_interception"])
    counts["duels_won"] = count_where(events["is_duel_won"])
    # The "accurate" tag (1801) is used on many event types (passes, duels,
    # free kicks, shots...), not only passes -- restrict to Pass events so
    # pass_accuracy_pct is a real percentage of passes, not of everything.
    counts["accurate_passes"] = count_where((events["eventName"] == "Pass") & events["is_accurate"])

    counts = counts.fillna(0).astype(int)
    counts.index.name = "playerId"
    return counts.reset_index()


COUNT_FEATURES = [
    "passes", "duels", "fouls", "shots", "offsides", "others_on_ball",
    "crosses", "air_duels", "clearances", "smart_passes", "key_passes",
    "goals", "sliding_tackles", "interceptions",
]


def build_profiles(counts: pd.DataFrame, minutes: pd.DataFrame) -> pd.DataFrame:
    profiles = counts.merge(minutes, on="playerId", how="left")
    profiles["minutes_played"] = profiles["minutes_played"].fillna(0)

    for col in COUNT_FEATURES:
        profiles[f"{col}_p90"] = profiles[col] / profiles["minutes_played"] * 90

    # Rates, not counts -- guard against dividing by zero for players with none.
    profiles["pass_accuracy_pct"] = (
        profiles["accurate_passes"] / profiles["passes"].replace(0, pd.NA) * 100
    )
    profiles["duel_win_pct"] = (
        profiles["duels_won"] / profiles["duels"].replace(0, pd.NA) * 100
    )

    return profiles


def main():
    players = pd.read_csv(PROCESSED_DIR / "players_midfielders.csv")
    player_ids = set(players["wyId"])

    print(f"Computing minutes played for {len(player_ids)} midfielders...")
    minutes = compute_minutes_played(player_ids)
    print(f"Minutes data found for {len(minutes)} of {len(player_ids)} midfielders.")

    print("Loading and filtering events (this reads ~900MB of JSON, one file at a time)...")
    events = get_events_cached(player_ids)
    print(f"Kept {len(events)} events belonging to midfielders.")

    counts = count_actions(events, player_ids)
    profiles = build_profiles(counts, minutes)

    before = len(profiles)
    profiles = profiles[profiles["minutes_played"] >= MIN_MINUTES].reset_index(drop=True)
    print(f"\nApplying minimum-minutes cutoff ({MIN_MINUTES} min): {before} -> {len(profiles)} players")

    print("\n=== Sample per-90 profile (first 5 players) ===")
    sample_cols = ["playerId", "minutes_played", "passes_p90", "duels_p90", "shots_p90", "pass_accuracy_pct"]
    print(profiles[sample_cols].head().to_string(index=False))

    out_path = PROCESSED_DIR / "player_profiles_midfielders.csv"
    profiles.to_csv(out_path, index=False)
    print(f"\nSaved {len(profiles)} player profiles to {out_path}")


if __name__ == "__main__":
    main()
