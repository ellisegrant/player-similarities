# How Stable Are "Similar Player" Recommendations? A Reproducibility Study Using Open Event Data

**Author:** Ellise Grant
**Status:** Living draft — updated after every step of the analysis. Not yet reviewed by a domain expert.
**Last updated:** 2026-12-26 (through Step 8 of 8 — see Section 10)

---

## Abstract

Recruitment tools in football routinely recommend "similar players" to scouts and analysts, but it is rarely reported how sensitive these recommendations are to modelling choices: how playing time is handled, which statistics are used, and which similarity method is applied. This project uses a public, season-long event dataset covering seven top-level competitions (Pappalardo et al., 2019) to build a baseline similarity model for midfielders, then formally measures how much its top-10 recommendations change under four kinds of perturbation: resampling the underlying matches, moving the minimum-minutes threshold, dropping feature groups, and switching to an entirely different similarity method. The headline result is that **similar-player recommendations are substantially unstable under every perturbation tested**, measured as the Jaccard overlap between a perturbed top-10 list and the baseline's: dropping just 20% of the season's matches at random leaves only about half of a player's top-10 list unchanged on average (mean Jaccard ≈ 0.54); dropping a single feature group (e.g. defensive actions) leaves under a third unchanged (mean Jaccard ≈ 0.29); and switching similarity method entirely, with identical input data, leaves under half unchanged (mean Jaccard ≈ 0.42). Four data-quality issues were discovered and corrected during this work (Section 7), underscoring the value of exactly this kind of reproducibility check.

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

## 4. Baseline and alternative model results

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

This is a striking early result: switching only the similarity method, with identical input data, can completely change who a specific player's "most similar" players are reported to be. It should not yet be read as a general finding — it is two players, not a systematic test — but it is a concrete preview of the instability this project exists to quantify, formalised in the next section.

## 5. Stability experiments

This section is the core of the research question: holding the real match data fixed, how much does a player's top-10 "most similar" list change when one modelling choice is perturbed at a time? Every perturbation below is compared back to the Step 4 baseline (cosine similarity, 16 standardised features, 900-minute cutoff, same 602 midfielders) using the **Jaccard overlap** of the two top-10 sets — the size of their intersection divided by the size of their union, which is 1.0 for identical lists and 0.0 when they share no players at all. Where a 95% confidence interval is reported for a mean Jaccard value, it is computed as mean ± 1.96 × standard error: for Section 5.1 (resampling), the standard error is taken across the 20 repeat-level means; for Sections 5.2–5.4 (single, deterministic computations each), it is taken across the per-player Jaccard values within that computation (602 players, or fewer where a stricter threshold reduced the eligible pool).

![Stability overview](figures/fig8_stability_overview.png)

*Figure 8. Distribution of per-player Jaccard overlap with the baseline top-10, across all four perturbation types. Boxes show the interquartile range; whiskers extend to the most extreme non-outlier values. The dotted line at 1.0 marks a perfectly unchanged list. No perturbation keeps the typical player's list fully intact.*

### 5.1 Resampling matches (Step 6a)

The season's 1,941 matches were randomly resampled 20 times, each time dropping a different random 20% of matches and rebuilding all 602 baseline players' per-90 profiles from the remaining 80% — same players, same features, same method, same threshold, only less data. Mean Jaccard overlap with the full-data baseline was consistently **0.52–0.54** across all 20 repeats (std. ≈ 0.16–0.17 per repeat), averaging **0.536** across repeats (95% CI 0.533–0.539, computed from the variation between the 20 repeat-level means — a tight interval, meaning the ~0.54 figure is not a fluke of which matches happened to be dropped). In other words, simply having had a slightly different (but equally valid) sample of the same season's matches — the kind of difference that would arise naturally from, say, data collection cutting off two months early — leaves roughly half of a typical player's top-10 list unchanged. This is pure sampling noise: nothing about the method, features, or player pool changed.

### 5.2 Minimum-minutes threshold (Step 6b)

