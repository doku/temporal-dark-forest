# Phase B track 2 — delay=0 + pre-fix core diff rerun (2026-12-24)

Current core (sha256 in `config.json`; tests 20/20), core/FINDINGS/MODEL
untouched, nothing to GitHub. Every affected archived cell rerun at
**alpha=0** (boom_anticipation off = pre-revision EU; diff vs archived
isolates the core-fix effect) **and alpha=1** (revised book preset),
paired seeds, **n=500/cell/alpha**, seeds 720000+600·cell (per-cell
seed0 in CSVs). 317 cells × 2 × 500 = 317,000 episodes, **0 crashes**.
"Changed" = |z|>1.96 two-proportion vs archived (unpaired).
Files: `run_delay0_prefix_diff.py`, `config.json`, `all_cells.csv`,
`affected_cells_diff.csv`, `delay_sweep.csv`, `delay_pstar.csv`,
`mechanism_trace.csv`, `edge_catalogue_rerun.csv`.

Fix semantics (runs/09): pre-fix delay=0 arrivals (t+0) were never
delivered in-loop — peace impossible, strikes resolved only in the
horizon drain, silence compounded every round. Post-fix they are
delivered at the start of the next round (1-round reactive lag).

## Verdict up front

1. **"Delay 0 catastrophic, p*≈0.02" dies at low priors, survives at
   p≥0.10.** Revised p* (k22 benevolent) **0.058** (alpha 0 and 1),
   not 0.019. Strike at p=0.03: 0.877 → **0.006–0.024**; p=0.05:
   0.970 → **0.30–0.36**; p=0.08: 0.980 → 0.90; p≥0.10: ≈1.000
   unchanged. Instant signals now win the race at low prior (mutual
   signal round 0, peace by ~round 3, peace_frac 0.93); instant
   weapons/silence win it from p≈0.06 up. FINDINGS limitation 6's
   "post-fix delay-0 strike still 1.000 at book preset" is true only
   at the book prior 0.25 — the low-prior half of every delay-0 curve
   was artifact.
2. **Delay non-monotonicity survives, reshaped.** Revised p*:
   delay 0 **0.058**, 1 **0.172**, 2 **0.169**, 4 0.149, 8 0.136,
   20 0.089, 40 0.022, 60/1000 **≤0.001** (strike 0.92/0.99 already
   at p=0.001). Safest is delay 1–2 (archived "delay 2 safest"
   survives within its {0,2,8,20} set); the catastrophic end is now
   delay ≥40, not delay 0. "Delay ≥ horizon does not protect"
   survives stronger (horizon-drain strikes + no peace possible).
   Alpha 1 shifts every p* down by ≤0.005 (delay 8: 0.136→0.133);
   at delay 0 alpha effect ≈0 (boom horizon max(delay,1)=1).
3. **Inbox-tie exclusions were immaterial.** All 8 affected cells
   rerun: alpha=0 diffs −0.019…+0.101, only 1/8 nominally changed
   (LHS set 327, +0.101, z=1.99 — archived n=99, so this is mostly
   archived noise; a 1/100 exclusion cannot move a rate by 0.10).
   No conclusion anywhere rests on the excluded episodes.
4. **Edge catalogue: 35/37 cells unchanged at alpha=0** (the 2 flags,
   baseline −0.073 and discount_1 +0.075, are seed noise — alpha=0
   delay-8 cells are distributionally identical to archived; expect
   ~2 false flags in 37). delay_0 cell itself unchanged at p=0.25
   (1.000, peace 0, median first strike 5). At alpha=1 three cells
   move vs archived: **tau_0.001 0.080→0.334** (anticipation flips
   near-deterministic best response; +0.232 vs alpha=0 paired),
   detection_hazard_0 0.555→0.456, discount_1 0.553→0.648. The
   "tau≈0 ⇒ strike 0.08" edge conclusion does **not** survive the
   revised preset; all other edge highlights do.

## Inventory of affected archived cells (runs/01..08)

