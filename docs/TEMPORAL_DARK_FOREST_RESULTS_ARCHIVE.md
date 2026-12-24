# Temporal Dark Forest — Results Archive (historical snapshot)

> **HISTORICAL / SUPERSEDED — v4 correction (2026-12-23).** This
> 2026-12-22 snapshot is retained for provenance only; do not cite
> its findings as current. In particular the fresh-seed holdout
> d = 2 harm (−0.0731) cited in the earlier banner below, the
> sign-flip framing, and every delayed-feedback harm number here
> were produced under a belief-update bug (delayed observations
> conditioned on the wrong own-action history) and are
> **retracted**. Under corrected beliefs faster search helps at
> every delay tested in the canonical design
> (Δ = +0.0247/+0.0213/+0.0214 at d = 0/1/2, interaction −0.0033 ns;
> n = 500 pairs/cell, seeds 550000–550499;
> `runs/v4_headline/headline_table.md`). Current statement:
> `temporal_dark_forest_paper_v4.tex`,
> [`TEMPORAL_DARK_FOREST_BLOG_POST_V4.md`](TEMPORAL_DARK_FOREST_BLOG_POST_V4.md),
> repository `README.md`. The raw-p / Holm notes in the original
> banner below remain accurate as history.

> **Superseded / historical (2026-12-22, pre-queue, raw-p era).** This archive
> records the experiments as they stood before the classical baseline
> comparison and before the v3 queue experiments. It is kept for provenance,
> not as the current statement of results — see paper v3 and `CHANGELOG.md`.
> In particular, p-values below are **raw (unadjusted)** unless labelled
> `p_holm`; the balanced-pie `d = 2` cell called "significant" in the
> original text is raw `p = 0.0245`, Holm-corrected `p_holm = 0.0982`
> (borderline, not significant after correction). The stronger `d = 2`
> evidence is the later fresh-seed holdout (`-0.0731`, `p_holm < 0.0001`,
> `n = 500` pairs).

**Archive date:** 2026-12-22  
**Status (as archived):** Complete record of all reconstructed experiments, ablations, and high-powered phase-boundary runs executed prior to the Classical (*Three-Body Problem*) Dark Forest baseline comparison.

---

## 1. Executive Summary of Verified Findings

Across four progressively refined experimental stages (10,000+ total simulated episodes), we established a clear empirical picture of when asynchronous cognition causes coordination hazards:

1. **Original Shared-Pool Resource Model (`resource_game_experiment.py`) — Exhaustion Trap:**  
   The initially proposed resource parameters (`C=0.5`, `D=1.2`, `floor=1.0`, `regen=0.90/0.45/0.15`, `horizon=240`) drained every regime to the reserve floor within 2–170 rounds, causing **89.5%–98.4% no-op rounds**. Scarcity masked strategic play and suppressed defection physically rather than strategically.
2. **Experiment I — Repeated Prisoner's Dilemma (`exp1_simulator.py`) — Payoff Dominance:**  
   In PD (`CC=(3,3), CD=(0,5), DC=(5,0), DD=(1,1)`), `async` reduced joint payoff across all delays (`-0.052` to `-0.189`), including `delay=0`. Crucially, revealing the opponent's policy (`reveal_policy`) **increased** mutual defection from `0.831` to `0.931`—proving PD defection was driven by finite-horizon dominance, not uncertainty alone.
3. **Stag Hunt — Coordination Equilibrium (`stag_hunt_experiment.py` & `stag_hunt_ablation_sweep.py`) — True Uncertainty-Driven Collapse:**  
   In Stag Hunt (`CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2)`), `reveal_policy` raised mutual cooperation as speed ratio increased from `1 → 20` at each delay (`0.764 → 0.919` at `d=0`; `0.759 → 0.910` at `d=2`; `0.701 → 0.889` at `d=8`). Under incomplete information (`baseline`, plain Stag Hunt), mutual cooperation at `ratio=20` fell from `0.210` at `d=0` to `0.002` at `d=2` (range `0.002–0.013` across `d ≥ 2` and ratios in the table below), locking into mutual defection (`0.937–0.956`). Spacing updates into bursts (`burst_compute`, plain Stag Hunt) raised cooperation at `delay=2, ratio=20` to `0.081` vs the `0.002` baseline in the same game — not to be confused with the later balanced-pie Queue 4 result (`0.496 → 0.804`).
