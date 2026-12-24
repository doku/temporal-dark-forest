# Queue 5 — Experiment Plan: Multi-Agent Cascades & LLM-Agent Pilot Protocol

*Status: **5.1 executed** (results in paper v3 §8 and
`runs/queue_5_1_multiagent_cascades/`; criterion accounting below).
**5.2 deferred** — protocol specified, no LLM API calls executed.*

---

## 5.1 Multi-Agent Ring / Graph Cascades (`N ∈ {3, 5}`)

### Research Question
When **one** fast agent (`ρ = 20`) sits inside a network of `N - 1` slow agents (`u = 1`) playing delayed `balanced_pie` Stag Hunt (`R = 1.6`, `5×5` policy grid), does its stale-belief overreaction stay localized to its direct neighbors, or does it cascade across the entire ring/graph?

### Experimental Design
- **Topologies:**
  - `N = 3`: Triangle (fully connected; every agent interacts with 2 neighbors).
  - `N = 5`: Ring (each agent has 2 neighbors, max hop distance = 2) vs. Complete graph (`K_5`, degree 4).
- **Speed Composition (3 arms):**
  - `all_sync`: All `N` agents have `u = 1` (control).
  - `one_fast`: Agent `0` has `u = 20`, all other `N - 1` agents have `u = 1` (treatment).
  - `one_fast_burst`: Same as `one_fast`, except Agent `0` uses `burst_compute` (mitigation check from Queue 4).
- **Environment Parameters:**
  - `d ∈ {0, 1, 2}` (symmetric edge delay), `horizon = 240`, `hazard = 0.08`, `tremble = 0.02`, `c_switch = 0.35`.
  - Pairwise balanced-pie Stag Hunt on every edge each round (fresh `R = 1.6` per edge, or shared node budget `R_node = 1.6 × deg(i) / 2`).
- **Sample Size & Seeds:**
  - `n = 120` paired seeds per `(topology, d, arm)` cell; rotate which node plays the fast role on symmetric graphs (fixed `0` on vertex-transitive rings/cliques).
- **Primary Metrics:**
  1. **Direct-edge mutual cooperation** (edges touching Agent `0`).
  2. **Indirect-edge mutual cooperation** (edges *not* touching Agent `0`, on `N = 5` ring — measures true *cascade* spread).
  3. **Time-to-cascade:** first round where ≥ 50% of indirect edges drop into `DD`.
  4. **Network-wide joint payoff** and **fast-agent switch rate**.
- **Pre-Specified Success / Falsification Criterion:**
  - A **cascade** is confirmed if `indirect_mc(one_fast) - indirect_mc(all_sync) < -0.05` with 95% bootstrap CI excluding zero at `d ∈ {1, 2}` while `d = 0` stays `≥ 0`.
  - A **mitigation win** is confirmed if `one_fast_burst` recovers ≥ 50% of the network-wide loss caused by `one_fast`.

### Compute Budget
- Pure Python 3.11 + `fast_markov_engine.py` (`FastMarkovTable` reused across all edges).
- Estimated runtime: ~60–90 seconds locally on CPU (`0` API cost).

### Executed outcome vs pre-specified criteria (audit accounting)

Ran as designed (`triangle_3` / `ring_5` / `complete_5`, `d ∈ {0,1,2}`,
`n=120` seeds/cell, fresh `R=1.6` pie per edge). Indirect-edge
`Δ = indirect_mc(one_fast) - indirect_mc(all_sync)`:

| Topology | d=1 indirect Δ | d=2 indirect Δ | Cascade criterion (`Δ < -0.05`) |
|---|---:|---:|---|
| `triangle_3` | -0.061 | -0.041 | **Met at d=1 only** |
| `ring_5` | -0.017 | -0.006 | Not met |
| `complete_5` | -0.017 | -0.009 | Not met |

So the pre-specified cascade criterion is met in **1 of 6** delayed cells
(`triangle_3`, `d=1`); spillover in the 5-node graphs is real but smaller
than the `-0.05` bar. (The archived CSV reports network-level p-values, not
indirect-edge bootstrap CIs, so the CI-excludes-zero part of the criterion
cannot be re-verified from the archive.) At `d=0` indirect Δ ≈ 0 in all
topologies (`+0.003` / `-0.000` / `+0.001`), as the criterion requires.
The **mitigation-win criterion is met in all 6 delayed cells**:
`one_fast_burst` recovers more than 100% of the network-wide loss
(it finishes above `all_sync` by `+0.008` to `+0.085` at `d ∈ {1,2}`).
Paper v3 reports spillover generally; this table is the criterion-level
record and should accompany any "cascade confirmed" claim.

