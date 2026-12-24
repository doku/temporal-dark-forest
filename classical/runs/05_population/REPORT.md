# Track 5/8 — Population N>2: book-faithful Dark Forest

## Design

Extension of `book_dark_forest.py` (core unmodified) in `population.py`;
sweep in `run_sweep.py`. **n = 200 episodes/cell**, seeds
`1500000 + cell*1000 + i` (disjoint blocks, `config.json`), horizon 60.
Proportions get Wilson 95% CIs; means get normal 95% CIs (summary.csv).

- **Geometry.** Civs on a ring, spacing near = 1 / far = 4.
  `dist_ij` = ring distance × spacing; signal/strike delay
  `delay_ij = max(1, round(dist_ij))`; passive detection hazard
  `h_ij = 0.06 / dist_ij` (core `detection_hazard` at unit distance,
  falling with distance). Broadcast reaches everyone, but far civs receive
  it after their own delay (far N=50: opposite side delay 100 > horizon,
  so effectively out of range).
- **Beliefs.** Pairwise level-0/1 hierarchy only: `b_ij` = i's P(j
  malicious), `m_ij` = i's estimate of j's P(i malicious); deeper levels
  fixed at the prior. Depth-1 reasoning:
  `q_ij = strike_prob(1, [b_ij, m_ij, prior], ctx_ij, cfg_ij)`.
  Silence: `odds_update(b_ij, 1.05)` per round once i knows j exists and no
  signal from j arrives that round; `m_ij` likewise once i believes j
  knows i exists (signal arrival to j, or exposure belief ≥ 0.5) and i is
  silent toward j. Cheap-talk signals (`signal_lik_h = signal_lik_b`, book
  preset): receipt reveals sender coordinates/existence
  (`p_detect_signal = 1`) and resets that round's silence, but
  `posterior(b, .85, .85) = b` — no reassurance.
- **Decisions.** Benevolent Hide/Signal/Strike by quantal response
  (tau = 0.1) over aggregate EUs: `action_eus` evaluated at
  `p_exp = 1, q_hide = p_die_hide/lethality, q_signal = p_die_after/lethality`,
  where `p_die_hide = 1 − Π_j(1 − p_exp_ij q_ij leth)` over alive j and
  `p_die_after` replaces `p_exp_ij` by 1 for signal recipients (all alive
  civs for broadcast; one directed target for pairwise, no third-party
  exposure). `b_agg` = mean recipient b, delay = mean recipient delay.
  Strike target = known-coords civ with highest pairwise EU gain
  (`EU_strike − EU_hide`); aggregate strike EU = aggregate hide EU + that
  gain, so residual threats from third parties stay in the baseline.
  Malicious civs strike the nearest known-coords civ when their weapon is
  ready and never signal. One-shot weapon (`strike_cooldown = ∞`, core
  default) except sensitivity S2.
- **Observed eliminations.** Civs who knew the victim existed learn of a
  strike after victim→observer delay, attacker identity unknown; their
  `b` toward every other alive civ is odds-multiplied by `obs_lr = 3`
  (S3 sets it to 1). A survived strike reveals the attacker to the victim
  (`b = 0.999`, coords known), as in the core.
- **Sweeps.** A (headline): N ∈ {2,3,5,10,25,50} × exactly {0,1} malicious
  × {near,far} × {broadcast,pairwise}, prior 0.10 (agents do not know the
  count). B: N × malicious fraction {0,0.05,0.1,0.25} (iid Bernoulli,
  calibrated prior = fraction) × {near,far}, broadcast only.
  Sensitivities: S1 prior 0.25 (book preset), S2 cooldown 5, S3 obs_lr 1,
  S4 resource_gain 0.
- **Implementation note.** Pairwise q/gain matrices and aggregate EUs use a
  vectorised algebraic replica of `strike_prob(depth=1)` / `action_eus` /
  `choice_probs`; `validate_replica()` checks it against the primitives on
  a grid (max abs diff ~1e-15, in config.json). Scalar belief events call
  `posterior` / `odds_update` directly.

