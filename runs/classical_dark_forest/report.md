# Classical (*Three-Body Problem*) Dark Forest Baseline Report

- **Core episodes:** 2400 (`4` delays × `3` `p_boom` × `4` intelligence profiles × `50` seeds, **all truly benevolent pairs**)
- **Ablations:** 9 conditions × `100` episodes each (`both truly benevolent`)

## Core Matrix: First-Strike Rate (Both Civilizations Truly Benevolent, `p_hostile = 0.25`)

| Delay `d` | `p_boom` | `k=(0,0)` | `k=(1,1)` | `k=(2,2)` | `k=(2,0)` (asym) |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.00 | 0.000 | 0.000 | 0.000 | 0.000 |
| 0 | 0.02 | 0.000 | 0.000 | 0.000 | 0.000 |
| 0 | 0.10 | 0.000 | 0.000 | 0.000 | 0.000 |
| 2 | 0.00 | 1.000 | 1.000 | 1.000 | 1.000 |
| 2 | 0.02 | 0.800 | 0.800 | 1.000 | 0.960 |
| 2 | 0.10 | 0.360 | 1.000 | 1.000 | 1.000 |
| 8 | 0.00 | 1.000 | 1.000 | 1.000 | 1.000 |
| 8 | 0.02 | 0.800 | 1.000 | 0.980 | 0.980 |
| 8 | 0.10 | 0.440 | 1.000 | 1.000 | 0.980 |
| 20 | 0.00 | 1.000 | 1.000 | 0.960 | 0.980 |
| 20 | 0.02 | 0.840 | 1.000 | 0.980 | 0.980 |
| 20 | 0.10 | 0.420 | 1.000 | 1.000 | 0.980 |

## One-at-a-Time Ablations (Ref: `d=8, p_boom=0.02, p_hostile=0.25, k=(2,2), fixed_pie`)

| Ablation | Strike Rate [95% CI] | Mutual Survival | Peace Frac | Hide Frac | Dark Forest Eq |
|---|---:|---:|---:|---:|---:|
| baseline_fixed_pie | 0.970 [0.936, 1.004] | 0.120 | 0.000 | 0.284 | 1.000 |
| abundant_resources | 0.980 [0.952, 1.008] | 0.110 | 0.000 | 0.128 | 0.980 |
| zero_delay | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 0.000 | 0.000 |
| zero_tech_boom | 0.960 [0.921, 0.999] | 0.160 | 0.000 | 0.128 | 0.960 |
| zero_hostile_prior | 0.000 [0.000, 0.000] | 1.000 | 0.730 | 0.101 | 0.000 |
| high_hostile_prior_50 | 1.000 [1.000, 1.000] | 0.100 | 0.000 | 0.128 | 1.000 |
| naive_k0 | 0.830 [0.756, 0.904] | 0.450 | 0.310 | 0.128 | 0.830 |
| low_detect_10pct | 0.390 [0.294, 0.486] | 0.710 | 0.000 | 0.829 | 1.000 |
| asym_intel_k2_k0 | 0.970 [0.936, 1.004] | 0.180 | 0.000 | 0.237 | 1.000 |

## Classical (Spatial) vs. Temporal Dark Forest Comparison

| Dimension | Classical (*Three-Body Problem*) | Temporal (Our Verified Archive) |
|---|---|---|
| Primary source of mismatch | Interstellar light-delay `d` + tech explosion | Asynchronous cognition speed (`ratio = 20`) + hidden policy drift |
| Stakes / absorbing failure | Existential elimination (`-12` vs `+3.5` peace) | Repeated payoffs + zero-sum per-round squeeze |
| Mechanism when `delay = 0` | Peace survives (zero first-strike risk) | Speed **helps** cooperation (`+1.7%, p = 0.0016` in `R=1.5–1.8`) |
| Mechanism when `delay > 0` | Benevolent civs preemptively strike once Chain of Suspicion (`k >= 1`) triggers | Speed **hurts** cooperation (`-5.9%, p = 0.0245` at `d=2` in `R=1.5–1.8`) |
| Effect of transparency / zero prior | `p_hostile=0` & `d=0` suppress strikes | `reveal_policy` restores `91.0%` mutual cooperation |
| Scarcity role | Amplifies preemptive strike pressure | Creates exact knife-edge (`1.5 ≤ R < 2.0`) where `DD` collides |
