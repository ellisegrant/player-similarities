# How Stable Are "Similar Player" Recommendations? A Reproducibility Study Using Open Event Data

**Author:** Ellise Grant
**Status:** Living draft — updated after every step of the analysis. Not yet reviewed by a domain expert.
**Last updated:** 2026-12-25 (through Step 5 of 8 — see Section 7)

---

## Abstract

Recruitment tools in football routinely recommend "similar players" to scouts and analysts, but it is rarely reported how sensitive these recommendations are to modelling choices: how playing time is handled, which statistics are used, and which similarity method is applied. This project uses a public, season-long event dataset covering seven top-level competitions (Pappalardo et al., 2019) to build a baseline similarity model for midfielders and will, in later steps, stress-test it by perturbing playing-time thresholds, feature sets, and the similarity method itself, measuring how much the top-10 recommended players change under each perturbation. This document reports progress through data loading, cleaning, profile construction, and two similarity models (a cosine-similarity baseline and a PCA + Euclidean alternative); the formal, dataset-wide stability experiments that are the core research contribution are not yet run. An early, informal comparison of the two models already shows a striking result for one player (zero overlap in the top-5 "most similar" list between methods), motivating the stability work to come. Three data-quality issues were discovered and corrected during this work (described in Section 5), underscoring the value of the planned reproducibility checks.

## 1. Introduction

Scouting departments and recruitment platforms increasingly rely on statistical "similar player" tools to shortlist transfer targets. These tools reduce a player's season to a vector of numbers and rank other players by distance or similarity in that vector space. The convenience of a ranked list can create an impression of precision that the underlying method may not support: small, defensible changes — a different minutes cutoff, a different stat basket, a different distance metric — can plausibly reorder who appears "similar" to whom.

**Research question.** How much do similar-player recommendations change when we vary (1) minutes played, (2) which features are used, and (3) the similarity method, holding the underlying data fixed?

This is a reproducibility/robustness study, not a player-quality or recruitment-success study. No claim is made here about whether statistically "similar" players are good replacements for one another on the pitch.

## 2. Data

**Source.** The Wyscout public event dataset released alongside Pappalardo, L., Cintia, P., Rossi, A. et al. *A public data set of spatio-temporal match events in soccer competitions*. Sci Data 6, 236 (2019). https://doi.org/10.1038/s41597-019-0247-7. Distributed via figshare under CC BY 4.0.

**Coverage.** Every logged on-ball event (passes, shots, duels, fouls, etc.) for one season of five domestic top flights plus two international tournaments:

![Matches per competition](figures/fig1_matches_per_competition.png)

*Figure 1. Matches per competition. 1,941 matches total: England, France, Italy, and Spain each played a full 380-match season; Germany's Bundesliga plays 306 (18 teams instead of 20); the World Cup 2018 and Euro 2016 contribute 64 and 51 matches respectively.*

**Scale.** 3,603 players, 142 teams, roughly 3.25 million logged events, ~950 MB of raw JSON.

**Position breakdown.** Players are pre-labelled by Wyscout into one of four role groups:

![Players per role](figures/fig2_players_per_role.png)

*Figure 2. All 3,603 players by position group. Midfielders are the largest group (1,257), which is why this project studies them first.*

## 3. Methods

### 3.1 Data cleaning and scope restriction

Two data-quality issues were fixed in the player roster before any analysis: height and weight were coded as `0` for unknown values rather than a true missing value, which would have silently biased any average that included them; these were converted to proper missing values. The roster was then filtered to the **Midfielder** role group only (1,257 of 3,603 players) — comparing across position groups is left for future work, since a winger and a center-back are not meaningfully "similar" on the same feature basis.

### 3.2 Player profile construction

For every midfielder, on-ball actions were aggregated across all of their appearances in the dataset and converted to a **per-90-minutes** rate, so that a player who featured in every match is compared fairly with one who played half a season. Minutes played were derived match-by-match from the lineup, bench, and substitution records: starters are credited from minute 0, substitutes from their entry minute, and any player sent off has their minutes capped at the red-card minute. Matches are assumed to run 90 minutes; only 10 of 1,941 matches (0.5%) went to extra time, so this is a minor simplification, not a major source of error.

![Minutes played distribution](figures/fig3_minutes_distribution.png)

*Figure 3. Minutes played across all 1,257 midfielders. A large group of fringe/unused squad players cluster near zero minutes; a provisional cutoff of 900 minutes (≈10 full matches) is applied before building similarity profiles, keeping 602 of 1,257 players. This cutoff is a modelling choice, not a finding — Step 6 of this project's plan tests directly how sensitive the final results are to where this line is drawn.*

Sixteen per-90 features were built from the event taxonomy: passing volume, duels, fouls, shots, offsides, general ball-carrying actions, crosses, aerial duels, clearances, "smart" (through) passes, key passes, goals, sliding tackles, and interceptions, plus two rate features — pass accuracy and duel win rate — computed as percentages rather than per-90 counts.

![Feature distributions](figures/fig4_feature_distributions.png)

*Figure 4. Distribution of four representative features among the 602 qualifying midfielders. Pass accuracy centers in the high-70s to high-80s percent, consistent with professional-level passing; key passes per 90 is right-skewed, as expected — most midfielders create few clear chances, a smaller number create many.*

### 3.3 Baseline similarity model

