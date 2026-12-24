# Track 8/8 — Sensitivity, robustness & null comparison

Book-faithful model (`book_dark_forest.py`, unmodified), benevolent-forced in every cell (strike rate = suspicion-chain preemption, not malicious draws). Wilson 95% CIs throughout. Seeds disjoint from 1,800,000 (blocks in config.json).

Core-bug note (core not modified): 6 book-model episodes crashed in `run_episode` horizon drain (`sorted(inbox)` compares payload dicts when two same-sender/same-kind items share an arrival round). Crashed episodes are excluded and counted per cell (`crashes` columns); rates/CIs use completed n.

## (a) Global sensitivity — Latin hypercube

400 parameter sets (LHS, RNG seed 20261224; uniform except elim_loss/tau log-uniform, delay/k integer), n=100 episodes/set, non-swept parameters at book-preset values, signal_lik_b=0.85 fixed. Strike rate across sets: mean 0.433, median 0.355, IQR [0.000, 0.890], fraction of sets with rate 0: 0.275, with rate >0.5: 0.438.

| rank | parameter | range | Spearman ρ | p | low-tercile rate | high-tercile rate | Δ (high−low) |
|---|---|---|---|---|---|---|---|
| 1 | tau | [0.01, 0.5] | +0.476 | 5.5e-24 | 0.264 | 0.682 | +0.419 |
| 2 | peace_payoff | [1.0, 5.0] | -0.425 | 5.6e-19 | 0.643 | 0.260 | -0.382 |
| 3 | resource_gain | [0.0, 1.0] | +0.306 | 4.2e-10 | 0.265 | 0.539 | +0.274 |
| 4 | p_hostile | [0.01, 0.5] | +0.253 | 3.1e-07 | 0.306 | 0.509 | +0.204 |
| 5 | strike_cost | [0.0, 20.0] | -0.183 | 0.00023 | 0.478 | 0.341 | -0.136 |
| 6 | elim_loss | [12, 5000] | +0.143 | 0.0041 | 0.364 | 0.473 | +0.109 |
| 7 | p_boom | [0.0, 0.1] | +0.133 | 0.0079 | 0.375 | 0.531 | +0.156 |
| 8 | leth_equal | [0.4, 1.0] | +0.102 | 0.042 | 0.393 | 0.491 | +0.098 |
| 9 | retaliation_certainty | [0.0, 1.0] | -0.101 | 0.044 | 0.494 | 0.401 | -0.094 |
| 10 | delay | [0, 30] | +0.069 | 0.17 | 0.408 | 0.490 | +0.082 |
| 11 | k | [0, 3] | -0.033 | 0.51 | 0.448 | 0.418 | -0.030 |
| 12 | signal_lik_h | [0.05, 0.85] | +0.027 | 0.59 | 0.440 | 0.442 | +0.002 |
| 13 | detection_hazard | [0.0, 0.2] | -0.011 | 0.83 | 0.436 | 0.405 | -0.031 |
| 14 | silence_lr | [1.0, 1.15] | +0.010 | 0.84 | 0.414 | 0.418 | +0.004 |

LHS dimensions are independent by construction, so ρ is an unconfounded marginal association (monotone effect only; non-monotone effects are understated — see tornado). Per-set rate noise at n=100 (SE ≤0.050) attenuates ρ somewhat but does not reorder strong effects.

### One-at-a-time tornado from book preset (range endpoints, n=300/level)

Book-preset centre strike rate: 0.808 [0.775, 0.838] (n=600).