The 900-minute cutoff was moved to four alternative values, rebuilding the eligible player pool and similarity rankings each time (minutes and action counts themselves are unchanged — only who's eligible to be compared changes):

| Threshold | Players eligible | Mean Jaccard vs. 900-min baseline | 95% CI |
|---|---|---|---|
| 450 min | 718 | 0.737 | 0.723–0.750 |
| 600 min | 677 | 0.798 | 0.786–0.810 |
| 900 min (baseline) | 602 | 1.000 (reference) | — |
| 1,200 min | 507 | 0.748 | 0.733–0.762 |
| 1,500 min | 427 | 0.602 | 0.584–0.620 |

Moving the threshold by a moderate amount (±300 minutes, roughly 3 matches) keeps 70–80% of the typical list intact. Moving it further (1,500 minutes, over double the baseline) drops overlap to 0.60 — and the relationship is not simply "closer threshold, closer result": 600 minutes outperforms 1,200 minutes despite being nominally further from 900 in absolute terms, which is itself informative — the effect of a threshold change depends on how many marginal players it adds or removes from the comparison pool, not just its numeric distance from the baseline.

### 5.3 Dropping feature groups (Step 6c)

The 16 baseline features were split into four interpretable groups, and each was removed in turn (the remaining features were re-standardised and re-compared from scratch):

| Group dropped | Features removed | Mean Jaccard vs. full-feature baseline | 95% CI |
|---|---|---|---|
| Attacking | shots_p90, goals_p90 (2) | 0.580 | 0.564–0.596 |
| Other | fouls_p90, offsides_p90, others_on_ball_p90 (3) | 0.487 | 0.472–0.502 |
| Passing | passes, smart passes, crosses, key passes, pass accuracy (5) | 0.356 | 0.341–0.372 |
| Defensive | duels, air duels, sliding tackles, interceptions, clearances, duel win % (6) | 0.291 | 0.277–0.306 |

This is the single most consequential perturbation tested. Removing the **defensive** feature group changes over 70% of the typical player's top-10 on average — more disruptive than losing 20% of the season's matches, and more disruptive than switching similarity method entirely (Section 5.4). Removing the small **attacking** group (shots and goals, only 2 of 16 features — unsurprising for midfielders, who rarely shoot or score relative to their other actions) changes the least, which is a sensible, non-arbitrary result: it suggests the ranking is not being driven by an idiosyncratic handful of features, but that passing and defensive-action features together carry most of the real signal in this particular feature set. The four groups' confidence intervals do not overlap, so this ordering (defensive < passing < other < attacking, in disruptiveness) is not an artefact of sampling noise across players — it reflects a real, consistent difference in how much each group of features contributes to the baseline ranking.

### 5.4 Switching similarity method (Step 6d)

Comparing the Step 4 baseline (cosine similarity) against the Step 5 alternative (PCA + Euclidean distance) across all 602 midfielders — not just the two anecdotal examples from Section 4.1 — gives a mean Jaccard overlap of **0.421** (95% CI 0.405–0.437). This confirms, formally and at full scale, what Section 4.1's two examples suggested: changing only the similarity method, with identical players and identical features, changes more than half of the typical top-10 list.

### 5.5 Interpretation

Ranked from least to most disruptive, the perturbations tested were: a moderate minutes-threshold shift (≈0.75–0.80) < a large minutes-threshold shift or dropping a small, low-signal feature group (≈0.58–0.60) < resampling 20% of the season's matches (≈0.53) < switching similarity method (≈0.42) < dropping a major feature group, passing or defensive (≈0.29–0.36). No perturbation tested left the list fully stable, and several of them — plausible choices any analyst might make without a second thought — changed the majority of a player's recommended comparisons. This directly answers the research question posed in Section 1: "similar player" recommendations built this way are not robust to small, defensible changes in methodology, and a single top-10 list should be read as one sample from a range of plausible answers, not a ground truth.

## 6. Interactive interface

The project's original plan (see the project's internal instructions) called for a small Streamlit app. That plan was deliberately revisited partway through: the goal shifted to building something closer to a polished, portfolio-grade interface, so the interactive layer was rebuilt as a proper client/server web app instead:

- **Backend:** a FastAPI service (`app/backend/`) that loads every artifact Steps 3-6 already produced (profiles, both similarity models, the stability results) once at startup, and serves them as a small JSON API. It also exposes one genuinely *live* computation — given an arbitrary minutes threshold, it reruns the real Step 6b logic (standardise, compute cosine similarity, rank, compare to the baseline) on the spot, rather than looking up a precomputed value.
- **Frontend:** a Next.js (React + TypeScript) app (`app/frontend/`) with three views:
  - **Player Explorer** — search any of the 602 qualifying midfielders, toggle between the baseline and alternative similarity methods, see the top-10 list, and click any result to see a feature-by-feature (z-score) breakdown of *why* the model considers the two players similar.
  - **Similarity Map** — every qualifying midfielder plotted in 2D (a PCA projection built solely for this visualisation, distinct from Step 5's 10-component alternative method), clickable to jump straight into the Explorer for that player.
  - **Stability Lab** — the Section 5 results as an interactive boxplot, plus a live slider over the minutes threshold that recomputes the model in real time and shows exactly how one chosen player's top-10 shifts as the threshold moves.

To run it locally: start the backend with `uvicorn main:app --reload --port 8000` from `app/backend/` (inside the project's Python environment, which needs `fastapi` and `uvicorn` in addition to `requirements.txt`'s original packages), then `npm install && npm run dev` from `app/frontend/` and open `http://localhost:3000`.

*A note on verification:* the interface was tested end-to-end through a full type-checked production build (`next build`, which caught and fixed two real bugs — a Recharts typing error, and a mismatched prop shape in the map's click handler that would have silently broken navigation), and every API endpoint was independently exercised with real requests against the live backend. The sandboxed environment this was built in could not run a visual, screenshot-based browser check, so the UI's appearance has not yet been visually confirmed by either the author or a reviewer — that is a concrete, open item for the next hands-on session, not a claim being made here.

## 7. Data-quality issues found and corrected

Three issues were caught during development and are recorded here for transparency, since they illustrate exactly the kind of fragility this project is designed to probe:

1. **Malformed substitution records.** A handful of matches store the literal string `"null"` rather than an empty list where no substitutions occurred, which crashed the minutes-played calculation until handled explicitly.
2. **Pass accuracy initially exceeded 100%.** Wyscout's "accurate" tag is shared across several event types (passes, duels, free kicks, shots, saves), not exclusive to passes. The first implementation summed the tag across all event types while dividing only by pass counts, producing an impossible result. This was caught by a basic sanity check (percentages must fall in [0, 100]) and corrected to restrict the tag to pass events only.
3. (Unrelated to the analysis, but corrected for data integrity) **722 player names were double-escaped in the raw file** — e.g. "Guðmundsson" stored as the literal text `Guðmundsson` rather than the intended character. Fixed so names display correctly.

A fourth issue surfaced while building the interface (Section 6), caught the same way as the second: a type-checked build and a careful read of the Recharts API documentation revealed that the Similarity Map's click handler was reading the wrong field of the event payload, which would have silently sent every click to an undefined player rather than erroring visibly. Fixed before the first production build passed.

## 8. Limitations

These apply to the project as a whole:

- Statistical similarity does not establish playing quality, value, or transfer suitability.
- Event data captures on-ball actions only; off-ball movement, positioning, and tactical context are invisible to this dataset.
- The stability experiments in Section 5 each change one thing at a time; combined effects (e.g. a stricter threshold *and* a smaller feature set *and* a different method, all at once) have not been tested and could compound or partially cancel out.
- The match-resampling experiment (5.1) holds the player pool fixed to isolate pure data noise; it does not capture the additional instability from players entering or leaving the eligible pool as their resampled minutes shift, which is a related but separate effect from Section 5.2's threshold experiment.
- All data comes from a single season (2017/18 for domestic leagues); results may not generalise to other seasons, competitions, or (untested here) other position groups.
- These findings describe *this* feature set and *these* two similarity methods; they are evidence that the specific pipeline built here is unstable, not a universal proof that no similarity method could ever be made more robust.
- The interactive interface (Section 6) has been functionally verified (type-checked build, live API round-trips) but not yet visually confirmed in a real browser by a person — treat its appearance, not its data, as unconfirmed until that happens.

## 9. Conclusion

This project set out to answer a narrow, concrete question: holding real match data fixed, how much do "similar player" recommendations change under small, individually defensible modelling choices? The answer, measured across four kinds of perturbation and 602 real midfielders, is that they change substantially every time — by as little as 20% (dropping a minor feature group) and by as much as 70% (dropping a major one), with resampling the same season's matches alone already changing roughly half of a typical list. None of the four perturbations tested is an unusual or adversarial choice; each is the kind of decision an analyst could easily make without a second thought, and each produces a meaningfully different shortlist of "similar" players for the same real player.

The practical implication is not that similarity-based scouting tools are useless, but that a single top-10 list should never be presented, or read, as a precise or singular answer. Reporting a *range* of plausible similar players across a few reasonable modelling choices — which this project's own interface now makes possible to generate interactively — would be a more honest and more useful product than the single ranked list most tools show today. The data-quality issues caught along the way (Section 7) reinforce the same point from a different angle: even a well-studied, widely-used public dataset contains quirks that silently break a model's assumptions until specifically checked for, which is itself an argument for building reproducibility checks into any similarity tool from the start rather than treating its output as self-evidently correct.

This is one feature set, two similarity methods, one position group, and one season of data. The findings describe the specific pipeline built here, not a universal law about player-similarity modelling — but the scale of the instability found, and the ordinariness of the choices that produced it, suggest the underlying concern generalises well beyond this particular project.

## 10. Project status and next steps

Final status against the original eight-step plan:

| Step | Description | Status |
|---|---|---|
| 1 | Load data, show scope | Done |
| 2 | Clean data, filter to midfielders | Done |
| 3 | Build per-90 player profiles | Done |
| 4 | Baseline similarity (cosine, standardised features) | Done |
| 5 | Alternative similarity method (Euclidean on PCA components) | Done |
| 6 | Stability experiments (match resampling, minutes threshold, feature-group ablation) | Done |
| 7 | Interactive interface: pick a player, see similar players and why (built as FastAPI + Next.js, not the originally planned Streamlit app — see Section 6) | Done, pending visual confirmation |
| 8 | Final write-up with full results, limitations, negative results | Done |

All eight steps of the original plan are now complete. The one genuinely open item is a first hands-on, visual pass over the interface (Section 6) by a person — everything else in this document describes work that has been run and checked against real output. The natural next step beyond the original plan is independent review: handing this document and the running interface to someone who did not build either, and seeing whether the findings and the tool hold up to a fresh, critical look.

## References

Pappalardo, L., Cintia, P., Rossi, A. et al. A public data set of spatio-temporal match events in soccer competitions. *Scientific Data* 6, 236 (2019). https://doi.org/10.1038/s41597-019-0247-7