### Simplifications vs the 2-agent core (explicit)

1. Depth-1 reasoning and level-0/1 beliefs only (core default k=2);
   deeper hierarchy levels pinned at the prior, not updated.
2. Tech fixed equal (lethality 0.95), no technological explosion
   (`p_boom` off) — isolates the population effect.
3. Verified peace state not tracked pairwise; the verification premium
   inside `action_eus` is retained, so signal incentive is as in the core,
   but no peace payoff stream is accumulated (outcomes are strikes,
   eliminations, survivors, signalling/hiding rates).
4. No automatic retaliation roll on a survived strike
   (`retaliation_certainty` still enters strike EU via the primitive);
   the victim retaliates only through its normal decision.
5. Aggregate-EU approximation above: third-party threats enter through
   `p_die_hide`/`p_die_after` and the strike-gain baseline, not through a
   full N-agent game tree; strike gain is the pairwise gain vs the target.
6. `m_ij` silence clock starts on signal arrival or exposure belief ≥ 0.5
   (core: meta-levels update symmetrically every round).
7. Observed-elimination updating (`obs_lr`) is new population machinery
   with no 2-agent analogue; S3 ablates it.
8. Malicious target = nearest known (core has one possible target);
   malicious deception signals off (`malicious_signal_prob = 0`).
9. Ring geometry with uniform spacing; no clustering, movement, or
   expansion; detection hazard 0.06/dist and delay = round(dist) are
   chosen, not derived.

## Results


### A headline (prior 0.10), broadcast signalling

| N | mal | delay | any-strike [Wilson] | elim. mean | survivor frac | signal rate | hide rate | any benev-on-benev | first-strike median* |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 0.00 [0.00,0.02] | 0.00 | 1.00 | 0.999 | 0.001 | 0.00 [0.00,0.02] | -1 |
| 2 | 0 | far | 0.04 [0.02,0.07] | 0.04 | 0.98 | 0.989 | 0.008 | 0.04 [0.02,0.07] | 2 |
| 2 | 1 | near | 1.00 [0.98,1.00] | 1.00 | 0.50 | 0.490 | 0.249 | 0.00 [0.00,0.02] | 1.0 |
| 2 | 1 | far | 1.00 [0.98,1.00] | 1.00 | 0.50 | 0.481 | 0.456 | 0.00 [0.00,0.02] | 4.0 |
| 3 | 0 | near | 0.76 [0.70,0.81] | 0.77 | 0.74 | 0.937 | 0.046 | 0.76 [0.70,0.81] | 1.0 |
| 3 | 0 | far | 0.98 [0.96,0.99] | 1.17 | 0.61 | 0.698 | 0.280 | 0.98 [0.96,0.99] | 7 |
| 3 | 1 | near | 1.00 [0.98,1.00] | 1.24 | 0.59 | 0.491 | 0.467 | 0.28 [0.23,0.35] | 1.0 |
| 3 | 1 | far | 1.00 [0.98,1.00] | 1.29 | 0.57 | 0.397 | 0.576 | 0.54 [0.47,0.61] | 6.5 |
| 5 | 0 | near | 1.00 [0.98,1.00] | 2.31 | 0.54 | 0.836 | 0.148 | 1.00 [0.98,1.00] | 1.0 |
| 5 | 0 | far | 1.00 [0.98,1.00] | 2.60 | 0.48 | 0.392 | 0.590 | 1.00 [0.98,1.00] | 4.0 |
| 5 | 1 | near | 1.00 [0.98,1.00] | 2.52 | 0.50 | 0.602 | 0.377 | 0.96 [0.92,0.98] | 1.0 |
| 5 | 1 | far | 1.00 [0.98,1.00] | 2.60 | 0.48 | 0.304 | 0.678 | 0.98 [0.96,0.99] | 4.0 |
| 10 | 0 | near | 1.00 [0.98,1.00] | 6.01 | 0.40 | 0.387 | 0.586 | 1.00 [0.98,1.00] | 0.0 |
| 10 | 0 | far | 1.00 [0.98,1.00] | 5.89 | 0.41 | 0.014 | 0.965 | 1.00 [0.98,1.00] | 1.0 |
| 10 | 1 | near | 1.00 [0.98,1.00] | 6.11 | 0.39 | 0.344 | 0.628 | 1.00 [0.98,1.00] | 0.0 |
| 10 | 1 | far | 1.00 [0.98,1.00] | 5.71 | 0.43 | 0.007 | 0.974 | 1.00 [0.98,1.00] | 1.0 |
| 25 | 0 | near | 1.00 [0.98,1.00] | 15.61 | 0.38 | 0.128 | 0.842 | 1.00 [0.98,1.00] | 0.0 |
| 25 | 0 | far | 1.00 [0.98,1.00] | 15.08 | 0.40 | 0.000 | 0.978 | 1.00 [0.98,1.00] | 0.0 |
| 25 | 1 | near | 1.00 [0.98,1.00] | 15.30 | 0.39 | 0.133 | 0.837 | 1.00 [0.98,1.00] | 0.0 |
| 25 | 1 | far | 1.00 [0.98,1.00] | 15.10 | 0.40 | 0.000 | 0.978 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 0 | near | 1.00 [0.98,1.00] | 30.50 | 0.39 | 0.245 | 0.725 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 0 | far | 1.00 [0.98,1.00] | 30.95 | 0.38 | 0.000 | 0.978 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 1 | near | 1.00 [0.98,1.00] | 30.68 | 0.39 | 0.235 | 0.734 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 1 | far | 1.00 [0.98,1.00] | 30.59 | 0.39 | 0.000 | 0.978 | 1.00 [0.98,1.00] | 0.0 |