| parameter | low value → rate [95% CI] | high value → rate [95% CI] | span |
|---|---|---|---|
| peace_payoff | 1.0 → 0.997 [0.981, 0.999] | 5.0 → 0.007 [0.002, 0.024] | 0.990 |
| p_hostile | 0.01 → 0.003 [0.001, 0.019] | 0.5 → 0.937 [0.903, 0.959] | 0.933 |
| tau | 0.01 → 0.283 [0.235, 0.337] | 0.5 → 1.000 [0.987, 1.000] | 0.717 |
| strike_cost | 0.0 → 0.767 [0.716, 0.811] | 20.0 → 0.060 [0.038, 0.093] | 0.707 |
| leth_equal | 0.4 → 0.113 [0.082, 0.154] | 1.0 → 0.790 [0.740, 0.832] | 0.677 |
| elim_loss | 12 → 0.050 [0.031, 0.081] | 5000 → 0.610 [0.554, 0.663] | 0.560 |
| resource_gain | 0.0 → 0.717 [0.663, 0.765] | 1.0 → 0.983 [0.962, 0.993] | 0.267 |
| p_boom | 0.0 → 0.913 [0.876, 0.940] | 0.1 → 0.660 [0.605, 0.711] | 0.253 |
| retaliation_certainty | 0.0 → 0.770 [0.719, 0.814] | 1.0 → 0.603 [0.547, 0.657] | 0.167 |
| detection_hazard | 0.0 → 0.597 [0.540, 0.651] | 0.2 → 0.690 [0.636, 0.740] | 0.093 |
| silence_lr | 1.0 → 0.733 [0.681, 0.780] | 1.15 → 0.810 [0.762, 0.850] | 0.077 |
| signal_lik_h | 0.05 → 0.670 [0.615, 0.721] | 0.85 → 0.743 [0.691, 0.789] | 0.073 |
| delay | 0 → 1.000 [0.987, 1.000] | 30 → 0.946 [0.915, 0.967] | 0.054 |
| k | 0 → 0.757 [0.705, 0.802] | 3 → 0.757 [0.705, 0.802] | 0.000 |

Tornado spans use full range endpoints, so they overstate plausible-range importance for parameters whose book value sits near one end (e.g. signal_lik_h=0.85 is the cheap-talk endpoint; leth_equal=0.95 near max). Read together with LHS ρ, which weights the whole range evenly.

### Shape check (LHS quintile mean strike rates; k by value)

Spearman misses non-monotone effects; quintiles (80 sets each) expose them:

| parameter | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---|---|---|---|---|
| elim_loss | 0.326 | 0.422 | 0.442 | 0.540 | 0.435 |
| p_boom | 0.364 | 0.417 | 0.354 | 0.547 | 0.483 |
| delay | 0.407 | 0.378 | 0.366 | 0.530 | 0.485 |
| detection_hazard | 0.375 | 0.513 | 0.446 | 0.436 | 0.396 |
| silence_lr | 0.406 | 0.461 | 0.439 | 0.417 | 0.442 |
| signal_lik_h | 0.414 | 0.461 | 0.419 | 0.394 | 0.477 |
| tau | 0.240 | 0.275 | 0.384 | 0.520 | 0.747 |
| peace_payoff | 0.728 | 0.526 | 0.378 | 0.311 | 0.222 |

Mean strike rate by reasoning depth: k=0: 0.497 (100 sets); k=1: 0.399 (100 sets); k=2: 0.382 (100 sets); k=3: 0.455 (100 sets).

## (b) Robustness

### Seed-block stability (5 disjoint blocks × n=300 per headline cell)

| cell | block rates | pooled rate [95% CI] | range | SD across blocks | binomial SD expected |
|---|---|---|---|---|---|
| book | 0.723, 0.760, 0.723, 0.777, 0.780 | 0.753 [0.730, 0.774] | 0.057 | 0.028 | 0.025 |
| shipped_like | 0.000, 0.000, 0.000, 0.000, 0.000 | 0.000 [0.000, 0.003] | 0.000 | 0.000 | 0.000 |
| book_p_hostile_0.05 | 0.010, 0.000, 0.003, 0.000, 0.003 | 0.003 [0.001, 0.008] | 0.010 | 0.004 | 0.003 |
| book_silence_lr_1.0 | 0.710, 0.743, 0.750, 0.730, 0.713 | 0.729 [0.706, 0.751] | 0.040 | 0.018 | 0.026 |

### Horizon (n=300/cell)

| preset | T=30 | T=60 | T=120 | T=300 |
|---|---|---|---|---|
| book | 0.780 [0.730, 0.823] | 0.790 [0.740, 0.832] | 0.717 [0.663, 0.765] | 1.000 [0.987, 1.000] |
| shipped_like | 0.000 [0.000, 0.013] | 0.000 [0.000, 0.013] | 0.000 [0.000, 0.013] | 0.000 [0.000, 0.013] |

