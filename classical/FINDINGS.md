# Book-Faithful Dark Forest — Exhaustive Study Findings

2026-12-24. New labelled model (`book_dark_forest.py`, design in MODEL.md),
eight parallel tracks plus a revision rerun (tracks 09-15), ~500k episodes
pre-revision plus revision reruns, disjoint seed blocks per track, Wilson
CIs throughout, shipped fixed model as null comparator. Track reports:
`runs/01..15_*/REPORT.md`. Figures: `figures/`. Episode-level data partly
excluded from this repository for size — see `DATA_MANIFEST.md`.

## Revision 2026-12-24 (anticipated boom + fixes + rerun)

Jason chose revise-and-rerun. Core (`runs/09_revision_core/`, tests
20/20): anticipated tech-boom term in EU (`boom_anticipation` alpha,
book preset alpha=1, alpha=0 bit-exact pre-revision), degenerate
`analytic_threshold_q` replaced by validated numeric `belief_threshold()`
(max |analytic−MC|=0.022), `shipped_like_preset` deprecated (invalid at
p≥0.48) in favour of `run_shipped_null()` direct shipped comparator,
receiver-observed type-dependent costly signalling added (default off).
Six rerun tracks `runs/10..15_*`, fresh seed blocks 710000–760000,
old(alpha=0) vs revised(alpha=1) paired. Superseded numbers below are
marked; unmarked conclusions survive.

**Headline survives, small nudge:** p* 0.131→**0.127**; strike
0.001/0.254/0.815 at prior 0.05/0.10/0.25 (n=1000). Shipped null p*≈0.472.
Sensitivity: silence/credibility/k stay marginal-null; elim_loss rank
6→3 (anticipation effect scales with stakes); delay weak-significant via
boom-horizon coupling. Depth contribution unchanged (k=0 still strikes
0.756 at p=0.25 — chain is the margin).

**Tech boom verdict:** anticipation does **not** flip boom-defusing at
book constants — slope halved (p=0.25, p_boom 0→0.3: −0.274→−0.184) but
still defuses, even at alpha=2. It flips only in corners: large lethality
jump (0.5/0.99/0.1: slope −0.054→**+0.196**) and existential stakes
(elim_loss=10000 ignites under both alphas via realised asymmetry).
`boom_defence_lag=False` reverses anticipation's sign — timing assumption
is load-bearing. Trailer still never strikes before catch-up; anticipation
raises *leader* preemption instead.

**Delay-0 correction (supersedes "p*≈0.02 catastrophic"):** pre-fix
artifact. Revised delay-0 p*=**0.058**; strike p=0.03: 0.877→0.006,
p=0.05: 0.970→0.30–0.36, p≥0.10 ≈1.000 unchanged. Safest plateau is now
delay 1–2 (p*≈0.17); catastrophic end is delay≥40 (p*≤0.022, delay≥horizon
p*≤0.001). Inbox-tie exclusions immaterial. Edge catalogue 35/37
unchanged at alpha=0; tau=0.001 edge dies under alpha=1 (0.080→0.334).

**Population tau:** broadcast cascade is equilibrium preemption, not tail
ignition — survives tau→0 (N=25 elim 0.615→0.608; tau share 1–22%).
Pairwise cascade mostly dies at tau→0 (100% tau share near; cliff between
tau 0.03 and 0.1). Anticipation deepens pairwise cascade (+0.022 elim),
broadcast saturated.

**Verification cliff mapped:** verify_c (strike=0.5) = 0.489/0.711/none
at p=0.05/0.10/0.25; contour ≈ constant verify·(peace−hide)≈1.0 at
p=0.10, book premium 1.20 only ~15% above — headline fragile at p=0.10
(verify margin −0.089, peace margin −0.22), robust at p=0.25. Mechanism
corrected: below cliff is hide→passive detection→immediate strike, not
silence compounding. Anticipation consumes ~half the p=0.10 margin.

**Communication:** credibility/silence conclusions survive (p* shift up
~0.01–0.02). "Costly signalling backfires" dies as blanket claim:
observed low cost helps (best p=0.10 strike 0.092 vs cheap 0.268),
backfires at cost≥10 (suppression beats saturating belief effect).
Disarmament survives. Broadcast costly signalling untested (scoped out:
needs population-model port).

**MAD/deception/trembling survive:** MAD boundary set identical, margins
erode (book lethality retaliation deterrence −0.206→−0.082). Deception
backfires cheap / works credible, and cheap+observed-costly now works
like credible. Trembling verbatim.

## Direct answer (pre-revision; see Revision above for current numbers)

**Yes, the book-faithful model produces a chain of suspicion — benevolent
pairs strike each other at moderate priors — but the chain is not mainly
driven by the book's signature mechanisms.** Headline (book preset, both
truly benevolent, delay 8, k=2): strike rate ≈0.003 at prior 0.05,
≈0.23–0.25 at 0.10, ≈0.72–0.81 at 0.25 (quote ranges; independent
estimates vary by seed block). Threshold p* (rate=0.5) ≈0.12–0.14 vs
shipped null p*≈0.44 and zero strikes at p≤0.35. Global sensitivity
(400 LHS sets) ranks what actually moves strike rate: **tau (choice
noise) +0.48, peace payoff −0.43, resource gain +0.31, prior +0.25,
strike cost −0.18**; silence-as-evidence (+0.01), signal credibility
(+0.03), delay (+0.07) and reasoning depth k (−0.03) are marginal-null
over the sampled ranges. Payoff geometry and noise ignite the chain;
recursive doubt, cheap talk and ominous silence mostly set the stage.

