# Track 2/8 — Communication (book-faithful Dark Forest)

## Setup

- Base: `book_preset()` (cheap talk 0.85/0.85, silence_lr=1.05, elim_loss=200,
  tau=0.1, k=2, delay=8, horizon=60, detection_hazard=0.06, verify_rounds=3,
  verify_prob_benevolent=0.8, unverified_peace_bonus=0), one lever varied at a time.
- Headline: `force_both_benevolent=True` — both agents actually benevolent;
  `p_hostile` is only the belief prior. Any strike is pure chain-of-suspicion.
- n=300/cell everywhere (main p in {0.05,0.10,0.25}; threshold sweep 12-point
  p grid 0–0.5), 393 cells, 117,900 episodes. Seeds disjoint per cell:
  cell i seed0=1,200,000+i*1000. Wilson 95% CIs on strike rates.
- Files: `run_study.py`, `results_all.csv` + per-section CSVs, `pstar.csv`,
  `config.json`, `make_report.py` (this report).
- Core bug found (not modified): `sorted(inbox)` in `run_episode` raises
  TypeError comparing payload dicts when two strikes share (arrival, kind,
  sender). One cell (threshold detection_hazard_0, p=0.2) hit it and was
  retried at seed0+500, still inside its disjoint 1000-seed block.

## Headline verdicts

1. **The chain is ignited less by what signals say than by whether signalling
   is worth doing at all.** Removing the expected signal payoff
   (verify_prob=0, peace=hide) or dropping verify_prob to 0.2 makes strike
   ≈0.93–1.00 at *every* prior including p=0.05 (p*≈0). At verify_prob=0.5
   strike is already 0.35/0.70/0.91 at p=.05/.10/.25 vs 0.003/0.26/0.77 at the
   book 0.8. The book preset sits just above a cliff in expected verification
   value: below it agents hide, silence compounds, passive detection
   (97.6% by round 60) hands out coordinates, and they strike.
2. **Credibility fizzles the chain at intermediate priors, cannot rescue high
   ones.** Cheap talk p*(0.5)=0.122; weak credibility (0.4/0.6) already lifts
   p* to 0.160, shipped (0.15/0.85) 0.166, strong (0.05/0.95) 0.177 — most of
   the gain from the first step away from cheap talk. But at p=0.25 even
   strong credibility still strikes 0.62: strikes are launched early
   (mean first strike ≈ round 5–6, most by round 16), before reassuring
   signals (delay 8) can arrive and compound. Perverse signals (0.85/0.15)
   are catastrophic: p*=0.009, strike 0.75 even at p=0.05.
3. **Silence-as-evidence is a second-order lever at book strength, first-order
   only if extreme and immediate.** lr 1.0→1.05 moves p* 0.140→0.122; lr≤1.02
   is indistinguishable from 1.0. lr=1.2 with silence counting immediately
   ignites (strike 0.12 at p=.05, 0.44 at p=.10, p*=0.105), but the
   strict-Bayesian variant (silence counts only after a signal could have
   arrived) neutralises most of it (0.02/0.21, p*=0.132). The book's
   psychology needs both a big LR *and* impatience about light delay.
4. **Costly signalling does NOT make cheap talk work — in this model it
   backfires, and structurally cannot work as signalling.** `signal_cost`
   enters only the sender's EU/payoff; it does not change likelihoods or the
   receiver's belief update, so it carries zero information about type.
   Behaviourally it just suppresses signalling: cheap-talk cost 20 gives
   strike 0.79/0.89/0.99 at p=.05/.10/.25 (p*=0.013), worse than perverse
   signals at low p. Even cost 5 raises strike at p=.10 (0.24→0.45 cheap;
   0.10→0.17 credible). Cost destroys the communication channel that was
   holding the chain down.
5. **Disarmament helps only when paired with credible signals, and
   mechanically, not informationally.** The receiver/modelled other never
   observes or credits disarmament (`strike_prob` always models the other as
   able to strike); it only disables the signaller's own strike option.
   Cheap+disarm60: p* 0.122→0.131, strike at p=.25 0.77→0.73 (early strikes
   precede any signal, so there is nothing to disarm). Credible+disarm5
   already cuts strike at p=.10 0.07→0.01 and p=.25 0.69→0.53: credibility
   makes agents signal instead of striking in the early window, and disarm
   then locks that in. A real proof-of-benevolence effect would need the
   receiver's beliefs to update on observed disarmament — absent here.
