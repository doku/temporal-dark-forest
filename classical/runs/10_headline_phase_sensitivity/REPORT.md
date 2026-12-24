# Phase B track 1 — Headline / phase / sensitivity rerun after core revision

2026-12-24. Old (`boom_anticipation` alpha=0, exactly pre-revision) vs
revised (alpha=1, current `book_preset`) side by side, paired episode
seeds within every cell, both truly benevolent
(`force_both_benevolent=True`) throughout. Core unmodified
(sha256 `b8f23e84…`, tests 20/20 verified before the run); FINDINGS.md /
MODEL.md untouched; nothing to GitHub. Fresh seed blocks from 710000
(headline 710000+, phase 820000+, LHS 1000000+, factorial 1500000+,
shipped 1600000+; rules in `config.json`). 232,000 book episodes +
13,000 shipped-null episodes. Wilson 95% CIs per cell; alpha deltas are
paired (discordant-pair CIs), so they are much tighter than the
per-cell CIs suggest.

## Verdict up front

**Every headline conclusion survives; anticipation moves numbers
modestly at book constants and mainly re-weights sensitivity toward
stakes.** Headline p* 0.131 → 0.127 (paired-bootstrap diff 95% CI
[−0.0066, −0.0020]: real, small). Strike at prior 0.25: 0.790 → 0.815.
Depth, delay-non-monotonicity, and the marginal-null status of
silence/credibility/k all survive. Two things genuinely move:
(1) in global sensitivity, `elim_loss` jumps rank 6 → 3
(ρ +0.156 → +0.323) because the anticipation term scales with stakes,
and delay becomes weak-but-significant (ρ +0.136, p=0.006, partly
mechanical since boom_horizon = delay); (2) delay=0 p* is 0.058 in
both alphas, not the 0.019 in FINDINGS — that was the pre-fix delay=0
artifact, not an anticipation effect.

## 1. Headline prior sweep (book preset, delay 8, k=2, n=1000/cell/alpha)

| prior | alpha=0 [95% CI] | alpha=1 [95% CI] | paired Δ [95% CI] |
|---|---|---|---|
| 0.03 | 0.002 [0.001, 0.007] | 0.002 [0.001, 0.007] | +0.000 |
| 0.05 | 0.000 [0.000, 0.004] | 0.001 [0.000, 0.006] | +0.001 [−0.001, +0.003] |
| 0.08 | 0.022 [0.015, 0.033] | 0.027 [0.019, 0.039] | +0.005 [+0.001, +0.009] |
| 0.10 | 0.229 [0.204, 0.256] | 0.254 [0.228, 0.282] | +0.025 [+0.015, +0.035] |
| 0.12 | 0.458 [0.427, 0.489] | 0.471 [0.440, 0.502] | +0.013 [+0.005, +0.021] |
| 0.15 | 0.572 [0.541, 0.602] | 0.591 [0.560, 0.621] | +0.019 [+0.011, +0.027] |
| 0.20 | 0.682 [0.652, 0.710] | 0.701 [0.672, 0.729] | +0.019 [+0.010, +0.028] |
| 0.25 | 0.790 [0.764, 0.814] | 0.815 [0.790, 0.838] | +0.025 [+0.015, +0.035] |
| 0.35 | 0.842 [0.818, 0.863] | 0.861 [0.838, 0.881] | +0.019 [+0.009, +0.029] |
| 0.50 | 0.916 [0.897, 0.932] | 0.936 [0.919, 0.950] | +0.020 [+0.009, +0.031] |

p* (rate=0.5, linear interpolation): alpha=0 **0.131** [bootstrap
0.124, 0.137], alpha=1 **0.127** [0.120, 0.133]. Discordance is
one-directional (e.g. prior 0.25: 27 alpha1-only strikes vs 2
alpha0-only per 1000) — anticipation only ever adds strikes at book
constants. FINDINGS headline (≈0.003 @0.05, 0.23–0.25 @0.10,
0.72–0.81 @0.25, p* 0.12–0.14) is reproduced by alpha=0 and shifted
up ~+0.02 by alpha=1. Consistent with Phase A validation
(p* 0.130→0.126 at n=300).

## 2. Phase diagram: prior × k × delay (n=500/cell/alpha)

Priors 0.03–0.25 (7) × k 0–3 × delay 0/2/8/20. Full grid in
`phase_cells.csv`; p* per (k, delay) in `summary.json`. Note phase-grid
p* values interpolate over a coarser prior grid (0.12→0.15) than the
headline, so absolute values sit ~+0.01 above headline p* at k=2/delay
8 (0.143/0.137 vs 0.131/0.127); within-grid comparisons are the point.

