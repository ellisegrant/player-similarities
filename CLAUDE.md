# Project: Reliable Player Similarity for Football Recruitment

## Goal
Test how stable player-similarity recommendations are when playing time,
features, or the similarity method change. Then build a small tool that
explains why two players are similar.

## Research question
How much do "similar player" recommendations change when we vary
(1) minutes played, (2) which features we use, (3) the similarity method?

## Data
- Wyscout public soccer event dataset (figshare, CC BY 4.0).
- Seven competitions, one season each. Cite Pappalardo et al. (2019).
- Put raw files in data/raw/. Never edit them.

## Tech
- Python 3.11, pandas, numpy, scikit-learn, matplotlib
- Streamlit for the small interface
- Jupyter notebooks for exploration, .py files in src/ for final code

## Folder structure
data/raw/        original downloads
data/processed/  cleaned tables
src/             reusable code
notebooks/       exploration
reports/         figures and final write-up
app/             Streamlit app

## Steps (do one at a time, stop after each for my review)
1. Load the data. Show which competitions, matches, and players exist.
2. Clean it. Keep one position group first (midfielders).
3. Build one profile per player from on-ball actions
   (passes, shots, duels, etc.), normalised per 90 minutes.
4. Baseline: cosine similarity on standardised features.
5. Alternative: one other method (e.g. Euclidean on PCA components).
6. Stability experiments:
   a. Remove random matches and see how each player's top-10 changes.
   b. Change the minimum-minutes threshold.
   c. Drop or swap feature groups.
   Measure change with overlap of top-10 lists (e.g. Jaccard).
7. Streamlit app: pick a player, show top similar players and the
   features that make them similar.
8. Write reports/summary.md with results, limitations, and negative results.

## Rules for Claude Code
- Explain each step in plain language before writing code.
- Keep code simple and commented. No fancy abstractions.
- Set random seeds so results are reproducible.
- Keep training/evaluation choices explicit; never leak information.
- Do not invent results. Print real numbers only.
- Ask me before adding a new library or changing the research question.

## Limits to state in the report
Similarity does not prove player quality or transfer success.
Event data does not capture off-ball movement.
