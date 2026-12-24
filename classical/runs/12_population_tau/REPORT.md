# Phase B track 3 — Tau tail-multiplicity in population cascades

2026-12-24. Reuse of Track 5 population harness/design
(`runs/05_population/REPORT.md`), revised core. Core/FINDINGS/MODEL
untouched; nothing to GitHub. 240 cells, 58,800 episodes, fresh paired
seeds 730000+ (below), horizon 60. Data: `episodes.csv`, `summary.csv`,
`paired_contrasts.csv`, `config.json`, full tables `tables.md`.

## Verdict up front

**Broadcast cascade survives tau->0 and the revised core; pairwise
(directed) cascade mostly does not — it is largely quantal tail
multiplicity.** Zero malicious, prior 0.10, alpha=1:

- Broadcast, tau=0.1 (book): any-strike 1.000 at N>=5, eliminated
  fraction N=5 0.467 near / 0.513 far, N=10 0.599/0.587, N=25
  0.615/0.603, N=50 0.621/0.613 (survivor fraction 0.38-0.39 at
  N>=25) — the Track-5 ~62% headline reproduces under the revised core.
- Broadcast, tau=0 (deterministic best response): any-strike
  0.990/0.993 at N=5, 1.000 at N=10/25; eliminated fraction N=5
  0.363/0.448, N=10 0.522/0.547, N=25 0.608/0.589. Tau tail share of
  eliminated fraction (tau=0.1 vs 0.001, paired): 22%/9% at N=5,
  10%/6% at N=10, 1%/2% at N=25 (near/far). The large-N broadcast
  cascade is equilibrium preemption (signal-EU collapse + detection
  targets + concealed strike gain), not tail ignition; tau only
  fattens it at N=5-10.
- Pairwise, tau=0.1: eliminated fraction N=5 0.033/0.154, N=10
  0.085/0.292, N=25 0.213/0.329. Tau=0: 0.000/0.000, 0.000/0.023,
  0.000/0.085; any-strike near 0.000 at all three N (far N=25 still
  0.890 any-strike but only 0.085 eliminated). Tau share 74-100%.
  Directed signalling is a deterministic peace at prior 0.10 near;
  its cascade is ignited by tail draws (then propagated by
  silence/observed-elimination updating), except far/large-N where
  delay-discounted verification + silence compounding produce some
  deterministic strikes.
- Revised vs old (alpha 1 vs 0, tau=0.1, prior 0.10, paired):
  broadcast eliminated-fraction diff mean +0.0007 over 24 configs
  (range -0.003..+0.007; saturated), pairwise mean +0.0220
  (range 0.000..+0.059, growing with N: N=50 near +0.059/+0.054
  zero/one hostile, N=25 +0.038..+0.043). Boom anticipation does not
  create or destroy the broadcast cascade; it measurably deepens the
  pairwise one, where signal EU is still viable and repricing waiting
  moves the margin. Signal rates barely move under alpha.

## Design / what changed vs Track 5

- Same ring geometry (near spacing 1 / far 4, delay=max(1,round(dist)),
  detection hazard 0.06/dist), pairwise level-0/1 beliefs, depth-1
  q replica, aggregate Hide/Signal EUs, broadcast vs pairwise
  (directed) signalling, obs_lr=3, one-shot weapons, cheap talk,
  silence_lr=1.05, prior = agents' P(other malicious), exact 0/1
  malicious counts. Track-5 simplifications retained (depth-1, no
  verified-peace state, aggregate-EU approximation, etc.).
- Revised core: `boom_anticipation` alpha=1 (book_preset) vs alpha=0
  (pre-revision). `p_boom=0.02` (book default) enters EU anticipation
  only; realised tech remains fixed equal, as Track 5 — labelled
  anticipation-only. (At p_boom=0 alpha would be exactly inert, so
  this is the only way the revision can act in this harness; a
  realised-boom population variant is a different model.) Replica
  extended with per-pair leth_eff/delta_wait; validated against
  `strike_prob`/`action_eus`/`choice_probs` primitives: max diff
  ~1e-14 over alpha in {0,1} x tau in {0,0.001,0.01,0.03,0.1,0.3}
  (`config.json`). Python alpha=0 is episode-for-episode identical to
  Track-5 `population.py` on tested configs (24/24 and 40/40 checks).
- Tau split into tau_q (modelled-other recursion) and tau_choice
  (actual draws), equal except split variants. Tau ablation
  {0,0.001,0.01,0.03,0.1,0.3} at N=5,10,25, zero malicious,
  prior 0.10, both modes/spacings, n=300/cell. Variants:
  tau_scaled_sqrtN (tau=0.1/sqrt(N) both roles),
  split_choice_low (tau_q=0.1, tau_choice=0.001),
  split_q_low (tau_q=0.001, tau_choice=0.1).
- Headline: N=2,3,5,10,25,50 x mode x near/far x mal 0/1 x prior
  0.10/0.25 revised (n=200, n=300 for tau configs); old alpha=0
  side-by-side at prior 0.10 (n=200).
- Paired seeds: config (N,mode,spacing,mal,prior) seed block
  730000+config_idx*1000; alpha/tau variants reuse episode seeds
  (common random numbers), so contrasts are paired (normal 95% CIs on
  per-seed diffs in `paired_contrasts.csv`); marginal proportions
  Wilson, means normal 95% CIs.
- Engine: `pop_fast.c` (gcc -O2) port of `population_tau.py`, used
  because shared-CPU contention made the Python sweep ~50x slower in
  CPU time. Validation: q/gain grid vs Python replica max diff
  ~1e-16; episode means vs 22 Python checkpoint cells (n=300,
  tau/variant broadcast N=5/10) and 3 extra Python configs
  (pairwise/hostile/prior-0.25) all within Monte Carlo noise
  (e.g. elim frac py/C 0.363/0.363, 0.522/0.541, 0.602/0.607 in
  spot cells). RNG stream differs from Python (splitmix64 seeded per
  episode); pairing is within-engine.

## Results

### Headline revised, prior 0.10

