# v4 Simulation-Count Accounting (Phase 2C, 2026-12-23)

Replaces the retracted ">35,000 paired simulations" (claim table R12).
**Units are never summed across kinds.** Pairs, episodes, cells, and
seeds are different units; every total below names its unit, and
duplicated rows/conditions are de-duplicated before totalling.
All counts were verified 2026-12-23 by counting rows in the data
files in `runs/v4_*/` and the legacy `runs/*/` archive — not by
trusting track reports (report numbers agreed wherever both exist).

## Unit definitions

- **Pair row**: one row of `pair_deltas.csv` — one paired contrast
  unit (usually async vs sync on the same seed/init/role; queue4:
  one arm episode vs the sync/async20 baseline; queue3: one row
  carries *both* belief arms, i.e. two pairs; classical
  `pair_diffs.csv`: one seed paired across legacy/fixed modes).
  Pair rows in different cells usually reuse the same seeds, so pair
  rows are **not** independent units; effective n is in the claim
  table.
- **Episode row**: one row of `episodes.csv` — one simulated episode
  (one arm/mode, one seed). Only some experiments archive episodes.
- **Cell**: one condition combination at the stated n. **Distinct
  cells** de-duplicate conditions that are identical by construction
  (listed per experiment); reported/aggregate rows can exceed
  distinct cells.
- **Represented episodes**: episodes implied by pair rows (×2 for an
  async+sync pair) where no `episodes.csv` exists. This counts
  archived information, not necessarily distinct simulations run
  (sync caching and identical-by-construction arms are noted).

## A. v4 runs (fixed-belief reruns + labelled legacy diagnostic arms)

