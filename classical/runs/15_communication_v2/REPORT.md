# Phase B track 6 — Communication rerun with costly-signalling fix

2026-12-24. Revised core (`book_preset()`, **boom_anticipation alpha=1**),
both agents forced benevolent throughout (`p_hostile` is only the belief
prior; any strike is chain-of-suspicion). **n=500/cell**, 239 cells =
119,500 episodes + 8,000 trace episodes. Paired seeds: conditions within a
section+prior share seed0 (paired differences are the primary evidence);
seed blocks disjoint across section+prior, starting 762000 (assigned
760000+ block, offset to avoid Phase A smoke seeds 760000–761299).
Old comparison: `runs/02_communication/REPORT.md` (alpha=0, n=300,
disjoint seeds). Cross-era differences therefore mix alpha, seed noise and
n; Phase A's paired alpha effect was small (strike +0.000…+0.037,
p* ≈0.130→0.126), so "move" below means pattern/magnitude change, not a
clean alpha attribution. Wilson 95% CIs; paired diffs with normal-approx
95% CIs (`comparisons_paired.csv`). p* = first 0.5-crossing, linear
interpolation on the old 12-point prior grid. Core/FINDINGS/MODEL
untouched; nothing to GitHub.

## Verdicts: survive / move / die

1. **Credibility spectrum: SURVIVES, shifts up slightly, saturates
   earlier than old disjoint-seed numbers suggested.** p* cheap 0.122→
   **0.137**, weak 0.160→**0.173**, shipped-credible 0.166→**0.185**,
   strong 0.177→**0.185**, perverse 0.009→**0.009**. With paired seeds
   shipped (0.15/0.85) and strong (0.05/0.95) have *identical strike
   counts at every grid prior* (final beliefs differ; choice
   probabilities are saturated at tau=0.1) — most of the gain really is
   the first step away from cheap talk, and there is no measurable
   shipped→strong gain at all. Credibility still cannot rescue p=0.25
   (strong strike 0.638; old 0.620).
2. **Silence: SURVIVES and strengthens at the extreme; strict-Bayesian
   neutralisation SURVIVES but is less complete.** lr=1.2 immediate:
   p* 0.105→**0.090**, strike p=.05/.10/.25 = **0.202/0.606/0.898**
   (old 0.083/0.507/0.843). Strict-Bayesian (silence only after a signal
   could arrive): p* 0.132→**0.135**, strike **0.050/0.332/0.844**
   (old 0.003/0.197/0.763) — most of the ignition is removed, not all.
   lr≤1.02 ≈ null survives (paired diff vs lr=1.0 at p=.10: +0.008
   [0.000,0.016] at 1.01, +0.018 [0.006,0.030] at 1.02, immediate;
   exactly 0.000 strike-count difference under strict-Bayesian up to
   lr=1.1 at p=.05/.10). Book lr=1.05 immediate is a real but second-order
   lever: p* **0.136** vs lr=1.0 **0.144** (old 0.122 vs 0.140 — same
   gap), paired strike diff at p=.10 +0.056 [0.036,0.076].
3. **"Costly signalling backfires": DIES as a blanket claim, survives
   for unobserved/high cost.** Receiver-observed, type-dependent cost
   now helps — but only in a low-cost window. Best cells: p=.10 cost1
   mult5 strike **0.092** vs cheap cost0 **0.268** (paired −0.176);
   p=.25 cost1 mult5 **0.674** vs **0.798** (−0.124). Cost5/mult3
   (Phase A smoke cell) helps less here: 0.228/0.734 vs 0.268/0.798
   (smoke n=300: 0.190/0.707 vs 0.257/0.780 — same direction, smaller).
   It backfires again at cost≥10 at p=.10 (cost10/mult3 0.376, cost20/
   mult3 0.608, *even at mult10*) and cost20 at p=.25 (0.840 vs 0.798).
   Unobserved cost backfires exactly as before (cost5: 0.498 at p=.10,
   old 0.453; cost20: 0.894, old 0.893) and is *episode-identical* to
   observed mult=1 at every cost/prior — the identity check that
   suppression is the whole unobserved effect.