Broadcast signalling still dies with N (signal rate, zero malicious,
near: 1.000 N=2 -> 0.812 N=5 -> 0.386 N=10 -> 0.129 N=25; far:
0.011 at N=10, 0.000 at N>=25) and any-strike is 1.000 at N>=5 with
~0.60 eliminated at N>=10. Pairwise signal rate stays 0.94-1.00
(zero malicious) and eliminations are roughly half broadcast at
large N (N=50 elim frac 0.319/0.327 vs 0.621/0.613). One hostile is
redundant under broadcast (N=25 near elim frac 0.615 -> 0.616, of
~15.4 eliminations 0.69 by the hostile) but triggers pairwise
benevolent-on-benevolent cascades (N=10 near: any benev-on-benev
0.467 -> 0.705, elim frac 0.085 -> 0.251, eliminations by benevolent
1.54 vs by hostile 0.96; N=25 near elim frac 0.213 -> 0.262).
Full tables below / `tables.md`.

### Prior 0.25 (book preset)

Both modes cascade at N>=3 (any-strike ~1.000, elim frac 0.50-0.63
at N>=5); even N=2 any-strike 0.80-0.85, elim frac ~0.43 zero
malicious. Pairwise protection largely disappears: signal rate far
~0.000-0.09 at N>=10 (near 0.42-0.68), elim frac N=25 0.590/0.592
vs broadcast 0.628/0.608. Prior, not malicious count, is the lever
at book preset.

### Tau ablation and cascade share

Broadcast elim frac is already most of the way to book value at
tau=0.01 (N=10 near 0.590 vs 0.599 at tau=0.1; N=25 near 0.619 vs
0.615) and saturates by tau=0.03; tau=0.3 only fattens N=5
(0.609/0.590). Pairwise ignition is sharp between tau=0.03 and 0.1
(near: elim frac 0.000 at tau<=0.03 for N=5,10,25 -> 0.033/0.085/
0.213 at tau=0.1 -> 0.58-0.61 at tau=0.3; far N=25 0.124 at 0.03 ->
0.329 at 0.1). So the pairwise cascade at book tau sits on a
quantal-ignition cliff; the broadcast cascade does not.
Tau=0.001 is close to but not exactly the deterministic limit at
small N broadcast (far N=5 elim frac 0.466 vs 0.448 at tau=0;
near N=10 0.541 vs 0.522); share numbers above use 0.001, using
tau=0 raises broadcast share to at most 13% (N=5 far, N=10 near).

### Variants: which noise, and scaling

- Broadcast: split_choice_low (deterministic draws, noisy q) elim
  frac N=5/10/25 near 0.366/0.536/0.607 — essentially the tau->0
  values; split_q_low (noisy draws, deterministic q) 0.459/0.599/
  0.616 — essentially book. The tau share under broadcast is actual
  choice-draw tail, not recursion-q inflation.
- Pairwise near: split_choice_low elim frac 0.000/0.000/0.044,
  split_q_low 0.027/0.068/0.127 (book 0.033/0.085/0.213): choice
  draws are the larger channel, q-noise contributes. Pairwise far
  both splits are intermediate and similar (N=25: 0.221 vs 0.230,
  book 0.329, tau=0 0.085): both channels matter when delay weakens
  signalling.
- tau_scaled_sqrtN (tau=0.045/0.032/0.020 at N=5/10/25): broadcast
  cascade intact (elim frac near 0.446/0.595/0.616); pairwise near
  elim frac 0.000 at all N (scaled tau falls below the ignition
  cliff), far 0.011/0.054/0.112. Per-agent noise shrinking as
  1/sqrt(N) would erase the directed-signalling cascade while
  leaving broadcast untouched — the two modes have opposite
  sensitivity to how tau scales with population.

### Old vs revised

See verdict. Alpha effect is pairwise-only in practice and grows
with N and delay (far pairwise N=10 zero-malicious +0.043
[+0.031,+0.054]; near N=50 +0.059 [+0.050,+0.068]); broadcast
diffs are within +-0.007 everywhere. Any-strike is saturated in
most cells, so alpha shows in cascade depth, not ignition.

## Limitations

- Anticipation-only boom (realised tech fixed); depth-1 beliefs;
  aggregate-EU approximation; obs_lr=3, ring geometry, hazard/delay
  rules inherited from Track 5. Cascade size remains
  one-shot-weapon-constrained (elim frac ~0.62 ceiling at large N
  broadcast is saturation, not equilibrium depth).
- Tau=0 is deterministic best response with H<S<X tie order;
  tau share is defined vs tau=0.001/0 at fixed other parameters —
  it attributes the tau=0.1 excess, not interactions with silence/
  obs_lr propagation after a tail ignition.
- C engine RNG differs from Python; validated distributionally
  (above), not episode-identical. n=200-300/cell: Wilson half-width
  up to ~0.07 at n=200, ~0.057 at n=300; paired diffs are tighter.
- Tau ablation is zero-malicious/prior-0.10 only; prior-0.25 tau
  dependence not run (headline suggests saturation there).

## Files

`population_tau.py` (Python reference harness), `pop_fast.c`
(engine; compile `gcc -O2 -o pop_fast pop_fast.c -lm`),
`run_sweep.py` / `run_sweep_fast.py`, `analyze.py`, `episodes.csv`
(58,800 rows), `summary.csv`, `paired_contrasts.csv`, `tables.md`,
`config.json`, `checkpoints_fast/` (resume), `checkpoints/`
(Python validation cells).

## Tables


### Revised (alpha=1, tau=0.1), prior 0.1, broadcast