| Experiment (folders) | Cells (distinct) | n/cell | Archived pair rows | Archived episode rows | Seeds | Duplicates / distinct-regime notes |
|---|---|---|---|---|---|---|
| Headline + planner ablation (`v4_headline`, `v4_planner_ablation`) | 16 (14) | 500 pairs | 8,000 | — (16,000 represented) | 550000–550499, same pair in every cell | `v4_headline` 3,000 rows are an exact subset of `v4_planner_ablation` (verified row-wise) — counted once. d=0 delay-aware ≡ zero-delay exact (2 cells duplicate by construction). 12 fixed cells + 4 legacy d=2 cells |
| Queue1.3 delay×speed heatmap (`v4_queue1_3`) | 56 (48 tested) | 500 pairs | 28,000 | — (56,000 represented; ≈28,000 distinct simulated) | 500000–500499 reused across cells | ρ=1 cells (8) structural Δ=0, async≡sync exact. Sync episodes cached across ρ (bit-identical): distinct sync 4,000 + distinct async 24,000 |
| Queue1.2 matched coverage (`v4_queue1_2`) | 16 stage-cells (10 distinct conditions) | screen 200, holdout 500 pairs | 5,000 | — (10,000 represented) | screen 501000–501199, holdout 502000–502499 | (5×5,ρ=20), (7×7,ρ=39), (9×9,ρ=65) appear in both stages on different seeds — replication, not new conditions. Sync cached across ρ |
| Balanced-pie R sweep (`v4_balanced_pie`) | 6 distinct (15 reported contrast rows) | 512 pairs = 64 seed clusters | 3,072 | 6,144 | 503000–503063 | R∈[1.5,2.0) is **one** condition: R=1.5/1.7/1.8 rows are labelled duplicates of R=1.6 (9 of 15 contrast rows), not evidence. Reveal check (80 episodes, seeds 504000–504004) reported but **not archived** — excluded from all totals |
| Queue2.1 step size η (`v4_queue2_1`) | 20 | 60 pairs | 1,200 | — (2,400 represented) | 510000–511199, disjoint per cell | — |
| Queue2.2 memory-1 (`v4_queue2_2`) | 4 adaptive + 36 self-play | 160 pairs; 60 seeds | 640 (adaptive only) | — (1,280 represented; self-play 2,160 episodes aggregate-only) | adaptive 513360–513999; self-play 511200–513359 | Self-play has **no archived pair/episode rows** (`self_play_results.csv` aggregate only) — excluded from pair total |
| Queue2.3 hazard (`v4_queue2_3`) | 24 (18 symmetric + 6 asymmetric) | 120 pairs | 2,880 | — (5,760 represented) | 514000–516879, disjoint per cell | — |
| Queue3.4 planning noise σ_plan (`v4_queue3_4`) | 18 | 120 pairs | 2,160 | — (4,320 represented) | 516880–519039, disjoint per cell | σ_plan ≠ σ_exec (robustness job3) |
| Queue3.1 oracle transparency (`v4_queue3_1`) | 21 | 500 pairs × 2 belief arms/row | 10,500 rows (=21,000 belief-pairs) | — (42,000 represented; 33,000 distinct) | 520000–520499 reused across cells | d=0 rows (3,500) fixed≡legacy exact; p_reveal=1, d>0 rows (1,000) fixed≡legacy exact — legacy arm adds no distinct episodes there |
| Queue3.2 channel noise (`v4_queue3_2`) | 24 reported (21 distinct) | 500 pairs × 2 belief arms/row | 12,000 rows (=24,000 belief-pairs) | — (48,000 represented; 35,000 distinct) | 521000–521499 reused | flip=0 ≡ drop=0 (3 cells, 1,500 rows duplicated exact, counted in Holm m as declared); d=0 fixed≡legacy |
| Queue3.3 asymmetry (`v4_queue3_3`) | 17 reported (15 distinct) | 500 pairs × 2 belief arms/row | 8,500 rows (=17,000 belief-pairs) | — (34,000 represented; 26,000 distinct) | 522000–522499 reused | Part A (0,0)≡Part B CD_fast=0,d=0 and A (2,2)≡B CD_fast=0,d=2 exact (1,000 rows duplicated); d=0 fixed≡legacy |
| Queue4 mitigations + equal compute (`v4_queue4_mitigations`, `v4_equal_compute_fixed`) | 78 (26 arms × d∈{0,1,2}) | 500 pairs | 39,000 distinct (27,000 + 21,000 in folders) | 39,000 distinct (27,000 + 21,000 in folders) | 530000–530499, same pairs every arm/delay | One union run split across two folders: 6 common arms (sync_both1, async20, burst20_honest_q20, cooldown20_aligned_even20, legacy_burst20, reveal_p0.25) = 9,000 pair/episode rows duplicated exact across folders — counted once |
| Queue5 networks (`v4_queue5_1`) | 54 episode cells (3 topologies × 3 arms × 3 delays × 2 beliefs) | 120 seeds | 4,320 (indirect-metric pair rows only) | 6,480 | 540000–540119 | `pair_deltas.csv` archives only the indirect-edge contrast (2 arms); network/direct Δs recompute from `episodes.csv` |
| Robustness (`v4_robustness`) | job1 6 + job2 22 cell-Δs (11 distinct configs × 2 delays) + job3 6 distinct (14 reported R rows/belief) | 200 / 64 / 80 pairs | 3,088 (fixed arm only) | — (6,176 represented, fixed) | job1 541000–541024, job2 542000–542007, job3 543000–543009 | Sensitivity: 11 distinct configs (legacy "15/15" duplicated base 5×). Smooth σ_exec: 7 R values = 3 distinct payoff regimes, copies labelled `copied_from_R`. **Legacy arm aggregate-only** — no legacy pair rows archived |
| Solidification (`v4_solidification`) | 8 fixed cells (holdout/mechanism/grid49/jitter × d∈{0,2}) | 500 / 100 / 80 / 80 pairs | 1,520 (fixed arm only) | — (3,040 represented, fixed) | 544000–547079 blocks per suite | **Legacy arm aggregate-only** — no legacy pair rows archived. Classical Wilson job not rerun (reads legacy archive) |
| Resource game (`v4_resource`) | 9 (3 regimes × d∈{0,2,8}) | 50 pairs (25 seeds × 2 roles) | 450 (fixed arm) | 1,800 (both beliefs × both modes) | 548000–548024 | Ratio=20 only; other ratios not rerun |
| Classical Dark Forest (`v4_classical`) | 57 conditions (48 core + 9 ablations) × 2 modes = 114 episode cells | core 100, ablations 500 | 9,300 pair-diffs (legacy-vs-fixed, separate unit) | 18,600 | 560000–569299, disjoint block per condition, paired across modes | Summary has 171 rows = 114 mode rows + 57 paired-diff rows |

### v4 totals (one unit at a time)

- **130,330 archived pair rows** across the 15 paired v4 experiments
  above (headline/planner and queue4/equal-compute de-duplicated;
  queue3 rows each carry two belief-pairs, counted as rows here).
  Classical pair-diffs are a different unit: **9,300**, not added.
- **72,024 archived episode rows** in the five experiments that
  archive `episodes.csv` (balanced-pie 6,144 + queue4/equal-compute
  union 39,000 + queue5 6,480 + resource 1,800 + classical 18,600).
  Experiments without `episodes.csv` contribute represented episodes
  (table column), which are **not** added to this total.
- **Cells**: 16+56+16+6+20+4+24+18+21+24+17+78+54+34+8+9+57 = 462
  reported cells/conditions, of which distinct-condition cells are
  fewer wherever the table notes duplicates (planner d=0, ρ=1,
  coverage stages, R duplicates, flip0/drop0, 3.3 overlaps,
  robustness copies). Do not quote 462 as "independent conditions".
- Seeds are reused across cells within most experiments (paired
  design) and disjoint across experiments (blocks 500000–569299);
  pair-row totals therefore overstate independent information by
  design — effective n per claim is in the claim table.

Suggested prose (README §6 / paper supplement): "The v4 reruns
archive 130,330 paired-contrast rows across 15 experiments
(plus 9,300 classical legacy-vs-fixed pair-diffs), with per-experiment
cells, n, and seed ranges in [this table]; 72,024 episode rows are
archived where episode-level output exists. Counts are not summed
across units, and duplicated conditions are counted once."

