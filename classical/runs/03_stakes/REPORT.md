# Track 3/8 — Stakes & Weapons (book-faithful Dark Forest)

## Headline verdicts

1. **Existential stakes do not produce peace; they produce hiding plus
   late, opportunistic strikes.** Strike rate rises with elim_loss up to
   L=1000 (p=0.1: 0.3% at L=12 → 27% at book L=200 → 70% at L=1000), then
   partially falls at L=10000 (43%) while signalling/peace collapse to ~0.
   The channel is not the strike-vs-hide gap (which existential loss makes
   *more* negative, §Analytic) — it is signal-regime collapse: at high L,
   signalling (exposure) becomes unaffordable, verified peace never forms,
   and quantal hide/strike choice plus tech-boom asymmetry eventually fires.
2. **MAD stabilises only at intermediate lethality with certain
   retaliation — "assured" destruction destroys deterrence.** At p=0.25,
   strike <10% only for leth_equal ≤0.5 with retaliation_certainty ≥0.5.
   At leth=0.99–1.0 retaliation certainty is irrelevant (strike 78–89% at
   p=0.25) because there is (almost) never a survivor to retaliate.
3. **Tech asymmetry stabilises overall** (2v1: 3.7% vs 26% strike at
   p=0.1; 3v1: 0.3%), but conditional on a strike the advantaged side
   increasingly is the striker (71% at 2v1, 90% at 3v1, p=0.25).
   First-strike lethality (leth_adv 0.8→1.0) barely matters; retaliation
   lethality (leth_disadv 0.1→0.8) paradoxically *destabilises*
   (21%→72% at p=0.25).
4. **Strike cost is a clean lever only when large:** cost 0–2 barely moves
   strike rates, cost 10 cuts p=0.1 strike 26%→0.7%, cost 50 suppresses
   strikes completely at all p≤0.25.
5. **Peace−hide payoff *difference*, not ratio, is the payoff lever.**
   Difference ≥2 (e.g. peace 2.5/hide 0.5, or 5/2) gives ~0% strike at
   p≤0.1; ratio-3 with difference 1 (1.5/0.5) still strikes 60% at p=0.1.
   Raising hide payoff alone destabilises (peace 2.5: hide 0.5→1→2 gives
   strike 0%→25%→93% at p=0.1).
6. **Discount/horizon flip regimes non-monotonically; there is no simple
   option value of waiting.** Myopia (discount 0.9) destabilises at book
   stakes (71% strike, p=0.1) but combined with L=10000 gives 0% strikes
   (pure hiding). Patience (≥0.999) stabilises at horizon 60 (~0%) but at
   horizon 200 silence-compounding destroys peace late (65% strike,
   median first strike round ~175).

## Methods

- Base `book_preset()`: delay 8, horizon 60, discount 0.98 (annuity
  A=35.12), tau=0.1, k=2/2, cheap-talk signals, silence_lr=1.05,
  elim_loss L=200, hide/peace 1/2.5, strike_cost 2, resource_gain
  0.1/round, leth_equal/adv/disadv 0.95/0.99/0.5,
  retaliation_certainty 0.1, detection_hazard 0.06, p_boom 0.02.
- `force_both_benevolent=True` everywhere: p_hostile ∈ {0.05, 0.1, 0.25}
  is the belief prior / recursion tail, not realised type. Every strike
  below is benevolent preemption under quantal choice.
- **452 cells × n=300 = 135,600 episodes.** Seeds disjoint:
  seed0 = 1,300,000 + cell_index×1000, seeds seed0..seed0+299.
  Wilson 95% CIs in the CSVs (`strike_lo/hi`, `elim_lo/hi`); at n=300 the
  half-width is ±5.7pp at 50%, ±3.4pp at 10%/90%, ±1.1pp at 1%.
  Book-equivalent cells replicated across studies (different seeds) agree:
  p=0.1 strike 24.0–26.7% across 7 replicates.