4. **Disarmament: SURVIVES, with saturation the old disjoint seeds
   masked.** Credible+disarm still dominates cheap+disarm (p=.25:
   credible_disarm60 **0.494**, p* **0.253** — the highest p* in this
   rerun; cheap_disarm60 0.734, p* 0.140, old 0.733/0.131). Paired
   disarm60-vs-0: cheap −0.058/−0.080 at p=.10/.25, credible
   −0.074/−0.168. But cheap disarm5=20=60 are episode-identical and
   credible 20=60: repeated signalling refreshes the disarm window, so
   duration beyond the re-signal interval buys nothing. Still
   mechanical (receiver never observes/credits disarmament), still
   cannot rescue p=.25 under cheap talk.
5. **Directed vs broadcast: not testable at pair level (scope note).**
   The pair core has no audience/interception parameter: a signal goes
   to the sole other civ, `p_detect_signal=1` exposes the sender to that
   receiver only. All results here are therefore the *directed,
   zero-third-party-exposure* case. Track 5 (population, alpha=0, cheap
   talk) found broadcast signalling collapses with N while directed
   survives; whether observed-cost credibility survives broadcast
   exposure (pay the cost *and* reveal coordinates to everyone) is
   untested and would need the costly posterior ported into the
   population model. Do not read the costly-signalling window as a
   broadcast result.

## (a) Credibility spectrum

Posterior after one signal from prior 0.25: cheap 0.250, weak 0.182,
shipped 0.056, strong 0.017, perverse 0.654 (`posterior_table.csv`).

| condition | p* old → new | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|---|
| cheap_0.85_0.85 | 0.122 → 0.137 | 0.002 | 0.264 [0.227,0.304] | 0.776 [0.737,0.810] | 0.58/0.18 | 0.59/0.13 |
| cheap_0.5_0.5 | 0.126 → (main only) | 0.002 | 0.264 | 0.776 | 0.58/0.18 | 0.59/0.13 |
| weak_0.4_0.6 | 0.160 → 0.173 | 0.002 | 0.086 [0.064,0.114] | 0.692 [0.650,0.731] | 0.61/0.27 | 0.76/0.21 |
| shipped_0.15_0.85 | 0.166 → 0.185 | 0.002 | 0.084 [0.063,0.112] | 0.638 [0.595,0.679] | 0.61/0.30 | 0.76/0.26 |
| strong_0.05_0.95 | 0.177 → 0.185 | 0.002 | 0.084 [0.063,0.112] | 0.638 [0.595,0.679] | 0.61/0.30 | 0.76/0.26 |
| perverse_0.85_0.15 | 0.009 → 0.009 | 0.834 [0.799,0.864] | 0.860 [0.827,0.888] | 0.942 [0.918,0.959] | 0.14/0.11 | 0.04/0.00 |

Paired vs cheap at p=.10: weak −0.178 [−0.212,−0.144], shipped/strong
−0.180 [−0.214,−0.146]; at p=.25: weak −0.084, shipped/strong −0.138.
Cheap 0.85/0.85 vs 0.5/0.5 episode-identical (only the LR enters), as
required. Mean first strike at p=.25 is round ≈4.5–6.2 in igniting
cells — before delay-8 signals can arrive — which still caps every
receipt-side lever.

## (b) Silence evidence