| N | mal | delay | n | any-strike [Wilson] | elim frac [CI] | survivor frac | signal rate | any benev-on-benev |
|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 200 | 0.000 [0.000,0.019] | 0.000 [0.000,0.000] | 1.000 | 1.000 | 0.000 |
| 2 | 0 | far | 200 | 0.045 [0.024,0.083] | 0.022 [0.008,0.037] | 0.978 | 0.992 | 0.045 |
| 2 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.500 [0.500,0.500] | 0.500 | 0.484 | 0.000 |
| 2 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.505 [0.498,0.512] | 0.495 | 0.476 | 0.000 |
| 3 | 0 | near | 200 | 0.725 [0.659,0.782] | 0.248 [0.226,0.271] | 0.752 | 0.939 | 0.725 |
| 3 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.387 [0.368,0.405] | 0.613 | 0.700 | 1.000 |
| 3 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.402 [0.381,0.422] | 0.598 | 0.489 | 0.335 |
| 3 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.418 [0.398,0.439] | 0.582 | 0.401 | 0.545 |
| 5 | 0 | near | 300 | 1.000 [0.987,1.000] | 0.467 [0.454,0.479] | 0.533 | 0.812 | 1.000 |
| 5 | 0 | far | 300 | 1.000 [0.987,1.000] | 0.513 [0.501,0.526] | 0.487 | 0.407 | 1.000 |
| 5 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.493 [0.478,0.508] | 0.507 | 0.613 | 0.945 |
| 5 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.533 [0.517,0.549] | 0.467 | 0.303 | 0.995 |
| 10 | 0 | near | 300 | 1.000 [0.987,1.000] | 0.599 [0.590,0.609] | 0.401 | 0.386 | 1.000 |
| 10 | 0 | far | 300 | 1.000 [0.987,1.000] | 0.587 [0.577,0.597] | 0.413 | 0.011 | 1.000 |
| 10 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.606 [0.595,0.617] | 0.394 | 0.352 | 1.000 |
| 10 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.584 [0.571,0.596] | 0.416 | 0.008 | 1.000 |
| 25 | 0 | near | 300 | 1.000 [0.987,1.000] | 0.615 [0.609,0.622] | 0.385 | 0.129 | 1.000 |
| 25 | 0 | far | 300 | 1.000 [0.987,1.000] | 0.603 [0.597,0.609] | 0.397 | 0.000 | 1.000 |
| 25 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.616 [0.608,0.623] | 0.384 | 0.132 | 1.000 |
| 25 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.607 [0.599,0.616] | 0.393 | 0.000 | 1.000 |
| 50 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.621 [0.615,0.627] | 0.379 | 0.235 | 1.000 |
| 50 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.613 [0.607,0.619] | 0.387 | 0.000 | 1.000 |
| 50 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.613 [0.607,0.619] | 0.387 | 0.239 | 1.000 |
| 50 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.614 [0.608,0.620] | 0.386 | 0.000 | 1.000 |

### Revised (alpha=1, tau=0.1), prior 0.1, pairwise

| N | mal | delay | n | any-strike [Wilson] | elim frac [CI] | survivor frac | signal rate | any benev-on-benev |
|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 200 | 0.005 [0.001,0.028] | 0.003 [0.000,0.007] | 0.998 | 1.000 | 0.005 |
| 2 | 0 | far | 200 | 0.035 [0.017,0.070] | 0.018 [0.005,0.030] | 0.983 | 0.990 | 0.035 |
| 2 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.497 [0.493,0.502] | 0.502 | 0.491 | 0.000 |
| 2 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.505 [0.495,0.515] | 0.495 | 0.471 | 0.000 |
| 3 | 0 | near | 200 | 0.020 [0.008,0.050] | 0.007 [0.000,0.013] | 0.993 | 0.999 | 0.020 |
| 3 | 0 | far | 200 | 0.135 [0.094,0.189] | 0.045 [0.029,0.061] | 0.955 | 0.968 | 0.135 |
| 3 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.370 [0.352,0.388] | 0.630 | 0.511 | 0.010 |
| 3 | 1 | far | 200 | 0.965 [0.930,0.983] | 0.383 [0.361,0.405] | 0.617 | 0.454 | 0.085 |
| 5 | 0 | near | 300 | 0.153 [0.117,0.198] | 0.033 [0.024,0.043] | 0.967 | 0.996 | 0.153 |
| 5 | 0 | far | 300 | 0.490 [0.434,0.546] | 0.154 [0.133,0.175] | 0.846 | 0.938 | 0.490 |
| 5 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.311 [0.290,0.332] | 0.689 | 0.716 | 0.345 |
| 5 | 1 | far | 200 | 0.970 [0.936,0.986] | 0.326 [0.304,0.348] | 0.674 | 0.660 | 0.515 |
| 10 | 0 | near | 300 | 0.467 [0.411,0.523] | 0.085 [0.071,0.099] | 0.915 | 0.993 | 0.467 |
| 10 | 0 | far | 300 | 0.953 [0.923,0.972] | 0.292 [0.274,0.311] | 0.708 | 0.900 | 0.953 |
| 10 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.251 [0.231,0.271] | 0.749 | 0.860 | 0.705 |
| 10 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.344 [0.327,0.361] | 0.656 | 0.794 | 0.935 |
| 25 | 0 | near | 300 | 0.967 [0.940,0.982] | 0.213 [0.198,0.228] | 0.787 | 0.987 | 0.967 |
| 25 | 0 | far | 300 | 1.000 [0.987,1.000] | 0.329 [0.318,0.340] | 0.671 | 0.940 | 1.000 |
| 25 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.262 [0.244,0.279] | 0.738 | 0.941 | 0.975 |
| 25 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.362 [0.349,0.375] | 0.638 | 0.894 | 1.000 |
| 50 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.319 [0.304,0.334] | 0.681 | 0.977 | 1.000 |
| 50 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.327 [0.318,0.336] | 0.673 | 0.961 | 1.000 |
| 50 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.325 [0.311,0.340] | 0.675 | 0.957 | 1.000 |
| 50 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.342 [0.332,0.352] | 0.658 | 0.938 | 1.000 |

### Revised (alpha=1, tau=0.1), prior 0.25, broadcast

