# Phase B track 5 — Tech-boom deep dive + MAD/lethality + deception/trembling

2026-12-24. Old (`boom_anticipation` alpha=0) vs revised (alpha=1, book
preset), **paired seeds** within each comparison group (same seed0 across
the swept factor and alpha; blocks disjoint across sections/groups, all
fresh 750000+). 498 cells, 285,000 episodes: n=500/cell, n=1000 for
deception/trembling. Benevolent-forced except deception (type draw prob =
prior). Wilson CIs in `cells.csv`; paired-difference CIs (normal approx on
per-seed diffs) in `contrasts.csv` (472 contrasts); full tables in
`analysis.txt`. Core/FINDINGS/MODEL untouched; nothing to GitHub.
Sanity: alpha effect at p_boom=0 is exactly 0.000 in every paired cell.

## Verdict up front

**Anticipation flattens boom-defusing at book constants but does not flip
it — except in two corners, one clean, one already ignited without it.**
(1) Book lethality: boom still defuses at delay 8/20 both priors; alpha=1
roughly halves the defusing slope. (2) **Clean flip:** if a boom is a
lethality jump (leth_equal 0.5 → adv 0.99 / disadv 0.1), alpha=0 boom
defuses (0.096→0.042 at p=0.25, p_boom 0→0.3) while alpha=1 boom ignites
(0.096→0.292). (3) At elim_loss=10000 boom ignites under *both* alphas
(realised asymmetry; strike 0.000 at p_boom=0), and anticipation mainly
shifts the peak to lower p_boom and amplifies it there (+0.55 at
p=0.25/p_boom=0.05), non-monotonically. MAD boundary set is unchanged but
margins erode. Deception and trembling conclusions survive essentially
unchanged; receiver-observed costly signalling behaves like credible
signals for the deceiver.

## 1. Boom sweep (p_boom 0–0.3 × prior × delay) — defusing survives, flattened

Strike rate, delay 8 (p_boom = 0/.005/.02/.05/.1/.2/.3):

| prior | alpha0 | alpha1 |
|---|---|---|
| 0.10 | .272 .266 .260 .236 .220 .196 .166 | .272 .266 .280 .262 .260 .234 .218 |
| 0.25 | .882 .830 .746 .684 .656 .602 .608 | .882 .836 .766 .754 .752 .694 .698 |

Paired slope p_boom 0.3−0: p=0.10/d8 −0.106 [−.133,−.079] (a0) →
−0.054 [−.083,−.025] (a1); p=0.25/d8 −0.274 → −0.184. Alpha effect grows
with p_boom (+0.020 at 0.02 to +0.052/+0.090 at 0.3, p=.10/.25, d8), as
Phase A found, and the alpha1 curve is non-monotone at p=0.25 (dip at
0.2, upturn at 0.3) — do not claim monotonicity. Delay 20: defusing
stronger, alpha effect +0.062/+0.022 at p_boom=0.3 (p=.10/.25), slope
still −0.210/−0.124 under alpha1. Delay 2 is the only near-flip at book
constants: p=0.10 slope a1 +0.014 [−.000,+.028] (base rate only
0.024→0.038); p=0.25/d2 alpha effect at p_boom=0.3 is the largest in the
main sweep (+0.150 [+.107,+.193], 0.494→0.644) yet still well below the
p_boom=0 rate 0.816. Striker tech (pooled p_boom≥0.02): ahead/equal/
behind = .180/.818/.002 (a0) → .213/.785/.001 (a1) — anticipation shifts
striking toward the tech leader; trailers essentially never strike.

**Old conclusion "boom defuses, never ignites": survives at book
constants, weakened** — defusing slope roughly halved, and "never" now
needs the corner qualifications in §3.

## 2. boom_horizon / boom_defence_lag — defence-lag assumption is load-bearing

Delay 8, alpha1, H = 1/2/4/8/20/60. Longer horizon raises strike at low
p_boom and saturates/peaks at high p_boom (non-monotone, as Phase A
warned): p=0.10/p_boom=0.02: 0.242→0.288 (H1→60) vs alpha0 ref 0.240;
p=0.25/p_boom=0.1: peak 0.746 at H4, 0.720–0.722 at H20–60 (a0 ref
0.680); p=0.10/p_boom=0.2: peak 0.214 at H4–8, 0.210 at H60.
`boom_defence_lag=False` (both-boom expectation: own boom counts as
defence) cuts strike sharply at p=0.10 — lagF−lagT −0.082 to −0.152,
pushing *below* the alpha0 reference (e.g. p_boom=0.02/H20: 0.124 vs a0
0.240): anticipation with symmetric defence is pacifying, not igniting.
At p=0.25 the lag effect is smaller (−0.006 to −0.094). **The sign of
the anticipation effect at low prior depends on the defence-lag timing
assumption; that assumption, not alpha, is the load-bearing choice.**

## 3. Corner search — where boom flips to ignition