### A headline (prior 0.10), pairwise signalling

| N | mal | delay | any-strike [Wilson] | elim. mean | survivor frac | signal rate | hide rate | any benev-on-benev | first-strike median* |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0 | near | 0.00 [0.00,0.02] | 0.00 | 1.00 | 1.000 | 0.000 | 0.00 [0.00,0.02] | -1 |
| 2 | 0 | far | 0.04 [0.02,0.08] | 0.04 | 0.98 | 0.991 | 0.005 | 0.04 [0.02,0.08] | 2 |
| 2 | 1 | near | 1.00 [0.98,1.00] | 1.00 | 0.50 | 0.489 | 0.256 | 0.00 [0.00,0.02] | 1.0 |
| 2 | 1 | far | 1.00 [0.98,1.00] | 1.01 | 0.49 | 0.473 | 0.462 | 0.00 [0.00,0.02] | 4.0 |
| 3 | 0 | near | 0.04 [0.02,0.08] | 0.04 | 0.99 | 0.999 | 0.001 | 0.04 [0.02,0.08] | 51.0 |
| 3 | 0 | far | 0.14 [0.10,0.19] | 0.18 | 0.94 | 0.967 | 0.031 | 0.14 [0.10,0.19] | 3.0 |
| 3 | 1 | near | 1.00 [0.98,1.00] | 1.10 | 0.63 | 0.510 | 0.480 | 0.03 [0.01,0.06] | 1.0 |
| 3 | 1 | far | 0.94 [0.90,0.97] | 1.01 | 0.66 | 0.437 | 0.552 | 0.07 [0.05,0.12] | 4 |
| 5 | 0 | near | 0.14 [0.10,0.20] | 0.20 | 0.96 | 0.994 | 0.006 | 0.14 [0.10,0.20] | 51 |
| 5 | 0 | far | 0.47 [0.40,0.54] | 0.66 | 0.87 | 0.941 | 0.056 | 0.47 [0.40,0.54] | 3.0 |
| 5 | 1 | near | 1.00 [0.98,1.00] | 1.45 | 0.71 | 0.707 | 0.286 | 0.31 [0.25,0.38] | 1.0 |
| 5 | 1 | far | 0.97 [0.94,0.99] | 1.56 | 0.69 | 0.678 | 0.315 | 0.45 [0.38,0.52] | 4 |
| 10 | 0 | near | 0.43 [0.37,0.50] | 0.74 | 0.93 | 0.994 | 0.005 | 0.43 [0.37,0.50] | 48 |
| 10 | 0 | far | 0.91 [0.86,0.94] | 2.29 | 0.77 | 0.925 | 0.070 | 0.91 [0.86,0.94] | 2.0 |
| 10 | 1 | near | 1.00 [0.98,1.00] | 2.08 | 0.79 | 0.865 | 0.131 | 0.60 [0.54,0.67] | 1.0 |
| 10 | 1 | far | 1.00 [0.98,1.00] | 3.31 | 0.67 | 0.773 | 0.219 | 0.93 [0.88,0.95] | 2.0 |
| 25 | 0 | near | 0.94 [0.89,0.96] | 4.07 | 0.84 | 0.990 | 0.007 | 0.94 [0.89,0.96] | 0 |
| 25 | 0 | far | 1.00 [0.98,1.00] | 7.07 | 0.72 | 0.944 | 0.050 | 1.00 [0.98,1.00] | 0.0 |
| 25 | 1 | near | 1.00 [0.98,1.00] | 5.54 | 0.78 | 0.942 | 0.053 | 0.97 [0.94,0.99] | 0.0 |
| 25 | 1 | far | 1.00 [0.98,1.00] | 8.20 | 0.67 | 0.889 | 0.104 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 0 | near | 1.00 [0.98,1.00] | 12.98 | 0.74 | 0.981 | 0.014 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 0 | far | 1.00 [0.98,1.00] | 15.28 | 0.69 | 0.962 | 0.031 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 1 | near | 1.00 [0.98,1.00] | 14.58 | 0.71 | 0.958 | 0.036 | 1.00 [0.98,1.00] | 0.0 |
| 50 | 1 | far | 1.00 [0.98,1.00] | 15.34 | 0.69 | 0.939 | 0.054 | 1.00 [0.98,1.00] | 0.0 |