| condition | strike p=.05 | strike p=.10 | strike p=.25 |
|---|---|---|---|
| lr1.0_after0 (p* 0.144; old 0.140) | 0.000 | 0.210 [0.177,0.248] | 0.794 [0.756,0.827] |
| lr1.01_after0 / after1 | 0.000 / 0.000 | 0.218 / 0.210 | 0.804 / 0.794 |
| lr1.02_after0 / after1 | 0.000 / 0.000 | 0.228 / 0.210 | 0.810 / 0.794 |
| lr1.05_after0 book (p* 0.136) / after1 | 0.002 / 0.000 | 0.266 / 0.210 | 0.820 / 0.798 |
| lr1.1_after0 / after1 | 0.002 / 0.000 | 0.378 / 0.210 | 0.840 / 0.798 |
| lr1.2_after0 (p* 0.090; old 0.105) | 0.202 [0.169,0.239] | 0.606 [0.563,0.648] | 0.898 [0.868,0.922] |
| lr1.2_after1 strict (p* 0.135; old 0.132) | 0.050 [0.034,0.073] | 0.332 [0.292,0.374] | 0.844 [0.810,0.873] |

Paired vs lr1.0_after0 at p=.10: lr1.05 immediate +0.056, lr1.1
immediate +0.168 [0.135,0.201], lr1.2 immediate +0.396 [0.353,0.439],
lr1.2 strict +0.122 [0.093,0.151]. Strict-Bayesian silence removes
~70% of the lr1.2 excess at p=.10 (0.606→0.332, vs 0.210 null) but
leaves a significant residual — the old "mostly neutralises" is now
"neutralises most, measurably not all", at both p=.05 and p=.10.
Mechanism unchanged: silence compounds on non-arrival rounds including
in-flight rounds unless `silence_after_delay_only`; late belief spikes
(max-q ≈0.70 at lr1.2 strict, p=.10) arrive after signalling/peace
patterns are set, so q overstates own strike propensity there.

## (c) Costly signalling proper (cheap-talk base, temperature=5)

Strike rate, observed cost × mimicry multiplier; cost0 = cheap talk.
Unobserved control = `signal_cost` (receiver sees nothing).

Prior 0.10 (cost0 strike 0.268, signal_frac 0.581, payoff +70.6):

| cost | mult1 | mult2 | mult3 | mult5 | mult10 | unobs |
|---|---|---|---|---|---|---|
| 1 | 0.334 | 0.128 | 0.100 | **0.092** | **0.092** | 0.334 |
| 2 | 0.374 | 0.120 | 0.118 | 0.118 | 0.118 | 0.374 |
| 5 | 0.498 | 0.230 | 0.228 | 0.228 | 0.228 | 0.498 |
| 10 | 0.670 | 0.376 | 0.376 | 0.376 | 0.376 | 0.670 |
| 20 | 0.894 | 0.610 | 0.608 | 0.608 | 0.608 | 0.894 |

Prior 0.25 (cost0 strike 0.798, signal_frac 0.152, payoff −70.5):

| cost | mult1 | mult2 | mult3 | mult5 | mult10 | unobs |
|---|---|---|---|---|---|---|
| 1 | 0.802 | 0.760 | 0.746 | **0.674** | 0.678 | 0.802 |
| 2 | 0.814 | 0.766 | 0.686 | 0.704 | 0.704 | 0.814 |
| 5 | 0.836 | 0.702 | 0.734 | 0.736 | 0.736 | 0.836 |
| 10 | 0.900 | 0.772 | 0.780 | 0.780 | 0.780 | 0.900 |
| 20 | 0.984 | 0.840 | 0.840 | 0.840 | 0.840 | 0.984 |

Old unobserved cheap-talk comparison (alpha=0): cost1 0.327/0.773,
cost5 0.453/0.760, cost20 0.893/0.990 at p=.10/.25 — backfire survives
at both priors, slightly worse at cost5/p=.10 (0.498).

### Decomposition: suppression vs belief updating

Total = suppression (mult1 − cost0: sender cost, zero type information;
identical to unobserved) + belief (mult3 − mult1 at same sender cost).
Paired diffs:

| prior | cost | suppression | belief (mult3) | total vs cost0 | signal_frac mult1 → mult3 (cost0) |
|---|---|---|---|---|---|
| 0.10 | 1 | +0.066 [0.044,0.088] | −0.234 [−0.271,−0.197] | −0.168 | 0.559 → 0.607 (0.581) |
| 0.10 | 2 | +0.106 | −0.256 | −0.150 | 0.529 → 0.610 |
| 0.10 | 5 | +0.230 | −0.270 | −0.040 [−0.072,−0.008] | 0.425 → 0.630 |
| 0.10 | 10 | +0.402 | −0.294 | **+0.108** | 0.273 → 0.622 |
| 0.10 | 20 | +0.626 | −0.286 | **+0.340** | 0.115 → 0.434 |
| 0.25 | 1 | +0.004 [−0.008,0.016] | −0.056 | −0.052 | 0.146 → 0.235 (0.152) |
| 0.25 | 2 | +0.016 | −0.128 | −0.112 | 0.136 → 0.285 |
| 0.25 | 5 | +0.038 | −0.102 | −0.064 | 0.115 → 0.227 |
| 0.25 | 10 | +0.102 | −0.120 | −0.018 [−0.046,0.010] | 0.083 → 0.181 |
| 0.25 | 20 | +0.186 | −0.144 | **+0.042 [0.013,0.071]** | 0.030 → 0.142 |

The belief effect **saturates** (≈−0.27…−0.29 at p=.10 once
cost≥5/mult≥2; ≈−0.12…−0.14 at p=.25) because the posterior is already
≈0 (cost5/mult3: 0.25→0.043 after one signal; cost10/mult3: →0.006;
`posterior_table.csv`) and because early strikes precede arrival.
Suppression does not saturate — it grows with cost — so the crossover
is set by cost alone: between 5 and 10 at p=.10, between 10 and 20 at
p=.25 (less signalling to suppress at p=.25: cost0 signal_frac 0.152
vs 0.581). Raising mult beyond ~3–5 buys almost nothing anywhere
(mult5→10 identical strike counts in most cells; small non-monotonicity
at p=.25, e.g. cost5 mult2 0.702 < mult3 0.734, is within paired noise
of a saturated effect — do not read an interior mult optimum).
Note signal_frac at mult3 *exceeds* cost0 for cost≤10: anticipated
receiver updating raises EU(signal) enough to overcome the sender cost
in action share. The cost is paid **per signal, repeatedly**
(signal_frac ≈0.6 over 60 rounds), so payoff turns sharply negative
even where strike falls: p=.10 payoff cost1/mult3 +79.8 (better than
cost0 +70.6), cost2/mult3 +44.4, cost5/mult3 −62.6, cost20/mult3
−322.5. Only the lowest-cost window is payoff-improving; there is no
one-shot separating signal in this implementation (cost level fixed by
config, not sender-chosen; malicious signal decision not cost-sensitive;
both agents benevolent here, so mimicry enters only through beliefs —
no actual deception/separating-equilibrium test).

### Posterior traces (`trace_summary.csv`, same paired seeds, n=500)

Mean belief b / q among both-alive pairs, signal share that round,
cumulative struck fraction:

| cell | round 0 | round 4 | round 8 | round 12 | round 20 | final strike |
|---|---|---|---|---|---|---|
| p=.10 cost0 | b.100 q.317 sig.00 struck.058 | b.104 q.121 sig.96 .236 | b.111 q.114 .268 | b.116 .268 | b.115 .268 | 0.268 |
| p=.10 cost5 mult1 (=unobs5) | b.100 q.570 sig.00 .064 | q.286 sig.13 .344 | q.146 sig.83 .486 | .498 | .498 | 0.498 |
| p=.10 cost5 mult3 | b.100 q.189 sig.89 .014 | q.104 sig.94 .132 | b.027 q.027 .228 | b.006 .228 | b.009 .228 | 0.228 |
| p=.10 cost20 mult3 | b.100 q.540 sig.27 .052 | q.107 sig.22 .340 | b.081 sig.64 .554 | b.034 .596 | b.014 .608 | 0.608 |
| p=.25 cost0 | b.251 q.661 sig.00 .072 | q.595 sig.04 .386 | b.273 q.547 .582 | b.285 .712 | b.305 .792 | 0.798 |
| p=.25 cost5 mult3 | b.251 q.661 sig.00 .072 | q.415 sig.11 .386 | b.273 q.278 .590 | b.206 .704 | b.062 .734 | 0.734 |
| p=.25 cost20 mult3 | b.251 q.661 sig.00 .072 | q.604 sig.03 .386 | b.273 q.336 .604 | b.277 .736 | b.149 .828 | 0.840 |