| N | mal | delay | n | any-strike [Wilson] | elim frac [CI] | survivor frac | signal rate | any benev-on-benev |
|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 200 | 0.845 [0.788,0.889] | 0.425 [0.399,0.451] | 0.575 | 0.131 | 0.845 |
| 2 | 0 | far | 200 | 0.835 [0.777,0.880] | 0.430 [0.401,0.459] | 0.570 | 0.000 | 0.835 |
| 2 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.505 [0.495,0.515] | 0.495 | 0.015 | 0.000 |
| 2 | 1 | far | 200 | 0.830 [0.772,0.876] | 0.425 [0.397,0.453] | 0.575 | 0.000 | 0.000 |
| 3 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.523 [0.500,0.546] | 0.477 | 0.303 | 1.000 |
| 3 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.497 [0.473,0.520] | 0.503 | 0.001 | 1.000 |
| 3 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.553 [0.531,0.575] | 0.447 | 0.171 | 0.495 |
| 3 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.538 [0.515,0.561] | 0.462 | 0.000 | 0.570 |
| 5 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.594 [0.582,0.606] | 0.406 | 0.309 | 1.000 |
| 5 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.547 [0.530,0.564] | 0.453 | 0.000 | 1.000 |
| 5 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.607 [0.594,0.620] | 0.393 | 0.226 | 0.995 |
| 5 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.550 [0.532,0.568] | 0.450 | 0.000 | 0.980 |
| 10 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.608 [0.598,0.619] | 0.391 | 0.144 | 1.000 |
| 10 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.575 [0.562,0.587] | 0.425 | 0.000 | 1.000 |
| 10 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.610 [0.598,0.622] | 0.390 | 0.132 | 1.000 |
| 10 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.576 [0.563,0.588] | 0.425 | 0.000 | 1.000 |
| 25 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.628 [0.619,0.637] | 0.372 | 0.299 | 1.000 |
| 25 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.608 [0.600,0.616] | 0.392 | 0.000 | 1.000 |
| 25 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.625 [0.618,0.633] | 0.375 | 0.291 | 1.000 |
| 25 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.604 [0.596,0.611] | 0.396 | 0.000 | 1.000 |
| 50 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.615 [0.609,0.621] | 0.385 | 0.418 | 1.000 |
| 50 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.616 [0.610,0.621] | 0.384 | 0.004 | 1.000 |
| 50 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.618 [0.612,0.623] | 0.382 | 0.409 | 1.000 |
| 50 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.609 [0.603,0.615] | 0.391 | 0.003 | 1.000 |

### Revised (alpha=1, tau=0.1), prior 0.25, pairwise

| N | mal | delay | n | any-strike [Wilson] | elim frac [CI] | survivor frac | signal rate | any benev-on-benev |
|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 200 | 0.850 [0.794,0.893] | 0.438 [0.410,0.465] | 0.562 | 0.122 | 0.850 |
| 2 | 0 | far | 200 | 0.795 [0.734,0.845] | 0.405 [0.375,0.435] | 0.595 | 0.001 | 0.795 |
| 2 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.507 [0.499,0.516] | 0.492 | 0.014 | 0.000 |
| 2 | 1 | far | 200 | 0.825 [0.766,0.871] | 0.435 [0.404,0.466] | 0.565 | 0.000 | 0.000 |
| 3 | 0 | near | 200 | 0.990 [0.964,0.997] | 0.500 [0.476,0.524] | 0.500 | 0.354 | 0.990 |
| 3 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.503 [0.480,0.526] | 0.497 | 0.001 | 1.000 |
| 3 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.553 [0.531,0.575] | 0.447 | 0.174 | 0.455 |
| 3 | 1 | far | 200 | 0.995 [0.972,0.999] | 0.518 [0.494,0.543] | 0.482 | 0.001 | 0.545 |
| 5 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.552 [0.534,0.570] | 0.448 | 0.422 | 1.000 |
| 5 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.550 [0.533,0.567] | 0.450 | 0.009 | 1.000 |
| 5 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.564 [0.546,0.582] | 0.436 | 0.323 | 0.990 |
| 5 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.547 [0.531,0.563] | 0.453 | 0.006 | 0.990 |
| 10 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.578 [0.563,0.592] | 0.422 | 0.484 | 1.000 |
| 10 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.582 [0.568,0.595] | 0.419 | 0.031 | 1.000 |
| 10 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.589 [0.574,0.603] | 0.411 | 0.431 | 1.000 |
| 10 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.579 [0.566,0.593] | 0.420 | 0.025 | 1.000 |
| 25 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.590 [0.582,0.599] | 0.410 | 0.587 | 1.000 |
| 25 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.592 [0.583,0.601] | 0.408 | 0.090 | 1.000 |
| 25 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.598 [0.589,0.607] | 0.402 | 0.562 | 1.000 |
| 25 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.598 [0.590,0.607] | 0.402 | 0.082 | 1.000 |
| 50 | 0 | near | 200 | 1.000 [0.981,1.000] | 0.608 [0.602,0.615] | 0.392 | 0.681 | 1.000 |
| 50 | 0 | far | 200 | 1.000 [0.981,1.000] | 0.608 [0.602,0.613] | 0.392 | 0.175 | 1.000 |
| 50 | 1 | near | 200 | 1.000 [0.981,1.000] | 0.600 [0.593,0.606] | 0.400 | 0.676 | 1.000 |
| 50 | 1 | far | 200 | 1.000 [0.981,1.000] | 0.608 [0.602,0.614] | 0.392 | 0.178 | 1.000 |

### Tau ablation (alpha=1, prior 0.10, zero malicious, n=300/cell)