*Median over episodes with a strike; −1 = no strikes. Signal/hide rates are per alive agent-round.


### B malicious fraction (broadcast, calibrated prior = fraction)

| N | frac | delay | mean mal. count | any-strike [Wilson] | elim. mean | survivor frac | signal rate | hide rate | any benev-on-benev |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0.0 | near | 0.00 | 0.01 [0.00,0.04] | 0.01 | 0.99 | 1.000 | 0.000 | 0.01 |
| 2 | 0.0 | far | 0.00 | 0.00 [0.00,0.02] | 0.00 | 1.00 | 1.000 | 0.000 | 0.00 |
| 2 | 0.05 | near | 0.07 | 0.07 [0.04,0.11] | 0.07 | 0.96 | 0.964 | 0.019 | 0.01 |
| 2 | 0.05 | far | 0.12 | 0.12 [0.08,0.17] | 0.12 | 0.94 | 0.941 | 0.052 | 0.01 |
| 2 | 0.1 | near | 0.17 | 0.18 [0.13,0.24] | 0.18 | 0.91 | 0.903 | 0.048 | 0.01 |
| 2 | 0.1 | far | 0.25 | 0.26 [0.20,0.32] | 0.26 | 0.87 | 0.860 | 0.123 | 0.02 |
| 2 | 0.25 | near | 0.51 | 0.91 [0.86,0.94] | 0.92 | 0.54 | 0.087 | 0.803 | 0.46 |
| 2 | 0.25 | far | 0.51 | 0.85 [0.80,0.90] | 0.91 | 0.55 | 0.001 | 0.969 | 0.46 |
| 3 | 0.0 | near | 0.00 | 0.00 [0.00,0.02] | 0.00 | 1.00 | 1.000 | 0.000 | 0.00 |
| 3 | 0.0 | far | 0.00 | 0.00 [0.00,0.02] | 0.00 | 1.00 | 1.000 | 0.000 | 0.00 |
| 3 | 0.05 | near | 0.18 | 0.17 [0.12,0.23] | 0.17 | 0.94 | 0.910 | 0.088 | 0.01 |
| 3 | 0.05 | far | 0.16 | 0.17 [0.13,0.23] | 0.16 | 0.95 | 0.926 | 0.073 | 0.03 |
| 3 | 0.1 | near | 0.33 | 0.81 [0.75,0.86] | 0.87 | 0.71 | 0.802 | 0.176 | 0.61 |
| 3 | 0.1 | far | 0.26 | 0.99 [0.96,1.00] | 1.20 | 0.60 | 0.606 | 0.370 | 0.82 |
| 3 | 0.25 | near | 0.66 | 1.00 [0.98,1.00] | 1.50 | 0.50 | 0.311 | 0.631 | 0.64 |
| 3 | 0.25 | far | 0.69 | 1.00 [0.98,1.00] | 1.51 | 0.50 | 0.001 | 0.978 | 0.64 |
| 5 | 0.0 | near | 0.00 | 0.00 [0.00,0.02] | 0.00 | 1.00 | 1.000 | 0.000 | 0.00 |
| 5 | 0.0 | far | 0.00 | 0.01 [0.00,0.03] | 0.01 | 1.00 | 1.000 | 0.000 | 0.01 |
| 5 | 0.05 | near | 0.27 | 0.79 [0.72,0.84] | 1.08 | 0.78 | 0.904 | 0.090 | 0.69 |
| 5 | 0.05 | far | 0.34 | 1.00 [0.98,1.00] | 1.93 | 0.61 | 0.768 | 0.217 | 0.96 |
| 5 | 0.1 | near | 0.43 | 1.00 [0.98,1.00] | 2.42 | 0.52 | 0.719 | 0.262 | 0.97 |
| 5 | 0.1 | far | 0.53 | 1.00 [0.98,1.00] | 2.60 | 0.48 | 0.363 | 0.620 | 0.96 |
| 5 | 0.25 | near | 1.16 | 1.00 [0.98,1.00] | 3.02 | 0.40 | 0.219 | 0.751 | 0.90 |
| 5 | 0.25 | far | 1.18 | 1.00 [0.98,1.00] | 2.75 | 0.45 | 0.000 | 0.982 | 0.82 |
| 10 | 0.0 | near | 0.00 | 0.01 [0.00,0.04] | 0.01 | 1.00 | 1.000 | 0.000 | 0.01 |
| 10 | 0.0 | far | 0.00 | 0.05 [0.03,0.09] | 0.04 | 1.00 | 1.000 | 0.000 | 0.05 |
| 10 | 0.05 | near | 0.56 | 1.00 [0.98,1.00] | 5.55 | 0.44 | 0.652 | 0.325 | 1.00 |
| 10 | 0.05 | far | 0.58 | 1.00 [0.98,1.00] | 5.72 | 0.43 | 0.224 | 0.756 | 1.00 |
| 10 | 0.1 | near | 0.99 | 1.00 [0.98,1.00] | 5.89 | 0.41 | 0.342 | 0.632 | 0.99 |
| 10 | 0.1 | far | 0.97 | 1.00 [0.98,1.00] | 5.91 | 0.41 | 0.012 | 0.967 | 1.00 |
| 10 | 0.25 | near | 2.38 | 1.00 [0.98,1.00] | 6.21 | 0.38 | 0.091 | 0.881 | 0.98 |
| 10 | 0.25 | far | 2.68 | 1.00 [0.98,1.00] | 5.96 | 0.40 | 0.000 | 0.979 | 0.98 |
| 25 | 0.0 | near | 0.00 | 0.04 [0.02,0.08] | 0.04 | 1.00 | 1.000 | 0.000 | 0.04 |
| 25 | 0.0 | far | 0.00 | 1.00 [0.98,1.00] | 9.57 | 0.62 | 0.975 | 0.016 | 1.00 |
| 25 | 0.05 | near | 1.36 | 1.00 [0.98,1.00] | 15.39 | 0.38 | 0.106 | 0.864 | 1.00 |
| 25 | 0.05 | far | 1.16 | 1.00 [0.98,1.00] | 15.17 | 0.39 | 0.000 | 0.978 | 1.00 |
| 25 | 0.1 | near | 2.62 | 1.00 [0.98,1.00] | 15.35 | 0.39 | 0.121 | 0.849 | 1.00 |
| 25 | 0.1 | far | 2.58 | 1.00 [0.98,1.00] | 15.20 | 0.39 | 0.000 | 0.978 | 1.00 |
| 25 | 0.25 | near | 6.68 | 1.00 [0.98,1.00] | 15.55 | 0.38 | 0.224 | 0.746 | 1.00 |
| 25 | 0.25 | far | 5.89 | 1.00 [0.98,1.00] | 15.13 | 0.39 | 0.000 | 0.978 | 1.00 |
| 50 | 0.0 | near | 0.00 | 0.33 [0.27,0.40] | 0.36 | 0.99 | 1.000 | 0.000 | 0.33 |
| 50 | 0.0 | far | 0.00 | 1.00 [0.98,1.00] | 30.81 | 0.38 | 0.000 | 0.978 | 1.00 |
| 50 | 0.05 | near | 2.40 | 1.00 [0.98,1.00] | 30.86 | 0.38 | 0.158 | 0.812 | 1.00 |
| 50 | 0.05 | far | 2.71 | 1.00 [0.98,1.00] | 30.60 | 0.39 | 0.000 | 0.978 | 1.00 |
| 50 | 0.1 | near | 5.28 | 1.00 [0.98,1.00] | 30.86 | 0.38 | 0.215 | 0.755 | 1.00 |
| 50 | 0.1 | far | 4.88 | 1.00 [0.98,1.00] | 30.71 | 0.39 | 0.000 | 0.978 | 1.00 |
| 50 | 0.25 | near | 12.72 | 1.00 [0.98,1.00] | 30.80 | 0.38 | 0.310 | 0.660 | 1.00 |
| 50 | 0.25 | far | 12.56 | 1.00 [0.98,1.00] | 30.50 | 0.39 | 0.002 | 0.976 | 1.00 |