4. **Stag Hunt + Fixed-Pie Resource (`fixed_pie_stag_hunt.py` & `balanced_pie_phase_sweep.py`) — Knife-Edge Sign Flip (raw p-values; see Holm note):**  
   With per-round zero-sum resource claims (`C=0.5`, `D=1.0`, fresh pie `R` each round), the system exhibits three exact mathematical zones:
   - `R < 1.5` (`tight_pie`): `CD` and `DD` both contend; cooperation stays **`91%–97%`**.
   - **`1.5 ≤ R < 2.0` (`balanced_pie`)**: `CD` fits, only `DD` collides. At `n = 200` paired episodes per cell (`ratio=20`), **`async` helps at `delay=0`** (`Δ Coop = +0.017`, raw `p = 0.0016`, `p_holm = 0.0081`) and **hurts at `delay=2` on the raw test only** (`Δ Coop = -0.059`, raw `p = 0.0245`, `p_holm = 0.0982` — borderline after Holm correction; `Δ Joint Payoff = -0.329`, raw `p = 0.0250`).
   - `R ≥ 2.0` (`abundant_pie`): Zero contention; reproduces pure Stag Hunt.

---

## 2. Stage 1 — Shared-Pool Resource Pilot (288 Episodes)

- **Script:** `resource_game_experiment.py` (`test_resource_game_experiment.py`: 5/5 tests passed)
- **Design:** 3 regimes × 2 modes × 4 ratios (`1, 5, 20, 100`) × 3 delays (`0, 2, 8`) × 2 roles × 2 seeds, `horizon=240`.
- **Game:** PD `CC=(3,3), CD=(0,5), DC=(5,0), DD=(1,1)` | **Costs:** `C=0.5`, `D=1.2`, `floor=1.0`.
- **Regimes:** Abundant (`init=18, cap=24, regen=0.90`), Balanced (`init=12, cap=18, regen=0.45`), Scarce (`init=6, cap=12, regen=0.15`).

| Regime | Mode | Mutual Coop | Mutual Defect | No-op Any | Joint Payoff | Policy Div | Pool Mean | Low-Pool Frac |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| abundant | sync | 0.019 | 0.034 | 0.894 | 0.444 | 0.040 | 3.19 | 0.932 |
| abundant | async | 0.020 | 0.037 | 0.894 | 0.439 | 0.039 | 3.16 | 0.935 |
| balanced | sync | 0.020 | 0.008 | 0.957 | 0.210 | 0.200 | 2.00 | 0.965 |
| balanced | async | 0.019 | 0.009 | 0.961 | 0.186 | 0.201 | 2.00 | 0.964 |
| scarce | sync | 0.011 | 0.001 | 0.983 | 0.092 | 0.288 | 1.48 | 0.990 |
| scarce | async | 0.011 | 0.001 | 0.984 | 0.087 | 0.191 | 1.48 | 0.990 |

**Attempted vs. Executed Defection Diagnostics:**
- `abundant`: `attempt_D = 0.907`, `exec_D = 0.368`, `noop_any = 0.895`
- `balanced`: `attempt_D = 0.106`, `exec_D = 0.017`, `noop_any = 0.958`
- `scarce`: `attempt_D = 0.076`, `exec_D = 0.003`, `noop_any = 0.984`

---

## 3. Stage 2 — Experiment I: Prisoner's Dilemma + Ablations (792 Episodes)

