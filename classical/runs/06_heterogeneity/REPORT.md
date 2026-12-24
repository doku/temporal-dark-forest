# Track 6/8 — Heterogeneity & Deception (book preset)

41 cells × n=800 completed episodes = 32,800. Seeds: disjoint block
1600000+, cell *i* base 1600000+10000*i* (see `config.json`).
`book_preset()` throughout except swept parameters. Wilson 95% CIs for all
proportions are in `summary.csv` (`_lo/_hi`); strike-rate CIs shown inline.
Raw rows in `episodes.csv`; regenerate with `run_heterogeneity.py`.
Individual survival derived from payoff (dead iff payoff < −50, since
elimination = −200); this agreed with `mutual_survival` in 100% of rows.
`striker` is the *first* striker only (retaliation excluded).

Core bug found in piloting (not modified): `run_episode` can raise
`TypeError` in `sorted(inbox)` when two in-flight items tie on
(arrival, kind, sender) and payload dicts get compared. The script logs
and replaces crashed seeds within the cell block; the archived run had
**0 crashes** in 32,800 episodes.

## (a) Mixed reasoning depth — benevolent-forced, prior p

| p | k_A v k_B | strike [95% CI] | 1st striker A / B | surv A / B | payoff A / B | max q A / B |
|---|---|---|---|---|---|---|
| .10 | 0v0 | .077 [.061,.098] | .036/.041 | .963/.959 | 118/117 | .25/.24 |
| .10 | 0v2 | .150 [.127,.176] | .020/.130 | .877/.968 | 90/109 | .24/.29 |
| .10 | 2v0 | .154 [.130,.180] | .133/.021 | .964/.874 | 107/88 | .29/.25 |
| .10 | 1v3 | .198 [.171,.227] | .050/.147 | .854/.941 | 78/97 | .24/.55 |
| .10 | 0v4 | .203 [.176,.232] | .028/.175 | .828/.959 | 72/100 | .24/.54 |
| .25 | 0v0 | .771 [.741,.799] | .380/.391 | .512/.534 | −60/−56 | .36/.36 |
| .25 | 0v2 | .764 [.733,.792] | .366/.398 | .490/.583 | −64/−45 | .36/.62 |
| .25 | 2v0 | .776 [.746,.804] | .421/.355 | .547/.481 | −54/−67 | .62/.36 |
| .25 | 1v3 | .776 [.746,.804] | .389/.388 | .511/.532 | −62/−57 | .63/.62 |
| .25 | 0v4 | .780 [.750,.807] | .360/.420 | .476/.571 | −69/−50 | .36/.62 |

**Verdict: sophistication is a private shield and a public hazard.**
At p=.10 the deeper reasoner strikes first overwhelmingly (pooled
0v2+2v0: sophisticated takes 86% of first strikes, survival .966 vs
naive .876) — but the *pair* strike rate rises with the deeper side's
depth (.077 at 0v0 → .15 at 0v2 → .20 at 1v3/0v4). Being smart protects
you by endangering your partner; mutual sophistication is worse for both
than mutual naivety. At p=.25 everything saturates: strike ≈ .77 for
every pairing (even 0v0 — q = prior = .25 already justifies preemption),
first-striker advantage shrinks (pooled 0v2 sophisticated share 53%),
yet a survival edge persists (.565 vs .486 pooled). Recursion saturates:
max q plateaus ≈ .62 for k≥2 at p=.25 and k≥3 at p=.10; extra depth past
saturation buys nothing.

## (b) Malicious fraction — type draw, prior fixed at book .25

| frac | strike [CI] | mutual surv | 1st striker mal / benev | mal share of strikes | surv mal / benev (agents) | payoff mal / benev | mixed-pair surv mal / benev |
|---|---|---|---|---|---|---|---|
| 0 | .748 [.716,.776] | .259 | .000/.748 | .00 | —/.536 | —/−53 | — |
| .05 | .787 [.758,.814] | .214 | .076/.711 | .10 | .511/.515 | −82/−61 | .512/.214 |
| .10 | .814 [.785,.839] | .189 | .115/.699 | .14 | .511/.490 | −84/−68 | .519/.264 |
| .25 | .858 [.832,.880] | .145 | .326/.531 | .38 | .454/.484 | −94/−70 | .508/.273 |
| .50 | .932 [.913,.948] | .072 | .589/.344 | .63 | .424/.394 | −100/−93 | .511/.234 |

