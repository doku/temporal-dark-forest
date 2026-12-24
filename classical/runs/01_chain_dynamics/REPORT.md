# Track 1/8 — Chain Dynamics (book-faithful Dark Forest)

## Setup

- Model: `book_preset()` (cheap-talk signals, `silence_lr=1.05`, `elim_loss=200`,
  `tau=0.1`, lethality 0.95 equal-tech, retaliation certainty 0.1, horizon 60),
  varying only `p_hostile`, `k_a/k_b`, `delay` unless stated. Core files untouched.
- Headline cells: `force_both_benevolent=True` — every strike is a benevolent pair
  striking (the chain, not actual malice). Type-draw variant in §B2.
- n=300 episodes/cell everywhere; Wilson 95% CIs in CSVs (typical half-width
  ≈0.055 at rate 0.5, ≈0.02 at rate 0.05).
- Seeds: base 1,100,000, disjoint 1000-wide blocks per cell
  (phase/shipped/trace: `1100000 + cell_idx*1000 + [0,300)`, cell order
  k × delay × p; type-draw: `+300000` offset). Full config in `config.json`.
- Compute note: sweeps used an exact-equivalent memoised `strike_prob` in the
  run script only (under cheap talk the two recursive branches are identical,
  since `posterior` is the identity). Verified before sweeping: max |Δq| =
  1.8e-15 over 300 random configs × k=0..6, and episode-identical outcomes
  vs core on a same-seed batch. Part (a) used core `strike_prob` directly.

Files: `run_chain_dynamics.py`, `config.json`, `a_q_recursion.csv` (240 rows),
`a_analytic_threshold.csv`, `b_phase_benevolent.csv` (200 cells),
`b_thresholds_book.csv`, `b_phase_typedraw_subset.csv` (40 cells),
`b_thresholds_typedraw_subset.csv`, `c_trace_medians.csv`,
`d_shipped_fixed_matched.csv` (200 cells), `d_thresholds_shipped.csv`.

## (a) q recursion vs depth — compounds once, saturates by k≈2–3, can overshoot

Symmetric beliefs (all levels = prior), modelled other knows coords, equal tech,
book preset (delay 8). q_k = P(other strikes | knows my coords) at depth k.

tau=0.1 (book default), p_exp=0.1:

| prior | q0 | q1 | q2 | q3 | q4 | q6 |
|---|---|---|---|---|---|---|
| 0.01 | .010 | .010 | .010 | .010 | .010 | .010 |
| 0.05 | .050 | .051 | .051 | .051 | .051 | .051 |
| 0.08 | .080 | .088 | .092 | .095 | .097 | .102 |
| 0.10 | .100 | .127 | .205 | .531 | .524 | .525 |
| 0.12 | .120 | .207 | .546 | .534 | .535 | .535 |
| 0.15 | .150 | .427 | .558 | .549 | .550 | .549 |
| 0.25 | .250 | .621 | .598 | .600 | .600 | .600 |
| 0.50 | .500 | .737 | .728 | .728 | .728 | .728 |
| 0.60 | .600 | .786 | .781 | .781 | .781 | .781 |

Verdicts:

- **Threshold, not gradual compounding.** Below prior ≈0.08 (tau=0.1, p_exp=0.1)
  the chain fizzles: q6−prior ≤0.022. Between prior 0.08→0.12 it ignites
  (q6 0.102→0.535), with the jump concentrated in one depth step
  (e.g. prior 0.10: q2=0.205 → q3=0.531; prior 0.12: q1=0.207 → q2=0.546).
  Above ignition q saturates on a plateau ≈0.52–0.65 (rising slowly with
  prior), never approaching 1: the modelled benevolent's strike choice prob
  is capped by the signal/hide alternatives in the quantal response.
- **Saturation depth:** of 240 (prior×tau×p_exp) rows, 87 saturate
  (|q_k−q6|<0.01) at k=0, 68 at k=1, 36 at k=2, 20 at k=3, 15 at k=4,
  6 at k=5, 8 only at k=6. Depth beyond 3 rarely matters — except exactly
  at the ignition boundary (prior 0.08–0.10), where k=3–6 is where it tips.
- **Overshoot/oscillation is real but small at book tau.** 90/240 rows are
  non-monotone in k; typical pattern is q1 or q2 overshooting the plateau by
  0.01–0.04 then damped oscillation (sign flips up to 5). Worst case is
  near-deterministic tau=0.01, prior 0.20, p_exp=0.1:
  q = .200, .588, .368, .480, .418, .451, .433 (overshoot 0.155, still
  oscillating at k=6). Low tau makes the recursion a near best-response
  cycle; tau≥0.1 damps it to ≤0.034 overshoot.