### Sensitivities (broadcast)

| sweep | N | mal | delay | any-strike | elim. mean | survivor frac | signal rate | hide rate | elim. by benev. | elim. by mal. |
|---|---|---|---|---|---|---|---|---|---|---|
| S1_prior025 | 2 | 0 | near | 0.85 | 0.84 | 0.58 | 0.122 | 0.758 | 0.84 | 0.00 |
| S1_prior025 | 2 | 1 | near | 1.00 | 1.02 | 0.49 | 0.014 | 0.850 | 0.39 | 0.64 |
| S1_prior025 | 10 | 0 | near | 1.00 | 6.12 | 0.39 | 0.124 | 0.849 | 6.12 | 0.00 |
| S1_prior025 | 10 | 1 | near | 1.00 | 6.17 | 0.38 | 0.116 | 0.857 | 5.47 | 0.69 |
| S1_prior025 | 50 | 0 | near | 1.00 | 30.89 | 0.38 | 0.409 | 0.561 | 30.89 | 0.00 |
| S1_prior025 | 50 | 1 | near | 1.00 | 30.60 | 0.39 | 0.410 | 0.560 | 29.88 | 0.72 |
| S2_cooldown5 | 10 | 1 | near | 1.00 | 8.62 | 0.14 | 0.230 | 0.685 | 7.24 | 1.38 |
| S2_cooldown5 | 10 | 1 | far | 1.00 | 8.23 | 0.18 | 0.035 | 0.911 | 7.28 | 0.95 |
| S2_cooldown5 | 25 | 1 | near | 1.00 | 23.75 | 0.05 | 0.031 | 0.854 | 22.45 | 1.31 |
| S2_cooldown5 | 25 | 1 | far | 1.00 | 22.25 | 0.11 | 0.001 | 0.918 | 20.96 | 1.28 |
| S2_cooldown5 | 50 | 1 | near | 1.00 | 48.20 | 0.04 | 0.001 | 0.866 | 46.69 | 1.51 |
| S2_cooldown5 | 50 | 1 | far | 1.00 | 46.38 | 0.07 | 0.000 | 0.897 | 45.09 | 1.29 |
| S3_obs_lr1 | 10 | 1 | near | 1.00 | 6.07 | 0.39 | 0.493 | 0.480 | 5.39 | 0.68 |
| S3_obs_lr1 | 10 | 1 | far | 1.00 | 5.86 | 0.41 | 0.015 | 0.965 | 5.23 | 0.62 |
| S3_obs_lr1 | 25 | 1 | near | 1.00 | 15.47 | 0.38 | 0.037 | 0.933 | 14.81 | 0.67 |
| S3_obs_lr1 | 25 | 1 | far | 1.00 | 15.32 | 0.39 | 0.000 | 0.978 | 14.68 | 0.65 |
| S3_obs_lr1 | 50 | 1 | near | 1.00 | 30.93 | 0.38 | 0.030 | 0.939 | 30.22 | 0.71 |
| S3_obs_lr1 | 50 | 1 | far | 1.00 | 30.70 | 0.39 | 0.000 | 0.978 | 30.09 | 0.61 |
| S4_resource_gain0 | 10 | 0 | near | 1.00 | 5.94 | 0.41 | 0.337 | 0.638 | 5.94 | 0.00 |
| S4_resource_gain0 | 10 | 1 | near | 1.00 | 5.96 | 0.40 | 0.328 | 0.647 | 5.29 | 0.67 |
| S4_resource_gain0 | 25 | 0 | near | 1.00 | 15.38 | 0.39 | 0.158 | 0.814 | 15.38 | 0.00 |
| S4_resource_gain0 | 25 | 1 | near | 1.00 | 15.43 | 0.38 | 0.143 | 0.828 | 14.65 | 0.78 |

