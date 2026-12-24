# Track 4/8 — Tech Explosion & Resources (book-faithful Dark Forest)

## Verdict up front

1. **Boom fear does not ignite the chain in this core — realized booms defuse it.**
   `p_boom` appears nowhere in `action_eus`/`strike_prob`: agents have no
   anticipated-explosion term, only realized relative tech. Raising
   `p_boom` 0→0.2 *cuts* strike rate at delay 8/20 (e.g. p_hostile=0.25,
   delay 8: 0.903→0.607; delay 20, p_hostile=0.1: 0.667→0.403). Mechanism:
   asymmetry breaks the symmetric recursion — the leader fears the trailer
   little (trailer lethality 0.5, leader 0.99), the trailer cannot profitably
   strike; analytic q at p_hostile=0.25 is 0.515 equal-tech vs 0.251 (leader)
   / 0.279 (trailer).
2. **Nobody strikes "before being overtaken."** The trailer strikes almost
   only *after* catch-up (before catch-up: 3.6% of trailer-first strikes for
   (2,1), 16.4% for (1,3)); the leader strikes first and early when it strikes
   at all. Boom *raises* strike rate from an asymmetric start (parity restores
   the equal-tech chain) while *lowering* it from a symmetric start.
3. **Resources vs suspicion: mostly interaction, with two pure corners.**
   At p_hostile=0.01, abundant/growth strike 0/3600 and 0/3600; fixed-pie
   strikes 0.001 (gain 0), 0.000 (0.1), 0.023 (0.5), **1.000 (gain 2, 900/900)**
   — extreme kill-gain is pure predation needing no suspicion. Pure suspicion
   (fixed-pie gain 0) needs p_hostile=0.25 (0.703; at 0.1 only 0.069, at 0.05
   0.003). Moderate gain 0.5 is nearly inert alone (+0.022 at 0.01) but
   explosive with a little suspicion (+0.464 at 0.05, +0.653 at 0.1).
4. **The hide_payoff "scarcity proxy" reverses sign**: hide 0.2 vs 1.0 *reduces*
   strikes everywhere (abundant, p_hostile=0.25: 0.467→0.030), because it
   raises the verified-peace premium (peace 2.5/3.5 fixed) and lowers the
   stream a strike protects. It measures value-of-contact, not carrying
   capacity — labelled proxy only.
5. **Reusable weapons barely move first strikes** (cooldown absent from EU;
   only availability gating), but cooldown 5 < delay 8 produces salvo spam:
   44.7% of episodes at p_hostile=0.25 have a same-agent repeat strike
   launched before the first lands; elimination +0.040 vs one-shot.

## Methods

- `book_preset()`, `force_both_benevolent=True` headline throughout,
  n=300/cell, Wilson 95% CIs (max half-width ≈0.057 at n=300; pooled cells
  tighter). Difference CIs are normal-approximation, labelled ±.
- 252 cells × 300 = 75,600 episodes: (a) p_hostile{0.05,0.1,0.25}×
  p_boom{0,0.005,0.02,0.05,0.1,0.2}×delay{0,8,20}=54; (b) tech{(1,1),(2,1),
  (1,3)}×p_boom{0,0.02,0.1}×p_hostile=27 (delay 8); (c) regime×gain{0,0.1,
  0.5,2}×growth{0,0.02,0.1}×p_hostile{0.01,0.05,0.1,0.25}=144 (delay 8);
  (d) hide{0.2,1}×regime×p_hostile=18; (e) cooldown{∞,5,20}×p_hostile=9.
  Defaults otherwise (p_boom=0.02, gain=0.1, growth=0.02, delay=8).
- Seeds: cell i uses block 1,400,000+i·1000, first 300 seeds; all 75,600
  seeds unique, range 1,400,000–1,651,299. Full config in `config.json`.
- Striker tech is decision-time tech extracted from trace (trace row t is
  post-boom, so round-t decisions use trace[t−1]); final `tech_a/tech_b`
  also in `episodes.csv.gz`. Trace verified outcome-identical on same seeds.
- Core not modified. Two script-local workarounds, both disclosed in
  `run_study.py`/`config.json`: exact memoization of `strike_prob`
  (verified identical on random states + episode batches), and a stable
  key-sort for the core's horizon drain `sorted(inbox)`, which crashes
  (dict comparison) when a retaliation and a chosen strike from the same
  sender arrive the same round; identical wherever core does not crash.

### Mechanism facts that bound every interpretation

