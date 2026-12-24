# Phase A — Core revision of book-faithful Dark Forest (2026-12-24)

Jason chose revise+rerun. This phase owns `book_dark_forest.py` +
`test_book_dark_forest.py` only; FINDINGS.md/MODEL.md untouched
(coordinator integrates), nothing pushed. Small validation runs only
(n=300/cell, paired seeds, fresh block 700000+; `config.json`,
`run_validation.py`). Full reruns are Phase B (list at end).
Pre-revision core sha256 `40207fd8…`; tests 13 → **20/20 pass**.

## Verdict up front (honest)

1. **Anticipated boom now exists in EU and moves decisions the book's
   way, but the episode-level effect is modest and does not reverse
   boom-defusing.** At parity/prior 0.25/p_exp 0.1, alpha 0→1 raises
   q 0.598→0.653 and flips the strike gap −0.014→+0.015. Paired-seed
   episodes: headline strike +0.000…+0.037 across priors (0.733→0.770
   at 0.25; p* ≈0.130→0.126 by interpolation). In the p_boom sweep the
   anticipation effect grows with p_boom (exactly 0 at p_boom=0;
   +0.113 at prior 0.25/p_boom 0.1) and flattens defusing
   (0.893→0.710 for p_boom 0→0.2 with anticipation vs 0.893→0.640
   without) — but realised asymmetry still defuses on net. Why so
   small: equal→advantaged lethality gain is tiny (0.95→0.99); the
   load-bearing term is strike-later degradation (0.95→0.5 if
   overtaken), and it is weighted by q_fear and discounted.
2. **Threshold fixed.** Old `analytic_threshold_q` (inf/zero only) is
   replaced by a numerically solved belief threshold b* (P(strike|
   coords) ≥ 0.5) with tau and exposure inside, plus an exact
   closed-form quadratic in the level-0 limit only. Book preset:
   b* = 0.088/0.099/0.398/0.856 at p_exp 0/0.1/0.5/1.0 (tau 0.1).
3. **`shipped_like_preset` deprecated, not calibrated** — calibration
   is structurally blocked (below). `run_shipped_null()` runs the
   shipped fixed model directly. Shipped threshold is sharp:
   0.000 at p≤0.44, 0.610 at 0.48, 0.860 at 0.50 (n=300); proxy 0.000
   everywhere on 0.05–0.60.
4. **Receiver-observed costly signalling implemented (minimal,
   default off) and it works where the unobserved version backfired:**
   observed cost 5, mimicry mult 3: strike 0.257→0.190 at prior 0.10
   (unobserved cost 5: 0.510), 0.780→0.707 at 0.25.

## 1. Anticipated tech-boom (`boom_anticipation`)

Parameters (BookConfig): `boom_anticipation` alpha (default **0** =
pre-revision EU bit-for-bit; **book_preset alpha=1**, justified in its
docstring: the book axiom is anticipated explosion during the lag;
shipped_like alpha=0), `boom_horizon` H (default None → max(delay,1)),
`boom_defence_lag` (default True).

Mechanism (in `action_eus`, so the modelled other in `strike_prob`
prices it too and q itself rises): waiting (hide/signal) is repriced
for a boom in the next H rounds, P(boom)=1−(1−p_boom)^H per side,
capped at one tech level:
(i) threat lethality blends toward post-boom lethality (other booms
against my current tech under defence-lag; both-boom expectation if
`boom_defence_lag=False`), raising P(die) while waiting/after
signalling; (ii) strike-later option repricing
`delta_wait = alpha·discount^H·q_fear·(E[leth_mine_future]−leth_mine)·(safe−fail)`,
E over both sides' boom indicators. At parity E[leth_future]=0.898 <
0.95 (downside 0.95→0.5 dwarfs upside 0.95→0.99) → waiting loses
value, use-it-or-lose-it; for a trailer E[leth_future] > leth_mine →
own-boom option value, waiting gains (test-checked). Strike now is
launch-locked (current leth_mine/retaliation, matching episode
payload mechanics); its fail branch inherits the repriced waiting
value. Labelled approximations: one-step repricing, not dynamic
programming; one-level boom cap; defence-lag timing asymmetry.

