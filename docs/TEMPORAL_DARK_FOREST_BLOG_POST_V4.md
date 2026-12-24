# We Were Wrong About the Sign Flip: A Belief-Update Bug, and What Survives It

*Temporal Dark Forest, corrected (v4) — by Jason Wang*

## The correction, first

In earlier versions of this project (papers v2/v3, blog posts v1/v2 —
all still in this repository, bannered historical) I claimed that
when one agent searches for a good strategy much faster than its
counterpart, cooperation improves if feedback is instant but
*collapses* if feedback is even one or two rounds late. A sign flip,
with a "danger zone" at short lag, fixed — I claimed — by calmer
pacing ("burst compute"), 25% disclosure, and similar guardrails.

**That headline is retracted.** It was caused by a bug in my own
simulation code. When an agent received a delayed observation of its
counterpart's move, it judged that move as if it were a response to
the agent's *most recent* actions — actions the counterpart had not
seen yet when it made the move. In plain terms: our agents were
blaming each other for not reacting to news that hadn't arrived.
That systematic misattribution destroyed coordination, more so for
the faster-searching agent, and it looked exactly like "thinking
faster breaks trust under lag." It wasn't thinking speed. It was
bookkeeping.

With the likelihood conditioned on the history the counterpart was
actually responding to, the effect reverses back to boring: faster
search helps, at every delay we tested, by about the same amount.
The rest of this post is what survives the correction, with the
conditions attached to every number and a pointer to the archived
data behind it. The full account is the v4 paper
(`temporal_dark_forest_paper_v4.tex`, correction note in §2).

## The analogy, labelled as analogy

