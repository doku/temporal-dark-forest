# Temporal Dark Forest — Master Research Queue (Task of Queues)

**Current Baseline (v2.1):** `https://github.com/doku/temporal-dark-forest`  
- Core paper: `temporal_dark_forest_paper_v2.pdf` (7 pages, 10/10 unit tests passing, 64-file repo bundle).  
- Proven baseline: `balanced_pie (R=1.6, ρ=20, 25-policy grid)` shows a replicated sign flip (`d=0: +0.0244`, `d=2: -0.0731`, both `p_holm < 0.0001` on `n=500` fresh holdout seeds).  
- Open question: Does the flip persist when **search coverage (`ρ / |Π|`)** is matched across finer grids, where is the exact **critical delay `d*`**, and which **guardrails** eliminate the `d=2` crash?

---

## Queue 1 — High-Impact Core Resolution (Grid Artifact vs. Real Law)
*Goal: Settle the single biggest reviewer question before running any broader sweeps.*

- [x] **1.1 Precomputed `|Π| × |Π|` Payoff Lookup Engine (`fast_markov_engine.py`)**
  - Cache exact `4×4` Markov rollout values for `(p_self, p_opp, s_self, s_opp)` per fixed `(R, c_C, c_D)` so `7×7`, `9×9`, and `256`-policy sweeps run 10–30× faster in pure Python.
  - Validate bit-for-bit agreement with `fixed_pie_stag_hunt.py` on 100 random policy pairs and add unit tests.
- [x] **1.2 Matched-Coverage Grid Sweep (`5×5`, `7×7`, `9×9`)**
  - Compare **fixed `ρ=20`** vs. **matched 80% coverage**: `5×5 (|Π|=25, ρ=20)`, `7×7 (|Π|=49, ρ=39)`, and `9×9 (|Π|=81, ρ=65)` at `R=1.6`, `d ∈ {0, 2}`.
  - Stage A screen: `n=80` paired episodes/cell; Stage B confirmation: `n=400` fresh holdout seeds on any cell showing a sign flip.
- [x] **1.3 Fine-Grained Critical Delay × Speed Heatmap (`d × ρ`)**
  - Sweep `d ∈ {0, 1, 2, 3, 4, 6, 8, 12}` × `ρ ∈ {1, 2, 4, 8, 16, 32}` (plus matched-coverage ratios) on `balanced_pie (R=1.6)` to locate the exact **critical delay `d*`** (especially `d=1` vs. `d=2` vs. `d=3`).
  - Produce vector PDF/PNG heatmap figure.

---

## Queue 2 — Eliminating Grid Artifacts (Continuous & Richer Policies)
*Goal: Verify whether the Temporal Dark Forest survives outside simple `(p_C, p_D)` discrete grids.*

- [x] **2.1 Continuous `(p_C, p_D) ∈ [0, 1]^2` Policy Dynamics**
  - Replace the discrete grid with continuous local search / evolutionary hill-climbing / small-step updates (no grid spacing at all).
  - Test step-size `η ∈ {0.05, 0.15, 0.30}` and `d ∈ {0, 1, 2, 4}` to see whether large-jump thrashing reproduces the `d=2` crash.
- [x] **2.2 Memory-1 Joint-State Strategies `(p_CC, p_CD, p_DC, p_DD)`**
  - Add classic named strategies (*Grim Trigger*, *Win-Stay-Lose-Shift / Pavlov*, *Generous TFT*, *Two-Tits-for-Tat*, *Suspicious TFT*) alongside random joint-state strategies.
  - Measure whether reactive forgiveness strategies survive `d=2` better than `(p_C, p_D)` policies.
- [x] **2.3 Bayesian Belief-Model Stress Test**
  - Compare exact Bayesian updates vs. recency-weighted exponential forgetting vs. miscalibrated hazard beliefs (`h_assumed ≠ h_true`).

---

## Queue 3 — Real-World Channels, Asymmetry & Edge Cases
*Goal: Test messy communication and asymmetric stakes closer to deployed systems.*