Two timing facts: (i) at p=.10 the belief effect acts *before* any
signal arrives, through anticipated updating in EU(signal)/q
(cost5/mult3 round-0 q 0.189 vs cost0 0.317, signal share 0.89 vs
0.00); (ii) at p=.25 q0 is saturated (0.661 in every cell) and ~59%
have struck by round 8, before the posterior collapses (b still 0.273
at round 8, 0.062 only by round 20 among survivors) — hence the small
p=.25 benefit. High cost backfires by suppressing exactly the early
signalling that carries the belief effect (cost20/mult3 p=.10 signal
share rounds 2–6: 0.18–0.29 vs 0.91–0.94 at cost5/mult3; posterior
eventually ≈0 among survivors, but 55% already struck by round 8).
Trace b/q are conditional on both alive that round (survivor
selection); main-table final_b averages all episodes.

## (d) Disarmament, credible vs cheap

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| cheap_disarm0 | 0.002 | 0.286 | 0.814 | 0.58/0.16 | 0.57/0.11 |
| cheap_disarm5/20/60 (identical) | 0.000 | 0.228 [0.193,0.267] | 0.734 [0.694,0.771] | 0.57/0.17 | 0.62/0.16 |
| credible_disarm0 | 0.002 | 0.090 | 0.662 | 0.61/0.29 | 0.76/0.24 |
| credible_disarm5 | 0.000 | 0.016 [0.008,0.031] | 0.544 [0.500,0.587] | 0.59/0.31 | 0.82/0.33 |
| credible_disarm20/60 (identical) | 0.000 | 0.016 | 0.494 [0.450,0.538] | 0.59/0.31 | 0.82/0.37 |

Old: cheap_disarm60 0.000/0.187/0.733 (p* 0.131→0.140);
credible_disarm5 0.000/0.010/0.530, credible_disarm60 0.000/0.000/0.537
(p* now 0.253, no old grid). Paired credible-vs-cheap at disarm60:
−0.212 [−0.248,−0.176] at p=.10, −0.240 [−0.277,−0.203] at p=.25.
Verdict unchanged in structure: disarmament is a sender-side commitment
device, unobserved by the receiver; it pays off mainly once credibility
already gets agents signalling in the early window, and duration
saturates at the re-signal interval (new paired-seed fact).

## Caveats

- Cross-section baselines differ by seed block (e.g. cheap-talk p=.25
  strike 0.776 in §a, 0.798 in §c, 0.814 in §d): compare within
  section (paired), not across.
- `signal_cost_temperature=5` fixed (not swept here); the cost window
  scales with it — odds factor exp(−(mult−1)·cost/5). Cost level is
  config-fixed, paid per signal; no sender-chosen separating cost, no
  hostile mimic actually deciding, verified peace still mechanical,
  meta-belief timing still approximated (sender beliefs[1] updates on
  sending, not arrival — part of the round-0 anticipation effect).
- Alpha=1 throughout; old-vs-new deltas are not alpha-isolated.

## Files

`run_study.py` (exact-memoization wrapper around the untouched core,
validated episode-identical vs uncached on 6 configs; per-cell
checkpoint/resume), `config.json`, `results_all.csv` +
`results_{a_credibility,b_silence,c_costly,d_disarm}.csv`,
`comparisons_paired.csv`, `pstar.csv`, `posterior_table.csv`,
`trace_summary.csv`, `checkpoint_{cells,trace}.jsonl` (per-episode
strike vectors), `analyze.py`, this report.