Direction/monotonicity (tests): q, strike gap monotone ↑ in alpha at
parity; EU(hide) monotone ↓; alpha effect exactly 0 at p_boom=0.
**Non-monotone in p_boom and H** (both-boom saturation): q at prior
0.25 peaks ≈0.707 at p_boom 0.1, 0.658 at 0.2; H=20 q 0.674 > H=8
0.653 > H=60 0.629. Do not claim monotonicity there in Phase B.

Validation (`headline_prior_sweep.csv`, paired seeds 700000+, n=300,
both benevolent): strike alpha0→alpha1: 0.000→0.000 (p .05),
0.040→0.043 (.08), 0.290→0.317 (.10), 0.453→0.470 (.12),
0.597→0.623 (.15), 0.733→0.770 (.25), 0.860→0.890 (.35).
`pboom_sweep.csv` (720000+): alpha effect 0.000 at p_boom=0 (exact,
paired), +0.010/+0.040 at p_boom 0.02 (prior .10/.25), rising to
+0.043/+0.070 at p_boom 0.2. Anticipation partially offsets realised
defusing; it does not ignite a boom-driven chain by itself at book
constants. That is a result, not a tuning failure to hide: Phase B
should test boom_horizon and lethality-table sensitivity before any
claim either way.

Regression: alpha=0 reproduces pre-revision q/EUs/batch outcomes
exactly (hardcoded reference values in
`test_boom_anticipation_off_exact_regression`).

## 2. Threshold (`belief_threshold` etc.)

Why the old one was degenerate: EU(strike)−EU(hide) *decreases* in q
at delay>0 (strike cannot dodge in-flight threat; fail branch
re-inherits EU(hide)), so there is no fear threshold vs hide; the
crossing is vs signal, whose premium collapses as belief rises.
New API:
- `benevolent_strike_choice_prob(b, cfg, p_exp, depth)` — per-decision
  strike propensity at uniform beliefs.
- `belief_threshold(cfg, p_exp, depth, target=0.5)` — first crossing
  of target, scan+bisection; inf if unreachable, 0 if already there.
  Tau inside: b* falls as tau rises (quantal tail: 0.141 at tau 0.01
  → 0.099 at 0.1 → 0.081 at 0.5, p_exp 0.1); tau=2 target 0.5
  unreachable (inf). Exposure protective: b* 0.088→0.856 over
  p_exp 0→1.
- `eu_gap_threshold(...)` — deterministic counterpart (EU strike ≥
  max(hide,signal)); slightly below b* at book tau (0.095 vs 0.099).
- `threshold_closed_form_level0(...)` — exact quadratic roots, **valid
  only at level-0** (q=q_signal=b; cheap talk, no observed cost,
  unverified peace). Reproduces Track-7 true crossings: 0.1375/0.1387/
  0.1440/0.1512 at p_exp 0/0.01/0.05/0.1 (alpha=0), inf at p_exp≥0.25.
  Depth≥1 has no closed form (softmax recursion) — numeric only.
- `analytic_threshold_q` kept as deprecated alias with new semantics
  (default p_exp changed 0.5→0.1); old test updated.

Validation (`threshold_validation.csv`, 96 cells prior×p_exp×tau,
decision-level MC n=4000/cell, RNG 730000): max |analytic−MC| P(strike)
= 0.022, mean 0.004 (MC noise scale); b* matches brute-force scan
(step 0.001) in every cell. Caveat: this validates the root-find and
choice maths, not episode rates — per-decision b* (≈0.099 at p_exp
0.1) is not the episode p* (≈0.13), which compounds rounds and gates
on learning coordinates.

## 3. Shipped null

