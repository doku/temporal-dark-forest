# v4 Classical Dark Forest — paired legacy-vs-fixed (fresh seeds)

- Seeds 560000–569299, disjoint block per condition; same seed under both modes (paired). Core n=100/cell, ablations n=500/condition. All pairs truly benevolent.
- Legacy = archived illustrative-oracle model (FTL revelation, ground-truth exposure, hand-built suspicion). Fixed = leakage fix (see `classical_dark_forest.py` docstring for definition + remaining assumptions).
- Strike-rate CIs are Wilson 95%; paired-diff CIs are normal-approx on per-seed diffs.

## Ablations: strike rate legacy -> fixed

| Ablation | Legacy [Wilson] | Fixed [Wilson] | Paired diff [95% CI] | Fixed peace | Legacy peace |
|---|---:|---:|---:|---:|---:|
| baseline_fixed_pie | 0.994 [0.983, 0.998] | 0.000 [0.000, 0.008] | -0.994 [-1.001, -0.987] | 0.900 | 0.000 |
| abundant_resources | 0.974 [0.956, 0.985] | 0.000 [0.000, 0.008] | -0.974 [-0.988, -0.960] | 0.950 | 0.000 |
| zero_delay | 0.000 [0.000, 0.008] | 0.000 [0.000, 0.008] | +0.000 [+0.000, +0.000] | 0.909 | 1.000 |
| zero_tech_boom | 0.950 [0.927, 0.966] | 0.000 [0.000, 0.008] | -0.950 [-0.969, -0.931] | 0.900 | 0.000 |
| zero_hostile_prior | 0.000 [0.000, 0.008] | 0.000 [0.000, 0.008] | +0.000 [+0.000, +0.000] | 1.000 | 0.715 |
| high_hostile_prior_50 | 1.000 [0.992, 1.000] | 0.800 [0.763, 0.833] | -0.200 [-0.235, -0.165] | 0.548 | 0.000 |
| naive_k0 | 0.808 [0.771, 0.840] | 0.000 [0.000, 0.008] | -0.808 [-0.843, -0.773] | 0.901 | 0.333 |
| low_detect_10pct | 0.376 [0.335, 0.419] | 0.000 [0.000, 0.008] | -0.376 [-0.418, -0.334] | 1.000 | 0.000 |
| asym_intel_k2_k0 | 0.962 [0.941, 0.976] | 0.000 [0.000, 0.008] | -0.962 [-0.979, -0.945] | 0.901 | 0.000 |

## Core matrix: strike rate (legacy / fixed)

| Delay | p_boom | k=(0,0) | k=(1,1) | k=(2,2) | k=(2,0) |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| 0 | 0.02 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| 0 | 0.10 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| 2 | 0.00 | 0.99 / 0.00 | 1.00 / 0.00 | 0.97 / 0.00 | 0.95 / 0.00 |
| 2 | 0.02 | 0.83 / 0.00 | 0.77 / 0.00 | 0.98 / 0.00 | 0.95 / 0.00 |
| 2 | 0.10 | 0.35 / 0.00 | 0.99 / 0.00 | 0.99 / 0.00 | 1.00 / 0.00 |
| 8 | 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 0.97 / 0.00 | 0.98 / 0.00 |
| 8 | 0.02 | 0.79 / 0.00 | 0.97 / 0.00 | 0.97 / 0.00 | 0.97 / 0.00 |
| 8 | 0.10 | 0.34 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 0.99 / 0.00 |
| 20 | 0.00 | 1.00 / 0.00 | 0.99 / 0.00 | 0.97 / 0.00 | 0.98 / 0.00 |
| 20 | 0.02 | 0.79 / 0.00 | 0.98 / 0.00 | 0.98 / 0.00 | 0.97 / 0.00 |
| 20 | 0.10 | 0.33 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 0.99 / 0.00 |

## Headline contrast (baseline d=8 vs zero delay, k=(2,2))

- Legacy: 0.994 at d=8 -> 0.000 at d=0.
- Fixed: 0.000 at d=8 -> 0.000 at d=0; peace_frac 0.900 (d=8) vs 0.909 (d=0).

See REPORT.md (repo root of this track) for interpretation, mechanism, and what remains assumed.