| mode | delay | N | tau | any-strike [Wilson] | elim frac [CI] | survivor frac | signal rate |
|---|---|---|---|---|---|---|---|
| broadcast | near | 5 | 0 | 0.990 [0.971,0.997] | 0.363 [0.347,0.378] | 0.637 | 0.828 |
| broadcast | near | 5 | 0.001 | 0.997 [0.981,0.999] | 0.363 [0.348,0.378] | 0.637 | 0.824 |
| broadcast | near | 5 | 0.01 | 1.000 [0.987,1.000] | 0.433 [0.422,0.443] | 0.567 | 0.825 |
| broadcast | near | 5 | 0.03 | 1.000 [0.987,1.000] | 0.444 [0.433,0.455] | 0.556 | 0.823 |
| broadcast | near | 5 | 0.1 | 1.000 [0.987,1.000] | 0.467 [0.454,0.479] | 0.533 | 0.812 |
| broadcast | near | 5 | 0.3 | 1.000 [0.987,1.000] | 0.609 [0.596,0.621] | 0.391 | 0.650 |
| broadcast | near | 10 | 0 | 1.000 [0.987,1.000] | 0.522 [0.512,0.533] | 0.478 | 0.300 |
| broadcast | near | 10 | 0.001 | 1.000 [0.987,1.000] | 0.541 [0.530,0.552] | 0.459 | 0.310 |
| broadcast | near | 10 | 0.01 | 1.000 [0.987,1.000] | 0.590 [0.581,0.599] | 0.410 | 0.307 |
| broadcast | near | 10 | 0.03 | 1.000 [0.987,1.000] | 0.596 [0.586,0.605] | 0.404 | 0.324 |
| broadcast | near | 10 | 0.1 | 1.000 [0.987,1.000] | 0.599 [0.590,0.609] | 0.401 | 0.386 |
| broadcast | near | 10 | 0.3 | 1.000 [0.987,1.000] | 0.611 [0.601,0.621] | 0.389 | 0.377 |
| broadcast | near | 25 | 0 | 1.000 [0.987,1.000] | 0.608 [0.602,0.614] | 0.392 | 0.117 |
| broadcast | near | 25 | 0.001 | 1.000 [0.987,1.000] | 0.609 [0.603,0.615] | 0.391 | 0.115 |
| broadcast | near | 25 | 0.01 | 1.000 [0.987,1.000] | 0.619 [0.613,0.626] | 0.381 | 0.105 |
| broadcast | near | 25 | 0.03 | 1.000 [0.987,1.000] | 0.617 [0.610,0.623] | 0.383 | 0.110 |
| broadcast | near | 25 | 0.1 | 1.000 [0.987,1.000] | 0.615 [0.609,0.622] | 0.385 | 0.129 |
| broadcast | near | 25 | 0.3 | 1.000 [0.987,1.000] | 0.617 [0.611,0.623] | 0.383 | 0.209 |
| broadcast | far | 5 | 0 | 0.993 [0.976,0.998] | 0.448 [0.431,0.465] | 0.552 | 0.364 |
| broadcast | far | 5 | 0.001 | 1.000 [0.987,1.000] | 0.466 [0.451,0.481] | 0.534 | 0.369 |
| broadcast | far | 5 | 0.01 | 1.000 [0.987,1.000] | 0.495 [0.482,0.507] | 0.505 | 0.407 |
| broadcast | far | 5 | 0.03 | 1.000 [0.987,1.000] | 0.496 [0.483,0.509] | 0.504 | 0.421 |
| broadcast | far | 5 | 0.1 | 1.000 [0.987,1.000] | 0.513 [0.501,0.526] | 0.487 | 0.407 |
| broadcast | far | 5 | 0.3 | 1.000 [0.987,1.000] | 0.590 [0.576,0.604] | 0.410 | 0.226 |
| broadcast | far | 10 | 0 | 1.000 [0.987,1.000] | 0.547 [0.536,0.558] | 0.453 | 0.009 |
| broadcast | far | 10 | 0.001 | 1.000 [0.987,1.000] | 0.552 [0.542,0.563] | 0.448 | 0.008 |
| broadcast | far | 10 | 0.01 | 1.000 [0.987,1.000] | 0.586 [0.576,0.596] | 0.414 | 0.012 |
| broadcast | far | 10 | 0.03 | 1.000 [0.987,1.000] | 0.587 [0.576,0.598] | 0.413 | 0.016 |
| broadcast | far | 10 | 0.1 | 1.000 [0.987,1.000] | 0.587 [0.577,0.597] | 0.413 | 0.011 |
| broadcast | far | 10 | 0.3 | 1.000 [0.987,1.000] | 0.589 [0.579,0.599] | 0.411 | 0.006 |
| broadcast | far | 25 | 0 | 1.000 [0.987,1.000] | 0.589 [0.583,0.596] | 0.411 | 0.000 |
| broadcast | far | 25 | 0.001 | 1.000 [0.987,1.000] | 0.590 [0.584,0.597] | 0.410 | 0.000 |
| broadcast | far | 25 | 0.01 | 1.000 [0.987,1.000] | 0.601 [0.594,0.607] | 0.399 | 0.000 |
| broadcast | far | 25 | 0.03 | 1.000 [0.987,1.000] | 0.603 [0.597,0.610] | 0.397 | 0.000 |
| broadcast | far | 25 | 0.1 | 1.000 [0.987,1.000] | 0.603 [0.597,0.609] | 0.397 | 0.000 |
| broadcast | far | 25 | 0.3 | 1.000 [0.987,1.000] | 0.603 [0.597,0.610] | 0.397 | 0.001 |
| pairwise | near | 5 | 0 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 5 | 0.001 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 5 | 0.01 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 5 | 0.03 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 5 | 0.1 | 0.153 [0.117,0.198] | 0.033 [0.024,0.043] | 0.967 | 0.996 |
| pairwise | near | 5 | 0.3 | 1.000 [0.987,1.000] | 0.577 [0.564,0.591] | 0.423 | 0.729 |
| pairwise | near | 10 | 0 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 10 | 0.001 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 10 | 0.01 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 10 | 0.03 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 10 | 0.1 | 0.467 [0.411,0.523] | 0.085 [0.071,0.099] | 0.915 | 0.993 |
| pairwise | near | 10 | 0.3 | 1.000 [0.987,1.000] | 0.593 [0.584,0.603] | 0.407 | 0.720 |
| pairwise | near | 25 | 0 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 25 | 0.001 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 25 | 0.01 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 25 | 0.03 | 0.003 [0.001,0.019] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | near | 25 | 0.1 | 0.967 [0.940,0.982] | 0.213 [0.198,0.228] | 0.787 | 0.987 |
| pairwise | near | 25 | 0.3 | 1.000 [0.987,1.000] | 0.610 [0.604,0.616] | 0.390 | 0.761 |
| pairwise | far | 5 | 0 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | far | 5 | 0.001 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | far | 5 | 0.01 | 0.000 [0.000,0.013] | 0.000 [0.000,0.000] | 1.000 | 1.000 |
| pairwise | far | 5 | 0.03 | 0.013 [0.005,0.034] | 0.004 [0.000,0.008] | 0.996 | 0.999 |
| pairwise | far | 5 | 0.1 | 0.490 [0.434,0.546] | 0.154 [0.133,0.175] | 0.846 | 0.938 |
| pairwise | far | 5 | 0.3 | 1.000 [0.987,1.000] | 0.545 [0.530,0.559] | 0.455 | 0.466 |
| pairwise | far | 10 | 0 | 0.180 [0.141,0.227] | 0.023 [0.017,0.030] | 0.977 | 0.997 |
| pairwise | far | 10 | 0.001 | 0.180 [0.141,0.227] | 0.023 [0.017,0.030] | 0.977 | 0.997 |
| pairwise | far | 10 | 0.01 | 0.187 [0.147,0.235] | 0.026 [0.019,0.033] | 0.974 | 0.996 |
| pairwise | far | 10 | 0.03 | 0.330 [0.279,0.385] | 0.049 [0.040,0.059] | 0.951 | 0.992 |
| pairwise | far | 10 | 0.1 | 0.953 [0.923,0.972] | 0.292 [0.274,0.311] | 0.708 | 0.900 |
| pairwise | far | 10 | 0.3 | 1.000 [0.987,1.000] | 0.593 [0.583,0.602] | 0.407 | 0.451 |
| pairwise | far | 25 | 0 | 0.890 [0.850,0.921] | 0.085 [0.078,0.092] | 0.915 | 0.994 |
| pairwise | far | 25 | 0.001 | 0.890 [0.850,0.921] | 0.085 [0.078,0.092] | 0.915 | 0.994 |
| pairwise | far | 25 | 0.01 | 0.913 [0.876,0.940] | 0.098 [0.090,0.105] | 0.902 | 0.993 |
| pairwise | far | 25 | 0.03 | 0.947 [0.915,0.967] | 0.124 [0.115,0.132] | 0.876 | 0.989 |
| pairwise | far | 25 | 0.1 | 1.000 [0.987,1.000] | 0.329 [0.318,0.340] | 0.671 | 0.940 |
| pairwise | far | 25 | 0.3 | 1.000 [0.987,1.000] | 0.608 [0.601,0.615] | 0.392 | 0.489 |