- **Exposure paradox (strongest effect in (a)):** q *falls* as p_exp rises.
  tau=0.1, prior 0.15: q6 = 0.588 (p_exp=0), 0.549 (0.1), 0.183 (0.5),
  0.150 (1.0 — no compounding at all). Mechanism: a modelled other who
  believes itself exposed expects to die during strike flight
  (`surv_flight = 1 − p_die`), so preemption stops paying. The chain is
  strongest for a hidden attacker who has found the other — asymmetric
  exposure, not mutual exposure. At p_exp=1, q_k = prior for all k at
  priors ≤0.35 (tau=0.1).
- **tau is load-bearing.** First prior (grid) with q6≥0.5 at p_exp=0.1:
  tau 0.01 → 0.35; 0.05 → 0.12; 0.1 → 0.10; 0.25 → 0.03; 0.5 → 0.03.
  But tau≥0.25 "ignition" at tiny priors is mostly quantal noise, not
  suspicion: at tau=0.5, prior 0.01, q6=0.493 — the modelled other strikes
  ~half the time because EU differences are ≪ tau. Do not read large-tau
  q as belief-driven.
- **Analytic threshold is degenerate in this preset**
  (`a_analytic_threshold.csv`): `analytic_threshold_q` = 0 at p_exp=0 or
  delay=0, and `inf` for delay>0, p_exp>0. EU(strike)−EU(hide) is already
  +0.0063 (per-annuity units) at q=0 — elimination is profitable on resource
  gain alone (0.1×annuity − strike cost, lethality 0.95, retaliation 0.1) —
  and *decreases* in q when delay>0 because flight survival falls faster
  than hide value. So there is no interior fear threshold q*; strike
  incentive is maximal at low fear/exposure and is only beaten by the
  *signal* alternative (peace premium), which the analytic function does
  not compare against. This explains much of (b).

## (b) Episode phase diagram — benevolent pairs strike at low priors; delay 0 worst, delay 2 safest

Strike rate (any strike, both truly benevolent), book preset, n=300/cell.
p* = prior where rate crosses 0.5 (linear interpolation in p; full grid +
Wilson CIs in `b_phase_benevolent.csv`, p10/p90 in `b_thresholds_book.csv`).

| k | delay 0 | delay 2 | delay 8 | delay 20 |
|---|---|---|---|---|
| (0,0) | 0.020 | 0.196 | 0.173 | 0.115 |
| (1,1) | 0.021 | 0.185 | 0.157 | 0.096 |
| (2,2) | 0.019 | 0.157 | 0.141 | 0.080 |
| (3,3) | 0.021 | 0.167 | 0.140 | 0.079 |
| (2,0) | 0.021 | 0.132 | 0.144 | 0.096 |

Strike rates at k=(2,2) across p = .01/.03/.05/.08/.10/.15/.20/.25/.35/.50:

| delay | rates |
|---|---|
| 0 | .170 .877 .970 .980 .997 1.000 1.000 1.000 .997 1.000 |
| 2 | .000 .000 .000 .000 .020 .480 .627 .670 .783 .900 |
| 8 | .000 .000 .003 .030 .250 .553 .723 .737 .847 .943 |
| 20 | .010 .033 .060 .500 .587 .720 .837 .870 .923 .977 |

Key cells with Wilson 95% CI: k=(2,2), delay 8: p=0.10 → 0.250 [0.204, 0.302];
p=0.15 → 0.553 [0.497, 0.609]; p=0.25 → 0.737 [0.684, 0.783].
k=(0,0), delay 8, p=0.10 → 0.053 [0.033, 0.085].

Verdicts:

- **Depth matters modestly, mostly k=0→2.** At delay 8, p* falls
  0.173 (k0) → 0.157 (k1) → 0.141 (k2) → 0.140 (k3): recursion saturates
  exactly as (a) predicts. But relative effect at the boundary is large:
  p=0.10, delay 8 strike rate 0.053 (k0) → 0.097 (k1) → 0.250 (k2) →
  0.250 (k3). Asymmetric (2,0) ≈ (2,2) (p* 0.144 vs 0.141 at delay 8) —
  one deep reasoner is enough; the k=0 partner's own strike incentive
  (see analytic note) does the rest.