The sixteen features were standardised (zero mean, unit variance) and compared pairwise using cosine similarity. Standardising first matters because cosine similarity is still sensitive to each feature's scale: passing volume (0–100 per 90) would otherwise dominate a comparison against, say, goals per 90 (0–0.6), regardless of standing direction. For every qualifying midfielder, the 10 most similar other midfielders by this measure were retained.

### 3.4 Alternative similarity model

A second, deliberately different method was built so that Step 6 can measure how much the two methods agree. Instead of comparing all 16 standardised features directly, the features were first compressed with Principal Component Analysis (PCA), and similarity was then measured as plain Euclidean (straight-line) distance between players in that compressed space — smaller distance means more similar.

![PCA variance explained](figures/fig6_pca_variance.png)

*Figure 6. Cumulative variance explained as more principal components are added. Reaching the project's 90% variance target requires 10 of the 16 possible components — the features are not highly redundant, so compressing them loses real information, which is exactly the kind of trade-off this alternative method is meant to expose.*

## 4. Results so far

As a qualitative sanity check (not a formal validation), the baseline model's output was inspected for a few recognisable players:

![Similarity example](figures/fig5_similarity_example.png)

*Figure 5. Christian Eriksen's five most similar midfielders under the baseline model. The top match, Luis Alberto, and second match, Kevin De Bruyne, are both widely regarded as elite creative attacking midfielders — the kind of grouping a football-literate reader would expect, which is a reasonable (if informal) sign that the feature set and normalisation are capturing real stylistic signal rather than noise.*

Two further examples from the same run, reported directly from script output (no numbers in this document are invented):

- **Dušan Tadić** → N. Sliti, R. de Paul, G. Kakuta, F. Kainz, José Luis Morales — wide, creative profiles.
- **Kevin Strootman** → V. Koziello, S. Rudy, Zurutuza, Jorginho, N. Mendy — deeper, more possession/duel-oriented profiles.

These checks are illustrative, not a validation methodology; they do not establish that the baseline model is "correct," only that its output is not obviously nonsensical.

### 4.1 First look at method sensitivity

Running the same 602 midfielders through the alternative (PCA + Euclidean) method and comparing its top-5 against the baseline's top-5 for the same two players already gives an early, informal answer to part of the research question — before any of Step 6's formal resampling experiments:

![Method comparison](figures/fig7_method_comparison.png)

*Figure 7. Overlap between the baseline and alternative methods' top-5 lists, for the same two players shown earlier. For Eriksen, 3 of the top 5 names are the same under both methods. For Strootman, the overlap is exactly zero — the two methods agree on nothing in his top 5, despite using the same underlying player data.*

This is a striking early result: switching only the similarity method, with identical input data, can completely change who a specific player's "most similar" players are reported to be. It should not yet be read as a general finding — it is two players, not a systematic test — but it is a concrete preview of the instability this project exists to quantify, and it directly motivates Step 6's formal, dataset-wide stability measurements.

## 5. Data-quality issues found and corrected

Two issues were caught during development and are recorded here for transparency, since they illustrate exactly the kind of fragility this project is designed to probe:

1. **Malformed substitution records.** A handful of matches store the literal string `"null"` rather than an empty list where no substitutions occurred, which crashed the minutes-played calculation until handled explicitly.
2. **Pass accuracy initially exceeded 100%.** Wyscout's "accurate" tag is shared across several event types (passes, duels, free kicks, shots, saves), not exclusive to passes. The first implementation summed the tag across all event types while dividing only by pass counts, producing an impossible result. This was caught by a basic sanity check (percentages must fall in [0, 100]) and corrected to restrict the tag to pass events only.
3. (Unrelated to the analysis, but corrected for data integrity) **722 player names were double-escaped in the raw file** — e.g. "Guðmundsson" stored as the literal text `Guðmundsson` rather than the intended character. Fixed so names display correctly.

## 6. Limitations

These apply to the project as a whole and will be revisited as later steps are completed:

- Statistical similarity does not establish playing quality, value, or transfer suitability.
- Event data captures on-ball actions only; off-ball movement, positioning, and tactical context are invisible to this dataset.
- The 900-minute cutoff, the specific choice of 16 features, and cosine similarity on standardised features are each one defensible choice among several — their individual and combined effect on the output has not yet been measured. That measurement is the actual point of this project and is planned for Step 6.
- All data comes from a single season (2017/18 for domestic leagues); results may not generalise to other seasons or competitions.

## 7. Project status and next steps

This paper will be extended after each remaining step in the project plan:

| Step | Description | Status |
|---|---|---|
| 1 | Load data, show scope | Done |
| 2 | Clean data, filter to midfielders | Done |
| 3 | Build per-90 player profiles | Done |
| 4 | Baseline similarity (cosine, standardised features) | Done |
| 5 | Alternative similarity method (Euclidean on PCA components) | Done |
| 6 | Stability experiments (match resampling, minutes threshold, feature-group ablation) | Not started |
| 7 | Streamlit interface: pick a player, see similar players and why | Not started |
| 8 | Final write-up with full results, limitations, negative results | Not started |

An interactive interface (Section 7, Step 7) is also planned, so that the eventual reviewer can explore individual players and comparisons directly rather than relying solely on this document.

## References

Pappalardo, L., Cintia, P., Rossi, A. et al. A public data set of spatio-temporal match events in soccer competitions. *Scientific Data* 6, 236 (2019). https://doi.org/10.1038/s41597-019-0247-7
