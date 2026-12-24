# Temporal Dark Forest, Corrected: Faster Search Helps Coordination Under Delayed Feedback When Beliefs Are Conditioned on the Right History (`v4`)

Reproducible simulation code, pair-level CSV outputs, and the v4 paper
([`docs/temporal_dark_forest_paper_v4.tex`](docs/temporal_dark_forest_paper_v4.tex);
plain-language post:
[`docs/TEMPORAL_DARK_FOREST_BLOG_POST_V4.md`](docs/TEMPORAL_DARK_FOREST_BLOG_POST_V4.md))
studying two stylised 25-policy Bayesian agents in a repeated
balanced-pie Stag Hunt when feedback arrives with a delay of `d` rounds
and one agent searches its policy space faster than the other (speed
ratio `ρ`). No large-language-model agents were run; nothing here is a
claim about deployed AI systems choosing anything. A separate,
clearly labelled classical Dark Forest study (shipped model as null,
plus a new book-faithful variant in [`classical/`](classical/)) is
summarised below; it is an analogy with constructed constants, not
evidence about civilisations and not a validation of the fiction that
motivated it.

## Correction notice — read this first

**The v2/v3 headline is retracted.** Earlier versions reported a sign
flip: faster search helps cooperation at zero delay but harms it under
short lag, with a critical delay `d*=1`, a danger zone, a
burst-compute mitigation ranked first, and a classical 97%→0% strike
switch (**retracted — do not cite it, or the legacy-oracle 0.994
strike rate below, as a finding**). All of that was produced under a
**belief-update bug**: under
delay, agents conditioned the likelihood of a delayed observation on
their own most recent action history (`hist_self[send_round-1]`)
instead of the history the opponent was actually responding to
(`hist_self[send_round-1-d]`), so stale moves were systematically
misattributed. The classical switch additionally came from an
oracle/leakage model (ground-truth exposure, hand-inflated suspicion).
With beliefs conditioned on the correct history, the sign flip, the
`d=2` harm, `d*=1`, and the burst ranking all disappear (below).
v2/v3 papers are retained, bannered, in
[`docs/archive/`](docs/archive/) (`SUPERSEDED_paper_v2.md`,
`SUPERSEDED_paper_v3.md`); blog v1/v2 and the results archive stay in
`docs/` with historical banners prepended. Legacy run folders under
`runs/` (non-`v4_` prefixes) are **retracted/historical** unless a v4
document explicitly re-derives a number from a `runs/v4_*` folder.
Every Stag Hunt number below names its `runs/v4_*` source; classical
numbers name theirs in [`classical/FINDINGS.md`](classical/FINDINGS.md)
(design: [`classical/MODEL.md`](classical/MODEL.md)).

## Key finding (corrected)

**Thesis (scoped):** in this agent class and game family, faster
search helps coordination at every delay tested when beliefs are
conditioned on the right history; the documented risk is
**misattribution under delay** — updating a model of a counterpart as
if stale feedback were current — not search speed itself.

Canonical headline (conditions box below; cooperative initialisations,
fixed beliefs, delay-aware planner, `n=500` pairs/cell, seeds
550000–550499; Δ = async − sync mutual-cooperation rate, paired;
seed-clustered bootstrap 95% CIs; declared Holm family `m=3`
{Δ(0), Δ(2), interaction}, Δ(1) descriptive;
source: [`runs/v4_headline/headline_table.md`](runs/v4_headline/headline_table.md),
pair data `runs/v4_headline/pair_deltas.csv`):

| d | Δ(d) [95% CI] | sync MC | async MC | p_Holm (m=3) |
|---:|---|---:|---:|---:|
| 0 | **+0.0247** [+0.0179, +0.0315] | 0.911 | 0.936 | 0.00015 |
| 1 | **+0.0213** [+0.0164, +0.0265] | 0.915 | 0.937 | — (descriptive) |
| 2 | **+0.0214** [+0.0169, +0.0261] | 0.908 | 0.929 | 0.00015 |

Interaction Δ(2)−Δ(0) = **−0.0033** [−0.0112, +0.0047], `p=0.414`
(not significant): the benefit is flat across delay, neither growing
nor flipping. Caveat that travels with every Δ in this repo: async
`ρ=20` vs sync is also ~20× the fast agent's candidate evaluations
(capped at the 25-policy space), so Δ is a search-intensity effect
until the equal-compute controls below are folded in.