- Lethality is purely relative (book preset: ahead 0.99 / equal 0.95 /
  behind 0.50); absolute tech level is irrelevant, and opponent tech is
  observed exactly. (2,1) and (3,1) have identical EUs; they differ only in
  catch-up time.
- `resource_gain` enters EU only under `fixed_pie` (gain×annuity, annuity
  ≈35.1, so gain 0.5 ≈ +17.6 total, gain 2 ≈ +70.2 vs elim_loss 200);
  `growth_rate` only under `growth` (signal premium + payoff-base growth).
  The other factorial cells are mechanically inert duplicates — pooled below
  for precision, and their agreement is itself a check (e.g. p_hostile=0.01
  abundant: 0 strikes in all 12 cells).
- `strike_cooldown` is absent from EU; agents do not value reuse.
- **Delay-0 is a core artifact, not a result**: signals/strikes scheduled at
  t+0 are never delivered in-loop (arrivals only processed at round start),
  so peace is impossible, silence odds compound every round, strikes launch
  (~0.95–1.00) and resolve only in the horizon drain. Delay-0 rows are
  reported for completeness and excluded from verdicts.

## (a) Boom × delay — strike rate (n=300/cell)

| p_hostile | delay | p_boom 0 | 0.005 | 0.02 | 0.05 | 0.1 | 0.2 | Δ(0.2−0) ±95% |
|---|---|---|---|---|---|---|---|---|
| 0.05 | 0† | 0.990 | 0.973 | 0.963 | 0.950 | 0.953 | 0.950 | −0.040 [−0.067,−0.013] |
| 0.05 | 8 | 0.003 | 0.007 | 0.007 | 0.000 | 0.003 | 0.003 | +0.000 [−0.009,+0.009] |
| 0.05 | 20 | 0.107 | 0.107 | 0.057 | 0.077 | 0.057 | 0.037 | −0.070 [−0.111,−0.029] |
| 0.1 | 0† | 1.000 | 0.993 | 0.997 | 0.983 | 0.990 | 0.997 | −0.003 [−0.010,+0.003] |
| 0.1 | 8 | 0.267 | 0.240 | 0.263 | 0.240 | 0.233 | 0.170 | −0.097 [−0.162,−0.031] |
| 0.1 | 20 | 0.667 | 0.670 | 0.617 | 0.530 | 0.477 | 0.403 | −0.263 [−0.340,−0.186] |
| 0.25 | 0† | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| 0.25 | 8 | 0.903 | 0.860 | 0.763 | 0.717 | 0.637 | 0.607 | −0.297 [−0.361,−0.232] |
| 0.25 | 20 | 0.940 | 0.913 | 0.877 | 0.870 | 0.843 | 0.800 | −0.140 [−0.193,−0.087] |

† artifact (above). Elimination ≈ strike rate at delay>0 (lethality 0.95);
peace_frac rises with p_boom where strikes fall (p_hostile=0.25, delay 8:
0.054→0.253; p_hostile=0.1, delay 20: 0.175→0.357). Longer delay alone
raises strikes (delay 20−8 at p_boom=0: +0.103 at 0.05, +0.400 at 0.1,
+0.037 at 0.25) — silence compounds while signals are in flight.

Who strikes (delay>0, p_boom≥0.02, 2,786 strike episodes): striker ahead
0.185 [0.171,0.200], equal 0.813, behind 0.002 (5 episodes); striker had
boomed 0.357 vs opponent boomed 0.244. At p_boom≥0.1: ahead 0.263, behind
0.001, boomed 0.546 vs 0.427. But strikes are early — median first-strike
round 1 (p_hostile=0.1, delay 8), 5–6 (0.25) — so most strike episodes
contain few booms (mean booms before strike at delay 8, p_hostile=0.25:
0.26 at p_boom=0.02, 2.46 at 0.2, while strike rate falls). Corr(booms
before strike, first-strike round)=0.50 is mechanical exposure time, not
boom-triggering. **Strike-now-vs-wait: there is no waiting-for-boom or
strike-before-their-boom behaviour to find, because the hazard is not in
the decision rule; conditional on striking, the striker is usually the
tech leader, but higher boom hazard means fewer strikes overall.**

## (b) Asymmetric initial tech (delay 8, n=300/cell)

Strike rate; trailer/leader = share of first strikes; catch-up/overtake =
trailer reaches ≥ / > leader at any point.