## Verdicts

1. **Broadcast signalling dies with N; directed signalling does not.**
   Broadcast signal rate (per alive agent-round, 0 malicious, near) falls
   0.999 (N=2) → 0.39 (N=10) → 0.13 (N=25); far it collapses to 0.014 at
   N=10 and 0.000 at N=25/50, with any-signal rate 0.01–0.08 — nobody dares
   broadcast. Pairwise (directed, no third-party exposure) signal rate
   stays 0.94–1.00 at every N and delay. Mechanism: broadcast
   `p_die_after = 1 − Π(1 − q_ij·leth)` → 1 as recipients multiply, so
   signal EU collapses; a directed signal exposes you to one civ.
2. **Hiding is chosen but does not save you.** Far/broadcast hide rate is
   0.965–0.978 at N≥10 (a hiding equilibrium in the signalling dimension),
   yet any-strike is 1.00 and `no_signal_no_strike = 0` in every headline
   cell: passive detection (hazard 0.06/dist, many watchers) supplies
   targets and concealed preemption follows.
3. **Cascades need no malicious civ at all (broadcast).** With exactly 0
   malicious and prior 0.10, broadcast any-strike is 0.76 (N=3, near),
   0.98 (N=3, far), 1.00 at N≥5; eliminations reach ~62% of the population
   (survivor fraction 0.38–0.41 at N≥10, both delays). Pairwise signalling
   delays and shrinks this (0 malicious, near: any-strike 0.04/0.14/0.43/
   0.94/1.00 at N=3/5/10/25/50; survivor fraction 0.74 at N=50 vs 0.39
   broadcast) but does not prevent it at large N. Far pairwise is worse
   than near (N=10: any-strike 0.91 vs 0.43) — longer silence, discounted
   verification premium.