## How the chain actually works here

- **Recursion is a threshold switch with a plateau, not gradual
  compounding.** q vs depth ignites between prior 0.08–0.12 (tau=0.1,
  low exposure), jumps to q≈0.52–0.65, saturates by k=2–3, sometimes
  overshoots/oscillates (damped; fixed-point map |Φ′|<1 everywhere,
  216/216 cells converge). Depth's own contribution: p* 0.173 (k=0) →
  0.141 (k=2); at the boundary prior 0.10 it multiplies strike rate ~5×
  (0.053→0.250). But k=0 pairs already strike 73% at prior 0.25 — most
  striking is payoff-driven, chain is the margin.
- **Bistability:** at low prior/tau/exposure there are two fixed points —
  low branch q*≈prior (what depth-k selects) and high branch q≈0.4–1.0.
  Book k=2 can stop before recursion ignition (worst |q₂−q*|=0.32).
- **Exposure paradox:** q *falls* as modelled exposure rises (prior 0.15:
  q=0.588 at p_exp=0 → 0.150 at p_exp=1). Strike is attractive from
  concealment, unattractive when exposed (flight + retaliation). Full
  mutual exposure is protective in episodes (start_exposed strike
  0.003–0.017; detection_hazard=1 → 0.007). Ignition is an **early
  low-exposure window**: median first strike round ~3, median q already
  0.57 at round 0; survivors' q collapses to ≈prior by round 8–10.
  Late silence-driven belief growth does not re-ignite within 60 rounds
  (but horizon 300 → strike 1.000; silence compounding wins eventually).
- **Delay non-monotone:** p* delay 0 ≈0.019 (catastrophic; instant
  weapons), delay 2 safest (0.157), delay 8 0.141, delay 20 0.080.
  Delay ≥ horizon does not protect (strikes drain at horizon).

## Communication (Track 2)

- **Whether signalling is worth it >> what signals say.** Book preset sits
  just above a verification-value cliff: verify_prob 0.8→0.5 raises
  strike to 0.35/0.70/0.91 (p=.05/.10/.25); →0.2 gives ~100% everywhere.
  Below the cliff: hide → silence compounds → passive detection → strike.
- Credibility helps at intermediate prior (p* cheap 0.122 → strong
  0.177) but cannot rescue p=0.25 (strike 0.62; first strikes round 5–6,
  before delay-8 signals arrive). Perverse signals: p*=0.009.
- Silence needs big LR *and* impatience: lr=1.2 immediate ignites
  (p*=0.105); strict-Bayesian silence (only after signal could arrive)
  mostly neutralises it. lr≤1.02 ≈ null.
- **Costly signalling backfires as implemented** (cost unobserved by
  receiver = no type information; suppresses signalling: cost 20 →
  p*=0.013). Disarmament helps only with credible signals (p=.25 strike
  0.69→0.53). Honest caveat: a real costly-signalling test needs
  type-dependent cost + receiver updating — not in core.
- Exposure-on-signal is load-bearing: p_detect_signal=0 → 0 strikes.
  Unverified peace bonus is a huge escape hatch (bonus 50 → p*=0.356),
  acting purely through EU, never paid — the shipped model's peace was
  bought this way.

## Stakes, weapons, MAD (Track 3)

- Existential stakes → hiding + late opportunistic strikes, not peace:
  p=0.1 strike L=12: 0.3%, L=200: 27%, L=1000: 70%, L=10000: 43%
  (signal/peace ≈0, median first strike ~round 20). p* falls 0.137 →
  0.021. Channel is signal-regime collapse, not strike-vs-hide gap
  (analytic gap → −∞ as L→∞; `analytic_threshold_q` is degenerate —
  inf/zero only, gap decreases in q — do not use as floor check).
- **MAD boundary:** strike <10% at p=0.25 only if lethality ≤0.5 AND
  retaliation certainty ≥0.5. Lethality ≥0.99 is retaliation-proof
  (78–89% strike). Deterrence needs weapons that often fail plus certain
  retaliation. Book point (0.95, 0.1) is far outside the stable region.
- Strike cost 10 nearly pacifies p=0.1 (26%→0.7%); cost 50 → 0%.
- Tech asymmetry stabilises (2v1 strike 3.7% vs 26% at p=0.1) but the
  advantaged side does the striking. Peace−hide payoff *difference* is
  the lever (diff ≥2 → ~0% at p≤0.1); raising hide payoff alone
  destabilises (0%→93%).

## Tech explosion & resources (Track 4)