- Files: `run_stakes.py` (rerunnable, per-cell checkpoint/resume via
  `partial_cells.csv`), `config.json` (full base config + every cell's
  overrides), one CSV per study + `all_cells.csv`, `analytic.csv`,
  auto-pivots for every grid in `tables.md`. Core model untouched; the
  script memoizes the pure `strike_prob` exactly (cheap talk ⇒
  q_signal ≡ q, so >half the recursion is duplicate calls), verified
  bit-identical episode rows vs uncached.
- Supplementary labelled cells beyond the literal grids: `c_mad_pure`
  (all lethality slots equal, boom-proof MAD, p=0.1), discount×stakes and
  horizon×stakes interactions, threshold p* scans (14 configs × 10 p).
- Elimination ≈ strike within ~1pp in almost every cell (lethality is
  high and failed strikes invite retaliation); exceptions are low-leth
  MAD cells (e.g. leth 0.5/ret 0, p=0.25: strike 34.7%, elim 29.3%).
  Tables below show strike%; elim% is in `tables.md`/CSVs.

## Analytic spine

EUs are per-round equivalents (total/A), tau=0.1 in those units. With
x = p_exp·q·leth_other, lm = my lethality, rd = retaliation_certainty ·
leth_other, W = hide·A, G = resource_gain·A = 3.51:

    EU(hide)   = W − x(W+L)
    EU(strike) = −cost + (1−x)[lm(W+G) + (1−lm)·fail] − xL,
    fail = (1−rd)·EU(hide) − rd·L        (delay > 0)

1. **Existential limit:** EU(strike)−EU(hide) ~
   −(L/A)(1−x)(1−lm)[(1−rd)x + rd] → −∞ as L→∞, unless lm=1 or
   (rd=0 and q=0). A strike does not insure against the threat priced
   into hiding: you can still die during the 8-round flight, and failure
   adds retaliation risk. Exceptions: lm=1 ⇒ gap = (−cost+(1−x)G)/A,
   L-independent (+0.038 at q=0.1, p_exp=0.5 — strike for resource gain);
   delay=0 removes the flight term and restores classic preemption
   (`analytic.csv: delay0_check`).
2. **`analytic_threshold_q` fails as a floor check in this regime.** It
   bisects assuming the gap increases in q; here the gap *decreases* in
   q, so it returns inf for every book-regime configuration checked —
   even where simulated strike rates reach 87%. The informative objects
   are the gap in tau units and its root: at p_exp=0.5 the gap root q
   falls 0.57 (L=0) → 0.49 (L=12) → 0.32 (L=50) → 0.037 (L=200) → none
   (L≥1000); at q=0 the gap hits zero at L≈246. Book stakes already make
   strike EU-inferior to hide except at near-zero fear; strikes happen
   because (a) gaps of −0.01…−0.03 are only −0.1…−0.3 tau, so quantal
   choice strikes ~40% of rounds where signalling is unattractive, and
   (b) signalling — the action that normally suppresses strike choice —
   collapses at high stakes/fear (next point).
3. **Signalling is the swing action.** Signal premium ≈
   (1−b)·0.8·(peace−hide)·discount^delay (+0.92 at book, b=0.1) vs
   exposure cost ≈ (1−p_exp)·q·leth·(W+L)/A. Already-exposed agents
   signal almost for free and suppress their own strike choice;
   unexposed agents who detect the other (knows coords, p_exp low,
   q high) are the strike window. Most levers below act by moving agents
   between the signal/peace regime and the hide/strike regime.
4. **Tech-boom asymmetry reopens the strike at extreme L.** Gap X−H at
   q=0.1, p_exp=0.5: equal-tech −1.84 at L=10000, but tech-advantaged
   (lm=0.99, leth_other=0.5) only −0.17, disadvantaged −19.5. Hence
   late strikes at L=10000 (median first-strike round ~20–23, vs round 1
   at book p=0.1 and ~5 at p=0.25) once booms create an advantaged side.

## (a) elim_loss — existential limit (strike%)

