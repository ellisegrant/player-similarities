# Step 1: Load the raw Wyscout data and show what's in it.
#
# We load the four small reference files (competitions, teams, players,
# matches) into pandas tables. The per-competition events files are much
# bigger (up to ~190 MB each of raw JSON), so for now we only report their
# size on disk -- we'll read them properly in Step 3 when we build player
# profiles and only need one position group.

import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def _fix_mojibake(s: str) -> str:
    """Fix double-escaped unicode in some player names, e.g. the raw file
    stores Jóhann Guðmundsson's name as the literal text 'Gu\\u00f0mundsson'
    instead of the character 'ð'. Leaves normal strings untouched."""
    if not isinstance(s, str) or "\\u" not in s:
        return s
    try:
        return s.encode("utf-8").decode("unicode_escape").replace("\xad", "")
    except UnicodeDecodeError:
        return s

# The seven competition files, named exactly as Wyscout stored them.
COMPETITION_FILES = [
    "England",
    "France",
    "Germany",
    "Italy",
    "Spain",
    "World_Cup",
    "European_Championship",
]


def load_competitions() -> pd.DataFrame:
    with open(RAW_DIR / "competitions.json") as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    # "area" is a nested dict like {"name": "Italy", ...}; pull out just the name.
    df["country"] = df["area"].apply(lambda a: a["name"])
    return df[["wyId", "name", "format", "country"]]


def load_teams() -> pd.DataFrame:
    with open(RAW_DIR / "teams.json") as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    df["country"] = df["area"].apply(lambda a: a["name"])
    return df[["wyId", "name", "officialName", "country"]]


def load_players() -> pd.DataFrame:
    with open(RAW_DIR / "players.json") as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    # "role" is a nested dict like {"name": "Midfielder", "code2": "MD", ...}.
    df["role_name"] = df["role"].apply(lambda r: r["name"] if r else None)
    for col in ["shortName", "firstName", "lastName"]:
        df[col] = df[col].apply(_fix_mojibake)
    return df[
        [
            "wyId",
            "shortName",
            "firstName",
            "lastName",
            "role_name",
            "birthDate",
            "foot",
            "height",
            "weight",
            "currentTeamId",
        ]
    ]


def load_matches() -> pd.DataFrame:
    """Load every competition's matches file and stack them into one table."""
    frames = []
    for comp_file in COMPETITION_FILES:
        path = RAW_DIR / "matches" / f"matches_{comp_file}.json"
        with open(path) as f:
            data = json.load(f)
        df = pd.DataFrame(data)
        df["competition_file"] = comp_file
        frames.append(df)
    return pd.concat(frames, ignore_index=True)[
        ["wyId", "label", "date", "competitionId", "seasonId", "competition_file", "status"]
    ]


def report_event_file_sizes() -> pd.DataFrame:
    """List the events files on disk and their size, without loading them."""
    rows = []
    for comp_file in COMPETITION_FILES:
        path = RAW_DIR / "events" / f"events_{comp_file}.json"
        size_mb = path.stat().st_size / (1024 * 1024)
        rows.append({"competition_file": comp_file, "size_mb": round(size_mb, 1)})
    return pd.DataFrame(rows)


def main():
    competitions = load_competitions()
    teams = load_teams()
    players = load_players()
    matches = load_matches()
    event_sizes = report_event_file_sizes()

    print("=== Competitions (7 expected) ===")
    print(competitions.to_string(index=False))

    print("\n=== Teams ===")
    print(f"Total teams: {len(teams)}")
    print(teams["country"].value_counts().to_string())

    print("\n=== Players ===")
    print(f"Total players: {len(players)}")
    print(players["role_name"].value_counts(dropna=False).to_string())

    print("\n=== Matches ===")
    print(f"Total matches: {len(matches)}")
    print(matches.groupby("competition_file")["wyId"].count().to_string())
    print("\nMatch status counts:")
    print(matches["status"].value_counts().to_string())

    print("\n=== Event files on disk (not yet loaded) ===")
    print(event_sizes.to_string(index=False))
    print(f"Total events file size: {event_sizes['size_mb'].sum():.1f} MB")


if __name__ == "__main__":
    main()