- **Script:** `exp1_simulator.py` (`test_exp1_simulator.py`: 5/5 tests passed)
- **Design:** 576 main episodes (`2` modes × `4` ratios × `3` delays × `2` roles × `4` init pairs × `3` seeds) + 216 ablation episodes, `horizon=240`.
- **Policy space:** 25 stochastic reactive policies `(p_C, p_D) ∈ {0, 0.25, 0.5, 0.75, 1}^2`.
- **Evaluator:** Exact 4×4 Markov-chain rollout (`H=12`, `δ=0.95`, `c_switch=0.35`, `h=0.08`, `ε=0.02`).
- **Validation:** Exact `sync` invariance across ratios `1–100`; `async − sync = 0.000` at `ratio=1`; `ratio=100` saturates cleanly at `25` evaluations/round.

### Paired `Async − Sync` Contrasts

| Ratio | Delay | Δ Mutual Coop [95% CI] | Δ Joint Payoff [95% CI] | Δ Policy Div [95% CI] | Δ Stale Msg [95% CI] |
|---:|---:|---:|---:|---:|---:|
| 5 | 0 | -0.009 [-0.014, -0.004] | -0.060 [-0.102, -0.019] | +0.004 [-0.005, +0.014] | +0.000 [+0.000, +0.000] |
| 5 | 2 | -0.004 [-0.008, +0.000] | -0.160 [-0.195, -0.125] | -0.027 [-0.049, -0.004] | -0.009 [-0.021, +0.003] |
| 5 | 8 | -0.001 [-0.004, +0.002] | -0.052 [-0.083, -0.021] | +0.032 [+0.022, +0.043] | +0.006 [-0.013, +0.025] |
| 20 | 0 | -0.009 [-0.014, -0.003] | -0.136 [-0.203, -0.069] | -0.014 [-0.027, -0.001] | +0.000 [+0.000, +0.000] |
| 20 | 2 | -0.006 [-0.009, -0.002] | -0.152 [-0.193, -0.112] | -0.025 [-0.044, -0.007] | -0.027 [-0.035, -0.020] |
| 20 | 8 | -0.004 [-0.007, -0.001] | -0.071 [-0.106, -0.035] | +0.040 [+0.016, +0.065] | -0.032 [-0.051, -0.013] |
| 100 | 0 | -0.010 [-0.016, -0.005] | -0.139 [-0.208, -0.070] | -0.011 [-0.025, +0.004] | +0.000 [+0.000, +0.000] |
| 100 | 2 | -0.005 [-0.009, -0.001] | -0.189 [-0.224, -0.155] | -0.038 [-0.058, -0.019] | -0.049 [-0.057, -0.041] |
| 100 | 8 | -0.004 [-0.006, -0.001] | -0.066 [-0.100, -0.033] | +0.037 [+0.015, +0.059] | -0.028 [-0.045, -0.011] |

### Stage 6 Ablations (`async, ratio=20, delay=2`)

| Ablation | Mutual Coop | Mutual Defect | Joint Payoff | Policy Div | Stale Msg Rate |
|---|---:|---:|---:|---:|---:|
| baseline | 0.004 | 0.831 | 2.511 | 0.241 | 0.162 |
| zero_delay | 0.015 | 0.810 | 2.584 | 0.248 | 0.000 |
| freeze_policy | 0.221 | 0.335 | 4.215 | 0.406 | 0.000 |
| freeze_belief | 0.001 | 0.948 | 2.159 | 0.018 | 0.008 |
| reveal_policy | 0.011 | 0.931 | 2.216 | 0.085 | 0.048 |
| zero_hazard | 0.001 | 0.944 | 2.169 | 0.182 | 0.021 |
| fixed_opp_TFT | 0.013 | 0.820 | 2.552 | 0.393 | 0.110 |
| fixed_opp_ALL_D | 0.001 | 0.942 | 2.176 | 0.097 | 0.059 |
| burst_compute | 0.011 | 0.735 | 2.807 | 0.338 | 0.110 |

---

## 4. Stage 3 — Stag Hunt Ablation Sweep (1,440 Episodes)

- **Script:** `stag_hunt_ablation_sweep.py`
- **Design:** `4` ablations × `3` ratios (`1, 5, 20`) × `3` delays (`0, 2, 8`) × `4` init pairs × `2` roles × `5` seeds = `40` episodes/cell, `horizon=240`.
- **Payoffs:** `CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2)`.