| L | p=0.05 | p=0.1 | p=0.25 | signal% (p=0.1) | peace% (p=0.1) |
|---|---|---|---|---|---|
| 12 | 0.0 | 0.3 | 6.7 | 58.4 | 83.4 |
| 50 | 0.0 | 0.0 | 34.3 | 58.6 | 83.5 |
| 200 (book) | 0.3 | 26.7 | 77.3 | 58.7 | 58.9 |
| 1000 | 50.7 | 69.7 | 87.3 | 18.2 | 14.4 |
| 10000 | 57.0 | 43.3 | 21.3 | 0.7 | 0.0 |

Verdict: raising stakes from shipped-like L=12 to book L=200 is itself
what creates the dark forest at p≥0.1, via fear-driven signal collapse
at p=0.25 (signal 60%→18%) and quantal strikes in the pre-peace window
at p=0.1 (median first strike round 1). At L=10000 strike rate
*falls* in p (57→43→21%): with signalling already dead, higher fear
only widens the negative strike gap; the remaining strikes are
low-fear, boom-advantaged opportunism. Existential loss deters the
*fearful* strike but not the *advantaged* one, and it buys zero peace.

## (b) strike_cost (strike%)

| cost | p=0.05 | p=0.1 | p=0.25 |
|---|---|---|---|
| 0 | 0.7 | 35.0 | 84.0 |
| 0.1 | 0.7 | 36.7 | 81.3 |
| 2 (book) | 0.3 | 26.0 | 72.3 |
| 10 | 0.0 | 0.7 | 43.7 |
| 50 | 0.0 | 0.0 | 0.0 |

Verdict: cost/A must reach several tau to matter (cost 2 = 0.57 tau,
cost 10 = 2.8 tau, cost 50 = 14 tau). Free strikes are only modestly
worse than book; the lever is one-sided — expensive strikes stabilise,
cheap strikes do not much destabilise beyond book.

## (c) MAD regime map: leth_equal × retaliation_certainty (strike%)

p=0.1 (p=0.05 is ≤3.7% everywhere — stable across the whole map):

| leth | ret 0 | ret 0.1 | ret 0.5 | ret 1 |
|---|---|---|---|---|
| 0.35 | 2.0 | 0.0 | 0.3 | 0.0 |
| 0.50 | 1.3 | 0.0 | 0.3 | 0.7 |
| 0.80 | 7.0 | 1.3 | 0.3 | 0.0 |
| 0.95 (book leth) | 36.3 | 25.3 | 3.7 | 1.0 |
| 0.99 | 31.7 | 40.7 | 29.7 | 30.3 |
| 1.00 | 43.3 | 41.7 | 43.7 | 38.3 |

p=0.25:

| leth | ret 0 | ret 0.1 | ret 0.5 | ret 1 |
|---|---|---|---|---|
| 0.35 | 14.3 | 12.7 | 5.3 | 3.3 |
| 0.50 | 34.7 | 16.0 | 7.0 | 5.3 |
| 0.80 | 68.3 | 53.0 | 15.3 | 12.3 |
| 0.95 | 77.3 | 76.3 | 70.3 | 55.0 |
| 0.99 | 88.7 | 79.7 | 78.0 | 78.3 |
| 1.00 | 80.7 | 81.7 | 82.0 | 80.0 |

**MAD boundary.** Strike <5% at p=0.1 requires leth ≤0.8 (any ret, except
leth 0.8/ret 0 at 7%) or leth 0.95 with ret ≥0.5. At p=0.25, strike <10%
requires leth ≤0.5 *and* ret ≥0.5; leth 0.8/ret ≥0.5 is near-stable
(12–15%); leth ≥0.95 is unstable at any retaliation certainty, and
leth ≥0.99 is retaliation-proof. This matches the analytic gap table
(`analytic.csv`): retaliation acts only through the failure branch
(1−lm), so deterrence needs weapons that *often fail* plus certain
retaliation — mutual vulnerability, not assured destruction. The pure
variant (all lethality slots equal, `c_mad_pure.csv`, p=0.1) is nearly
identical, so boom-created asymmetry is not driving the map. Note the
book point (0.95, 0.1) sits just outside the stable region at p=0.1 and
deep outside at p=0.25; raising retaliation certainty to 0.5–1 at book
lethality would stabilise p=0.1 (25%→1–4%) but not p=0.25 (76%→55–70%).