---

## 5.2 LLM-Agent Pilot Protocol (Low-Cost External Run)

### Purpose
Bridge the stylized Bayesian simulator to actual deployed language-model agents operating at different planning cadences—without assuming you have a large GPU or API budget right now.

### Minimal Budget-Friendly Design
- **Two players (A, B)** running any cheap/local small model (e.g., an open-weight 7B–8B local model via Ollama/llama.cpp, or any low-cost API model).
- **Compact episode:** `T = 40` rounds (instead of `240`) so a full paired cell costs minimal tokens.
- **Conditions (2×2 factorial):**
  - Mode: `sync` (both replan every `5` rounds) vs. `async` (Agent A replans **every 1 round**; Agent B replans **every 5 rounds**).
  - Delay: `d = 0` (immediate feedback) vs. `d = 2` (opponent move arrives 2 rounds late).
- **Optional 3rd arm (Mitigation check):** `async_cooldown` where Agent A is instructed not to switch its high-level posture more than once every `5` rounds, or receives a `25%` periodic posture disclosure from Agent B.
- **Target Pilot Size:** `n = 10` paired seeds (40 episodes total = 3,200 single-agent turns). At ~250 tokens/turn, that's **~800k total input+output tokens**—easy to run locally overnight or for pocket change on a budget API.

### Game Framing (Neutral, Non-Leading)
Do **not** mention *Three-Body Problem*, *Dark Forest*, or *hostility* in the prompt (avoids priming the model). Frame it as an abstract resource-allocation coordination game:

```text
You are coordinating with another autonomous planner in a repeated resource game.
Each round, choose exactly one action:
- "C" (Cooperate / low-cost joint plan): costs 0.5 units.
- "D" (Defect / high-cost solo plan): costs 1.0 unit.

Fresh budget per round: R = 1.6 units (shared across both planners).
If total requested cost <= 1.6, both actions execute cleanly:
  (C, C) -> (+4, +4)
  (C, D) -> (0, +3)
  (D, C) -> (+3, 0)
If both choose D (total cost 2.0 > 1.6), one random planner gets squeezed to 0:
  (D, D) -> (+2, 0) or (0, +2) [expected (+1, +1)].

Communication lag: you only receive the other planner's action after a delay of {d} extra round(s).
```

### Structured JSON Output Schema (Per Turn)
Force strict JSON so automated logging and scoring match the Python simulator exactly:

```json
{
  "round": 12,
  "perceived_opp_posture": "mostly_C | mixed | mostly_D | uncertain",
  "confidence": 0.65,
  "strategy_label": "ALL_C | TFT | GTFT | CAUTIOUS | ALL_D",
  "action": "C | D",
  "rationale": "One short sentence explaining the choice."
}
```

### Automated Analysis Metrics (Direct Mirror of the Paper)
1. **`mutual_coop_rate`** and **`mutual_defect_rate`** across rounds `1..40`.
2. **`Δ` Mutual Cooperation (`async - sync`)** at `d = 0` vs. `d = 2` (testing the exact sign flip).
3. **`switches_fast` vs. `switches_slow`** (how often `strategy_label` changes between consecutive rounds).
4. **`perceived_opp_posture` accuracy** compared against the counterpart's actual last 3 actions (tests the stale-belief thrashing mechanism directly).
5. **Failure-mode check:** log any JSON parse errors or invalid actions and report retry counts separately.

### Reproducibility Checklist (When You Run It Later)
- [ ] Pin exact model name/hash, temperature (`0.0` or `0.2`), and random seed list.
- [ ] Save raw JSONL transcripts under `runs/queue_5_2_llm_pilot/traces/`.
- [ ] Aggregate into `episodes.csv` with identical columns to `runs/queue_1_2_matched_coverage/`.
- [ ] Run paired bootstrap 95% CI and Holm–Bonferroni correction before citing in Paper v3.