Note horizon also enters the annuity A in EU (stationary approximation), so this is not a pure censoring check: longer T raises stream value W relative to elim_loss.

### n convergence (book preset, nested prefixes of one 1,600-episode run)

| n | strike rate [95% CI] | Wilson width |
|---|---|---|
| 50 | 0.820 [0.692, 0.902] | 0.210 |
| 100 | 0.820 [0.733, 0.883] | 0.150 |
| 200 | 0.815 [0.755, 0.863] | 0.107 |
| 400 | 0.797 [0.755, 0.834] | 0.079 |
| 800 | 0.780 [0.750, 0.807] | 0.057 |
| 1600 | 0.772 [0.751, 0.792] | 0.041 |

Prefixes are nested, not independent replicates; the point is CI width scaling (~1/√n) and estimate drift, cross-checked by the seed blocks above.

## (c) Null comparison — shipped fixed vs shipped-like vs book (k=2, n=400/cell)

| p_hostile | delay | shipped fixed [95% CI] | shipped-like [95% CI] | book [95% CI] | book − shipped |
|---|---|---|---|---|---|
| 0.05 | 0 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.955 [0.930, 0.971] | +0.955 |
| 0.05 | 8 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.003 [0.000, 0.014] | +0.003 |
| 0.05 | 20 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.077 [0.055, 0.108] | +0.077 |
| 0.1 | 0 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.988 [0.971, 0.995] | +0.988 |
| 0.1 | 8 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.260 [0.219, 0.305] | +0.260 |
| 0.1 | 20 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.580 [0.531, 0.627] | +0.580 |
| 0.25 | 0 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 1.000 [0.990, 1.000] | +1.000 |
| 0.25 | 8 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.750 [0.705, 0.790] | +0.750 |
| 0.25 | 20 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.907 [0.875, 0.932] | +0.907 |
| 0.4 | 0 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.998 [0.986, 1.000] | +0.998 |
| 0.4 | 8 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.885 [0.850, 0.913] | +0.885 |
| 0.4 | 20 | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.010] | 0.960 [0.936, 0.975] | +0.960 |
| 0.5 | 0 | 0.623 [0.574, 0.669] | 0.000 [0.000, 0.010] | 1.000 [0.990, 1.000] | +0.377 |
| 0.5 | 8 | 0.850 [0.812, 0.882] | 0.000 [0.000, 0.010] | 0.917 [0.886, 0.941] | +0.068 |
| 0.5 | 20 | 0.550 [0.501, 0.598] | 0.000 [0.000, 0.010] | 0.978 [0.958, 0.988] | +0.427 |

Shipped-like vs shipped fixed: mean |Δ| = 0.135, max |Δ| = 0.850 over 15 cells. Book − shipped: mean +0.616, range [+0.003, +1.000]. Same seed0 per cell across the three models (seed streams are not paired episode-by-episode — RNG consumption differs by model — so treat as independent samples).

## Verdicts

1. **Payoff geometry and choice noise move the chain; the signature
   book mechanisms barely do (over these ranges).** LHS ranking:
   tau ρ=+0.476, peace_payoff −0.425, resource_gain +0.306,
   p_hostile +0.253, strike_cost −0.183 (all p≤2e-4); elim_loss,
   p_boom, leth_equal, retaliation_certainty weak (ρ≈0.10–0.14).
   Silence-as-evidence (silence_lr ρ=+0.010), signal credibility
   (signal_lik_h ρ=+0.027), detection_hazard (−0.011), delay (+0.069)
   and reasoning depth k (−0.033) are marginal-null globally, and
   their tornado spans at the book centre are also small
   (silence 0.077, signal_lik_h 0.073, delay 0.054, detection 0.093,
   k 0.000 — k=0 and k=3 both 227/300 strikes). Caveat: the book
   centre already strikes at 0.81, so ceiling compression shrinks
   upward OAT effects; the global LHS nulls are the stronger evidence.