## (d) First-strike advantage

Tech asymmetry (strike%; striker-A share at p=0.25 in brackets):

| tech A v B | p=0.05 | p=0.1 | p=0.25 |
|---|---|---|---|
| 1v1 | 1.0 | 26.0 | 77.7 [54%] |
| 2v1 | 0.0 | 3.7 | 49.0 [71%] |
| 3v1 | 0.0 | 0.3 | 32.0 [90%] |
| 1v2 (mirror check) | 0.0 | 2.7 | 42.0 [37%] |

Asymmetry stabilises because the disadvantaged side's strike gap is
deeply negative (−0.47 at book, q=0.1) and the advantaged side fears
little (leth_other=0.5) so it signals/verifies peace (peace% 80–83 at
p=0.1 vs 59 symmetric). Magnitude beyond one tech level matters only
through striker identity (lethality is a step function of tech sign).

Lethality asymmetry at tech 2v1, p=0.25 (strike%; p=0.05 ≈0 and
p=0.1 ≤9.7% across this grid):

| leth_adv \ leth_disadv | 0.1 | 0.35 | 0.5 (book) | 0.8 |
|---|---|---|---|---|
| 0.80 | 15.7 | 22.3 | 33.0 | 66.7 |
| 0.95 | 25.0 | 34.7 | 45.7 | 74.0 |
| 0.99 (book) | 20.7 | 31.3 | 47.0 | 72.0 |
| 1.00 | 22.0 | 35.3 | 44.7 | 75.7 |

Verdict: first-strike lethality is nearly irrelevant (rows flat);
retaliation lethality is the destabiliser (columns steep) — a more
lethal disadvantaged side both strikes more itself and frightens the
advantaged side out of signalling. "Better retaliation" stabilises in
the symmetric MAD map (via certainty) but destabilises here (via
lethality), because certainty only prices the failure branch while
lethality also raises the disadvantaged side's own first-strike value
and the advantaged side's fear.

## (e) Discount × horizon × stakes

Strike% at p=0.1, book L=200 (full p grids in `tables.md`):

| discount \ horizon | 20 | 60 | 200 |
|---|---|---|---|
| 0.9 | 50.3 | 71.3 | 70.7 |
| 0.98 (book) | 55.0 | 24.0 | 30.0 |
| 0.999 | 37.7 | 0.3 | 65.7 |
| 1.0 | 40.3 | 0.7 | 65.3 |

Discount × stakes at horizon 60, p=0.1 (strike%):

| discount \ L | 12 | 200 | 10000 |
|---|---|---|---|
| 0.9 | 6.0 | 75.0 | 0.0 |
| 0.98 | 0.0 | 24.0 | 47.0 |
| 0.999 | 0.0 | 0.3 | 65.0 |
| 1.0 | 0.3 | 1.0 | 63.0 |

Horizon × stakes at discount 0.98, p=0.25 (strike%): horizon 20/60/200
gives L=12: 5.0/4.3/98.0; L=200: 69.3/73.3/94.3; L=10000: 0.7/18.0/53.0.

Verdict: three channels collide. (i) Annuity dilution: decisions see
L/A and cost/A; A spans 8.8 (0.9/20) to 200 (1.0/200). (ii) Signal
premium carries discount^delay: myopia (0.9^8=0.43) halves it and
collapses signalling — hence discount 0.9 destabilises at L=200 but,
with L/A=1000 at L=10000, produces pure hiding (hide 100%, strike 0%).
(iii) Time itself: horizon 20 truncates signal/verify (delay 8 +
verify rounds) and destabilises; horizon 200 lets silence-compounding
(odds ×1.05 per silent round; cheap-talk signals never reduce belief,
and verified-peace agents signal only intermittently) drive beliefs
toward 1 until peace breaks late — median first strike ~round 175 at
discount ≥0.999, and even L=12 strikes 98% by horizon 200 at p=0.25.
Waiting has option value only in the narrow patient-but-not-too-long
window (discount ≥0.999, horizon 60).