- [x] **3.1 Partial Transparency Curve (`p_reveal`)**
  - Sweep `p_reveal ∈ {0.0, 0.10, 0.25, 0.50, 0.75, 1.0}` at `d=2` to find the minimum disclosure rate that prevents collapse.
- [x] **3.2 Channel Noise & Packet Drops**
  - Add action-flip observation noise (`5%, 10%, 15%`) and random message drop rates (`10%, 25%, 50%`) alongside `d ∈ {0, 2}`.
- [x] **3.3 Asymmetric Delay & Asymmetric Stakes**
  - Test `d_A ≠ d_B` (fast perception vs. slow perception) and asymmetric sucker payoff `CD` (one agent loses more when betrayed).
- [x] **3.4 Noisy Cost Planning Phase Map**
  - Expand the `σ=0.15` noisy-planning check into a full sweep `σ ∈ {0.0, 0.02, 0.05, 0.10, 0.15, 0.25}` to find the exact noise threshold where the `d=2` crash disappears.

---

## Queue 4 — Practical Mitigations & AI-Safety Guardrails
*Goal: Turn the diagnosis ("policy thrashing on stale beliefs") into concrete, testable fixes.*

- [x] **4.1 Policy Cooldown (`k ∈ {1, 2, 3, 5}` rounds)**
  - Forbid strategy switching more than once every `k` rounds; measure recovery in mutual cooperation and joint payoff at `d=2`.
- [x] **4.2 Hysteresis / Adaptive Switching Threshold**
  - Sweep switching cost / minimum gain threshold (`c_switch ∈ {0.35, 0.70, 1.25, 2.00}`) and compare against `freeze_policy`.
- [x] **4.3 Entropy-Triggered Pacing (Adaptive `u_fast`)**
  - Automatically throttle the fast agent's update rate when its belief entropy exceeds a threshold (`H_max`), testing if dynamic slowdown beats fixed `burst_compute`.
- [x] **4.4 Mitigation Comparison Table**
  - Compare cooperation recovery, worst-case seed loss (5th percentile), and average payoff overhead across Cooldown, Hysteresis, Entropy Pacing, `burst_compute`, and Partial Transparency.

---

## Queue 5 — Multi-Agent Cascades & LLM-Agent Bridge
*Goal: Extend beyond two stylized Bayesian agents.*

- [x] **5.1 Multi-Agent Ring / Graph (`N ∈ {3, 5}`)**
  - Place one fast agent (`ρ=20`) among `N-1` slow agents under `d=2` Stag Hunt to test whether one twitchy agent triggers a network-wide defection cascade.
- [~] **5.2 (protocol ready, deferred) Small LLM-Agent Pilot (Optional External-Model Run)**
  - Define a clean JSON/prompt protocol for two LLM agents operating at asymmetric planning cadences (every 1 round vs. every 5 rounds) on delayed fixed-pie Stag Hunt, with automated scoring and trace logging.

---

## Queue 6 — Paper v3 Integration, Verification & Release
*Goal: Fold completed queues into a stronger publication-ready artifact.*

- [x] **6.1 Regenerate Publication Figures & Tables**
  - Add matched-coverage bar chart, `d × ρ` critical-delay heatmap, `p_reveal` curve, and mitigation comparison plot (vector PDF + 300 DPI PNG).
- [x] **6.2 Statistical Audit & Holdout Verification**
  - Apply Holm–Bonferroni across all new confirmatory tests, Wilson score 95% CIs on bounded probabilities, bootstrap CIs, and role-symmetry checks.
- [x] **6.3 Update `temporal_dark_forest_paper_v3.tex/.pdf` & GitHub Release**
  - Update `README.md`, `CITATION.cff`, `run_all.py`, run `python3 -m unittest`, verify clean `pdflatex` compile, and bundle/push release `v3.0`.

---

### Execution Rules
1. Always tackle **one queue item at a time**, saving CSVs and summary stats under `runs/queue_<N>_<item>/`.
2. Use **paired seeds** and **two-stage screening** (`n=80` screen → `n=400–500` disjoint holdout seeds on boundary cells).
3. Keep reporting honest: record null results and boundary conditions alongside positive findings.
4. Keep citations strictly to sources actually used (`liu2008`).