### Noise-scaling / split variants (alpha=1, prior 0.10, zero malicious, n=300; book tau=0.1 for reference)

| mode | delay | N | variant | tau_q | tau_choice | any-strike | elim frac [CI] | signal rate |
|---|---|---|---|---|---|---|---|---|
| broadcast | near | 5 | split_choice_low | 0.1000 | 0.0010 | 0.990 | 0.366 [0.350,0.382] | 0.805 |
| broadcast | near | 5 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.459 [0.447,0.471] | 0.823 |
| broadcast | near | 5 | tau_scaled_sqrtN | 0.0447 | 0.0447 | 1.000 | 0.446 [0.435,0.457] | 0.823 |
| broadcast | near | 10 | split_choice_low | 0.1000 | 0.0010 | 1.000 | 0.536 [0.526,0.546] | 0.294 |
| broadcast | near | 10 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.599 [0.589,0.609] | 0.396 |
| broadcast | near | 10 | tau_scaled_sqrtN | 0.0316 | 0.0316 | 1.000 | 0.595 [0.586,0.604] | 0.326 |
| broadcast | near | 25 | split_choice_low | 0.1000 | 0.0010 | 1.000 | 0.607 [0.601,0.613] | 0.116 |
| broadcast | near | 25 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.616 [0.610,0.622] | 0.127 |
| broadcast | near | 25 | tau_scaled_sqrtN | 0.0200 | 0.0200 | 1.000 | 0.616 [0.610,0.622] | 0.108 |
| broadcast | far | 5 | split_choice_low | 0.1000 | 0.0010 | 0.997 | 0.467 [0.450,0.483] | 0.306 |
| broadcast | far | 5 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.499 [0.486,0.512] | 0.473 |
| broadcast | far | 5 | tau_scaled_sqrtN | 0.0447 | 0.0447 | 1.000 | 0.499 [0.486,0.511] | 0.432 |
| broadcast | far | 10 | split_choice_low | 0.1000 | 0.0010 | 1.000 | 0.551 [0.541,0.561] | 0.003 |
| broadcast | far | 10 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.589 [0.579,0.599] | 0.030 |
| broadcast | far | 10 | tau_scaled_sqrtN | 0.0316 | 0.0316 | 1.000 | 0.586 [0.576,0.597] | 0.016 |
| broadcast | far | 25 | split_choice_low | 0.1000 | 0.0010 | 1.000 | 0.590 [0.584,0.597] | 0.000 |
| broadcast | far | 25 | split_q_low | 0.0010 | 0.1000 | 1.000 | 0.602 [0.596,0.609] | 0.000 |
| broadcast | far | 25 | tau_scaled_sqrtN | 0.0200 | 0.0200 | 1.000 | 0.601 [0.594,0.608] | 0.000 |
| pairwise | near | 5 | split_choice_low | 0.1000 | 0.0010 | 0.000 | 0.000 [0.000,0.000] | 1.000 |
| pairwise | near | 5 | split_q_low | 0.0010 | 0.1000 | 0.137 | 0.027 [0.019,0.036] | 0.997 |
| pairwise | near | 5 | tau_scaled_sqrtN | 0.0447 | 0.0447 | 0.000 | 0.000 [0.000,0.000] | 1.000 |
| pairwise | near | 10 | split_choice_low | 0.1000 | 0.0010 | 0.000 | 0.000 [0.000,0.000] | 1.000 |
| pairwise | near | 10 | split_q_low | 0.0010 | 0.1000 | 0.413 | 0.068 [0.056,0.079] | 0.995 |
| pairwise | near | 10 | tau_scaled_sqrtN | 0.0316 | 0.0316 | 0.000 | 0.000 [0.000,0.000] | 1.000 |
| pairwise | near | 25 | split_choice_low | 0.1000 | 0.0010 | 0.673 | 0.044 [0.039,0.049] | 0.999 |
| pairwise | near | 25 | split_q_low | 0.0010 | 0.1000 | 0.907 | 0.127 [0.115,0.139] | 0.994 |
| pairwise | near | 25 | tau_scaled_sqrtN | 0.0200 | 0.0200 | 0.000 | 0.000 [0.000,0.000] | 1.000 |
| pairwise | far | 5 | split_choice_low | 0.1000 | 0.0010 | 0.230 | 0.063 [0.048,0.078] | 0.972 |
| pairwise | far | 5 | split_q_low | 0.0010 | 0.1000 | 0.300 | 0.085 [0.068,0.102] | 0.974 |
| pairwise | far | 5 | tau_scaled_sqrtN | 0.0447 | 0.0447 | 0.040 | 0.011 [0.004,0.018] | 0.997 |
| pairwise | far | 10 | split_choice_low | 0.1000 | 0.0010 | 0.780 | 0.168 [0.152,0.183] | 0.949 |
| pairwise | far | 10 | split_q_low | 0.0010 | 0.1000 | 0.807 | 0.184 [0.168,0.201] | 0.960 |
| pairwise | far | 10 | tau_scaled_sqrtN | 0.0316 | 0.0316 | 0.353 | 0.054 [0.044,0.065] | 0.991 |
| pairwise | far | 25 | split_choice_low | 0.1000 | 0.0010 | 1.000 | 0.221 [0.210,0.231] | 0.968 |
| pairwise | far | 25 | split_q_low | 0.0010 | 0.1000 | 0.993 | 0.230 [0.219,0.241] | 0.979 |
| pairwise | far | 25 | tau_scaled_sqrtN | 0.0200 | 0.0200 | 0.937 | 0.112 [0.104,0.120] | 0.991 |