Calibration attempts (n=150–200, seeds 700000): unverified bonus
10/25/50/2.5·annuity, verify_prob 0, elim_loss 12, shipped lethality
table, retaliation 1, tau 0.01, discount 0/0.5 — all strike 0.000 at
p=0.5. Structural reason: book EU strike cannot dodge in-flight
threat and risks the whole stream; shipped one-shot EU strike removes
threat ∝ exposure with no stream at risk. Only delay=0 distortion
moved it (0.487 at p=0.6, still 0 at 0.5). So: preset deprecated in
docstring (retained for archived-run reproduction),
`run_shipped_null(p, n, seed0, …)` loads
`../../classical_dark_forest.py` (repository root) mode='fixed'
directly, raises if absent (no silent proxy fallback).
`shipped_null_comparison.csv` (740000+, n=300): shipped 0.000 at
p 0.05–0.44, 0.610 at 0.48, 0.860/0.853/0.817 at 0.50/0.55/0.60;
proxy 0.000 at every prior. Null agreement is therefore exact by
construction when Phase B uses the helper; any archived
shipped_like comparison at p≥0.48 is invalid and must be redone.

## 4. Costly signalling (observed, type-dependent)

New params, default off/old behaviour: `observed_signal_cost=0`,
`hostile_mimicry_cost_mult=1`, `signal_cost_temperature=5`.
`signal_posterior()` centralises all signal belief updates (receiver,
sender meta-belief, recursion q_signal): base Bayes on likelihoods,
times odds factor exp(−(mult−1)·cost·decay/temperature) when cost
observed. Sender EU/payoff charges cost (hostile pays mult× in
realised payoff). Scope limits in docstring: cost level fixed, not
sender-chosen (no separating-equilibrium search); malicious signal
decision not cost-sensitive; temperature assumed.
Smoke check (`costly_signalling.csv`, paired 760000+, n=300): cheap
0.257/0.780, costly mult3 0.190/0.707, unobserved cost5 0.510/0.847
at prior 0.10/0.25 — observed cost helps, unobserved backfires, as
Track 2's caveat predicted. Posterior 0.25→0.043 for one costly
signal (cost5/mult3/temp5) on top of cheap talk.

## 5. Tests

20/20 pass (`python3 test_book_dark_forest.py`): existing 13 (one
updated for threshold semantics) + 7 new — anticipation off exact
regression, anticipation direction/monotonicity (incl. trailer
option value), threshold vs brute force (+tau/exposure/closed-form),
delay=0 delivery (both-malicious exposed: launch round 0, mutual
death round 1, rounds_played=2; credible signals delivered, peace
forms, belief falls — 1-round reactive lag semantics), inbox tie
no-crash stress (lethality 0 + retaliation 1 + cooldown 0; and
detection_hazard=0), shipped null agreement + proxy failure, costly
signalling (posterior directions, default exact, episode belief).

## What Phase B must rerun

Everything that used book_preset defaults, because anticipation is now
ON there — i.e. all headline/track numbers are pre-revision
(alpha=0) unless rerun: headline prior sweep + p*, boom/tech track
(esp. p_boom×delay and asymmetric tech; add boom_horizon and
boom_defence_lag sensitivity), communication track costly-signalling
section (now with observed cost; sweep cost×mult×temperature),
edge/analytic threshold surface (use belief_threshold; delay=0 cells
already post-fix but re-verify), population/heterogeneity/sensitivity
tracks (tau ranking may shift), and any shipped_like comparison at
p≥0.48 (use run_shipped_null). FINDINGS.md/MODEL.md integration:
anticipation mechanism + defaults, threshold semantics, shipped_like
deprecation, costly-signalling scope limits, MODEL.md shipped bonus
2.5-vs-50 discrepancy can now be closed as deprecated-preset note.

## Files

`run_validation.py`, `config.json` (full book preset, seed blocks,
core hash), `headline_prior_sweep.csv`, `pboom_sweep.csv`,
`threshold_validation.csv`, `shipped_null_comparison.csv`,
`costly_signalling.csv`, this report.
