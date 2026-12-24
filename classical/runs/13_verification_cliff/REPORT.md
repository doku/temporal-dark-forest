# Phase B track 4 — Verification-value cliff mapping (2026-12-24)

Revised core, book preset (`boom_anticipation` alpha=1, verify_prob=0.8,
peace_payoff=2.5, hide=1.0, p_detect_signal=1.0, detection_hazard=0.06),
both benevolent forced (prior = belief only). 320 cells × n=400 = 128,000
episodes, seeds cell i: seed0=740000+i·1000 (disjoint). Wilson CIs in
`cells.csv`; contours in `contour_*.csv`, p* in `pstar.csv`, traces in
`trace_episodes.csv`/`trace_rounds.csv`/`trace_summary.csv`, full config in
`config.json` (incl. core sha256), scripts `run_cliff.py`/`analyze_cliff.py`.
Grids: verify fine 0–1 (0.05 steps 0.3–0.95) × priors 0.05/0.10/0.25;
verify{0.4,0.55,0.7,0.8,0.9} × peace{1,1.5,2,2.5,3,4} / ×
p_detect_signal{0,0.5,1} / × hazard{0,0.03,0.06,0.12,0.25}, all × 3 priors;
p* sweeps (priors 0.05–0.25) per dimension; alpha=0 ablation; trace cells.
(Grid trimmed from 559 to 320 cells for shared-CPU budget; n=400 kept.)
Nothing pushed; core/FINDINGS/MODEL untouched.

## Verdict: headline is fragile at p=0.10, robust at p=0.25, safe-but-cliffed at p=0.05

Book point reproduced: strike **0.008 / 0.283 / 0.788** at p=0.05/0.10/0.25,
p* = **0.130**. But the book point sits on the steep segment of the
verification ramp at p=0.10: verify_prob 0.8→0.71 or peace_payoff 2.5→2.28
flips p=0.10 to majority-strike, while verify 0.8→0.9 cuts strike
0.283→0.073 and peace 2.5→3.0 cuts it to 0.003. The p=0.25 headline is
robust in the verify dimension (strike ≥0.73 for every verify_prob in
[0,1], incl. 0.77 at verify=1.0) but not in peace (peace=4 → 0.385,
peace=5 → 0.010). At p=0.05 the margin is wide (verify cliff at 0.49).

## The cliff in verify_prob (book peace/exposure)

| verify | 0 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.85 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p=0.05 | .998 | .898 | .800 | .710 | .478 | .080 | .020 | .025 | .010 | .008 | .008 | .003 | .003 |
| p=0.10 | .995 | .958 | .920 | .795 | .690 | .568 | .560 | .528 | .408 | .283 | .148 | .073 | .015 |
| p=0.25 | .998 | .975 | .958 | .933 | .908 | .815 | .858 | .848 | .845 | .788 | .768 | .770 | .768 |

Strike=0.5 contour verify_c: **0.489 (p=.05), 0.711 (p=.10), none ≤1
(p=.25)**. Steepness: local slope at contour −2.1 (p=.05) and −2.4
(p=.10) per unit verify (≈∓0.24 strike per ±0.1 verify near book at
p=.10); 10–90% width 0.40 (p=.05) / 0.57 (p=.10) — a steep ramp, not a
discontinuity, but the book point is on its steepest stretch at p=.10
(0.75→0.9: 0.408→0.073). Prior result confirmed and sharpened:
verify 0.5 gives 0.478/0.690/0.908 (prior track: 0.35/0.70/0.91, alpha=0);
verify 0.2 gives 0.90/0.96/0.98.

Signal/hide fractions along the ramp (p=.10): verify 0→0.8→1.0 moves
signal_frac 0.03→0.58→0.59, hide_frac 0.87→0.38→0.41, peace_frac
0→0.57→0.82. Signalling collapses below the cliff; above ~0.85 extra
verification buys peace_frac, not more signalling.

## Contour tables: verify_c (strike=0.5) by peace / exposure

By peace_payoff (`>0.9` = strike >0.5 even at verify=0.9; `<0.4` = strike
<0.5 already at verify=0.4):

| peace | 1.0 | 1.5 | 2.0 | 2.5 (book) | 3.0 | 4.0 |
|---|---|---|---|---|---|---|
| p=.05 | >0.9 | >0.9 | 0.718 | 0.472 | <0.4 | <0.4 |
| p=.10 | >0.9 | >0.9 | >0.9 | 0.711 | 0.496 | <0.4 |
| p=.25 | >0.9 | >0.9 | >0.9 | >0.9 | >0.9 | 0.690 |

By p_detect_signal:

| p_detect | 0 | 0.5 | 1.0 (book) |
|---|---|---|---|
| p=.05 | <0.4 | <0.4 | 0.472 |
| p=.10 | <0.4 | 0.426 | 0.711 |
| p=.25 | <0.4 | 0.850 | >0.9 |

By detection_hazard:

| hazard | 0 | 0.03 | 0.06 (book) | 0.12 | 0.25 |
|---|---|---|---|---|---|
| p=.05 | 0.407 | 0.448 | 0.472 | 0.455 | 0.419 |
| p=.10 | 0.591 | 0.648 | 0.711 | 0.632 | 0.542 |
| p=.25 | 0.829 | >0.9 | >0.9 | >0.9 | >0.9 |