## (f) Peace/hide payoffs (strike%, p=0.1)

| peace \ hide | 0.5 | 1.0 (book hide) | 2.0 |
|---|---|---|---|
| 1.0 | 93.3 | 99.7 | 100.0 |
| 1.5 | 60.3 | 92.3 | 99.7 |
| 2.5 (book peace) | 0.0 | 25.0 | 92.7 |
| 5.0 | 0.0 | 0.0 | 0.0 |

At p=0.05 the stable region is peace−hide ≥1.5 (plus 5/2); at p=0.25
only peace 5 with hide ≤1 is stable (0.3–1.3%; 5/2 strikes 46.7%).
Signal/peace fractions track the boundary exactly (stable cells:
signal ~58%, peace ~83%). Verdict: the absolute premium
(peace−hide), scaled by (1−b)·0.8·discount^delay, must beat the
exposure cost; ratio is a misleading summary (ratio 3 at 1.5/0.5
strikes 60%, ratio 2.5 at 5/2 strikes 0%). A comfortable hiding payoff
is itself a dark-forest force: it shrinks the peace premium while
raising the stream put at risk by signalling.

## Threshold p* (strike crosses 50%, first crossing)

| config | p* | strike% at p = .005,.01,.02,.03,.05,.075,.1,.15,.25,.4 |
|---|---|---|
| book | 0.137 | 0,0,0,0,1,4,26,58,74,84 |
| L=12 | >0.40 | 0,1,0,0,0,1,0,1,4,46 |
| L=1000 | 0.047 | 0,0,1,27,54,68,77,79,87,92 |
| L=10000 | 0.021* | 0,16,49,55,58,51,45,36,18,10 |
| cost=0 | 0.130 | 0,0,0,0,0,5,35,60,76,87 |
| cost=50 | >0.40 | 0 across |
| leth 0.35, ret 0.1 | >0.40 | 2,1,1,1,1,0,0,1,7,32 |
| leth 0.5, ret 1 (MAD) | >0.40 | 0,0,0,0,0,0,0,0,6,32 |
| leth 0.95, ret 1 | 0.230 | 0,0,0,0,0,0,1,11,60,82 |
| leth 1, ret 1 | 0.116 | 0,0,0,0,2,4,41,70,81,92 |
| tech 2v1 | 0.285 | 0,0,0,0,0,1,3,11,42,76 |
| peace 5, hide 0.5 | 0.392 | 0,0,0,0,0,0,0,0,0,53 |
| peace 1, hide 2 | <0.005 | 98–100 across |
| discount 0.9 | 0.037 | 0,5,30,43,63,64,76,79,85,89 |

*L=10000 is non-monotone: strike peaks near p≈0.05 and falls to 10% at
p=0.4 (fear deters once signalling is already dead), so p* is a first
crossing, not a phase boundary. Strongest stabilisers by p*: strike
cost 50, low lethality, MAD (0.5/1), low stakes L=12, large peace
premium. Strongest destabilisers: peace≤hide, myopia, existential
stakes at low p.

## Caveats / model artifacts to carry forward

- `analytic_threshold_q` returns inf throughout the book regime (gap
  decreasing in q); do not use it as a strike floor for this model.
- Several effects run through quantal choice with tau=0.1 against EU
  gaps of a few hundredths, repeated over rounds; a deterministic
  (tau→0) variant would show sharper, different boundaries.
- Silence-compounding over long horizons destroys verified peace even
  under frequent cheap-talk signalling (signals never lower belief;
  intermittent arrivals each multiply odds by 1.05). Horizon-200 results
  are substantially this artifact/mechanism, labelled as such.
- Lethality is a step function of tech sign, so tech-gap magnitude
  (2v1 vs 3v1) affects outcomes only via boom dynamics and striker
  identity, not weapon quality per se.
- All results are both-benevolent; p_hostile is belief, not type.
  Malicious-type strikes would add a floor not measured here.