- **Most striking is not the chain.** Even k=(0,0) benevolent pairs strike
  73% at p=0.25, delay 8, and 15% at p=0.01, delay 0. Level-0 benevolent
  agents preempt because striking a found, unexposed target is EU-positive
  in this preset (resource gain + safety, retaliation 0.1, lethality 0.95,
  L=200 makes the small death-risk term dominate hide/signal once q is
  non-trivial). The chain lowers p* by ~0.03; the payoff structure sets p*.
- **Delay is non-monotone: 0 ≫ 20 > 8 > 2 in violence.** Delay 0 is
  catastrophic (p*≈0.02 for every k; rate 0.88 already at p=0.03, k=(2,2)):
  strikes land instantly (`surv_flight=1`) and signals reveal coords
  instantly, so whoever detects first kills. Delay 2 is safest (p* 0.13–0.20):
  flight risk deters striking while signals still arrive fast enough to
  build verified peace. Longer delays re-ignite: signals/peace arrive late,
  silence accumulates (`silence_lr=1.05`/round), and the early
  low-exposure strike window (see (c)) stays open longer relative to
  verification. Note delay enters EU flight survival only as delay=0 vs >0;
  the 2→20 gradient is dynamic (signal timing + silence), not the EU term.
- Rates are monotone non-decreasing in p within every (k, delay) row
  (no drop >0.02 anywhere).

### B2. Type-draw variant (types actually drawn at p_hostile; k∈{(0,0),(2,2)}, delay∈{0,8})

p* (delay 8): k=(0,0) 0.143, k=(2,2) 0.117 — vs benevolent-forced 0.173/0.141.
Actual malice adds strikes on top of the chain but does not change the
picture: at p=0.25, delay 8, k=(2,2), overall rate 0.847, and conditional on
the drawn pair actually being both-benevolent (58% of episodes) the rate is
0.736 — i.e. most type-draw strikes at this prior are still benevolent-pair
strikes. At delay 0, p*≈0.02 either way.

## (c) Trajectories — ignition is an early low-exposure window, not slow suspicion build-up

Trace cells (n=300 each, same seeds as phase cells; medians over both agents,
split by episode outcome; full per-round table in `c_trace_medians.csv`).
Median b / q / p_exp at rounds 0, 3, 8, 20:

| cell (group) | r0 | r3 | r8 | r20 |
|---|---|---|---|---|
| p=.03 k22 d8 (all, rate 0) | .030/.030/.06 | .030/.030/.22 | .030/.030/1.0 | .033/.033/1.0 |
| p=.08 k22 d8 (fizzle, 291 eps) | .080/.096/.06 | .080/.085/.22 | .080/.080/1.0 | .088/.088/1.0 |
| p=.15 k22 d8 (ignite, 166) | .150/.568/.06 | .150/.542/.22 | .170/.237/.43 | .245/.246/1.0* |
| p=.15 k22 d8 (fizzle, 134) | .150/.568/.06 | .150/.542/.22 | .214/.214/.43 | .156/.156/1.0 |
| p=.15 k22 d20 (ignite, 216) | .150/.564/.06 | .150/.518/.22 | .163/.502/.43 | .250/.263/.73 |
| p=.15 k22 d0 (all strike) | .150/.847/.06 | .150/.997/.22 | .150/1.00/.43 | .232/1.00/.73 |
| p=.25 k00 d8 (ignite, 218) | .250/.250/.06 | .250/.250/.22 | .269/.269/.43 | .288/.288/1.0* |

\* few episodes still traced (most ended by death); late-round medians are
survivor-biased — see n_agents_traced in CSV.

Time-to-first-strike (conditional on striking): p=0.15, k=(2,2): delay 8
median round 3 (q25 1, q75 6, q90 9, 69% by round 5, 98% by round 10);
delay 20 median 5 (52% by 5, 83% by 10); delay 0 median 5 but long tail
(q90 23, max 50 — rate 1.0, late strikes are slow detections).
p=0.10, delay 8: median 1, 96% by round 5. p=0.25, delay 8: median 4.

Verdicts:

- **q starts high and decays; b barely moves early.** At p=0.15, median q is
  already 0.57 at round 0 (the recursion, at low p_exp) while median b stays
  at the prior through round ~5 (cheap talk: signals don't update b; silence
  only counts after contact). Ignition = an agent passively detects coords
  (hazard 0.06/round) while its own p_exp is still low, inside roughly the
  first 5 rounds. If nobody strikes by ~round 8–10, p_exp→1 (own signals
  arrived / detection belief saturates), q collapses to ≈b (0.15–0.21), and
  the pair usually survives — fizzling is exposure, not trust.