## B. Legacy archive (pre-v4, legacy beliefs unless noted; historical only)

Counted row-wise from `runs/*/` (non-`v4_`). Most legacy queue runs
are **aggregate-only** (no pair rows), so their underlying pairs
cannot be recomputed; "represented pairs" sums the aggregate `n`
column and inherits every duplicate in those files.

| Legacy folder | Archived rows (by file) | Represented pairs/episodes (aggregate n) | Notes |
|---|---|---|---|
| `balanced_pie_phase_sweep` | episodes 6,000; contrasts 15 | 3,000 pairs | 3,600/6,000 episode rows are R-duplicate copies (R=1.5/1.7/1.8) |
| `classical_dark_forest` | episodes 2,400; ablations 9 | 900 ablation episodes | Oracle/legacy model only |
| `exp1_pilot` | episodes 576; aggregates 24; contrasts 12; ablations 9 | 576 episodes / 288 pairs | Pilot |
| `fixed_pie_pilot` | episodes 2,160 | — | Pilot |
| `queue_1_2_matched_coverage` | results 16 | 2,600 pairs | Aggregate-only |
| `queue_1_3_delay_speed_heatmap` | results 48 | 5,760 pairs | Aggregate-only; ρ=20 not run |
| `queue_2_1_continuous_policies` | results 20 | 1,200 pairs | Aggregate-only |
| `queue_2_2_memory1_strategies` | adaptive 4; self-play 36 | 640 adaptive pairs | Aggregate-only |
| `queue_2_3_belief_stress_test` | hazard 18; asymmetric 6 | 2,160 symmetric pairs (+720 asymmetric) | Aggregate-only |
| `queue_3_1_partial_transparency` | results 21 | 3,150 pairs | Aggregate-only |
| `queue_3_2_channel_noise` | results 24 | 3,600 pairs | Aggregate-only; flip0/drop0 duplicate included |
| `queue_3_3_asymmetry` | delay 8; stakes 9 | 1,200 + 1,350 pairs | Aggregate-only |
| `queue_3_4_noisy_planning_sweep` | results 18 | 2,160 pairs | Aggregate-only |
| `queue_4_mitigations` | comparison 16 | 3,200 (n column) | Aggregate-only |
| `queue_5_1_multiagent_cascades` | results 27 | 3,240 seed-rows | Aggregate-only |
| `resource_game_pilot` | episodes 288; aggregates 72; contrasts 36 | 288 episodes / 144 pairs | Pilot, n_pairs=4/cell headline cells |
| `robustness_suite` | sensitivity 15; smooth 14; stat-audit 6 | 1,200 stat-audit pairs | 15 sensitivity rows = 11 distinct configs; 14 smooth rows = 7 R × 2 delays = 3 regimes |
| `solidification_suite` | holdout 2; mechanism 4; grid 2; jitter 2; classical Wilson 9 | 1,000 + 400 + 160 + 160 pairs; 900 Wilson episodes | Aggregate-only |
| `stag_hunt_ablation_sweep` | sweep 36 | 1,440 episodes | Aggregate-only |
| `stag_hunt_pilot` | episodes 576 | — | Pilot |
| `v3_holm_audit` | summary 11 | — | Audit of archived p-values, no new simulations |
| `settling_a_belief_fix` | pair_diffs 6,000 | 6,000 pair rows | Settling checks: fixed vs legacy arms, seeds 200000+ |
| `settling_b_equal_compute` | episodes 26,000; diffs 26,000; arm_summary 52 | 26,000 episodes/pair rows | Legacy-belief equal-compute (Track B) |
| `settling_c_factorial` | pair_diffs 14,400 | 14,400 pair rows | Settling factorial, seeds 400000+ |

Legacy totals (one unit at a time, duplicates included as archived):
**38,000 archived episode rows** (balanced 6,000 + classical 2,400 +
exp1 576 + fixed-pie 2,160 + resource 288 + stag-hunt pilot 576 +
settling-B 26,000) and **46,400 settling pair/diff rows**
(6,000 + 26,000 + 14,400). Aggregate-only queue runs represent
≈35k pairs by their `n` columns, but with duplicated conditions,
reused seeds, and no pair-level archive that number must not be
quoted as a simulation count — it is exactly the unit-mixed
aggregate R12 retracts. Legacy numbers are historical/diagnostic
only; no v4 claim rests on them (claim table rule 4).

## C. Gaps found while counting (fix before quoting)

1. `v4_robustness` and `v4_solidification` archive fixed-arm pair
   rows only (no belief column); their legacy arms exist only as
   summary/aggregate rows. Legacy-vs-fixed contrasts there cannot be
   recomputed from pair data.
2. `v4_queue2_2` self-play (2,160 episodes) and the balanced-pie
   reveal check (80 episodes) have no archived pair/episode rows.
3. Aggregate CSVs in queue1/queue2 store cell means at 4–5 decimals;
   recomputed pair-row means differ by ≤5×10⁻⁵ (rounding). Quote
   claim-table values, not re-rounded aggregates.