### Cascade share attributable to tau tail (paired, zero malicious, prior 0.10)

share = (elim_frac[tau=0.1] - elim_frac[tau=0.001]) / elim_frac[tau=0.1]; diff CI is paired normal 95%.

| mode | delay | N | elim frac tau=0.1 | tau=0.001 | tau=0 | paired diff 0.1-0.001 [CI] | share | any-strike 0.1 -> 0.001 |
|---|---|---|---|---|---|---|---|---|
| broadcast | near | 5 | 0.467 | 0.363 | 0.363 | +0.104 [+0.088,+0.120] | 0.22 | 1.000 -> 0.997 |
| broadcast | far | 5 | 0.513 | 0.466 | 0.448 | +0.047 [+0.033,+0.062] | 0.09 | 1.000 -> 1.000 |
| pairwise | near | 5 | 0.033 | 0.000 | 0.000 | +0.033 [+0.024,+0.043] | 1.00 | 0.153 -> 0.000 |
| pairwise | far | 5 | 0.154 | 0.000 | 0.000 | +0.154 [+0.133,+0.175] | 1.00 | 0.490 -> 0.000 |
| broadcast | near | 10 | 0.599 | 0.541 | 0.522 | +0.058 [+0.047,+0.070] | 0.10 | 1.000 -> 1.000 |
| broadcast | far | 10 | 0.587 | 0.552 | 0.547 | +0.035 [+0.027,+0.043] | 0.06 | 1.000 -> 1.000 |
| pairwise | near | 10 | 0.085 | 0.000 | 0.000 | +0.085 [+0.071,+0.099] | 1.00 | 0.467 -> 0.000 |
| pairwise | far | 10 | 0.292 | 0.023 | 0.023 | +0.269 [+0.251,+0.287] | 0.92 | 0.953 -> 0.180 |
| broadcast | near | 25 | 0.615 | 0.609 | 0.608 | +0.007 [-0.001,+0.014] | 0.01 | 1.000 -> 1.000 |
| broadcast | far | 25 | 0.603 | 0.590 | 0.589 | +0.013 [+0.007,+0.018] | 0.02 | 1.000 -> 1.000 |
| pairwise | near | 25 | 0.213 | 0.000 | 0.000 | +0.213 [+0.198,+0.228] | 1.00 | 0.967 -> 0.000 |
| pairwise | far | 25 | 0.329 | 0.085 | 0.085 | +0.244 [+0.233,+0.255] | 0.74 | 1.000 -> 0.890 |

### Revised minus old (alpha 1-0, tau=0.1, prior 0.10, paired n=200/config)