2. **Depth does not compound monotonically.** LHS mean strike rate by
   k is U-shaped (k=0: 0.497, k=1: 0.399, k=2: 0.382, k=3: 0.455):
   level-0 agents already preempt on the prior alone, shallow
   recursion initially brakes, deeper recursion re-accelerates.
   Any "chain compounds with k" claim needs this qualifier.
3. **Several effects are non-monotone, so Spearman understates them.**
   elim_loss is an inverted U (tornado: L=12 → 0.050, centre L=200 →
   0.808, L=5000 → 0.610; LHS quintiles peak in Q4): existential
   stakes also deter one's own strike via flight/retaliation risk.
   Delay dips in the middle (0 → 1.000, 8 → 0.808, 30 → 0.946;
   same dip at delay=8 in the null table). p_boom is positive in LHS
   (ρ=+0.133) yet its tornado endpoints fall (0 → 0.913, 0.1 → 0.660)
   — interaction-driven, sign depends on where you stand.
   detection_hazard quintiles peak in Q2 then decline (more
   detection = more strike opportunities but also more exposure fear).
4. **Tau is a first-order driver, not a smoothing detail.** Strike
   rate rises monotonically across tau quintiles (0.240 → 0.747);
   tornado tau=0.01 → 0.283 vs tau=0.5 → 1.000. Conclusions drawn at
   tau=0.1 do not transfer to near-deterministic agents.
5. **Robustness: seed-stable within binomial noise, horizon-sensitive.**
   Book-preset block rates span 0.723–0.780 (pooled 0.753, n=1500);
   other headline cells are near-degenerate (shipped-like 0/1500,
   book p_hostile=0.05 pooled 0.003, book silence_lr=1 pooled 0.729 —
   silence off costs only ~0.02 vs book pooled, confirming verdict 1).
   Independent book-preset estimates (tornado centre 0.808 [n=600],
   convergence 0.773 [n=1600], horizon T=60 0.790 [n=300]) sit
   0.75–0.81: quote the headline as ≈0.75–0.81, not a point.
   Horizon is not a pure censoring knob: book strike rate is
   0.780/0.790/0.717/1.000 at T=30/60/120/300 (T=300 saturates;
   shipped-like stays 0 at all T). n-convergence: Wilson width
   0.210 (n=50) → 0.041 (n=1600), estimate drifting 0.820 → 0.773
   within CIs — n≥400/cell is adequate for ±0.04 claims.
6. **Null comparison: shipped-like approximates shipped only below
   the shipped threshold.** Identical 0.000 rates in all 12 cells
   with p_hostile≤0.4, but at p_hostile=0.5 shipped fixed strikes
   0.550–0.850 while shipped-like stays 0.000 (mean |Δ|=0.135,
   max 0.850, entirely from that row). The shipped-like preset's
   strike threshold lies above p=0.5 where the shipped model's lies
   between 0.4 and 0.5 — do not use shipped-like as a shipped proxy
   near/above threshold. (Code note: shipped_like_preset sets
   unverified_peace_bonus=50, not the 2.5 MODEL.md mentions; that
   large bonus plausibly suppresses its threshold crossing.)
7. **Book-vs-null divergence is large but not mainly
   chain-of-suspicion.** Book − shipped averages +0.616 (range
   +0.003 at p=0.05/delay=8 to +1.000); book strikes 0.955 even at
   p_hostile=0.05 with delay=0. But per verdict 1, the preset gap is
   carried mostly by generic parameters that differ between presets
   (elim_loss 200 vs 12, tau 0.1 vs 0.01, lethality, retaliation
   certainty, unverified-peace bonus, peace/resource payoffs), while
   silence_lr, cheap-talk signals and k — the book-specific
   mechanisms — contribute little marginal movement. Attributing the
   book preset's strike rate to the suspicion chain specifically is
   not supported by this sensitivity analysis; it is primarily a
   stakes/payoff/noise effect in this parameterisation.

## Files

- `run_sensitivity.py` — this study (rerun regenerates CSVs + report; `--report-only` rebuilds report from CSVs)
- `lhs_sets.csv`, `sensitivity_rank.csv`, `tornado.csv`, `robustness_seedblocks.csv`, `horizon.csv`, `n_convergence.csv`, `null_comparison.csv`, `config.json`