| p_hostile | tech | p_boom | strike | elim | FSR med | trailer-first | catch-up | overtake |
|---|---|---|---|---|---|---|---|---|
| 0.05 | (1,1)/(2,1)/(1,3) | 0–0.1 | ≤0.007 all 9 cells | ≤0.007 | — | — | up to 0.747 | up to 0.577 |
| 0.1 | (1,1) | 0 / 0.02 / 0.1 | 0.243 / 0.250 / 0.290 | =strike | 1 | — | — | — |
| 0.1 | (2,1) | 0 / 0.02 / 0.1 | 0.010 / 0.023 / 0.047 | =strike | 4/3/3 | 0 / 0.14 / 0.43 | 0 / 0.473 / 0.787 | 0 / 0.203 / 0.520 |
| 0.1 | (1,3) | 0 / 0.02 / 0.1 | 0.007 / 0.003 / 0.017 | ≈strike | 4/3/5 | 0 / 0 / 0.20 | 0 / 0.193 / 0.553 | 0 / 0.063 / 0.333 |
| 0.25 | (1,1) | 0 / 0.02 / 0.1 | 0.870 / 0.757 / 0.667 | ≈strike | 6/6/5 | — | — | — |
| 0.25 | (2,1) | 0 / 0.02 / 0.1 | 0.273 / 0.453 / 0.573 | =strike | 3/5/6 | 0 / 0.31 / 0.52 | 0 / 0.433 / 0.720 | 0 / 0.110 / 0.400 |
| 0.25 | (1,3) | 0 / 0.02 / 0.1 | 0.317 / 0.307 / 0.443 | ≈strike | 4/4/6 | 0.02 / 0.11 / 0.35 | 0 / 0.140 / 0.397 | 0 / 0.050 / 0.237 |

Asymmetry vs equal at p_boom=0: −0.233/−0.237 (p_hostile=0.1, (2,1)/(1,3)),
−0.597/−0.553 (0.25). Boom from asymmetry *raises* strikes at 0.25
((2,1): +0.300 [0.225,0.375] for p_boom 0→0.1; (1,3): +0.127) while lowering
them from equality (−0.203) — convergence to parity restores the chain.
Trailer-first strikes are late (median round 10–11 vs leader-first 3–4) and
post-catch-up (above). The leader does not preempt the catch-up either: its
strike share falls as catch-up becomes likely. At p_hostile=0.05 tech
asymmetry is irrelevant because essentially nobody strikes.

## (c) Resources — decomposition (delay 8; pooled over inert dimensions)

Strike rate [Wilson 95%]. Fixed-pie pooled over growth_rate (n=900);
abundant pooled over gain+growth (n=3600); growth pooled over gain (n=1200).

| p_hostile | fixed gain 0 | 0.1 | 0.5 | 2 | abundant | growth gr 0 | 0.02 | 0.1 |
|---|---|---|---|---|---|---|---|---|
| 0.01 | 0.001 [0,0.006] | 0.000 [0,0.004] | 0.023 [0.015,0.035] | **1.000 [0.996,1]** | 0.000 [0,0.001] | 0.000 | 0.000 | 0.000 |
| 0.05 | 0.003 | 0.007 | 0.468 [0.435,0.500] | 1.000 | 0.000 | 0.001 | 0.001 | 0.000 |
| 0.1 | 0.069 [0.054,0.087] | 0.238 [0.211,0.267] | 0.722 [0.692,0.750] | 1.000 | 0.000 | 0.064 | 0.017 | 0.003 |
| 0.25 | 0.703 [0.673,0.732] | 0.766 | 0.894 [0.873,0.913] | 1.000 | 0.416 [0.400,0.432] | 0.706 | 0.681 | 0.609 |

Contrasts (Δ ± normal-approx 95%):

- Resource effect (fixed-pie gain−0): gain 0.5: +0.022 [0.012,0.032] at
  p_hostile=0.01, +0.464 [0.432,0.497] at 0.05, +0.653 [0.620,0.687] at 0.1,
  +0.191 [0.155,0.227] at 0.25 (ceiling). Gain 0.1 (the default): −0.001,
  +0.003, +0.169, +0.062 — even the default gain is a major strike driver at
  p_hostile=0.1. Gain 2: +0.999/+0.997/+0.931/+0.297.
- Suspicion effect (p_hostile−0.01): fixed gain 0: +0.002/+0.068/+0.702
  (0.05/0.1/0.25); abundant: 0/0/+0.416; growth gr=0.02: +0.001/+0.017/
  +0.681; fixed gain 2: 0 at every level (saturated predation).
- Growth is protective where it binds: growth regime strike falls with
  growth_rate (p_hostile=0.1: 0.064→0.017→0.003 for gr 0/0.02/0.1;
  0.25: 0.706→0.681→0.609). Abundance (peace payoff 3.5) suppresses
  suspicion strikes entirely until p_hostile=0.25.