12 corners × prior .10/.25 × p_boom 0/.05/.2/.3 × alpha. Slope = strike
(p_boom=0.3) − strike(0), paired.

- **Clean anticipation flip — `boom_jump`** (leth_equal 0.5, adv 0.99,
  disadv 0.1; a MAD-stable equal-tech world where explosion is decisive):
  p=0.25 slope a0 −0.054 [−.075,−.033] → a1 **+0.196 [+.156,+.236]**
  (0.096→0.292; alpha effect +0.250 at p_boom=0.3; striker-ahead share
  0.92). At p=0.10 both ≈0 (0.000→0.006): flip needs prior too.
  Mechanism: with equal-tech lethality low, waiting is safe unless the
  other booms — exactly the book's anticipated-explosion logic, and it
  only bites when the lethality *jump* is large. Book table (0.95→0.99/
  0.5) has too little upside jump.
- **Already ignited without anticipation — elim_loss=10000:** strike
  0.000 at p_boom=0 (pure hiding, signal_frac ≈0) → a0 0.744/0.364 and
  a1 0.670/0.452 at p_boom=0.3 (p=.10/.25). Realised asymmetry alone
  ignites (advantaged-side opportunism, striker-ahead 1.00 under a0).
  Anticipation amplifies at low p_boom (p=0.25/p_boom=0.05: a0 0.236 →
  a1 0.786, alpha effect +0.550; striker-ahead share drops to 0.51 —
  equal-tech preemption before any boom) then the alpha1 curve *declines*
  in p_boom (0.786→0.656→0.452); at p=0.10/p_boom=0.3 alpha effect is
  negative (−0.074). Anticipation shifts ignition to lower boom hazard;
  it does not create it here.
- **Saturated-ceiling positives (not flips):** elim1000 p=0.25 (slope
  +0.032 a0 / +0.040 a1, base 0.856), delay20+elim1000 p=0.25
  (+0.068/+0.064), elim1000+peace1.5 and delay20+elim1000+peace1.5
  (slopes +0.02…+0.12 both alphas, base 0.87–0.95). Boom pushes an
  already-ignited world to ~0.98; alpha adds ≤+0.02.
- **No flip:** delay20 (slope a1 −0.180/−0.096), delay40 (−0.088/−0.036;
  alpha effect ≈0 — horizon 60 truncates), peace1.5 (−0.074/−0.022),
  peace1.0 (saturated 1.000), delay20+peace1.5, elim1000 p=0.10
  (−0.122 a1; alpha effect +0.10 but slope stays negative),
  leth_disadv=0.1 alone (−0.058/−0.242 a1; alpha effect up to +0.200 at
  p=0.25/p_boom=0.2 yet defusing survives because equal-tech lethality
  0.95 already ignites at p_boom=0).

**Answer to the flip question:** yes, anticipation flips boom to
ignition pressure in the large-lethality-jump corner (and trivially at
delay2/p=0.10 within noise); high delay and low peace payoff do *not*
flip it (they saturate/truncate); high elim_loss flips boom under both
models via realised asymmetry, with anticipation amplifying at low
p_boom only.

## 4. Asymmetric tech / trailer — survives; leader preempts more

Delay 8. Asymmetry still stabilises (p=0.25, p_boom=0: 1v1 0.890, 2v1
0.292, 1v3 0.302, both alphas identical at p_boom=0); boom from
asymmetry still raises strike toward parity, amplified by anticipation
(2v1 p=0.25 p_boom=0.1: a0 0.592 → a1 0.700, alpha effect +0.108;
non-monotone: a1 falls to 0.660 at p_boom=0.2). **Trailer
strike-before-overtaken: still essentially never.** Trailer-first share
of first strikes at p_boom≥0.02 is mostly post-catch-up;
trailer-before-catchup share ≤0.02 in every alpha1 cell with
p_boom≥0.02 (max 0.06 at p=0.10/2v1/p_boom=0.02, small k). What
anticipation adds is *leader* preemption before catch-up: leader-before-
catchup share at p=0.25/2v1/p_boom=0.1 rises 0.38 (a0) → 0.46 (a1), and
trailer-first share falls 0.53→0.39. The book's "strike before they
overtake you" appears, but executed by the leader, not the trailer.

## 5. MAD / lethality boundary (p=0.25) — boundary survives, margins erode

Original design (leth_equal × retaliation_certainty, adv/disadv 0.99/0.5,
p_boom=0.02). Strike<0.10 cell set is **identical** under both alphas:
{(0.35, ret≥0.1), (0.5, ret≥0.5)}. But every cell shifts up under alpha1
(anticipation prices a boom to adv lethality 0.99): leth0.35/ret0
0.134→0.242 (+0.108); leth0.8/ret1 0.100→0.132 (crosses 0.10; near-stable
region shrinks); book lethality 0.95: ret0.1 0.758→0.788, ret0.5
0.692→0.764, ret1 0.552→**0.706** (+0.154 — certain retaliation deters
much less once a boom can make retaliation irrelevant); leth≥0.99 stays
retaliation-proof (0.77–0.83 both alphas). Stable cells' margins thin
(0.5/ret0.5: 0.052→0.064; 0.5/ret1: 0.048→0.068) but do not cross.
**"MAD needs weapons that often fail + certain retaliation": survives;
add "and no anticipated explosion that bypasses retaliation" — at book
lethality anticipation removes about a third of retaliation's deterrent
value (ret 0.1→1: −0.206 a0 vs −0.082 a1).**