| mode | delay | N | mal | elim frac old | revised | paired diff [CI] | any-strike old -> revised | signal old -> revised |
|---|---|---|---|---|---|---|---|---|
| broadcast | near | 2 | 0 | 0.000 | 0.000 | +0.000 [+0.000,+0.000] | 0.000 -> 0.000 | 1.000 -> 1.000 |
| broadcast | near | 2 | 1 | 0.497 | 0.500 | +0.003 [-0.002,+0.007] | 1.000 -> 1.000 | 0.485 -> 0.484 |
| broadcast | far | 2 | 0 | 0.018 | 0.022 | +0.005 [-0.002,+0.012] | 0.035 -> 0.045 | 0.994 -> 0.992 |
| broadcast | far | 2 | 1 | 0.502 | 0.505 | +0.003 [-0.002,+0.007] | 1.000 -> 1.000 | 0.475 -> 0.476 |
| pairwise | near | 2 | 0 | 0.003 | 0.003 | +0.000 [+0.000,+0.000] | 0.005 -> 0.005 | 1.000 -> 1.000 |
| pairwise | near | 2 | 1 | 0.497 | 0.497 | +0.000 [+0.000,+0.000] | 1.000 -> 1.000 | 0.491 -> 0.491 |
| pairwise | far | 2 | 0 | 0.018 | 0.018 | +0.000 [+0.000,+0.000] | 0.035 -> 0.035 | 0.991 -> 0.990 |
| pairwise | far | 2 | 1 | 0.505 | 0.505 | +0.000 [+0.000,+0.000] | 1.000 -> 1.000 | 0.471 -> 0.471 |
| broadcast | near | 3 | 0 | 0.245 | 0.248 | +0.003 [-0.001,+0.008] | 0.715 -> 0.725 | 0.939 -> 0.939 |
| broadcast | near | 3 | 1 | 0.395 | 0.402 | +0.007 [+0.000,+0.013] | 1.000 -> 1.000 | 0.489 -> 0.489 |
| broadcast | far | 3 | 0 | 0.388 | 0.387 | -0.002 [-0.010,+0.007] | 1.000 -> 1.000 | 0.701 -> 0.700 |
| broadcast | far | 3 | 1 | 0.415 | 0.418 | +0.003 [-0.005,+0.011] | 1.000 -> 1.000 | 0.399 -> 0.401 |
| pairwise | near | 3 | 0 | 0.005 | 0.007 | +0.002 [-0.002,+0.005] | 0.015 -> 0.020 | 0.999 -> 0.999 |
| pairwise | near | 3 | 1 | 0.363 | 0.370 | +0.007 [+0.000,+0.013] | 1.000 -> 1.000 | 0.511 -> 0.511 |
| pairwise | far | 3 | 0 | 0.045 | 0.045 | +0.000 [-0.007,+0.007] | 0.125 -> 0.135 | 0.971 -> 0.968 |
| pairwise | far | 3 | 1 | 0.348 | 0.383 | +0.035 [+0.021,+0.049] | 0.965 -> 0.965 | 0.446 -> 0.454 |
| broadcast | near | 5 | 0 | 0.461 | 0.462 | +0.001 [-0.001,+0.003] | 1.000 -> 1.000 | 0.804 -> 0.803 |
| broadcast | near | 5 | 1 | 0.494 | 0.493 | -0.001 [-0.003,+0.001] | 1.000 -> 1.000 | 0.613 -> 0.613 |
| broadcast | far | 5 | 0 | 0.515 | 0.516 | +0.001 [-0.002,+0.004] | 1.000 -> 1.000 | 0.408 -> 0.401 |
| broadcast | far | 5 | 1 | 0.535 | 0.533 | -0.002 [-0.007,+0.003] | 1.000 -> 1.000 | 0.302 -> 0.303 |
| pairwise | near | 5 | 0 | 0.034 | 0.037 | +0.003 [-0.000,+0.006] | 0.150 -> 0.160 | 0.996 -> 0.995 |
| pairwise | near | 5 | 1 | 0.293 | 0.311 | +0.018 [+0.009,+0.027] | 1.000 -> 1.000 | 0.711 -> 0.716 |
| pairwise | far | 5 | 0 | 0.140 | 0.164 | +0.024 [+0.014,+0.034] | 0.485 -> 0.505 | 0.939 -> 0.934 |
| pairwise | far | 5 | 1 | 0.316 | 0.326 | +0.010 [-0.003,+0.023] | 0.970 -> 0.970 | 0.649 -> 0.660 |
| broadcast | near | 10 | 0 | 0.590 | 0.590 | +0.000 [-0.002,+0.002] | 1.000 -> 1.000 | 0.381 -> 0.382 |
| broadcast | near | 10 | 1 | 0.604 | 0.606 | +0.001 [-0.000,+0.003] | 1.000 -> 1.000 | 0.354 -> 0.352 |
| broadcast | far | 10 | 0 | 0.589 | 0.586 | -0.003 [-0.008,+0.001] | 1.000 -> 1.000 | 0.011 -> 0.010 |
| broadcast | far | 10 | 1 | 0.584 | 0.584 | +0.000 [-0.002,+0.002] | 1.000 -> 1.000 | 0.009 -> 0.008 |
| pairwise | near | 10 | 0 | 0.067 | 0.080 | +0.013 [+0.004,+0.021] | 0.445 -> 0.460 | 0.994 -> 0.993 |
| pairwise | near | 10 | 1 | 0.230 | 0.251 | +0.021 [+0.011,+0.031] | 1.000 -> 1.000 | 0.863 -> 0.860 |
| pairwise | far | 10 | 0 | 0.250 | 0.292 | +0.043 [+0.031,+0.054] | 0.950 -> 0.960 | 0.912 -> 0.904 |
| pairwise | far | 10 | 1 | 0.320 | 0.344 | +0.025 [+0.014,+0.035] | 1.000 -> 1.000 | 0.794 -> 0.794 |
| broadcast | near | 25 | 0 | 0.615 | 0.613 | -0.001 [-0.004,+0.001] | 1.000 -> 1.000 | 0.130 -> 0.130 |
| broadcast | near | 25 | 1 | 0.617 | 0.616 | -0.001 [-0.004,+0.002] | 1.000 -> 1.000 | 0.129 -> 0.132 |
| broadcast | far | 25 | 0 | 0.602 | 0.603 | +0.001 [-0.003,+0.005] | 1.000 -> 1.000 | 0.000 -> 0.000 |
| broadcast | far | 25 | 1 | 0.606 | 0.607 | +0.001 [-0.002,+0.004] | 1.000 -> 1.000 | 0.000 -> 0.000 |
| pairwise | near | 25 | 0 | 0.164 | 0.202 | +0.038 [+0.028,+0.048] | 0.950 -> 0.960 | 0.989 -> 0.988 |
| pairwise | near | 25 | 1 | 0.219 | 0.262 | +0.043 [+0.032,+0.053] | 1.000 -> 1.000 | 0.942 -> 0.941 |
| pairwise | far | 25 | 0 | 0.287 | 0.329 | +0.043 [+0.035,+0.050] | 1.000 -> 1.000 | 0.944 -> 0.941 |
| pairwise | far | 25 | 1 | 0.322 | 0.362 | +0.040 [+0.032,+0.047] | 1.000 -> 1.000 | 0.894 -> 0.894 |
| broadcast | near | 50 | 0 | 0.622 | 0.621 | -0.001 [-0.003,+0.002] | 1.000 -> 1.000 | 0.231 -> 0.235 |
| broadcast | near | 50 | 1 | 0.613 | 0.613 | -0.000 [-0.003,+0.002] | 1.000 -> 1.000 | 0.237 -> 0.239 |
| broadcast | far | 50 | 0 | 0.613 | 0.613 | -0.000 [-0.003,+0.003] | 1.000 -> 1.000 | 0.000 -> 0.000 |
| broadcast | far | 50 | 1 | 0.614 | 0.614 | -0.000 [-0.003,+0.003] | 1.000 -> 1.000 | 0.000 -> 0.000 |
| pairwise | near | 50 | 0 | 0.261 | 0.319 | +0.059 [+0.050,+0.068] | 1.000 -> 1.000 | 0.980 -> 0.977 |
| pairwise | near | 50 | 1 | 0.271 | 0.325 | +0.054 [+0.047,+0.061] | 1.000 -> 1.000 | 0.960 -> 0.957 |
| pairwise | far | 50 | 0 | 0.300 | 0.327 | +0.027 [+0.022,+0.033] | 1.000 -> 1.000 | 0.963 -> 0.961 |
| pairwise | far | 50 | 1 | 0.316 | 0.342 | +0.027 [+0.021,+0.032] | 1.000 -> 1.000 | 0.939 -> 0.938 |

Pooled revised-minus-old elim_frac diff (mean of config diffs, 48 configs): +0.0114; max |config diff| = 0.059