**Verdict: malice is nearly redundant — suspicion does the killing.**
With *zero* malicious agents the strike rate is already .748. Raising
the true malicious fraction 0→.5 only adds .18. At the book point
(frac=.25) 62% of first strikes are benevolent preemptions; even at
frac=.5, 37% are. Pooled survival by type is near-equal (malicious
slightly worse, and worse payoff — no peace stream), but *within mixed
pairs* the malicious side is strongly advantaged (survival ≈ .51 vs
benevolent ≈ .21–.27; malicious takes ~70% of first strikes). Every
mixed pair in (b)/(c)/(e) had a strike (4,060/4,060): over 60 rounds
detection (hazard .06) or signalling eventually exposes someone, and
then someone shoots.

## (c) Deception — type draw p=.25, malicious_signal_prob × credibility

| signals | msp | strike [CI] | mutual surv | mal share strikes | surv mal/benev (agents) | mixed surv mal / benev | mixed mal share 1st strikes | signal frac |
|---|---|---|---|---|---|---|---|---|
| cheap (.85,.85) | 0 | .877 [.853,.898] | .128 | .34 | .446/.449 | .490/.264 | .65 | .127 |
| cheap | .5 | .863 [.837,.885] | .140 | .31 | .270/.493 | .302/.342 | .57 | .235 |
| cheap | 1.0 | .879 [.854,.900] | .125 | .27 | .213/.483 | .248/.399 | .47 | .337 |
| credible (.15,.85) | 0 | .840 [.813,.864] | .164 | .41 | .500/.476 | .551/.220 | .69 | .201 |
| credible | .5 | .805 [.776,.831] | .200 | .44 | .524/.497 | .649/.201 | .76 | .347 |
| credible | 1.0 | .831 [.804,.856] | .175 | .43 | .534/.484 | .636/.219 | .77 | .454 |

**Verdict: false peace works only if peace signals are credible — under
cheap talk it is self-doxing.** With cheap talk, signalling malicious
agents crash their own mixed-pair survival .490→.248 and *raise* their
victim's .264→.399: the signal reveals the deceiver's coordinates on
arrival (`p_detect_signal=1`) while moving beliefs not at all, so the
victim preempts. Strike rate is unchanged (~.87) — deception only
reallocates who dies, toward the deceiver. With credible signals the
sign flips: deceiver mixed survival .551→.636, first-strike share
.69→.77, while the benevolent partner gains nothing (.220→.219, ~78%
die regardless). Credibility itself (msp=0: strike .877→.840, mutual
survival .128→.164) helps mainly via benevolent–benevolent pairs.

## (d) Tremble — benevolent-forced (pure error-driven escalation)

| p | tremble | strike [CI] | mutual surv | payoff/agent | median 1st-strike round | signal frac |
|---|---|---|---|---|---|---|
| .10 | 0 | .231 [.203,.262] | .769 | +79 | 1 | .584 |
| .10 | .01 | .472 [.438,.507] | .537 | +42 | 8 | .607 |
| .10 | .05 | .846 [.820,.870] | .165 | −33 | 16 | .660 |
| .10 | .10 | .974 [.960,.983] | .033 | −75 | 14 | .684 |
| .25 | 0 | .769 [.738,.797] | .233 | −58 | 5 | .180 |
| .25 | .01 | .815 [.787,.840] | .186 | −62 | 6 | .191 |
| .25 | .05 | .961 [.946,.973] | .046 | −86 | 7 | .236 |
| .25 | .10 | .990 [.980,.995] | .014 | −103 | 7 | .237 |