**Depth contribution to p* (delay 8):** alpha=0: k=0 0.186 → k=1 0.148
→ k=2 0.143 → k=3 0.125. Alpha=1: 0.181 → 0.143 → 0.137 → 0.122.
Depth k=0→2 lowers p* by 0.043 (alpha=0) / 0.044 (alpha=1) — same as
pre-revision (FINDINGS 0.173→0.141), anticipation does not amplify or
damp the chain's own contribution. At boundary prior 0.10/delay 8,
depth multiplies strike ~4× (alpha=1: k=0 0.072 → k=2 0.258 → k=3
0.298); at prior 0.25 k=0 already strikes 0.756 (alpha=1) — "most
striking is payoff-driven, chain is the margin" survives verbatim.

**Delay (k=2) p*:** delay 0: 0.058 / 0.058 (alpha 0/1); delay 2:
0.170 / 0.163 (safest); delay 8: 0.143 / 0.137; delay 20: 0.084 /
0.080. Non-monotonicity survives; anticipation shifts p* down
increasingly with delay (pooled paired Δ by delay: 0.0005 @0, 0.0035
@2, 0.0129 @8, 0.0233 @20 — mechanical, boom_horizon = delay, so
longer lag = more anticipated-boom exposure). **Correction:** FINDINGS
delay-0 p* ≈0.019 does not reproduce even at alpha=0 (0.058; strike
0.348 @prior 0.05, 1.000 @0.10) — that number came from pre-fix
delay=0 cells. Instant weapons are still the most dangerous regime,
just less extreme than reported.

## 3. Global sensitivity (Track 8 design reused, paired alpha)

Track 8's exact 400 LHS parameter sets (same ranges/transforms,
signal_lik_b=0.85, non-swept at book preset), n=100/set/alpha, fresh
paired seeds; `boom_anticipation` added as a within-set paired factor.
Alpha=0 rerun reproduces Track 8's ranking closely (tau ρ +0.475 vs
+0.476, peace −0.438 vs −0.425, resource +0.304 vs +0.306, prior
+0.258 vs +0.253), validating the comparison.

| rank (α=1) | parameter | ρ alpha=0 (rank) | ρ alpha=1 | p (α=1) | tercile Δ α=0 → α=1 |
|---|---|---|---|---|---|
| 1 | peace_payoff | −0.438 (2) | −0.445 | 7e-21 | −0.383 → −0.369 |
| 2 | tau | +0.475 (1) | +0.352 | 4e-13 | +0.425 → +0.303 |
| 3 | elim_loss | +0.156 (6) | **+0.323** | 3e-11 | +0.120 → +0.322 |
| 4 | p_hostile | +0.258 (4) | +0.323 | 4e-11 | +0.204 → +0.292 |
| 5 | resource_gain | +0.304 (3) | +0.211 | 2e-5 | +0.273 → +0.173 |
| 6 | p_boom | +0.139 (7) | +0.185 | 2e-4 | +0.168 → +0.195 |
| 7 | strike_cost | −0.170 (5) | −0.155 | 0.002 | −0.126 → −0.119 |
| 8 | delay | +0.093 (10) | +0.136 | 0.006 | +0.100 → +0.122 |
| 9 | retaliation_certainty | −0.097 (9) | −0.085 | 0.088 | −0.093 → −0.097 |
| 10 | leth_equal | +0.108 (8) | +0.075 | 0.135 | +0.108 → +0.062 |
| 11 | silence_lr | +0.029 (12) | +0.054 | 0.29 | +0.011 → +0.035 |
| 12 | k | −0.042 (11) | −0.037 | 0.46 | −0.038 → −0.015 |
| 13 | detection_hazard | −0.027 (13) | +0.034 | 0.50 | −0.035 → −0.010 |
| 14 | signal_lik_h | +0.013 (14) | +0.023 | 0.64 | −0.004 → +0.005 |

**Silence, signal credibility and k stay marginal-null under the
revised model** (ρ ≤0.054, all ns; tercile Δ ≤0.035). Delay moves from
marginal to weak (ρ +0.136, p=0.006) but that is substantially the
boom_horizon=delay coupling, not communication lag per se. The big
mover is stakes: mean LHS strike rate 0.428 → 0.513, pooled paired
Δ = +0.085 [+0.082, +0.088] — far larger than the +0.02 at book
constants, because per-set Δ is driven by elim_loss (Spearman
Δ-vs-elim_loss ρ=+0.485, p=5e-25; tercile mean Δ 0.006 / 0.040 /
0.208 for L ≲90 / 90–668 / >668). Anticipation is a stakes-scaled
effect: at existential L it is first-order, at book L=200 it is a
+0.02 nudge. Tau's ρ falls (+0.475→+0.352) as anticipation substitutes
for noise-driven ignition; peace payoff takes rank 1. Depth U-shape
survives both alphas (mean rate by k, alpha=1: 0.572 / 0.468 / 0.469 /
0.541 for k=0/1/2/3; alpha=0: 0.497 / 0.397 / 0.369 / 0.450).