### Canonical conditions

Unless a number flags its deviation inline, it uses: balanced-pie
Stag Hunt, pie `R=1.6`, action costs `C=0.5`, `D=1.0`, base payoffs
CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2) before the pie squeeze;
`ρ=20` (sync = 1 candidate evaluation/agent/round; async fast agent
20, slow agent 1); 5×5 policy grid `(p_C, p_D) ∈ {0, 0.25, 0.5, 0.75, 1}²`
(25 policies), `p_init=0.5`, uniform prior; policy-change hazard
`h=0.08`/round; tremble `ε=0.02`; switching cost `c_switch=0.35`;
planner lookahead 12, discount 0.95; horizon `T=240`; delivery: an
action at round `t` arrives at the start of `t+1+d`; beliefs fixed
(context `hist_self[send_round-1-d]`); canonical planner delay-aware
(exact lagged-reaction rollout). Cooperative population = TFT/TFT,
ALL_C/TFT, GENEROUS/TFT, CAUTIOUS/CAUTIOUS. Full box, verified
against code: `runs/v4_headline/headline_table.md`.

## Pillars of the v4 evidence

| # | Pillar | Corrected result (conditions attached) | Source |
|---|---|---|---|
| 1 | Headline + planner ablation | Δ above; zero-delay-planner comparator +0.0247/+0.0228/+0.0321 (interaction +0.0074) — delay-aware planning shrinks the d=2 benefit, never flips it. Under *legacy* beliefs the delay-aware planner makes harm worse: d=2 Δ −0.1436 [−0.1776, −0.1103] vs −0.0788 zero-delay (exact planning on misattributed beliefs amplifies the error). Symmetric population same pattern. n=500/cell, seeds 550000–550499. | `runs/v4_headline/`, `runs/v4_planner_ablation/` |
| 2 | Boundary map (no harm region) | Delay×speed heatmap: Δ positive in all 48 cells (d∈{0,1,2,3,4,6,8,12} × ρ∈{2,4,8,16,20,25}, R=1.6, n=500/cell, seeds 500000–500499; range +0.005…+0.034, 47/48 Holm-significant); legacy d=1/ρ=16 Δ=−0.119 becomes +0.033. Matched coverage: Δ positive in all 16 cells (5×5/7×7/9×9, coverage 0.25–0.80, d∈{0,2}). Balanced-pie: Δ positive at both distinct R conditions, d∈{0,2,8} (R∈[1.5,2.0) is one condition). Queue-2/3.4 thresholds (η≤0.30, h≥0.20, σ_plan≥0.10) are moot — no lag penalty to remove; Δ≥0 essentially everywhere. | `runs/v4_queue1_3/`, `runs/v4_queue1_2/`, `runs/v4_balanced_pie/`, `runs/v4_queue2_1/`, `runs/v4_queue2_3/`, `runs/v4_queue3_4/` |
| 3 | Equal compute, pacing, disclosure — nothing left to mitigate at d=2 | 26 arms × d∈{0,1,2} × n=500, seeds 530000–530499, symmetric inits, zero-delay planner. Async−sync +0.0251/+0.0325/+0.0356. Reallocating search to the slow agent wins: both10 (total evals ≈ async) − async = +0.0114 at d=2; staggered commit is the best arm at every delay (+0.0178 vs async at d=2). Fast-agent commit pacing (the honest form of "burst compute"; name retired) helps at d=0 (+0.0177), is neutral at d=1, hurts slightly at d=2 (−0.0052); search concentration adds nothing over pure cooldown. 14/15 original queue-4 mitigations are significantly *worse* than doing nothing at d=2. Oracle disclosure (shared instantaneous reveal) lowers absolute cooperation monotonically (25% reveal: async MC −0.022…−0.028 vs 0% at d∈{1,2}, n=500, seeds 520000–520499) and widens Δ only by hurting sync more — not a mitigation. | `runs/v4_equal_compute_fixed/`, `runs/v4_queue4_mitigations/`, `runs/v4_queue3_1/` |
| 4 | Classical baseline (analogy, leakage-fixed) | At the archived reference point (d=8 vs d=0, p_boom=0.02, p_hostile=0.25, k=(2,2), both truly benevolent, n=500/condition): fixed-model strike rate 0.000 [0.000, 0.008] at both delays (legacy oracle: 0.994 at d=8 — **retracted/historical, not a finding**); peace fraction 0.900/0.909. Strike rate is 0.000 in all 48 core-grid cells at the reference prior; at p_hostile=0.50 the fixed model strikes at 0.800 under those archived conditions — the driver is the prior crossing the shipped model's binary-preemption threshold (binding threshold ≈0.478; see Classical section below), not delay. Constructed payoffs; illustrative only. | `runs/v4_classical/`, `classical/FINDINGS.md` |
| 5 | Surviving harms (real, scoped — none is a delay sign flip) | Adaptive memory-1 selection: Δ −0.0032 (d=2), −0.0054 (d=4), ρ=7, n=160/cell, sync MC≈0.945 ceiling. Abundant pie R≥2.0 with execution-cost jitter σ_exec=0.15: Δ −0.1208 (d=0), −0.2274 (d=2). Resource game: small negative ΔMC in 8/9 cells (fast agent burns the shared pool; noop rates 0.88–0.99), all delays incl. d=0. Extreme *perceived* sucker penalty CD_fast=−2: Δ −0.131 at d=0, reversing to +0.081 at d=2 (perceived-only stakes). Extreme flip noise 15% at d=0: Δ −0.024. Network cascade criterion met in 0/6 cells; one-fast indirect Δ is +0.0004…+0.0021 (tiny benefit). | `runs/v4_queue2_2/`, `runs/v4_robustness/`, `runs/v4_resource/`, `runs/v4_queue3_3/`, `runs/v4_queue3_2/`, `runs/v4_queue5_1/` |