6. **The shipped escape hatch is enormous.** unverified_peace_bonus=50 (the
   value in `shipped_like_preset()` code; MODEL.md says 2.5 — discrepancy
   flagged) lifts p* to 0.356, strike at p=.25 0.78→0.13, at p=.10 →0.00.
   Even bonus=10 lifts p* to 0.173 (≈ strong credibility). The bonus is never
   paid in realised payoff; it works purely by inflating EU(signal) so
   signalling crowds out striking in the early rounds. Any shipped-model
   peace result is substantially this term.
7. **Impossibility cuts both ways.** No passive detection (hazard=0) does not
   save you at moderate priors — signalling itself reveals coordinates and
   strike is 0.62 at p=.25 (but late, mean first strike ≈ round 37) — yet at
   p≥0.35 strike collapses to ≈0 because fear suppresses signalling and the
   two never meet: non-monotone in p. Conversely `p_detect_signal=0` alone
   (signals don't reveal coordinates) gives strike 0.000 at all p≤0.25:
   costless-exposure signalling always beats striking. Exposure-on-signal,
   not detection per se, is the load-bearing danger.
8. **Verification delay barely matters; verification probability is the
   cliff.** verify_rounds 0→30 leaves strike ≈ unchanged (peace_frac falls
   mechanically 0.83→0.40 at p=.05, signal_frac rises as agents keep
   signalling). Note verify_rounds is measured from first contact, not from
   mutual signal receipt, and verify_prob never gates actual verification —
   it only scales the EU premium. Both are modelling shortcuts that mute
   (rounds) and amplify (prob) their apparent importance.

## (a) Signal credibility spectrum

Posterior after one signal from prior 0.25: cheap 0.250, weak 0.182,
shipped 0.056, strong 0.017, perverse 0.654. The two cheap-talk variants
(0.85/0.85 vs 0.5/0.5) are statistically identical everywhere, as they must
be — only the likelihood ratio enters.

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| cheap_0.85_0.85 | 0.007 [0.002,0.024] | 0.227 [0.183,0.277] | 0.720 [0.667,0.768] | 0.59/0.20 | 0.62/0.17 |
| cheap_0.5_0.5 | 0.007 [0.002,0.024] | 0.250 [0.204,0.302] | 0.760 [0.709,0.805] | 0.59/0.19 | 0.60/0.15 |
| weak_0.4_0.6 | 0.007 [0.002,0.024] | 0.053 [0.033,0.085] | 0.697 [0.642,0.746] | 0.60/0.27 | 0.79/0.21 |
| shipped_0.15_0.85 | 0.003 [0.001,0.019] | 0.053 [0.033,0.085] | 0.647 [0.591,0.699] | 0.59/0.29 | 0.79/0.25 |
| strong_0.05_0.95 | 0.000 [0.000,0.013] | 0.077 [0.052,0.112] | 0.620 [0.564,0.673] | 0.61/0.29 | 0.77/0.27 |
| perverse_0.85_0.15 | 0.753 [0.702,0.799] | 0.813 [0.765,0.853] | 0.953 [0.923,0.972] | 0.24/0.15 | 0.08/0.01 |

## (b) Silence evidence

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| lr1.0_after0 | 0.003 [0.001,0.019] | 0.190 [0.150,0.238] | 0.740 [0.688,0.786] | 0.59/0.20 | 0.65/0.16 |
| lr1.0_after1 | 0.000 [0.000,0.013] | 0.160 [0.123,0.206] | 0.707 [0.653,0.755] | 0.58/0.21 | 0.67/0.18 |
| lr1.01_after0 | 0.000 [0.000,0.013] | 0.180 [0.141,0.227] | 0.753 [0.702,0.799] | 0.58/0.20 | 0.66/0.15 |
| lr1.01_after1 | 0.003 [0.001,0.019] | 0.200 [0.159,0.249] | 0.700 [0.646,0.749] | 0.59/0.23 | 0.64/0.19 |
| lr1.02_after0 | 0.007 [0.002,0.024] | 0.223 [0.180,0.274] | 0.730 [0.677,0.777] | 0.59/0.19 | 0.62/0.16 |
| lr1.02_after1 | 0.003 [0.001,0.019] | 0.183 [0.144,0.231] | 0.743 [0.691,0.789] | 0.59/0.20 | 0.65/0.16 |
| lr1.05_after0 | 0.003 [0.001,0.019] | 0.230 [0.186,0.281] | 0.753 [0.702,0.799] | 0.58/0.17 | 0.62/0.15 |
| lr1.05_after1 | 0.003 [0.001,0.019] | 0.203 [0.162,0.252] | 0.757 [0.705,0.802] | 0.59/0.20 | 0.64/0.15 |
| lr1.1_after0 | 0.017 [0.007,0.038] | 0.357 [0.305,0.412] | 0.783 [0.733,0.826] | 0.54/0.17 | 0.51/0.13 |
| lr1.1_after1 | 0.007 [0.002,0.024] | 0.143 [0.108,0.188] | 0.733 [0.681,0.780] | 0.58/0.20 | 0.69/0.17 |
| lr1.2_after0 | 0.083 [0.057,0.120] | 0.507 [0.450,0.563] | 0.843 [0.798,0.880] | 0.51/0.13 | 0.41/0.10 |
| lr1.2_after1 | 0.003 [0.001,0.019] | 0.197 [0.156,0.245] | 0.763 [0.712,0.808] | 0.59/0.19 | 0.67/0.16 |

Note lr=1.1/1.2 with after_delay_only show very high mean max-q (≈0.69–0.71)
yet low strike at p=.05: suspicion spikes late, after verified peace /
signalling patterns are established, and q (modelled other) overstates own
strike propensity. Silence updates beliefs[0] and even meta-levels but not
beliefs[1] (my estimate of other's suspicion of me), so the recursion
understates how suspicious the other has become of my silence.

## (c) Repeated signalling × credibility (signal_repeat_decay)

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| cheap_0.85_0.85_decay0.0 | 0.010 [0.003,0.029] | 0.240 [0.195,0.291] | 0.777 [0.726,0.820] | 0.59/0.18 | 0.61/0.14 |
| cheap_0.85_0.85_decay0.5 | 0.007 [0.002,0.024] | 0.207 [0.165,0.256] | 0.790 [0.740,0.832] | 0.58/0.18 | 0.64/0.13 |
| cheap_0.85_0.85_decay1.0 | 0.003 [0.001,0.019] | 0.250 [0.204,0.302] | 0.773 [0.723,0.817] | 0.59/0.18 | 0.60/0.14 |
| weak_0.4_0.6_decay0.0 | 0.003 [0.001,0.019] | 0.077 [0.052,0.112] | 0.697 [0.642,0.746] | 0.60/0.27 | 0.77/0.21 |
| weak_0.4_0.6_decay0.5 | 0.007 [0.002,0.024] | 0.033 [0.018,0.060] | 0.720 [0.667,0.768] | 0.59/0.27 | 0.80/0.19 |
| weak_0.4_0.6_decay1.0 | 0.007 [0.002,0.024] | 0.047 [0.028,0.077] | 0.710 [0.656,0.758] | 0.59/0.26 | 0.79/0.20 |
| shipped_0.15_0.85_decay0.0 | 0.007 [0.002,0.024] | 0.043 [0.025,0.073] | 0.647 [0.591,0.699] | 0.59/0.28 | 0.80/0.25 |
| shipped_0.15_0.85_decay0.5 | 0.007 [0.002,0.024] | 0.083 [0.057,0.120] | 0.673 [0.618,0.724] | 0.61/0.29 | 0.76/0.23 |
| shipped_0.15_0.85_decay1.0 | 0.007 [0.002,0.024] | 0.090 [0.063,0.128] | 0.617 [0.561,0.670] | 0.61/0.31 | 0.76/0.27 |
| strong_0.05_0.95_decay0.0 | 0.003 [0.001,0.019] | 0.073 [0.049,0.109] | 0.677 [0.622,0.727] | 0.61/0.28 | 0.77/0.23 |
| strong_0.05_0.95_decay0.5 | 0.013 [0.005,0.034] | 0.080 [0.054,0.116] | 0.683 [0.629,0.733] | 0.60/0.27 | 0.76/0.22 |
| strong_0.05_0.95_decay1.0 | 0.000 [0.000,0.013] | 0.090 [0.063,0.128] | 0.627 [0.571,0.679] | 0.61/0.30 | 0.76/0.26 |

Decay 0 = only first signal counts; 1 = every signal full Bayes. Final
belief collapses with decay=1 (credible p=.25: final b 0.23→0.14; weak:
0.33→0.21) but strike does not fall — if anything it ticks up at p=.10 for
shipped/strong (0.04→0.09, CIs overlap). Reassurance arrives after the
early strike window; repeated signalling also keeps coordinates known.
Cheap talk is decay-invariant (LR=1), as required.

## (d) Costly signalling

Signal cost (per signal, deducted in EU and payoff; no belief effect):

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 | payoff p=.25 |
|---|---|---|---|---|---|---|
| cheap_cost0 | 0.003 [0.001,0.019] | 0.240 [0.195,0.291] | 0.803 [0.755,0.844] | 0.58/0.16 | 0.61/0.12 | -66 |
| cheap_cost1 | 0.000 [0.000,0.013] | 0.327 [0.276,0.382] | 0.773 [0.723,0.817] | 0.56/0.17 | 0.53/0.14 | -70 |
| cheap_cost5 | 0.020 [0.009,0.043] | 0.453 [0.398,0.510] | 0.760 [0.709,0.805] | 0.45/0.16 | 0.41/0.13 | -98 |
| cheap_cost20 | 0.790 [0.740,0.832] | 0.893 [0.853,0.923] | 0.990 [0.971,0.997] | 0.13/0.03 | 0.06/0.00 | -127 |
| credible_cost0 | 0.000 [0.000,0.013] | 0.103 [0.074,0.143] | 0.700 [0.646,0.749] | 0.61/0.30 | 0.75/0.21 | -38 |
| credible_cost1 | 0.000 [0.000,0.013] | 0.083 [0.057,0.120] | 0.660 [0.605,0.711] | 0.60/0.29 | 0.76/0.24 | -42 |
| credible_cost5 | 0.017 [0.007,0.038] | 0.170 [0.132,0.217] | 0.753 [0.702,0.799] | 0.62/0.21 | 0.69/0.17 | -99 |
| credible_cost20 | 0.410 [0.356,0.466] | 0.593 [0.537,0.647] | 0.850 [0.805,0.886] | 0.44/0.14 | 0.32/0.10 | -181 |

Disarmament (signalling disables own strike for N rounds; unobserved by other):

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| cheap_disarm0 | 0.013 [0.005,0.034] | 0.217 [0.174,0.267] | 0.773 [0.723,0.817] | 0.58/0.17 | 0.63/0.14 |
| cheap_disarm5 | 0.000 [0.000,0.013] | 0.247 [0.201,0.298] | 0.743 [0.691,0.789] | 0.58/0.18 | 0.61/0.16 |
| cheap_disarm20 | 0.000 [0.000,0.013] | 0.187 [0.147,0.235] | 0.693 [0.639,0.743] | 0.58/0.20 | 0.65/0.19 |
| cheap_disarm60 | 0.000 [0.000,0.013] | 0.187 [0.147,0.235] | 0.733 [0.681,0.780] | 0.57/0.19 | 0.65/0.16 |
| credible_disarm0 | 0.003 [0.001,0.019] | 0.073 [0.049,0.109] | 0.687 [0.632,0.737] | 0.60/0.26 | 0.77/0.22 |
| credible_disarm5 | 0.000 [0.000,0.013] | 0.010 [0.003,0.029] | 0.530 [0.474,0.586] | 0.59/0.31 | 0.82/0.34 |
| credible_disarm20 | 0.000 [0.000,0.013] | 0.007 [0.002,0.024] | 0.490 [0.434,0.546] | 0.58/0.33 | 0.83/0.36 |
| credible_disarm60 | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.537 [0.480,0.592] | 0.58/0.31 | 0.83/0.33 |

Verdict on the equilibrium question: no — cost cannot make cheap talk work
here, because (i) structurally, cost is not type-dependent and receivers do
not update on it, so there is no separating equilibrium to find; (ii)
behaviourally, the binding margin is signal-vs-hide/strike in the first
~6 rounds, and taxing the signal pushes agents into hide→silence→detect→
strike. Disarmament is a commitment device on the sender only; it pays off
only once credibility already gets agents to signal early.

## (e) Communication impossibility

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| baseline_book | 0.000 [0.000,0.013] | 0.213 [0.171,0.263] | 0.727 [0.674,0.774] | 0.59/0.20 | 0.63/0.17 |
| no_detect_signal_only | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.58/0.58 | 0.84/0.83 |
| no_signal_payoff_only | 0.997 [0.981,0.999] | 0.997 [0.981,0.999] | 1.000 [0.987,1.000] | 0.02/0.01 | 0.00/0.00 |
| impossible_combined | 0.987 [0.966,0.995] | 0.987 [0.966,0.995] | 0.993 [0.976,0.998] | 0.45/0.46 | 0.10/0.10 |
| detection_hazard_0 | 0.000 [0.000,0.013] | 0.003 [0.001,0.019] | 0.590 [0.534,0.644] | 0.38/0.17 | 0.46/0.00 |
| impossible_plus_detection0 | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.50/0.50 | 0.80/0.80 |

Decomposition is the story: no-detect-on-signal alone → 0 strikes;
no-signal-payoff alone → ≈100% strikes; combined → ≈99% (signalling still
reveals existence, triggering silence updates, while passive detection
eventually reveals coordinates); combined + no passive detection → 0
strikes and payoff exactly 60 (hide payoff × 60 rounds; peace_frac≈0.80 is
mechanical, peace_payoff=hide_payoff=1). detection_hazard=0 alone is
non-monotone in p (see threshold table): 0.62 strike at p=.25, 0.05 at
p=.35, 0.00 at p=.50.

## (f) Verification

Verify rounds:

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| verify_rounds0 | 0.000 [0.000,0.013] | 0.247 [0.201,0.298] | 0.763 [0.712,0.808] | 0.58/0.17 | 0.63/0.15 |
| verify_rounds3 | 0.003 [0.001,0.019] | 0.263 [0.217,0.316] | 0.743 [0.691,0.789] | 0.59/0.18 | 0.59/0.16 |
| verify_rounds10 | 0.000 [0.000,0.013] | 0.293 [0.245,0.347] | 0.793 [0.744,0.835] | 0.62/0.17 | 0.49/0.11 |
| verify_rounds30 | 0.007 [0.002,0.024] | 0.237 [0.192,0.288] | 0.783 [0.733,0.826] | 0.75/0.21 | 0.28/0.05 |

Verify probability (EU premium only; actual verification is deterministic
given mutual signals + contact age + no strike yet):

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| verify_prob0.2 | 0.933 [0.899,0.956] | 0.963 [0.936,0.979] | 0.977 [0.953,0.989] | 0.09/0.04 | 0.02/0.01 |
| verify_prob0.5 | 0.347 [0.295,0.402] | 0.697 [0.642,0.746] | 0.907 [0.868,0.935] | 0.24/0.10 | 0.21/0.04 |
| verify_prob0.8 | 0.003 [0.001,0.019] | 0.260 [0.214,0.312] | 0.767 [0.716,0.811] | 0.59/0.20 | 0.59/0.14 |
| verify_prob1.0 | 0.000 [0.000,0.013] | 0.007 [0.002,0.024] | 0.600 [0.544,0.654] | 0.59/0.28 | 0.83/0.27 |

Unverified peace bonus (EU only, never paid):

| condition | strike p=.05 | strike p=.10 | strike p=.25 | signal_frac p=.10/.25 | peace_frac p=.10/.25 |
|---|---|---|---|---|---|
| unverified0 | 0.010 [0.003,0.029] | 0.293 [0.245,0.347] | 0.777 [0.726,0.820] | 0.59/0.18 | 0.57/0.14 |
| unverified10 | 0.000 [0.000,0.013] | 0.007 [0.002,0.024] | 0.677 [0.622,0.727] | 0.58/0.24 | 0.83/0.22 |
| unverified50 | 0.000 [0.000,0.013] | 0.000 [0.000,0.013] | 0.130 [0.097,0.173] | 0.58/0.59 | 0.83/0.71 |

## Threshold p* shifts (main levers)

p* = prior where any_strike crosses 0.5 (and 0.1), linear interpolation,
n=300/grid point. Baseline book cheap talk: p*=0.122.

| lever | p* (strike=0.5) | p* (strike=0.1) | strike p=.05 | strike p=.25 | strike p=.50 |
|---|---|---|---|---|---|
| impossible_combined | 0.000 | 0.000 | 0.983 | 0.987 | 1.000 |
| verify_prob0.2 | 0.000 | 0.000 | 0.907 | 0.977 | 0.993 |
| cred_perverse_0.85_0.15 | 0.009 | 0.002 | 0.773 | 0.977 | 0.997 |
| cheap_cost20 | 0.013 | 0.000 | 0.780 | 0.973 | 0.987 |
| silence_lr1.2_after0 | 0.105 | 0.049 | 0.117 | 0.867 | 0.973 |
| cred_cheap_0.85_0.85 | 0.122 | 0.084 | 0.003 | 0.783 | 0.923 |
| cred_cheap_0.5_0.5 | 0.126 | 0.087 | 0.000 | 0.793 | 0.923 |
| cheap_disarm60 | 0.131 | 0.091 | 0.000 | 0.707 | 0.887 |
| silence_lr1.2_after1 | 0.132 | 0.084 | 0.017 | 0.760 | 0.923 |
| silence_lr1.0 | 0.140 | 0.108 | 0.000 | 0.743 | 0.913 |
| detection_hazard_0 | 0.145 | 0.108 | 0.003 | 0.617 | 0.000 |
| cred_weak_0.4_0.6 | 0.160 | 0.104 | 0.007 | 0.690 | 0.893 |
| verify_prob1.0 | 0.164 | 0.115 | 0.000 | 0.620 | 0.897 |
| cred_shipped_0.15_0.85 | 0.166 | 0.105 | 0.003 | 0.643 | 0.843 |
| unverified10 | 0.173 | 0.122 | 0.000 | 0.683 | 0.917 |
| cred_strong_0.05_0.95 | 0.177 | 0.108 | 0.003 | 0.663 | 0.877 |
| unverified50 | 0.356 | 0.129 | 0.000 | 0.130 | 0.777 |

Ranking of p* shifts vs baseline 0.122: unverified50 +0.234 (escape hatch),
strong credibility +0.055, unverified10 +0.051, shipped credibility +0.044,
verify_prob=1.0 +0.042, weak credibility +0.038, silence_lr=1.0 +0.018,
cheap disarm60 +0.009; negative: silence lr1.2 immediate −0.017, cheap
cost20 −0.109, perverse −0.113, verify_prob=0.2 / impossible ≈ −0.122
(strike >0.5 even at p=0). detection_hazard_0 p* is a first crossing only;
the curve re-collapses at high p.

## Mechanism audit (why these numbers, and caveats)

- Verified peace is mechanical: mutual signals received + t−contact ≥
  verify_rounds + no strike yet ⇒ peace payoff, regardless of credibility.
  Cheap talk therefore *does* produce verified peace in-episode
  (peace_frac 0.83 at p=.05); credibility only moves beliefs/q. This is
  generous to communication relative to the book.
- The early window decides: mean first strike ≈ round 1–6 at p=.10–.25 in
  most igniting cells, before any signal (delay 8) can be received.
  Communication levers that act on receipt (credibility, repetition) are
  thus capped; levers that act on the decision to signal vs strike
  (verify_prob, unverified bonus, signal cost) are not.
- signal_cost / disarm_rounds / verify_prob / unverified_bonus act only in
  EU calculus (disarm also mechanically disables own strike); none is
  observed by the receiver. Conclusions about "costly signalling" are
  conclusions about this implementation, and they identify exactly what a
  book-faithful version would need: type-dependent cost + receiver updating.
- Silence is applied on every non-arrival round after contact, including
  rounds where a signal is in flight; after_delay_only exempts only the
  first delay+1 rounds after contact.
- `shipped_like_preset()` sets unverified_peace_bonus=50 while MODEL.md
  says 2.5. At 50 the term dominates; the shipped-like peace results should
  be read with that in mind.
- All headline cells force both benevolent; with actually-malicious agents
  deception (malicious_signal_prob) would interact with credibility —
  out of scope here, flagged for synthesis.