The "Dark Forest" name comes from Liu Cixin's fiction: civilisations
that cannot verify each other's intentions across communication
delay may shoot first. That story motivated the question; it is not
evidence for anything here. I also built a small classical
Dark-Forest-style model, and earlier posts reported that peaceful
agents there fired preemptively 97% of the time under delay and 0%
without it. That switch is also retracted — do not cite it as a
finding: the old model leaked —
agents were handed ground-truth knowledge of their exposure, signals
revealed coordinates faster than the message itself arrived, and
suspicion was inflated by hand-tuned delay coefficients. In the
leakage-fixed model, at the same reference settings (both sides
truly benevolent, prior probability of hostility 0.25, n=500 per
condition), the strike rate is 0.000 at delay 8 *and* 0.000 at delay
0, with peace about 90% of the time in both cases
(`runs/v4_classical/`). Strikes do appear if the prior suspicion is
raised to 0.50 (strike rate 0.800) — in that shipped model, the
driver is how suspicious you start out, not the delay. Payoffs in
that model are constructed constants; treat it as an illustration of
how easily a "result" can be built into the formulas, which, in
hindsight, is the theme of this whole project. Below ("The classical
model, rebuilt faithfully") is what happened when I then built the
book's mechanisms in properly, as a separate, labelled model.

## The setup, in plain language

Two agents repeatedly play a coordination game (a "balanced-pie"
Stag Hunt: cooperating together pays best, playing safe protects
you, and both playing safe collides over a tight shared budget).
Each agent maintains beliefs over a small menu of 25 candidate
strategies for its counterpart, updates those beliefs from observed
moves, and picks its own strategy by searching the menu — the
"fast" agent evaluates 20 candidates per round, the "slow" agent
and the equal-speed baseline evaluate 1 (speed ratio ρ=20). Feedback
about the counterpart's move arrives `d` rounds late. The headline
number, Δ, is how much more (or less) often the pair cooperates
mutually with the fast/slow pairing than with both agents at equal
speed, on the same 500 paired seeds (550000–550499), cooperative
starting strategies, corrected beliefs, and a planner that itself
accounts for the delay. One honest caveat: the fast agent also does
~20× more candidate evaluations, so Δ mixes "faster" with "more
search"; the equal-compute arms below separate those.

## What the bug did, and what survives

Under the buggy beliefs, mutual cooperation at delay 2 collapsed
(sync baseline around 0.53–0.58 instead of ~0.90) and the fast agent
did worse still. Planning *exactly* on those wrong beliefs makes it
worst of all: Δ = −0.144 at d=2 with a delay-aware planner under
legacy beliefs, versus −0.079 with the original planner
(`runs/v4_planner_ablation/`). Precise reasoning on misattributed
evidence is worse than sloppy reasoning on it. That, if anything,
is the real cautionary tale here.

Under corrected beliefs, the canonical result is flat and positive:

- d=0: Δ = **+0.0247** (cooperation 0.911 → 0.936)
- d=1: Δ = **+0.0213** (0.915 → 0.937)
- d=2: Δ = **+0.0214** (0.908 → 0.929)

The change from d=0 to d=2 (−0.0033) is not statistically
distinguishable from zero. Source: `runs/v4_headline/`. Across a
wider map — delays up to 12, speed ratios 2 to 25, 500 pairs per
cell — Δ is positive in all 48 cells tested, roughly +0.005 to
+0.034, saturating around +0.03 once the fast agent searches at
least 8× as often (`runs/v4_queue1_3/`). The old "critical delay"
cell (d=1, ρ=16, Δ=−0.119) is now Δ=+0.033. There is no danger
zone to map, and the various "boundaries" I reported before —
finer strategy grids, smaller steps, faster forgetting, noisier
planning — are moot: there is no lag penalty for them to remove
(`runs/v4_queue1_2/`, `runs/v4_queue2_1/`, `runs/v4_queue2_3/`,
`runs/v4_queue3_4/`).

Equal compute answers the "is it just more search?" question:
giving the *slow* agent the extra search instead (both agents at
10 evaluations, about the same total as the fast/slow pairing)
beats the asymmetric pairing by +0.011 at d=2, and staggering the
two agents' commitment by one round is the best arrangement tested
at every delay (`runs/v4_equal_compute_fixed/`). Asymmetry itself
is not harmful; search helps, and sharing it helps more.

## Pacing and disclosure, honestly

"Burst compute" — my old #1 mitigation — was never compute-matched
as coded, and almost all of its apparent rescue was simply freezing
strategy changes most rounds. Renamed honestly as commit pacing, it
does have a real effect, but with the opposite sign pattern to the
old story: pacing the fast agent helps at zero delay (+0.018 over
unpaced fast search), is neutral at d=1, and slightly *hurts* at
d=2 (−0.005). At d=2 under corrected beliefs, 14 of the 15 original
"mitigations" are significantly worse than doing nothing
(`runs/v4_queue4_mitigations/`). There is nothing left to mitigate,
so the guardrails mostly get in the way.

Disclosure fares no better. The "25% disclosure" arm was an oracle:
on 25% of rounds both agents' beliefs were set to the counterpart's
true current strategy, instantly, bypassing the delay. Under
corrected beliefs that *lowers* absolute cooperation (async
cooperation down 0.022–0.028 at d=1–2 versus no disclosure,
n=500, `runs/v4_queue3_1/`); it only widened the fast–slow gap by
hurting the equal-speed baseline more. I am not going to repeat
the old advice that deployed systems should pace themselves or
disclose more on the basis of this work. The corrected results do
not support it.

## What still genuinely hurts (small, specific, not a sign flip)

A few negative effects survive, each in its own scoped conditions:
selecting among memory-1 strategies, faster search costs about
0.3–0.5 percentage points at d≥2 against a 94.5% cooperation ceiling
(`runs/v4_queue2_2/`); with an abundant shared pie and noisy
execution costs, faster search is genuinely harmful (−0.227 at
d=2, `runs/v4_robustness/`); in a shared-resource game the fast
agent drains the pool slightly faster at every delay including
zero (`runs/v4_resource/`); an extreme *perceived* penalty for
being suckered makes faster search harmful at zero delay (−0.131)
and, oddly, beneficial under delay (+0.081, perceived-only stakes,
`runs/v4_queue3_3/`); and 15% action-flip noise makes speed harmful
at zero delay (−0.024, `runs/v4_queue3_2/`). In networks, the
pre-specified cascade criterion is met in 0 of 6 cells; the
spillover to indirect neighbours is a tiny benefit
(+0.0004…+0.0021, `runs/v4_queue5_1/`). None of these is "delay
flips the sign of speed." Several are zero-delay effects that the
old framing would have misread.

## The classical model, rebuilt faithfully — and what actually drives it

First, why the shipped classical model above never produced the
book's chain of suspicion. It turns out the recursion in that code
is a binary switch, not a compounding amplifier: suspicion is either
your starting prior or 1.0, nothing in between, because "will they
preempt me?" was computed as a deterministic yes/no. One level of
"I think you think…" does something; levels two, three, and four
change literally nothing. Silence carried no evidence by
construction, and signalling paid a peace bonus whether or not peace
was ever verified. So benevolent pairs only strike once the starting
prior crosses a threshold of about 0.478 (strike rate 0.000 at prior
0.46 and below, 0.596 at 0.48, 0.810 at 0.50; delay 8, n=500 per
cell). A discontinuity, not a spiral of doubt.

So I built a second, clearly labelled model that takes the book's
mechanisms seriously ([`classical/MODEL.md`](../classical/MODEL.md),
results in [`classical/FINDINGS.md`](../classical/FINDINGS.md)):
probabilistic recursive beliefs that *can* compound, cheap-talk
signals that prove nothing, silence that counts as ominous evidence,
no peace payoff until contact is mutual, sustained, and verified,
and — after a revision — the anticipated tech explosion priced into
the decision, not just realised after the fact. Both sides truly
benevolent, delay 8, and the other constants as documented there.
That model does ignite: strike rate 0.001 at prior 0.05, **0.254 at
prior 0.10, 0.815 at prior 0.25** (n=1000), with the 50% threshold
at a prior of about **0.127**, versus about 0.472 for the shipped
model run as a direct comparator. (0.472 is an episode-rate
threshold; the 0.478 above is the shipped model's analytic belief
threshold. Different statistics, close numbers, easy to conflate —
hence this parenthesis.)

But here is the part I did not expect: when I varied everything at
once to see what actually moves the strike rate, the book's
signature mechanisms were near the bottom of the list. The big
drivers were choice noise (how randomly agents pick among their
options), the peace payoff, the resource gain from killing, the
prior itself, and the cost of striking. Silence-as-evidence, signal
credibility, and reasoning depth were marginal — pairs with *no*
recursive reasoning at all still strike 0.756 of the time at prior
0.25, so the chain is the margin, not the engine. Delay, marginal
before the revision, became weak-but-real once boom anticipation
coupled to it. In other words: build the Dark Forest faithfully and
it burns, but in this model it mostly burns because of payoff
geometry and noise, with recursive doubt setting the stage. And the
noise really is load-bearing: turn it nearly off and the moderate-
prior strikes largely vanish. Every constant here is assumed, none
measured, so this is a map of one constructed model's corners — not
evidence that the book is right about anything, and not evidence
about real civilisations.

Three smaller results, each only with its conditions attached.
Anticipating the tech boom does not flip the earlier "boom defuses"
result at the book-like constants: it halves the defusing effect
but realised asymmetry still calms things down, and it only flips
in corners — a huge lethality jump, or existential stakes. The side
that is behind still never strikes before catching up; anticipation
mainly makes the *leader* more trigger-happy. In populations,
broadcast signalling cascades with no malicious civilisation at all:
at prior 0.10, someone strikes in every run once there are five or
more civilisations, with roughly 62% eliminated — and that survives
turning the choice noise off, so it is equilibrium preemption, not
random tail draws. Finally, whether verified peace can hold sits on
a cliff that is uncomfortably close at prior 0.10 (the preset sits
only about 15% above it, and boom anticipation eats about half that
margin) but comfortably distant at prior 0.25; below the cliff,
pairs hide, get passively detected, and strike immediately — again,
not silence slowly compounding. The retracted 97%→0% switch stays
retracted; nothing in this section revives it.

## What this does not prove

These are stylised Bayesian agents with a 25-strategy menu and a
12-step planner, in one family of coordination games with
constructed payoffs. No language-model agents were run. Nothing
here shows what real AI systems, organisations, or civilisations
do under delay, and the Dark Forest remains fiction that motivated
a question, not a finding. The classical models above — shipped null
and book-faithful variant alike — are constructed analogies; the
variant igniting at moderate priors is a property of its assumed
constants (choice noise especially), not a validation of the book.
What the corrected work does document, within its scope, is a
failure mode worth checking in any system
that learns about a counterpart from delayed feedback: if you
score stale observations against your current behaviour instead of
the behaviour they were responding to, you will manufacture
distrust out of bookkeeping — and reasoning more precisely on top
of that error makes it worse, not better.

## How we caught it, and how to check us

An audit of v3 (claim consistency, compute accounting, cloned
simulators) flagged that the burst arm wasn't compute-matched and
that numbers had been spliced across conditions; settling checks
then isolated the belief-context error by toggling only the
conditioning history on matched seeds. Every v4 experiment was
rerun under corrected beliefs on fresh seeds, with pair-level data
archived: each `runs/v4_*/` folder contains `config.json` (script,
parameters, seed ranges), `pair_deltas.csv` (one row per paired
comparison), and `summary.json`, so every number in this post can
be recomputed from the archive without rerunning anything, or
rerun from the scripts (see `REPRODUCING.md`; 83 unit tests,
including regression tests that pin the legacy behaviour so the
bug stays reproducible as history, clearly labelled). Legacy
results are kept, bannered retracted/historical, rather than
deleted — including this post's predecessors. If you replicate
this and find another bug, that is the system working; please say
so.

## What's next

Open questions, not promised results: whether the flat benefit
survives richer agent classes and games; a properly designed
disclosure channel (not an oracle); whether anything here
transfers to language-model agents, which would need its own
pilot and its own correction-first write-up if it goes wrong; and,
in the classical variant, asymmetric choice noise, probabilistic
verified peace, and broadcast costly signalling, which
`classical/FINDINGS.md` lists as still open.