Exploratory / robustness arms not in the pillars (asymmetry of delay
does nothing: Δ +0.022…+0.034 for all 8 (d_fast, d_slow) pairs,
`runs/v4_queue3_3/`; sensitivity sign flips 0/11 distinct configs,
holdout d=2 Δ +0.0342, `runs/v4_robustness/`, `runs/v4_solidification/`)
are reported with their conditions in the paper; do not quote them
without those conditions.

## Classical Dark Forest: shipped null vs book-faithful variant

Two distinct classical models, kept separate. Neither validates the
book, and neither is evidence about real civilisations: every
constant is assumed, none empirical, so this maps a model's corners.
Design: [`classical/MODEL.md`](classical/MODEL.md); full results,
including the 2026-12-24 revision (anticipated tech boom priced into
expected utility, `alpha=1` in the book preset; `alpha=0` reproduces
the pre-revision model exactly):
[`classical/FINDINGS.md`](classical/FINDINGS.md). Numbers below are
the revised ones unless labelled pre-revision; superseded
pre-revision numbers in `classical/FINDINGS.md` are marked there.

**The shipped fixed model has no chain of suspicion.** Its recursion
is a binary switch, not a compounding amplifier: suspicion
`q ∈ {b_hostile, 1.0}` exactly, because the preemption term is a
deterministic 0/1 best-response prediction. There is one real step
(k=0→k=1, "they might preempt me"); k=2, 3, 4 change nothing. Silence
is uninformative by fiat, and signalling pays an unverified peace
bonus. The binding strike threshold is ≈**0.478** (the modelled
other's threshold; equal-tech `q*_min = 0.484` at exposure ≈0.47).
Simulation matches (delay 8, k=(2,2), n=500/cell): strike rate 0.000
at prior p ≤ 0.46, 0.596 at p = 0.48, 0.810 at p = 0.50 — a
discontinuity, not a ramp. (The archived `runs/v4_classical/`
reference point in pillar 4 gives 0.000 at p_hostile=0.25 at both
d=0 and d=8 and 0.800 at p_hostile=0.50 under its conditions; the
small difference from 0.810 is conditions/seeds, not a second
result.) The old 97%→0% delay switch and the legacy-oracle 0.994
remain retracted leakage artefacts, above.

**A new, labelled book-faithful variant does ignite — mostly for
non-book reasons.** Probabilistic level-k beliefs (recursion can
compound), cheap-talk signals, silence as evidence
(`silence_lr=1.05`), no unverified peace bonus (peace only after
mutual, sustained, verified contact), anticipated boom in EU
(`alpha=1`), choice noise `tau=0.1`, k=2, elimination loss L=200,
equal-tech lethality 0.95, retaliation certainty 0.1, delay 8, both
sides truly benevolent. Revised headline: strike rate **0.001 /
0.254 / 0.815** at prior **0.05 / 0.10 / 0.25** (n=1000); threshold
p* (strike rate = 0.5) ≈ **0.127**, versus shipped-null p* ≈
**0.472** from the direct shipped comparator (`run_shipped_null()`).
Note 0.472 (an episode-rate threshold) and 0.478 (the analytic
belief threshold above) are different statistics, not two estimates
of one number. The pre-revision p* ≈ 0.131 is superseded.

What actually moves the strike rate (global sensitivity, 400 LHS
sets, pre-revision ranking; revision leaves the top drivers in
place): **choice noise tau +0.48, peace payoff −0.43, resource gain
+0.31, prior +0.25, strike cost −0.18**. The book's signature
mechanisms are marginal over the sampled ranges: silence-as-evidence
+0.01, signal credibility +0.03, reasoning depth k −0.03 (k=0 pairs
still strike 0.756 at p=0.25 in the revision — the chain is the
margin, payoff geometry and noise do most of the work). Delay was
+0.07 pre-revision and is weak-but-significant in the revision via
boom-horizon coupling; elimination-loss stakes rise in rank (6→3)
once boom anticipation scales with stakes. Tau is load-bearing
throughout: near the deterministic limit the picture changes sharply
(e.g. pre-revision tau=0.01, p=0.10: strike 0.000).

Three scoped results worth quoting only with their conditions:

- **Anticipated tech boom does not flip boom-defusing at book
  constants.** Pricing the boom into EU halves the defusing slope
  (p=0.25, p_boom 0→0.3: −0.274 → −0.184) but realised asymmetry
  still defuses, even at `alpha=2`. It flips only in corners: a
  large lethality jump (slope −0.054 → +0.196) and existential
  stakes. The trailer still never strikes before catch-up;
  anticipation raises *leader* preemption instead. The
  boom-defence-lag timing assumption is load-bearing — removing it
  reverses anticipation's sign.
- **Broadcast cascades need no malicious civilisation.** Broadcast
  signalling, prior 0.10, zero malicious: any-strike 1.00 at N≥5,
  ~62% of the population eliminated (pre-revision population track).
  The revision shows this is equilibrium preemption, not choice-noise
  tail ignition: it survives tau→0 (N=25 elimination 0.615→0.608).
  Directed pairwise signalling delays/shrinks cascades and its
  cascade mostly dies at tau→0.
- **The verification cliff is fragile at p=0.10, robust at p=0.25.**
  Critical verification probability (strike = 0.5) is 0.489 / 0.711 /
  none at p = 0.05 / 0.10 / 0.25; at p=0.10 the contour is roughly
  `verify·(peace−hide) ≈ 1.0` and the book preset's premium (1.20)
  sits only ~15% above it (verify margin −0.089, peace margin
  −0.22), with boom anticipation consuming about half that margin.
  Below the cliff the mechanism is hide → passive detection →
  immediate strike, not silence compounding.

In short: build the book's mechanisms in faithfully and benevolent
pairs do strike each other at moderate priors — but in this model
the ignition is bought mainly by choice noise, payoff geometry,
resource gain, prior, and strike cost, while recursive doubt, ominous
silence, and delay mostly set the stage. That is a statement about
this constructed model, not about the book's plausibility or any real
civilisation.

## Simulation-count accounting (honest units)

There is **no summed total**: units differ (pairs, pair-rows across
cells, episodes, encounters), the same seed pairs are reused across
cells within an experiment, and some folders are views of the same
run (headline ⊂ planner ablation; queue-4 and equal-compute are one
39,000-episode run). The v3 unit-mixed aggregate is retracted.
Per-experiment accounting (pair-rows = rows in the archived pair-level
CSV; `n`/cell and seeds from each folder's `config.json`):

| Experiment | Design (cells × n/cell) | Pair-rows archived | Seeds | Source |
|---|---|---:|---|---|
| Canonical headline | 3 delays × 500 (canonical arm; folder also holds zero-delay comparator) | 3,000 | 550000–550499 | `runs/v4_headline/pair_deltas.csv` |
| Planner ablation | 16 cells × 500 | 8,000 | 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv` |
| Queue 1.3 heatmap | 56 cells (incl. ρ=1) × 500 | 28,000 | 500000–500499 | `runs/v4_queue1_3/pair_deltas.csv` |
| Queue 1.2 matched coverage | screen 10 cells × 200 + holdout 6 cells × 500 | 5,000 | 501000–501199, 502000–502499 | `runs/v4_queue1_2/pair_deltas.csv` |
| Balanced-pie sweep | 6 distinct cells × 512 pairs (64 seed clusters) | 3,072 | 503000–503063 | `runs/v4_balanced_pie/pair_deltas.csv` |
| Queue 2.1 step size η | 20 cells × 60 | 1,200 | 510000–511199 | `runs/v4_queue2_1/pair_deltas.csv` |
| Queue 2.2 memory-1 | adaptive 4 cells × 160 (self-play descriptive, separate) | 640 | 511200–513999 | `runs/v4_queue2_2/pair_deltas.csv` |
| Queue 2.3 hazard | 24 cells × 120 | 2,880 | 514000–516879 | `runs/v4_queue2_3/pair_deltas.csv` |
| Queue 3.4 σ_plan | 18 cells × 120 | 2,160 | 516880–519039 | `runs/v4_queue3_4/pair_deltas.csv` |
| Queue 3.1 transparency | 21 cells × 500 (both belief arms per row) | 10,500 | 520000–520499 | `runs/v4_queue3_1/pair_deltas.csv` |
| Queue 3.2 channel noise | 24 cells × 500 (both belief arms per row) | 12,000 | 521000–521499 | `runs/v4_queue3_2/pair_deltas.csv` |
| Queue 3.3 asymmetry | 17 cells × 500 (both belief arms per row) | 8,500 | 522000–522499 | `runs/v4_queue3_3/pair_deltas.csv` |
| Queue 4 mitigations | 18 arms × 3 delays × 500 | 27,000 | 530000–530499 | `runs/v4_queue4_mitigations/pair_deltas.csv` |
| Equal-compute / pacing | 14 arms × 3 delays × 500 (same run as queue 4) | 21,000 | 530000–530499 | `runs/v4_equal_compute_fixed/pair_deltas.csv` |
| Queue 5.1 networks | per `config.json` (3 topologies × delays × arms) | 4,320 | 540000–540119 | `runs/v4_queue5_1/pair_deltas.csv` |
| Robustness | jobs 1–3, distinct configs only (11 sensitivity, 3 smooth regimes) | 3,088 | 541000–543009 | `runs/v4_robustness/pair_deltas.csv` |
| Solidification | holdout n=500/delay; mechanism n=100; grid/jitter n=80 | 1,520 | 544000–547079 | `runs/v4_solidification/pair_deltas.csv` |
| Resource game | 9 headline cells × 50 pairs | 450 | 548000–548024 | `runs/v4_resource/pair_deltas.csv` |
| Classical (fixed vs legacy) | core 48 cells × 100 + ablations n=500; 18,600 episodes | 9,300 paired rows | 560000–569299 | `runs/v4_classical/pair_diffs.csv` |

Legacy (retracted/historical) folders — `runs/queue_*/`,
`runs/settling_*/`, `runs/classical_dark_forest/`, pilots, etc. — are
kept for provenance and legacy-mode reproduction only; their counts
are not part of the v4 evidence base. The book-faithful classical
study under `classical/` is likewise not in the table above and not
summed into any total: `classical/FINDINGS.md` reports ~500k episodes
across its eight pre-revision tracks plus six revision rerun tracks,
with per-track reports under `classical/runs/`.

## Quick start

Pure Python 3.10+ standard library for simulations (v4 runs recorded
under Python 3.12.3 in each `config.json`); `matplotlib` only for
figures (`requirements.txt`).

```bash
python3 -m unittest discover -p 'test_*.py'   # 83 v4 tests
```

The book-faithful classical model lives in `classical/`
(`classical/book_dark_forest.py`, design in
[`classical/MODEL.md`](classical/MODEL.md), results in
[`classical/FINDINGS.md`](classical/FINDINGS.md); its revised core
reports 20/20 tests there — see that file rather than assuming the
83 above includes it).

Reproduce the canonical headline / planner ablation (writes
`runs/v4_headline/` + `runs/v4_planner_ablation/`; equivalence gate
first with `--check-only`):

```bash
python3 runs/v4_planner_ablation/run_v4_planner_ablation.py --check-only
python3 runs/v4_planner_ablation/run_v4_planner_ablation.py
```

Other v4 entry points, legacy-mode flags, and overwrite warnings:
[`REPRODUCING.md`](REPRODUCING.md). In short: v4 scripts default to
`belief_context="fixed"` and to their `runs/v4_*` folder;
`--belief-context legacy` (where offered) reproduces the retracted
behaviour and must be pointed at a scratch output directory, never at
the archived legacy folders. The classical script is the exception:
`classical_dark_forest.py --mode` defaults to `legacy` (the archived
oracle model); the v4 classical evidence comes from
`python3 v4_classical.py`.

> **Warning:** reruns overwrite `runs/` outputs in place. Work in a
> copy or a clean checkout you can diff against the archive.

## How to verify a number

Every v4 claim traces to a run folder containing `config.json`
(script, parameters, seed ranges, belief context), `pair_deltas.csv`
(one row per paired comparison, full precision), and `summary.json`.
Worked example: Δ(2)=+0.0214 is the mean of `diff` over the
canonical-arm, d=2 rows of `runs/v4_headline/pair_deltas.csv`, with
conditions in `runs/v4_headline/config.json` and the table in
`runs/v4_headline/headline_table.md`. The claim→source discipline is
documented in
[`docs/v4_claim_source_table.md`](docs/v4_claim_source_table.md).

## Repository layout

- `docs/temporal_dark_forest_paper_v4.tex` — current (v4) paper source
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST_V4.md` — current blog post
- `docs/archive/` — v2/v3 papers, SUPERSEDED banners (historical)
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST.md` (v1),
  `docs/TEMPORAL_DARK_FOREST_BLOG_POST_V2.md` / `.html` (v2),
  `docs/TEMPORAL_DARK_FOREST_RESULTS_ARCHIVE.md` — historical,
  bannered in place; do not cite as current
- `docs/v4_claim_source_table.md`, `docs/v4_related_work.md`,
  `docs/v4_readme_blog_outlines.md` — v4 scaffolding / verification
- `runs/v4_*/` — v4 evidence (fixed beliefs unless labelled legacy arm)
- `runs/` (non-`v4_`) — legacy archive, retracted/historical
- `classical/` — book-faithful Dark Forest variant (labelled new
  model; shipped fixed model is its null comparator):
  `classical/MODEL.md` (design/assumptions register),
  `classical/FINDINGS.md` (results incl. 2026-12-24 revision;
  superseded numbers marked), `classical/book_dark_forest.py`,
  `classical/test_book_dark_forest.py`, `classical/runs/`
  (per-track reports), `classical/figures/`
- `REPRODUCING.md` — fixed vs legacy reproduction instructions
- `CHANGELOG.md` — version history incl. the v4 correction entry
- `CITATION.cff` — citation metadata (version 4.0 = v4 correction)

## Limitations (short form)

One agent class (25-policy Bayesian agents with a 12-step planner),
one game family (balanced-pie Stag Hunt and variants), constructed
payoffs, no LLM agents, no human subjects. Δ confounds search speed
with search intensity except in the equal-compute arms. Several
boundary arms keep audited design quirks (flat switch cost vs η,
oracle disclosure, perceived-only stakes, topology/degree confound in
networks) — each is labelled where its number appears. Both
classical models (shipped null and book-faithful variant in
`classical/`) are analogies with constructed, non-empirical
constants — choice noise tau is load-bearing in the variant — not
evidence about civilisations or AI systems, and not a validation of
the fiction. Full list: paper §Limitations and
`classical/FINDINGS.md` §Limitations.

## License

MIT for code; CC-BY-4.0 for the v4 manuscript, figures, and CSV
datasets (see [`LICENSE`](LICENSE), which names the v4 manuscript
explicitly; archived v2/v3 manuscripts remain CC-BY-4.0 as historical
documents).
