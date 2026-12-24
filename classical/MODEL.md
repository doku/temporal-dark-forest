# Book-Faithful Dark Forest — Model Design

Jason's order 2026-12-24: model Liu Cixin's chain of suspicion faithfully
and exhaust its corners. The shipped fixed model
(`../classical_dark_forest.py` at the repository root, mode='fixed') is the null
comparator: it has a one-step binary preemption switch, not a compounding
chain (verification summarised in the v4 paper, `../docs/temporal_dark_forest_paper_v4.tex`). This is a **new, labelled model**
(`book_dark_forest.py`); it does not replace the shipped model anywhere.

## Book axioms → mechanisms

| # | Axiom (Liu) | Mechanism here |
|---|---|---|
| 1 | Survival is the primary need | Elimination loss `elim_loss` L plus loss of the whole future payoff stream; stakes sweepable to existential |
| 2 | Civilizations grow/expand; total resources finite | Resource regimes (fixed-pie / abundant / growth), kill gain `resource_gain`, expansion growth forfeited while hiding (opportunity cost of hiding) |
| 3 | Chain of suspicion: benevolence unverifiable, recursive doubt | Probabilistic level-k belief hierarchy: beliefs[0]=P(other malicious), beliefs[1]=my estimate of other's P(I am malicious), beliefs[2]=…; smooth quantal-response preemption prediction so recursion can compound gradually; signals cheap talk by default (`signal_lik_h == signal_lik_b`), credibility parameterised |
| 4 | Technological explosion | Per-round boom hazard `p_boom`, tech-dependent strike lethality, asymmetric boom via tech state; **anticipated boom in EU** (revision 2026-12-24): `boom_anticipation` alpha prices P(other booms during delay/travel/waiting) into threat lethality and strike-later option value, plus own-boom option value of waiting; `boom_horizon`, `boom_defence_lag` parameterise timing. Alpha=0 reproduces pre-revision EU exactly; book preset alpha=1 |
| 5 | Light-speed limit on communication (and weapons) | Signals and strikes both travel `delay` rounds; silence during transit is (parameterised) evidence or not |
| 6 | Exposure is danger; hiding is the default | Signalling reveals coordinates on arrival (prob `p_detect_signal`); passive detection hazard; hiding yields lower payoff but no new exposure |
| 7 | No verified peace without mutual, sustained contact | Peace payoff only after mutual signals received + `verify_rounds` without a strike; `unverified_peace_bonus=0` by default (shipped model paid it unverified) |

## Decision model

Each round, a benevolent agent chooses Hide / Signal / Strike (Strike only
if it knows the other's coordinates) by quantal response:
P(action) ∝ exp(EU(action)/tau). tau→0 is deterministic best response
(shipped-model-like); tau>0 smooths.

EU is total remaining value (stationary approximation, horizon T, discount
gamma, annuity A = Σ gamma^t):

- Alive stream value W = u·A, u = hide or verified-peace payoff.
- Death: −L and stream lost.
- EU(hide): survival against per-round death hazard
  p_die = p_exp · q · leth_other, where p_exp = my belief the other knows
  my coordinates, q = P(other strikes | knows my coordinates),
  leth_other = their strike lethality vs my tech.
- EU(signal): exposure rises on arrival (after delay), other's belief
  about me updates by signal likelihoods (cheap talk ⇒ no update), chance
  of verified peace thereafter; signal cost / disarmament variants.
- EU(strike): survive the flight delay, kill with p_kill (tech-dependent),
  else face retaliation with certainty parameter; kill yields safety +
  resource gain.

Suspicion recursion (the chain): q at depth k is
q = b·1 + (1−b)·P(benevolent other chooses Strike), where the other's
choice probabilities are computed from *their* EUs using *their* fear
q′ at depth k−1 with beliefs shifted one level (beliefs[1], beliefs[2], …).
Level 0: q = b (only the malicious strike). Because choice is smooth
(tau>0) and beliefs are probabilities, q is continuous in beliefs and
depth — recursion can compound, saturate, or fizzle, as data decides.

Belief updates:
- Received peace signal: Bayes with (signal_lik_h, signal_lik_b);
  repeated signals discounted by `signal_repeat_decay`. Optional
  receiver-observed costly signalling (revision 2026-12-24):
  `observed_signal_cost` with type-dependent `hostile_mimicry_cost_mult`
  updates receiver beliefs via `signal_posterior()`; default off.
  Broadcast costly signalling (pay + reveal to all) is not modelled —
  pair results are directed/zero-third-party-exposure.
- Silence: if I know the other exists and no signal arrives, odds(b)
  multiply by `silence_lr` per round (book psychology; =1 is shipped
  null). Optional strict-Bayesian variant: silence counts only once a
  signal could have arrived (`silence_after_delay_only`).
- Meta-levels update symmetrically for my own signal/silence as the other
  would perceive them, delayed by `delay`.
- A survived strike reveals attacker coordinates + hostility (b→~1).

Malicious agents strike as soon as they know coordinates; with
`malicious_signal_prob>0` they may send false peace signals first
(deception). Trembling-hand errors via `tremble`.

## Assumptions register (explicit, sweepable)

Payoff constants, lethality table, detection hazard, signal likelihoods,
silence LR, tau, discounting, stationary-EU approximation, symmetric
exposure approximation inside recursion, tech estimation, one strike
weapon reusable after cooldown (`strike_cooldown`, default ∞ = one-shot
like shipped), retaliation certainty, boom-anticipation timing
(`boom_horizon` default max(delay,1); `boom_defence_lag` is load-bearing —
without it anticipation can change sign), costly-signalling cost level
(fixed, malicious decision not cost-sensitive). None of these is
empirical; the study's job is mapping which of them the chain depends on.

Threshold: `belief_threshold()` numerically solves P(strike|coords)≥0.5
in belief b with tau+exposure inside (validated vs MC, max err 0.022);
`threshold_closed_form_level0()` is exact quadratic at level 0 only.
The old degenerate `analytic_threshold_q` is superseded. Note belief
threshold b* ≠ episode threshold p*.

## Presets

- `book_preset()`: cheap-talk signals, silence_lr=1.05, L=200,
  unverified bonus 0, tau=0.1, k=2, lethality 0.95 equal-tech,
  retaliation certainty 0.1 (strike from concealment, attacker unknown),
  boom_anticipation alpha=1 (revision 2026-12-24).
- `shipped_like_preset()`: **deprecated, not a valid shipped proxy**
  (0.000 at p=0.5 vs shipped 0.85; calibration structurally blocked).
  Use `run_shipped_null()` to call the shipped fixed model directly.
- Defaults in `BookConfig` are neutral midpoints; every run archives its
  full config.