- **Boom defuses, never ignites** — as implemented. p_boom is absent from
  EU/recursion (no anticipated-explosion term; only realised relative
  tech). p_boom 0→0.2 cuts strikes (0.90→0.61 at p=.25/delay 8).
  Asymmetry breaks the symmetric recursion; trailer strikes almost only
  after catch-up (no strike-before-overtaken). A book-faithful boom term
  in EU is the obvious next model revision.
- Decomposition: interaction, two pure corners. Extreme kill-gain
  (gain=2) is pure predation: 100% strikes at prior 0.01. Pure suspicion
  (gain 0) needs prior 0.25 (70%). Moderate gain amplifies suspicion
  strongly (+0.65 at prior 0.1). Growth/abundance protective.
- Reusable weapons (cooldown 5 < delay 8): salvo spam, elimination up.

## Population (Track 5)

- **Broadcast signalling dies with N** (signal rate 0.999 at N=2 → 0.13
  at N=25 near, 0.000 far N≥25); directed pairwise signalling survives
  (0.94–1.00). Far/broadcast hiding equilibrium in signalling — but
  any-strike still 1.00 via passive detection targets.
- Cascades need no malicious civ: broadcast, prior 0.10, zero malicious:
  any-strike 1.00 at N≥5, ~62% of population eliminated. Pairwise
  delays/shrinks (N=50 survivor frac 0.74 vs 0.39), doesn't prevent.
- One hostile under pairwise clearly triggers benevolent-on-benevolent
  cascades (eliminations 0.74→2.08 at N=10); under broadcast it's
  redundant (already saturated). Malicious fraction saturates by 0.05.
- Caveat: tau=0.1 quantal multiplicity (N×60 tail draws) partly ignites
  large-N cascades; tau sweep needed to separate equilibrium preemption
  from tail ignition. Cascade size is weapon-constrained (cooldown 5 →
  survivor frac 0.04–0.18).

## Heterogeneity & deception (Track 6)

- Sophistication = private shield, public hazard: deeper reasoner takes
  86% of first strikes at p=.10, survives more (.966 vs .876), but pair
  strike rate rises with max depth.
- Malice nearly redundant: at prior .25, 62% of first strikes are
  benevolent (frac=.25); all 4,060 mixed pairs had a strike.
- Deception backfires under cheap talk (deceiver survival .49→.25;
  signalling reveals own coords, beliefs unmoved), works if signals
  credible (deceiver .55→.64, partner ~78% dies).
- Trembling catastrophic: 1% tremble strike .23→.47 at p=.10; 5% → .85
  (uniform tremble incl. accidental self-exposure).
- Over-suspicion costs far more than under-suspicion in aggregate
  (prior .5/true .05: strike .936, benevolent payoff −98 vs +120
  matched), but under-suspicion is fatal in mixed pairs (benevolent
  survival .093). Behaviour tracks prior, not truth.

## Edge catalogue & analytic (Track 7)

37 cells in `runs/07_edge_analytic/edge_catalogue.csv`. Highlights:
tau=0.001 strike 0.080 vs tau=10 1.000; k=0 still 0.743; elim_loss=0
0.013; indestructible 0.023 (strikes still launched); lethality 0 →
strike 1.000/survival 1.000 (free shots); discount 0 → 0.000;
horizon 500 → 1.000; perverse signals 0.96–0.98; silence reassuring
(lr=0.95) only 0.713. Silence ignition belief b_ign = 0.082/0.091/
0.166/0.897 at p_exp 0/0.1/0.5/1 — book prior 0.25 already past
ignition at low exposure.

## Limitations (honest)

1. Tau is load-bearing everywhere; quantal tail draws over many rounds/
   agents can masquerade as chain ignition. Deterministic-limit results
   differ sharply (tau=0.01, p=.10: strike 0.000).
2. ~~No anticipated tech-boom in EU~~ (fixed in revision; alpha=1 book preset); opponent tech observed exactly;
   lethality purely relative.
3. ~~Costly signalling unobserved by receiver~~ (observed-cost variant added, default off; broadcast form still unmodelled); disarmament unobserved; verified peace
   mechanical (mutual signals + age), so cheap talk already yields peace
   at low prior.
4. Symmetric-exposure approximation in recursion; meta-belief timing
   approximated; stationary EU; one-shot threat probability.
5. ~~`analytic_threshold_q` degenerate; shipped_like invalid proxy~~ (both fixed in revision: numeric belief_threshold, run_shipped_null direct comparator).
6. Core bugs found by tracks and fixed post-runs: `sorted(inbox)` tie
   crash (episodes excluded/counted in tracks), delay=0 arrivals
   delivered next round (pre-fix delay-0 cells are artifacts; post-fix
   delay-0 strike still 1.000 at book preset, now via instant weapons).
   Archived track data used pre-fix core; delay-0 cells rerun in revision (runs/11), tie exclusions immaterial.
7. All constants assumed, none empirical. This maps a model's corners,
   not civilizations.

## What would change the picture

Done in revision: anticipated-boom EU term, receiver-observed costly
signalling, population tau sweep. Still open: tau-asymmetry,
probabilistic verified peace, broadcast costly signalling.