**Alpha × p_boom interaction.** In LHS, Δ-vs-p_boom is weak and
non-monotone (ρ=+0.103, p=0.039; quartile mean Δ 0.053 / 0.118 /
0.077 / 0.091; below/above-median pooled Δ 0.085 / 0.084) because
elim_loss/delay heterogeneity swamps it. The clean factorial (book
constants, n=500, paired across alpha) shows the interaction plainly:

| prior | p_boom | α=0 | α=0.5 | α=1 | α=2 |
|---|---|---|---|---|---|
| 0.10 | 0 | 0.278 | 0.278 | 0.278 | 0.278 |
| 0.10 | 0.02 | 0.250 | 0.268 | 0.280 | 0.300 |
| 0.10 | 0.05 | 0.232 | 0.252 | 0.272 | 0.304 |
| 0.10 | 0.10 | 0.194 | 0.212 | 0.224 | 0.276 |
| 0.10 | 0.20 | 0.178 | 0.194 | 0.226 | 0.274 |
| 0.25 | 0 | 0.884 | 0.884 | 0.884 | 0.884 |
| 0.25 | 0.02 | 0.750 | 0.768 | 0.776 | 0.806 |
| 0.25 | 0.05 | 0.684 | 0.714 | 0.744 | 0.794 |
| 0.25 | 0.10 | 0.690 | 0.740 | 0.782 | 0.826 |
| 0.25 | 0.20 | 0.632 | 0.710 | 0.746 | 0.766 |

Alpha effect exactly 0 at p_boom=0 (paired-identical), monotone in
alpha, growing in p_boom (α=1 Δ at p_boom 0.2: +0.048 @prior 0.10,
+0.114 @0.25) — but realised-boom defusing still wins on net
(α=1, prior 0.25: 0.884 at p_boom 0 → 0.746 at 0.2). "Boom defuses,
never ignites" survives in net terms; anticipation flattens the
defusing slope, it does not reverse it, even at alpha=2.

## 4. Shipped null (`run_shipped_null()`, n=1000/cell)

Strike 0.000 [0.000, 0.004] at every prior 0.03–0.44, 0.632 [0.602,
0.661] at 0.48, 0.848 [0.824, 0.869] at 0.50; interpolated p* = 0.472.
Book-vs-shipped threshold gap (0.127 vs 0.472) and zero shipped
strikes at p≤0.35 survive exactly. Helper returns aggregates only, so
no episode archive for this section.

## Survive / move / die

- **Survive:** chain ignites at moderate priors (p*≈0.13, strike
  0.815 @0.25 revised); depth is a margin not the engine (k=0 strikes
  0.756 @0.25; depth Δp* −0.044); delay non-monotone, delay 2 safest,
  delay 20 dangerous; payoff geometry + noise dominate sensitivity;
  silence/credibility/k marginal-null globally; boom defuses on net;
  shipped null threshold ~0.47 vs book ~0.13.
- **Move:** headline rates +~0.02, p* −0.004 (paired-significant);
  elim_loss rank 6→3 and delay ns→weak in sensitivity (both via
  anticipation coupling: stakes scaling, horizon=delay); tau ρ
  +0.475→+0.352, peace payoff to rank 1; LHS mean rate +0.085
  (stakes-driven, not representative of book constants).
- **Die / correct:** FINDINGS delay-0 p* 0.019 (pre-fix artifact;
  0.058 both alphas). Nothing else dies; no conclusion flips sign.

## Caveats

LHS per-set n=100 (SE ≤0.05) attenuates ρ as in Track 8; ranks 3/4
(elim_loss/p_hostile, ρ 0.323/0.323) are effectively tied. Phase p*
interpolation is coarse-grid (see §2). Alpha=2 in the factorial is a
dose-response probe, not a proposed preset. All constants assumed;
this maps the revised model's corners, not civilizations.

## Files

`run_headline_phase_sensitivity.py` (rerun regenerates all below),
`config.json`, `headline_cells.csv`, `phase_cells.csv`,
`lhs_sets_paired.csv`, `sensitivity_rank.csv`, `factorial_cells.csv`,
`shipped_null_cells.csv`, `summary.json`,
`episodes_{headline,phase,lhs,factorial}.csv.gz` (episode-level
archive, 232k rows), `run.log`.