**Verdict: tiny error rates are catastrophic over long horizons.**
A 1% tremble doubles the strike rate at p=.10 (.231→.472); 5% nearly
guarantees war at either prior. Errors compound across ~120
agent-decisions, and the delayed median first-strike round at p=.10
shows late, accumulated accidents rather than early suspicion.
Implementation caveat: tremble replaces the action with a *uniform*
draw over available actions (hide/signal, plus strike if coords known),
so part of the channel is accidental signalling → self-exposure, not
only accidental strikes.

## (e) Prior mismatch — p_hostile = prior, malicious_fraction = true rate

| prior | true frac | strike [CI] | mutual surv | 1st striker mal / benev | surv mal/benev (agents) | payoff benev | mixed surv mal / benev |
|---|---|---|---|---|---|---|---|
| .05 | .25 | .460 [.426,.495] | .542 | .458/.003 | .762/.757 | +54 | .911/.093 |
| .25 | .05 | .807 [.779,.833] | .203 | .060/.748 | .402/.498 | −66 | .423/.333 |
| .50 | .05 | .936 [.917,.951] | .069 | .076/.860 | .516/.402 | −98 | .516/.242 |
| .05 | .50 | .741 [.710,.770] | .261 | .740/.001 | .646/.550 | −14 | .918/.085 |
| .05 | .05 (matched ref) | .094 [.075,.116] | .906 | .092/.001 | .895/.956 | +120 | .917/.083 |
| .50 | .50 (matched ref) | .981 [.969,.989] | .024 | .547/.434 | .372/.388 | −103 | .386/.350 |
| .25 | .25 (matched, = b) | .858 [.832,.880] | .145 | .326/.531 | .454/.484 | −70 | .508/.273 |

**Verdict: over-suspicion is far costlier in aggregate than
under-suspicion — but under-suspicion is fatal conditional on actually
meeting a malicious agent.** Prior .5 vs true .05: strike .936 vs .094
matched, benevolent payoff −98 vs +120; 92% of first strikes are
benevolent false positives. Prior .05 vs true .25: strike *falls* to
.460 (vs .858 matched) and mutual survival rises to .542, because most
benevolent agents meet benevolent partners and stay peaceful — yet in
mixed pairs the benevolent side survives only .093 and essentially
never strikes first (.003 of episodes). Behaviour tracks the prior far
more than the truth: at true frac=.05, strike goes .094/.807/.936 as
prior goes .05/.25/.50. In this model, believing the forest is dark is
what makes it dark.

## (f) Global tau — benevolent-forced (asymmetry not expressible)

Core has a single `tau`, used both for actual quantal choice and inside
the recursion as the modelled other's noise, so calm-vs-jittery pairings
cannot be tested without modifying core — noted as a limitation.

| p | tau | strike [CI] | mutual surv | payoff/agent | max q |
|---|---|---|---|---|---|
| .10 | .01 | .000 [.000,.005] | 1.000 | +135 | .256 |
| .10 | .10 (book) | .249 [.220,.280] | .754 | +75 | .297 |
| .10 | .30 | .854 [.828,.877] | .150 | −72 | .549 |
| .25 | .01 | .291 [.261,.324] | .718 | +52 | .537 |
| .25 | .10 (book) | .756 [.725,.785] | .245 | −55 | .620 |
| .25 | .30 | .955 [.938,.967] | .054 | −100 | .642 |

**Verdict: tau is load-bearing, not a smoothing detail.** Near-
deterministic best response (tau=.01) is peaceful at p=.10 (0/800
strikes) and mostly peaceful at p=.25 (.291); book tau=.1 already
produces .25/.76 strike rates, and tau=.3 near-certain war. Because
tau also enters the recursion, choice noise compounds into feared
preemption q (max q .256→.549 at p=.10) — jitter is interpreted, via
the chain, as hostility.

## Cross-cutting

The drivers rank: prior belief and noise (tau, tremble) ≫ reasoning
depth asymmetry > actual malicious fraction. War at the book point is
mostly benevolent-on-benevolent or benevolent preemption; heterogeneity
(sophistication, malice, deception) mainly reallocates *who* dies and
*who shoots first*, while the aggregate strike rate is set by suspicion
parameters. Deception is the one heterogeneity lever that can backfire
on its user (cheap talk) or entrench advantage (credible signals).