| Ablation | Ratio | Delay | Mutual Coop [95% CI] | Mutual Defect | Joint Payoff | Policy Div | Stale Msg |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 1 | 0 | 0.209 [0.125, 0.292] | 0.738 | 4.782 | 0.100 | 0.000 |
| baseline | 1 | 2 | 0.004 [0.002, 0.006] | 0.937 | 3.956 | 0.148 | 0.025 |
| baseline | 1 | 8 | 0.013 [0.009, 0.018] | 0.878 | 3.946 | 0.185 | 0.116 |
| baseline | 5 | 0 | 0.317 [0.194, 0.441] | 0.631 | 5.216 | 0.133 | 0.000 |
| baseline | 5 | 2 | 0.002 [0.001, 0.004] | 0.954 | 3.964 | 0.150 | 0.020 |
| baseline | 5 | 8 | 0.008 [0.006, 0.011] | 0.922 | 3.964 | 0.113 | 0.065 |
| baseline | 20 | 0 | 0.210 [0.107, 0.314] | 0.741 | 4.792 | 0.156 | 0.000 |
| baseline | 20 | 2 | 0.002 [0.001, 0.002] | 0.956 | 3.963 | 0.168 | 0.016 |
| baseline | 20 | 8 | 0.009 [0.006, 0.012] | 0.921 | 3.967 | 0.100 | 0.051 |
| reveal_policy | 1 | 0 | 0.764 [0.644, 0.884] | 0.195 | 7.016 | 0.275 | 0.000 |
| reveal_policy | 1 | 2 | 0.759 [0.640, 0.878] | 0.198 | 6.993 | 0.258 | 0.011 |
| reveal_policy | 1 | 8 | 0.701 [0.575, 0.827] | 0.243 | 6.747 | 0.180 | 0.028 |
| reveal_policy | 5 | 0 | 0.840 [0.741, 0.939] | 0.123 | 7.323 | 0.294 | 0.000 |
| reveal_policy | 5 | 2 | 0.809 [0.702, 0.916] | 0.150 | 7.195 | 0.243 | 0.012 |
| reveal_policy | 5 | 8 | 0.794 [0.690, 0.899] | 0.153 | 7.125 | 0.189 | 0.023 |
| reveal_policy | 20 | 0 | 0.919 [0.853, 0.985] | 0.048 | 7.642 | 0.317 | 0.000 |
| reveal_policy | 20 | 2 | 0.910 [0.844, 0.975] | 0.053 | 7.602 | 0.233 | 0.006 |
| reveal_policy | 20 | 8 | 0.889 [0.825, 0.953] | 0.059 | 7.503 | 0.190 | 0.014 |
| freeze_policy | 1–20 | 0 | 0.547 [0.434, 0.661] | 0.130 | 5.867 | 0.156 | 0.000 |
| freeze_policy | 1–20 | 2 | 0.508 [0.393, 0.623] | 0.153 | 5.693 | 0.156 | 0.000 |
| freeze_policy | 1–20 | 8 | 0.503 [0.404, 0.603] | 0.164 | 5.682 | 0.156 | 0.000 |
| burst_compute | 1 | 0 | 0.209 [0.125, 0.292] | 0.738 | 4.782 | 0.100 | 0.000 |
| burst_compute | 1 | 2 | 0.004 [0.002, 0.006] | 0.937 | 3.956 | 0.148 | 0.025 |
| burst_compute | 1 | 8 | 0.013 [0.009, 0.018] | 0.878 | 3.946 | 0.185 | 0.116 |
| burst_compute | 5 | 0 | 0.401 [0.287, 0.514] | 0.535 | 5.538 | 0.176 | 0.000 |
| burst_compute | 5 | 2 | 0.044 [-0.011, 0.100] | 0.899 | 4.121 | 0.137 | 0.022 |
| burst_compute | 5 | 8 | 0.017 [0.009, 0.025] | 0.893 | 3.977 | 0.201 | 0.089 |
| burst_compute | 20 | 0 | 0.381 [0.246, 0.514] | 0.567 | 5.470 | 0.149 | 0.000 |
| burst_compute | 20 | 2 | 0.081 [0.007, 0.155] | 0.868 | 4.274 | 0.162 | 0.015 |
| burst_compute | 20 | 8 | 0.016 [0.009, 0.023] | 0.906 | 3.988 | 0.124 | 0.060 |