**Premium-index collapse:** the peace contour is well described by
expected verification premium `verify_prob·(peace−hide)`: contour premium
≈0.71 at p=.05 (peace 2.0: 0.718; peace 2.5: 0.707) and ≈1.0–1.07 at
p=.10 (peace 3.0: 0.992; peace 2.5: 1.067); book premium = 0.8·1.5 = 1.20,
only ~15% above the p=.10 contour. Verify_prob and peace payoff are
near-substitutes through this product; neither is separately identified
by behaviour. Exposure shifts the contour the other way: safer signalling
(p_detect 1→0.5) drops verify_c at p=.10 from 0.711 to 0.426; hazard is
non-monotone (verify_c peaks at book hazard 0.06, falls both ways —
more hazard = earlier coords but also higher modelled exposure, which
protects).

## Distance-to-cliff / robustness margins (from book point)

Strike at p=0.10 crossing 0.5 (book strike 0.283):

| dimension | book | crossing | margin |
|---|---|---|---|
| verify_prob ↓ | 0.80 | 0.711 | **−0.089** (−11%) |
| peace_payoff ↓ | 2.50 | 2.28 | **−0.22** (−9%) |
| p_detect_signal | 1.00 | none in [0,1] | already at max; ↓ only protects (0.5→strike .010, 0→.003) |
| detection_hazard | 0.06 | none in [0,1] | strike peaks ~0.29 at hazard 0.01–0.06, falls both ways (0→.010, 0.25→.045, 1→0) |

p* shifting by >0.02 (book p*=0.130; targets 0.110/0.150, linear interp
on measured p* points):

| dimension | p* points | move for −0.02 | move for +0.02 |
|---|---|---|---|
| verify | .5→.055, .65→.093, .75→.114, .8→.130, .9→.155 | ↓ to ≈0.73 (−0.07) | ↑ to ≈0.88 (+0.08) |
| peace | 1.5→<.05, 2→.069, 2.5→.130, 3→.199 | ↓ to ≈2.34 (−0.16) | ↑ to ≈2.64 (+0.14) |
| p_detect | .25→>.25, .5→.246, 1→.130 | n/a (↓ raises p*) | ↓ to ≈0.91 (−0.09, bracket 0.5–1) |
| hazard | .01→.155, .03→.119, .06→.130, .12→.144 | none in [0.01,0.12] (dip −0.010 at .03) | ↓ to ≈0.013 (−0.047, ~4.6× lower) |

So p* is fragile to ~±0.07 verify / ±0.15 peace — well within the range
of plausible constant choices, since none of these constants is empirical.
Exposure is asymmetric: the book point is at the *most dangerous*
p_detect_signal (1.0) and near the most dangerous hazard, so exposure
perturbations mostly rescue; verify/peace perturbations can kill either
way. Headline claims should be quoted as "at premium 1.2, ~15% above the
p=0.10 contour", not as robust constants.

## Mechanism below the cliff (traces, n=400/cell)

Correction to the prior narrative: below the cliff it is **hide →
passive detection → immediate strike**, with silence-belief compounding
barely involved. At verify=0.2/0.5, p=.05/.10 (strike 0.44–0.94):
median hide_frac before first strike = 1.00; **96–98% of first strikes
are passive-detection-only** (no signal from the other had arrived);
median first strike round 3–6; median belief at strike 0.052 (p=.05) /
0.109 (p=.10) — essentially the prior, ~one silence update (first belief
move median round 5); median q at strike ≈0.50–0.54 (p=.10). Agents do
not wait for silence to compound: the moment passive detection hands out
coordinates (hazard 0.06 × 2 agents), low verification premium makes
strike beat signal/hide at low exposure. At book verify=0.8, p=.10
(strike 0.30 in trace cells): median first signal round 2, first strike
round 2, still 99% passive-only coords — even above the cliff, strikes
precede signal arrival (delay 8); verification value works by making
agents signal-and-wait in the first rounds, not by reassurance received.

## Alpha (boom anticipation) cliff shift

Alpha=0 vs 1: verify_c moves **+0.025 (p=.05: 0.464→0.489)** and
**+0.041 (p=.10: 0.671→0.711)**; book strike p=.10 0.263→0.283,
p* 0.134→0.130. Anticipation shifts the cliff right (more verification
needed) modestly — about half the book point's distance to the cliff at
p=.10 — but does not create or remove it. Pre-revision (alpha=0) cliff
claims survive qualitatively; margins quoted from alpha=0 runs overstate
robustness by ~0.04 verify units at p=.10.

## Caveats

- verify_prob acts only in EU premium; actual verification is mechanical
  (mutual signals + verify_rounds). The cliff is in *expected* value.
- Contour/p* values are linear interpolations on n=400 cells (Wilson
  half-width ≈±0.05 at strike 0.5); verify_c precision ≈±0.02–0.03.
- p_detect p* margin interpolated between only 0.5 and 1.0 — bracket,
  not a precise location. Hazard p* beyond 0.12 not swept.
- Trace coords-source inference: strike with no arrived signal ⇒ passive
  detection (only two coords channels in core).