- Mechanism at the predation corner (p_hostile=0.01, gain 2): max_q=1.000,
  peace_frac=0, signal_frac=0.113, median FSR 5–6 — the recursion itself is
  resource-driven (analytic q=0.9998 at p_exp=0.5; EU strike −1.331 >
  hide −2.179 > signal −4.348 per-round-equivalent). At gain 0.5,
  p_hostile=0.01: q=0.0127, EU signal 1.930 > strike 1.341 — signalling
  still dominates, hence only 0.023 strikes; a little suspicion flips it
  (p_hostile=0.05, gain 0.5: max_q=0.568, peace_frac 0.416, FSR med 2).

**Decomposition verdict:** strikes = suspicion-driven only at
p_hostile≈0.25; resource-driven only at gain≈2; in between — including the
book-preset default gain 0.1 at p_hostile=0.1 (0.069→0.238) — the chain is
an interaction: kill-gain lowers the suspicion threshold at which recursive
fear ignites, and suspicion makes moderate kill-gain worth taking.

## (d) Scarcity proxy: hide_payoff × regime (n=300/cell) — proxy, confounded

Strike rate hide 0.2 vs 1.0 (Δ ±95%):

| p_hostile | fixed_pie | abundant | growth |
|---|---|---|---|
| 0.05 | 0.000 vs 0.007 (−0.007) | 0.000 vs 0.000 | 0.000 vs 0.000 |
| 0.1 | 0.003 vs 0.190 (−0.187 [−0.232,−0.142]) | 0.000 vs 0.000 | 0.000 vs 0.020 (−0.020) |
| 0.25 | 0.580 vs 0.730 (−0.150 [−0.225,−0.075]) | 0.030 vs 0.467 (−0.437 [−0.496,−0.377]) | 0.387 vs 0.713 (−0.327 [−0.402,−0.251]) |

Peace_frac rises correspondingly (abundant 0.25: 0.394→0.807). Lowering
hide_payoff with peace_payoff fixed enlarges the peace premium and shrinks
both the at-risk stream and the post-kill safe stream, so contact dominates
preemption. A true carrying-capacity squeeze (peace payoff falling too) is
not in the core and cannot be read off this proxy.

## (e) Reusable weapons: strike_cooldown (n=300/cell)

| p_hostile | cooldown | strike [Wilson] | elim | repeat-strike episodes | FSR med |
|---|---|---|---|---|---|
| 0.05 | ∞ / 5 / 20 | 0.003 / 0.003 / 0.003 | =strike | 0 / 0 / 0 | 7/4/6 |
| 0.1 | ∞ / 5 / 20 | 0.263 [0.217,0.316] / 0.273 / 0.260 | =strike | 0 / 0.027 / 0 | 1 |
| 0.25 | ∞ / 5 / 20 | 0.747 [0.695,0.793] / 0.783 [0.733,0.826] / 0.740 | 0.743 / 0.783 / 0.740 | 0 / **0.447** / 0.003 | 5 |

First-strike Δ(cd5−∞)=+0.010 [−0.061,0.081] at 0.1, +0.037 [−0.031,0.104]
at 0.25 — indistinguishable from zero, as expected since reuse is not in
EU. The action is in repeats: cooldown 5 < flight delay 8 lets a striker
salvo again before the first strike lands (not merely after a miss);
cooldown 20 > delay mostly cannot. Elimination gain at 0.25 is +0.040.

## Analytic cross-check (analytic_eu.csv; p_exp=0.5, knows coords)

q / EU(hide, signal, strike), per-round-equivalent: equal tech q=0.010 /
0.102 / 0.515 at p_hostile=0.01/0.1/0.25 (chain compounds between 0.1 and
0.25); leader (2v1) q≈p_hostile at all levels, trailer (1v2) q=0.010/
0.101/0.279 with EU(strike) far below hide (0.615/0.199/−0.585). Signal EU
dominates at low p_hostile (peace premium), which is why exposure and
verified peace, not hiding, are the default path until suspicion or
kill-gain flips the ordering.

## Files

`run_study.py` (design + runner), `analyze.py`/`analysis.txt` (pooled
contrasts), `config.json` (base config + all 252 cells + seed blocks),
`cells_summary.csv` + `section_{a,b,c,d,e}.csv` (per-cell rates, Wilson
CIs, FSR quantiles, striker-tech shares), `episodes.csv.gz` (75,600 slim
episode rows incl. decision-time tech at strike), `analytic_eu.csv`,
`run.log`.