Delay=0 episode cells: **112** — track01 benevolent 50 (5 k × 10 p) +
type-draw 20, track04 §a 18 (3 p × 6 p_boom), track07 delay_0 1,
track08 tornado delay-low 1, null-comparison book 5 + shipped_like 5,
LHS delay=0 sets 12. All rerun (sections A1–A7 + E).
Inbox-tie: track02 1 cell retried whole-cell at seed0+500
(detection_hazard_0, p=0.2), track07 detection_hazard_0 1/300 ep
excluded, track08 6 ep excluded (5 LHS sets + tornado delay-30).
Track04 used an identical-where-it-doesn't-crash key-sort workaround
(no exclusions); track06 logged 0 crashes/32,800; track03/05 have no
crash records (05 is its own engine, delay≥1 by construction); track01
shipped-matched delay-0 cells (50) are shipped-core, unaffected;
track01/03 delay-0 analytic rows are EU-only, unaffected by the
delivery fix (alpha moves delay-0 belief threshold 0.111→0.111,
negligible).

## Diff vs archived (alpha=0 = core-fix effect; alpha=1 ≈ identical at delay 0)

| section | cells | changed | mean diff | worst |
|---|---|---|---|---|
| A1 01 benevolent d0 | 50 | 20 (all p≤0.08, all k) | −0.171 | k22 p0.03: 0.877→0.006 |
| A2 01 type-draw d0 | 20 | 10 | −0.154 | k22 p0.03: 0.850→0.052 |
| A3 04 boom d0 | 18 | 6 (all p=0.05) | −0.188 | p0.05 p_boom0.1: 0.953→0.228 |
| A5 08 tornado d0 | 1 | 0 | 0.000 | 1.000→1.000 (p=0.25 centre) |
| A6 08 null d0 | 10 | 1 | −0.068 | book p0.05: 0.955→0.276; shipped_like 0→0 all p |
| A7 08 LHS d0 | 12 | 7 | −0.174 | set346: 0.980→0.006; set249: 0.890→1.000 |
| B tie cells | 8 | 1 | +0.02 | set327 +0.101 (archived n=99) |
| E edge (alpha0) | 37 | 2 (noise) | −0.002 | baseline −0.073 |

Alpha1−alpha0 paired mean diff: delay-0 sections −0.002…+0.001
(anticipation inert at delay 0); delay sweep +0.005; edge +0.009
(driven by tau_0.001). So at delay 0 the entire diff is the core fix,
not anticipation — the separation the design wanted.

k-dependence at delay 0 (A1 p*, alpha0): k00 0.061, k11 0.060,
k22 0.060, k33 0.059, k20 0.059 (archived all ≈0.02); type-draw
k22 0.055. Depth still irrelevant at delay 0, at a 3× higher p*.

Track04 delay-0 rows (excluded from its verdicts as artifact) are now
usable and show a new effect: at p=0.05, p_boom 0→0.005+ cuts strike
0.804→0.23–0.50 (realised-boom defusing, stronger than at delay 8);
at p≥0.10 delay-0 strike ≈1 regardless of p_boom. Track08: tornado
delay span unchanged (centre p=0.25 saturated); null book−shipped at
p=0.05/delay0 shrinks +0.955→+0.276; the 12 LHS delay-0 sets drop
mean −0.174, which will push the LHS delay Spearman (+0.069 archived)
more positive — full LHS rerun is another track's job, not done here.

## Delay sweep (k22 benevolent, n=500; alpha0; alpha1 p* in brackets)

| delay | archived p* | revised p* | strike p=.03 | p=.10 | p=.25 | peace_frac p=.10 |
|---|---|---|---|---|---|---|
| 0 | 0.019 | **0.058** [0.058] | 0.012 | 0.998 | 1.000 | 0.71 |
| 1 | — (0.677 @.25) | 0.172 [0.171] | 0.000 | 0.010 | 0.682 | 0.92 |
| 2 | 0.157 | 0.169 [0.166] | 0.000 | 0.020 | 0.678 | 0.90 |
| 4 | — | 0.149 [0.146] | 0.000 | 0.092 | 0.728 | 0.81 |
| 8 | 0.141 | 0.136 [0.133] | 0.004 | 0.264 | 0.780 | 0.59 |
| 20 | 0.080 | 0.089 [0.085] | 0.038 | 0.582 | 0.862 | 0.23 |
| 40 | — | 0.022 [0.020] | 0.652 | 0.910 | 0.976 | 0.01 |
| 60 | — (0.997 @.25) | ≤0.001 | 0.954 | 0.972 | 0.988 | 0.00 |
| 1000 | — (1.000 @.25) | ≤0.001 | 0.994 | 0.992 | 0.998 | 0.00 |