4. **One hostile among benevolent: yes, benevolent-on-benevolent cascades —
   but under broadcast they were already happening.** Broadcast N≥10:
   adding 1 malicious barely moves eliminations (N=25 near 15.61 → 15.30;
   of ~15 eliminations only ~0.7 are by the malicious civ, the rest
   benevolent-on-benevolent), and the first striker is usually benevolent
   (malicious-first 3–17% at N≥10). Under pairwise signalling the single
   hostile is clearly the trigger: N=5 near, any benev-on-benev
   0.14 → 0.31 and eliminations 0.20 → 1.45; N=10 near, 0.43 → 0.60 and
   0.74 → 2.08 (eliminations by benevolent 1.15 > by malicious 0.93);
   malicious-first 92% at N=10 near.
5. **Malicious fraction saturates fast (broadcast, calibrated prior).**
   Fraction 0.05 already gives any-strike 0.79–1.00 at N≥5; at N≥10,
   fractions 0.05/0.1/0.25 are indistinguishable (eliminations ≈5.5–6.2
   of 10, survivor fraction ≈0.4). Only at N≤3 is the response graded in
   the fraction. Time to first strike collapses with N (median round 0 at
   N≥25 in most headline cells — detection multiplicity), while far delay
   postpones it at small N (median 4–7 vs 1 at N=2–3).