- Igniting vs fizzling episodes are **indistinguishable in median b/q for the
  first ~5 rounds** (identical medians above): outcome is decided by
  detection timing / quantal draw, not by a diverging suspicion path.
  Divergence appears only after strikes land (survivor b→0.999) or peace
  verifies.
- Silence does grind b up late (fizzle cell p=0.08: median b 0.080 at r8 →
  0.141 at r40 → 0.203 at r59, q=b by then since p_exp=1), but by then
  q≈b and strike incentive is exposure-deterred, so late suspicion rarely
  ignites within horizon 60. Whether it would at horizon ≫60 is open.

## (d) Shipped null (fixed mode) at matched p/delay/k, same n and seed numbers

Shipped `CosmicConfig(mode='fixed', force_both_benevolent=True)`, full
200-cell grid. **Zero strikes in every cell with p_hostile ≤ 0.35** (all k,
all delays). p* ≈ 0.44–0.48 for k≥1 (delay 8, k=(2,2): 0.443; rate at
p=0.5 is 0.807), and >0.5 for k=(0,0) except delay 20 (0.479).
Depth beyond k=1 changes p* by ≤0.01; delay has no monotone effect
(k=(2,2) p*: 0.468/0.460/0.443/0.485 for delay 0/2/8/20).

| cell k=(2,2) | book | shipped |
|---|---|---|
| p=0.10, delay 8 | 0.250 | 0.000 |
| p=0.15, delay 8 | 0.553 | 0.000 |
| p=0.25, delay 8 | 0.737 | 0.000 |
| p=0.25, delay 0 | 1.000 | 0.000 |
| p=0.50, delay 8 | 0.943 | 0.807 |
| p* delay 8 | 0.141 | 0.443 |
| p* delay 0 | 0.019 | 0.468 |
| p* delay 20 | 0.080 | 0.485 |

**Caveat on attribution:** matched on p/delay/k/n only, *not* on payoffs.
The book preset differs from shipped in elim_loss (200 vs shipped's implicit
scale), lethality (0.95 vs 0.80), retaliation (0.1), cheap-talk vs credible
signals, silence evidence, unverified peace bonus (0 vs shipped's), and
tau>0 vs deterministic best response. So the ~0.30 p* gap is the *preset*
gap, not pure recursion: §(b) shows book k=(0,0) already has p*=0.173 at
delay 8, i.e. most of the gap exists with no chain at all. The chain's own
contribution within the book model is p* −0.03 (k0→k2) and a ~5× rate
multiplier at the boundary prior (p=0.10, delay 8). Conversely the shipped
model's cliff at p≈0.37–0.5 (0 strikes at 0.35, 0.81 at 0.5, delay 8 k22)
is its deterministic one-step switch; the book model replaces the cliff
with a smooth ramp starting at p≈0.05–0.08.

## Bottom line

1. The recursion compounds as a threshold switch, saturating by k=2–3 on a
   plateau q≈0.52–0.65, with damped overshoot (worse at low tau). Depth
   beyond 3 is nearly irrelevant except at the ignition boundary.
2. Benevolent-pair strike threshold (book preset): p*≈0.14 at delay 8,
   k=(2,2); 0.02 at delay 0; 0.08 at delay 20; safest at delay 2 (0.16).
3. Ignition is early (median first strike round 3 at p=0.15/delay 8) and
   driven by asymmetric exposure — a hidden finder strikes; mutual exposure
   *deters* (q→prior at p_exp=1). Suspicion b itself barely moves before
   ignition; late silence-driven b growth does not re-ignite within horizon.
4. vs shipped null: p* 0.14 vs 0.44 (delay 8, k22), but most of that gap is
   payoff/preset, not recursion — book k=0 alone gives p*=0.17. The chain
   is a boundary amplifier (~5× rate at p=0.10), not the engine.
5. Open/caveats: tau≥0.25 q values are noise-dominated; analytic_threshold_q
   is degenerate (0/inf) in this preset and compares strike vs hide only;
   late-round trace medians are survivor-biased; horizon-60 censoring of
   silence accumulation untested; all payoff constants are assumed, and
   (a)'s symmetric-beliefs slice does not cover asymmetric hierarchies.