Full prior grid (0.001–0.25) in `delay_sweep.csv`. Delay 1 vs 2 p*
difference (0.172 vs 0.169) is within noise; read as a 1–2 plateau.

## Delay-0 mechanism (traces, alpha0, n=500; medians conditional)

| cell | strike | med 1st signal | med mutual signal | peace-any | med 1st strike |
|---|---|---|---|---|---|
| d0 p=.03 | 0.024 | 0 | 0 | 0.998 | 54 |
| d0 p=.10 | 0.996 | 0 | 0 | 0.842 | 26.5 |
| d0 p=.25 | 1.000 | 20 | 41.5 | 0.000 | 6 |
| d1 p=.10 | 0.006 | 0 | 0 | 0.994 | 1 |
| d2 p=.10 | 0.020 | 0 | 0 | 0.980 | 0 |
| d8 p=.10 | 0.250 | 2 | 2 | 0.750 | 1 |
| d8 p=.25 | 0.736 | 9 | 15 | 0.264 | 5 |

Three regimes at delay 0, separated by counterfactuals
(`mechanism_trace.csv`, D2):
- **p=0.03 — instant signals win.** Both signal round 0, peace forms
  (~round 3 proxy), peace_frac 0.93, residual strikes are late
  (median 54). Pre-fix this cell struck 0.877 because signals never
  arrived and silence compounded.
- **p=0.10 — peace forms, then silence breaks it.** Signals round 0,
  peace-any 0.84–0.88, yet strike 0.996 at median round 26.5:
  agents stop signalling in peace, silence odds (lr 1.05) compound,
  belief crosses ignition, strike from inside verified peace.
  Proof: silence_lr=1 at d0/p=.10 → strike **0.162** (median 2);
  credible signals → 0.926 (median 36); p_detect_signal=0 → 0.992
  (signal exposure is *not* load-bearing at delay 0, unlike delay 8
  where it zeroes strikes). Neither pure instant-weapons nor
  instant-signals: it is the silence clock running at full speed
  with no transit excuse.
- **p=0.25 — instant weapons / EU preemption.** Median first signal
  round 20 (they hide/strike first), peace-any 0, median strike 6,
  silence_lr=1 still 1.000. Archived mechanism claim survives here.
  detection_hazard=0 → 0.708 (median 31): coords then come only from
  instant signals, which mostly never get sent.

## Conclusions: survive / move / die

- **Die:** delay-0 p*≈0.02 and "rate 0.88 already at p=0.03"
  (track01/FINDINGS); "whoever detects first kills" as the delay-0
  mechanism below p≈0.06; book−shipped +0.955 at p=0.05/delay0
  (→+0.276); tau_0.001 edge 0.080 under revised preset (→0.334).
- **Move:** safest delay 2 → plateau 1–2; delay-0 p* 0.019→0.058
  (still 2nd-worst region after delay≥40); track04 delay-0 rows from
  artifact-excluded to evidence of strong boom-defusing at p=0.05;
  LHS delay effect will strengthen positive on full rerun.
- **Survive:** delay non-monotone; delay≥horizon no protection
  (stronger); delay 20 worse than 8; delay-0 strike 1.000 at book
  prior 0.25 (edge cell unchanged); depth irrelevant at delay 0;
  all other 34 edge cells; every conclusion that rested on
  tie-crash exclusions (none move).
- Caveat: p* from linear interpolation on the stated prior grid,
  n=500 (rate SE ≤0.022); delay-0 cliff p=0.03→0.08 is steep, so
  p*≈0.058±~0.005. Peace-round medians are a proxy (mutual-signal
  arrival + verify_rounds); peace-any/peace_frac are exact.