## 6. Deception — survives; observed costly signalling = credible-like

Type draw = prior, malicious_signal_prob (msp) 0/.5/1, n=1000. Note
any-strike is exactly invariant to msp within regime (every mixed pair
strikes in all 60 cells; benevolent pairs unaffected) — deception only
reallocates who dies, as before. Alpha effects on strike are ≤+0.020.

p=0.25, mixed-pair survival (malicious / benevolent), msp 0→1, alpha1
(alpha0 near-identical):

| regime | strike | mal surv | benev surv | mal 1st-share |
|---|---|---|---|---|
| cheap | 0.870 | .467→.236 | .289→.356 | .62→.46 |
| credible (.15/.85) | 0.804 | .536→.661 | .214→.186 | .69→.76 |
| cheap + observed cost5/mult3 | 0.836 | .506→.644 | .225→.194 | .66→.76 |
| credible + observed cost | 0.836 | .506→.647 | .222→.194 | .65→.76 |
| cheap + unobserved cost5 | 0.912 | .464→.225 | .281→.347 | .61→.44 |

Cheap-talk deception still backfires (deceiver survival halved);
credible deception still works. **New: receiver-observed costly
signalling makes deception work like credible signals** (deceiver
.51→.64, partner .23→.19) while overall strike sits between cheap and
credible (0.836 vs 0.870/0.804) — the belief benefit is partly offset by
benevolent signalling suppression from the cost itself; adding credible
likelihoods on top of observed cost changes nothing (identical strike,
near-identical survival). Unobserved cost is worst on both margins
(strike 0.912, deceiver still backfires). At p=0.10 deception is
near-irrelevant in every regime (malicious first-strike share
0.78–0.98, mal survival 0.63–0.91 regardless of msp; cheap-talk backfire
absent: .810→.794) — the original backfire result is a p=0.25
phenomenon. Measurement note: payoff<−50 death inference is invalid in
cost regimes (signal costs alone breach it; up to 992/1000 violations);
survival above uses trace-reconstructed costs
(`fix_deception_survival.py`, strike rates verified identical on rerun,
0 violations after correction).

## 7. Trembling — survives unchanged

Benevolent-forced, n=1000. Strike tremble 0/1%/5%: p=0.10 a0
0.237/0.470/0.876 → a1 0.256/0.492/0.876; p=0.25 a0 0.763/0.825/0.952 →
a1 0.793/0.840/0.952. Alpha effect +0.015…+0.030 at tremble ≤1%, exactly
0.000 at 5% (saturation). Tremble slopes near-identical across alphas
(p=0.10, 1%: +0.233 a0 / +0.236 a1). **"1% tremble doubles strike at
p=0.10; 5% ≈ certain war": survives verbatim under revised model.**

## Survive / move / die

| Original conclusion | Verdict |
|---|---|
| Boom defuses, never ignites (book constants) | **Survives, weakened**: slope ~halved; non-monotone upturns |
| Boom never ignites anywhere | **Dies**: clean flip at large lethality jump (boom_jump p=.25); realised-asymmetry ignition at elim10000 both alphas |
| Nobody strikes before being overtaken (trailer) | **Survives** (≤0.02); leader preemption before catch-up rises under alpha1 |
| Asymmetry stabilises; boom from asymmetry raises strike | **Survives**, amplified (2v1 p=.25/pb.1 alpha eff +0.108) |
| MAD: strike<10% iff leth≤0.5 & ret≥0.5 (p=.25); leth≥0.99 retaliation-proof | **Survives** as a set; margins erode, leth0.8/ret1 crosses 0.10, book-leth retaliation deterrence −0.206→−0.082 |
| Deception backfires cheap / works credible | **Survives** at p=.25; near-irrelevant at p=.10 (new) |
| Costly signalling backfires (unobserved) | **Survives** for unobserved; **moves** for observed: credible-like, deception works, strike between cheap/credible |
| Tremble 1% doubles, 5% ≈ war | **Survives verbatim** |

## Files

`run_study.py` (design+runner), `analyze.py`, `fix_deception_survival.py`,
`config.json` (full preset + all 498 cells + seed design + core sha256
b8f23e84…), `cells.csv` (per-cell rates, Wilson CIs, striker-tech/trailer/
mixed-pair stats), `episodes.csv.gz` (285k slim rows),
`contrasts.csv` (472 paired diffs), `deception_survival_corrected.csv`,
`analysis.txt`, `run.log`.