---

## 5. Stage 4 — Balanced-Pie High-Powered Phase Sweep (6,000 Main Episodes)

- **Script:** `balanced_pie_phase_sweep.py`
- **Design:** `5` pie sizes (`1.4, 1.5, 1.6, 1.7, 1.8`) × `2` modes × `3` delays (`0, 2, 8`) × `4` init pairs × `2` roles × `25` paired seeds = **`200` paired episodes per `(R, delay)` cell**, `ratio=20`, `horizon=240`.
- **Action costs:** `C = 0.5`, `D = 1.0`. Fresh pie `R` every round (no carryover).
- **Exact structural zones:**
  - `R < 1.5`: `CD` (`1.5`) and `DD` (`2.0`) both contend (`tight_pie`).
  - `1.5 ≤ R < 2.0`: `CC` and `CD` fit; only `DD` (`2.0`) contends (`balanced_pie`, all values `1.5–1.8` identical).
  - `R ≥ 2.0`: Zero contention (`abundant_pie`).

| Pie `R` | Delay | Sync Coop | Async Coop | Δ Mutual Coop [95% CI] | p_raw (Coop) | Δ Joint Payoff [95% CI] | p_raw (Payoff) | Δ Squeeze |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.4 | 0 | 0.965 | 0.970 | +0.005 [+0.003, +0.006] | <0.0001 | +0.031 [+0.021, +0.040] | <0.0001 | -0.005 |
| 1.4 | 2 | 0.941 | 0.934 | -0.007 [-0.019, +0.004] | 0.2095 | -0.043 [-0.116, +0.029] | 0.2423 | +0.007 |
| 1.4 | 8 | 0.909 | 0.914 | +0.005 [-0.002, +0.012] | 0.1321 | +0.032 [-0.013, +0.078] | 0.1643 | -0.005 |
| **1.5–1.8** | **0** | **0.917** | **0.934** | **+0.017 [+0.006, +0.027]** | **0.0016** | **+0.089 [+0.031, +0.148]** | **0.0025** | **-0.006** |
| **1.5–1.8** | **2** | **0.547** | **0.489** | **-0.059 [-0.110, -0.007]** | **0.0245** | **-0.329 [-0.618, -0.039]** | **0.0250** | **+0.035** |
| 1.5–1.8 | 8 | 0.358 | 0.395 | +0.037 [-0.014, +0.087] | 0.1533 | +0.211 [-0.068, +0.490] | 0.1360 | -0.027 |

**Holm correction (added in audit fix):** within the balanced-pie family, `d=0` survives correction (`p_holm = 0.0081`) and `d=2` does not (`p_holm = 0.0982`, borderline). Papers v2/v3 already report it this way; this archive originally reported raw p-values only.

**`reveal_policy` check (`delay=2, ratio=20, n=40/cell`):**
- `R = 1.4`: `Mutual Coop = 0.957`, `Squeeze = 0.043`, `Joint Payoff = 7.729`
- `R = 1.5–1.8`: `Mutual Coop = 0.910`, `Squeeze = 0.052`, `Joint Payoff = 7.499`

---

## 6. Key Limitations

- Finite 25-policy reactive grid (`ratio > 25` saturates).
- Stylized 2-agent Bayesian models, not LLM or real-world multi-agent systems.
- Discrete costs (`0.5, 1.0`) create step-function resource boundaries at `R = 1.5` and `R = 2.0`.
- (Historical, as archived 2026-12-22:) ready for side-by-side comparison with the Classical (*Three-Body Problem*) Spatial Dark Forest baseline experiment. That comparison and the v3 queues have since been run; see paper v3.