6. **Ablations:** observed-elimination updating is *not* the cascade driver
   (S3 obs_lr=1: eliminations essentially unchanged, e.g. N=25 near
   15.47 vs 15.30); neither is resource greed (S4 resource_gain=0:
   15.38 vs 15.61 at N=25, 0 malicious). The driver is signal-EU collapse
   under broadcast exposure plus detection-supplied targets. Prior matters
   at small N (S1 prior 0.25: N=2, 0 malicious, any-strike 0.85 vs 0.00 at
   prior 0.10) but not at large N (same saturation).

## Limitations / artefacts to not over-read

- **Quantal-response multiplicity.** tau = 0.1 gives every agent-round a
  tail strike probability; with N×60 draws, any-strike → 1 at large N
  partly by multiplicity. Proof: sweep B fraction 0 with calibrated prior
  0 still cascades far at N=25/50 (any-strike 1.00, eliminations
  9.57/30.81) and any-strike 0.33 near at N=50, where deterministic best
  response would signal. A tau sweep (not run) is needed to separate
  equilibrium preemption from tail-draw ignition; the broadcast
  hide-vs-strike margin itself is positive for a concealed attacker, so
  broadcast cascades are not *only* this artefact.
- **One-shot saturation.** Survivor fraction ≈0.39 at large N is set by
  the core's one-shot weapon (each civ kills at most once, minus misses
  and strikes at already-dead targets). With cooldown 5 (S2) survivor
  fraction falls to 0.04–0.18. Read cascade *size* as weapon-constrained.
- Pairwise signalling is a best case (perfectly directed, zero
  interception/third-party exposure); broadcast is the opposite extreme
  (every recipient learns coordinates with probability 1). Reality is
  between, and the contrast is the point.
- Headline prior 0.10, obs_lr = 3, ring geometry, hazard 0.06/dist and
  delay = round(dist) are chosen parameters (S1/S3 vary two of them);
  depth-1 beliefs, no tech explosion, no verified-peace state, aggregate-EU
  approximation and other simplifications are listed in Design above.
- n = 200/cell: Wilson half-width up to ≈0.07; differences smaller than
  that (e.g. 0 vs 1 malicious under broadcast at large N) are not resolved
  beyond "no large effect".

## Files

`population.py` (simulator), `run_sweep.py` (118 cells × 200 = 23,600
episodes, checkpointed per cell), `episodes.csv`, `summary.csv` (Wilson CIs
for proportions, normal CIs for means), `config.json` (full cell list, seed
blocks, replica validation max diff ~1e-15).
