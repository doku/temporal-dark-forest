# From Light-Years to Clock Cycles: Testing the Dark Forest Across Space and Time

> **HISTORICAL / SUPERSEDED — v4 correction (2026-12-23).** This
> pre-queue post (2026-12-22) is retained for provenance only; do not
> cite its findings as current. Its delay-harm / sign-flip story was
> produced under a belief-update bug (delayed observations conditioned
> on the wrong own-action history) and is **retracted**; the classical
> strike switch likewise came from an oracle/leakage model. Under
> corrected beliefs faster search helps at every delay tested in the
> canonical design (Δ = +0.0247/+0.0213/+0.0214 at d = 0/1/2,
> interaction −0.0033 ns; n = 500 pairs/cell, seeds 550000–550499;
> `runs/v4_headline/headline_table.md`). Current post:
> [`TEMPORAL_DARK_FOREST_BLOG_POST_V4.md`](TEMPORAL_DARK_FOREST_BLOG_POST_V4.md);
> current paper: `temporal_dark_forest_paper_v4.tex`. (Earlier audit
> fixes below — classical Wilson CIs, the 91.0%/0.2% conflation, raw
> vs Holm p — remain as recorded, but are superseded by this notice.)

> **Superseded / pre-queue post (2026-12-22).** This is the original detailed
> blog post, written before the v3 queue experiments (heatmap, mitigations,
> networks). The current public-facing post is
> [`TEMPORAL_DARK_FOREST_BLOG_POST_V2.md`](TEMPORAL_DARK_FOREST_BLOG_POST_V2.md)
> and the current paper is v3. Numbers below have been corrected where the
> audit found errors (classical Wilson CIs; the 91.0%/0.2% comparison; raw vs
> Holm-corrected p-values), but the framing and coverage are historical.

In Liu Cixin’s *The Three-Body Problem*, the universe is eerily quiet—not because life is rare, and not because alien civilizations are naturally cruel, but because survival under uncertainty pushes even benevolent civilizations to shoot first.

It is one of the most memorable ideas in modern science fiction. But does it actually hold up when you formalize it as a game-theoretic experiment? And more interestingly: **does the same trap appear when two agents occupy the same room, but think at radically different speeds?**

Over a series of experiments—moving from a *Three-Body Problem* baseline (`3,300` simulated encounters) to a **Temporal Dark Forest** simulator (`10,000+` repeated-game episodes)—we tested both questions from first principles. Here is what we built, what broke along the way, and the exact conditions under which hostility emerges between agents that have no built-in desire to fight.

---

## 1. The Classical Dark Forest: Why Benevolent Civilizations Still Shoot First

The novel builds the Dark Forest from two axioms and two concepts:

1. **Survival is the primary need** of any civilization. Elimination is final.
2. **Civilizations continuously grow**, while total matter in the universe remains fixed.
3. **The Chain of Suspicion:** Even if Civilization A is benevolent and believes Civilization B is benevolent, A cannot verify that B *knows* A is benevolent. Across light-years of communication delay, that recursive doubt (`I think you think I think...`) cannot be closed in time.
4. **Technological Explosion:** A weaker civilization can undergo a sudden, discontinuous leap in capability while a message or strike is still in transit—turning a harmless neighbor into an existential threat overnight.

### Experimental Setup: The *Three-Body Problem* Baseline

To test this without rigging the outcome, we forced **every pair of civilizations in our core matrix to be truly benevolent** (`malicious = False`). Neither wanted war. Each round, a civilization could choose one of three actions:

- **Hide (`H`):** Stay silent and collect a safe baseline payoff (`+1.0`/round).
- **Signal Peace (`S`):** Broadcast peaceful intent (`+2.5` to `+3.5` mutual bonus if verified), risking coordinate exposure with probability `p_detect`.
- **Preemptive Strike (`X`):** Available once the neighbor’s coordinates are known (via signaling or passive discovery at `6% × p_detect` per round). Costs `2.0`, travels for `d` rounds, and inflicts an existential loss of `-12.0` if it hits.

We swept interstellar delay (`d ∈ {0, 2, 8, 20}`), technological explosion rate (`p_boom ∈ {0.00, 0.02, 0.10}`), hostile prior (`p_hostile`), stealth (`p_detect`), resource scarcity (`abundant` vs `fixed_pie`), and recursive reasoning depth `k ∈ {0, 1, 2}` (including asymmetric intelligence `k = (2, 0)`).

### Baseline Results: Delay + Suspicion Create a 97% First-Strike Rate

| Ablation (`ref: d=8, p_boom=0.02, p_hostile=0.25, k=(2,2)`) | Strike Rate [Wilson 95% CI] | Mutual Survival | Peace Frac | Hide Frac | Dark Forest Eq |
|---|---:|---:|---:|---:|---:|
| `baseline_fixed_pie` | **0.970** [0.916, 0.990] | 0.120 | 0.000 | 0.284 | 1.000 |
| `abundant_resources` | 0.980 [0.930, 0.995] | 0.110 | 0.000 | 0.128 | 0.980 |
| **`zero_delay` (`d = 0`)** | **0.000** [0.000, 0.037] | **1.000** | **1.000** | 0.000 | **0.000** |
| **`zero_hostile_prior` (`p_hostile = 0`)** | **0.000** [0.000, 0.037] | **1.000** | **0.730** | 0.101 | **0.000** |
| `zero_tech_boom` | 0.960 [0.902, 0.984] | 0.160 | 0.000 | 0.128 | 0.960 |
| `high_hostile_prior_50` | 1.000 [0.963, 1.000] | 0.100 | 0.000 | 0.128 | 1.000 |
| `naive_k0` | 0.830 [0.745, 0.891] | 0.450 | 0.310 | 0.128 | 0.830 |
| **`low_detect_10pct` (stealth)** | **0.390** [0.300, 0.488] | **0.710** | 0.000 | **0.829** | 1.000 |
| `asym_intel_k2_k0` | 0.970 [0.916, 0.990] | 0.180 | 0.000 | 0.237 | 1.000 |

Three patterns jump straight out:

- **Two switches turn the entire Dark Forest off:** Removing light-speed delay (`d = 0`) *or* removing initial suspicion (`p_hostile = 0`) drops first strikes from **97% to 0%** and raises mutual survival to **100%**.
- **Higher reasoning depth destroys deterrence:** In the core sweep at `d = 2, p_boom = 0.10`, naive civilizations (`k = (0, 0)`) actually *hesitated* to strike (`0.360` strike rate). Once either agent modeled the other's Chain of Suspicion (`k = (1, 1)`, `(2, 2)`, or asymmetric `(2, 0)`), the strike rate snapped right back to **1.000**.
- **Stealth converts war into silence:** Dropping detectability to `10%` cut strikes from `0.970` to **`0.390`** and raised mutual survival to **`0.710`**—simply because civilizations spent **`82.9%`** of rounds hiding quietly in the dark.

---

## 2. Crossing the Bridge: The Temporal Dark Forest

In the classical Dark Forest, **space** creates the information gap: light takes years to cross between stars.

In the **Temporal Dark Forest**, **cognitive speed** creates the gap. Two agents can share the same external environment and take the exact same number of physical actions per round, yet operate on radically different internal clocks:

- **Environment clock:** When real actions happen, payoffs are scored, and resources update (fixed at **1 action per agent per round**).
- **Cognition clock:** How many times an agent can revise beliefs, evaluate candidate policies, and update its strategy between actions ($\rho = u_{\text{fast}} / u_{\text{slow}}$).
- **Communication clock:** How many external rounds it takes for an action observation or message to arrive (`delay = d`).

When $\rho = 20$, the fast agent can revise its internal model and strategy twenty times while the slow agent is still reacting to yesterday's message. The receiver isn't necessarily irrational—it is optimizing against a *version of its partner that no longer exists*.

---

## 3. Experimental Requirements (How to Reconstruct This Cleanly)

To isolate **asynchronous cognition** without cheating, a valid Temporal Dark Forest simulator has to enforce strict rules:

1. **Equal external actions:** Faster thinking never buys extra physical moves or extra resource consumption.
2. **External-clock policy hazard:** Any exogenous policy-change hazard ($h = 0.08$) runs once per *environment round*, never once per internal update.
3. **25-policy reactive strategy space:** Policies are pairs $(p_C, p_D) \in \{0, 0.25, 0.5, 0.75, 1\}^2$ representing the probability of cooperating after the opponent cooperated or defected, with action tremble $\epsilon = 0.02$.
4. **State-aware exact evaluation:** Candidate policies are scored with an exact $4 \times 4$ Markov-chain rollout over joint states `(CC, CD, DC, DD)` starting from the *current* interaction state (horizon $H = 12$, discount $\delta = 0.95$).
5. **Switching cost anchored to reality:** A switching cost ($c_{\text{switch}} = 0.35$) compares candidates against the agent's *last externally executed policy*, not intermediate scratchpad evaluations.
6. **Paired controls and unit-tested symmetry:** Every asynchronous run shares the same random seed, initial policies, and delay schedule as a synchronous control; `ratio = 1` must match `sync` identically; `sync` must be invariant to nominal `ratio`; and fast/slow roles (`A`/`B`) are swapped to eliminate bias.
7. **One-at-a-time ablations:** Always test `zero_delay`, `freeze_policy`, `reveal_policy`, `zero_hazard`, and `burst_compute` (equal total evaluations, clustered in time) so you know *why* an outcome happened.

---

## 4. What Failed First—and What Finally Broke Coordination

Science works best when you show the dead ends too. Before finding a clean Temporal Dark Forest collapse, two earlier setups failed for completely instructive reasons:

- **Pitfall 1 — The Exhaustion Trap (Shared-Pool Resource Pilot, 288 episodes):**  
  With a depleting shared pool (`C = 0.5`, `D = 1.2`, reserve floor `1.0`, regen `0.90 / 0.45 / 0.15` over `240` rounds), every regime ran dry almost immediately. **`89.5%` to `98.4%`** of rounds turned into unaffordable `NOOP` failures, drowning out any difference between sync and async agents.
- **Pitfall 2 — Payoff Dominance in Prisoner's Dilemma (792 episodes):**  
  In repeated Prisoner's Dilemma (`CC=(3,3), CD=(0,5), DC=(5,0), DD=(1,1)`), async cognition lowered joint payoff across all delays (`-0.052` to `-0.189`), even at `delay = 0`. When we turned on `reveal_policy` (perfect knowledge of the opponent's policy), mutual defection actually **jumped from `0.831` to `0.931`**. That proved PD hostility came from finite-horizon dominance, not Dark Forest uncertainty.

### Success 1: Stag Hunt — Where Uncertainty Actually Causes Hostility (1,440 Episodes)

Switching to **Stag Hunt** (`CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2)`) fixes the problem because mutual cooperation `(C, C)` is a genuine payoff-dominant Nash equilibrium. If both agents know what the other is doing, cooperating strictly beats defecting.

Across a `1,440`-episode sweep (`40` episodes per cell, `240` rounds):

| Ablation | Ratio | Delay | Mutual Coop [95% CI] | Mutual Defect | Joint Payoff |
|---|---:|---:|---:|---:|---:|
| `reveal_policy` | 1 | 2 | 0.759 [0.640, 0.878] | 0.198 | 6.993 |
| `reveal_policy` | 5 | 2 | 0.809 [0.702, 0.916] | 0.150 | 7.195 |
| **`reveal_policy`** | **20** | **2** | **0.910 [0.844, 0.975]** | **0.053** | **7.602** |
| `baseline` | 1 | 0 | 0.209 [0.125, 0.292] | 0.738 | 4.782 |
| **`baseline`** | **20** | **2** | **0.002 [0.001, 0.002]** | **0.956** | **3.963** |
| **`burst_compute`** | **20** | **2** | **0.081 [0.007, 0.155]** | **0.868** | **4.274** |

- Under **transparency (`reveal_policy`)**, faster thinking *helps* coordination across every delay (`0.764 → 0.919` at `d=0`; `0.759 → 0.910` at `d=2`; `0.701 → 0.889` at `d=8`).
- Under **delayed, opaque beliefs (`baseline`, plain Stag Hunt, `ratio = 20`)**, adding `2` rounds of lag drops mutual cooperation from **`0.210` at `d = 0` to `0.002` at `d = 2`** (`0.209` at `ratio = 1, d = 0`) and locks agents into defensive defection (**`95.6%`**). (An earlier version of this post wrote "91.0% to 0.2%"; that conflated two different ablations — `0.910` is `reveal_policy` at `d = 2`, so the `91%` vs `0.2%` contrast is the effect of *transparency* at fixed delay, not the effect of delay.)
- Spacing updates into bursts (`burst_compute`, **plain Stag Hunt**, `delay = 2, ratio = 20`) raises mutual cooperation to `0.081` vs the `0.002` opaque baseline in the same game. Do not confuse this with the later balanced-pie mitigation result (`0.496 → 0.804`, Queue 4): same intervention name, different game and baseline.

### Success 2: The High-Powered Resource Knife-Edge (6,000 Episodes)

Finally, to test Axiom 2 (finite resources) *without* triggering the exhaustion trap, we added a **zero-sum fixed-pie budget `R`** regenerated fresh every round (`C = 0.5`, `D = 1.0`). Because `CC = 1.0`, mutual cooperation **always fits cleanly**; only hoarding (`D`) causes rivalrous contention.

We ran `6,000` main episodes (`25` paired seeds = **`200` paired episodes per `(R, delay)` cell**) across `R = 1.4, 1.5, 1.6, 1.7, 1.8` at `ratio = 20`:

| Pie Zone `R` | Delay | Sync Coop | Async Coop | Δ Mutual Coop [95% CI] | p (Coop) | Δ Joint Payoff [95% CI] | p (Payoff) | Δ Squeeze |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `R = 1.4` (`CD` & `DD` collide) | 0 | 0.965 | 0.970 | +0.005 [+0.003, +0.006] | <0.0001 | +0.031 [+0.021, +0.040] | <0.0001 | -0.005 |
| `R = 1.4` (`CD` & `DD` collide) | 2 | 0.941 | 0.934 | -0.007 [-0.019, +0.004] | 0.2095 | -0.043 [-0.116, +0.029] | 0.2423 | +0.007 |
| **`1.5 ≤ R < 2.0` (only `DD` collides)** | **0** | **0.917** | **0.934** | **+0.017 [+0.006, +0.027]** | **0.0016** | **+0.089 [+0.031, +0.148]** | **0.0025** | **-0.006** |
| **`1.5 ≤ R < 2.0` (only `DD` collides)** | **2** | **0.547** | **0.489** | **-0.059 [-0.110, -0.007]** | **0.0245** | **-0.329 [-0.618, -0.039]** | **0.0250** | **+0.035** |
| `1.5 ≤ R < 2.0` (only `DD` collides) | 8 | 0.358 | 0.395 | +0.037 [-0.014, +0.087] | 0.1533 | +0.211 [-0.068, +0.490] | 0.1360 | -0.027 |

Inside the exact **knife-edge zone (`1.5 ≤ R < 2.0`)** where unilateral hoarding works safely but mutual hoarding collides, **the exact same speed advantage flips sign**:

- At **`delay = 0`**, faster thinking **helps** (`+1.7%` mutual cooperation, raw `p = 0.0016`, Holm-corrected `p_holm = 0.0081`; `+0.089` joint payoff, raw `p = 0.0025`).
- At **`delay = 2`**, faster thinking **hurts on the raw test but is only borderline after correction** (`-5.9%` mutual cooperation, raw `p = 0.0245`, Holm-corrected `p_holm = 0.0982`; `-0.329` joint payoff, raw `p = 0.0250`; `+3.5%` squeeze collisions). The stronger `d = 2` evidence is the later fresh-seed holdout (`-0.0731`, `p_holm < 0.0001`, `n = 500` pairs; paper v2/v3), not this sweep cell.
- Turn on **`reveal_policy`** at `delay = 2`, and cooperation snaps straight back to **`91.0%`** (`7.499 / 8.0`).
- Push delay to `8`, and *both* sync and async agents lose track—washing out the speed difference (`p = 0.1533`).

---

## 5. Side-by-Side: Space vs. Time

| Dimension | Classical (*Three-Body Problem*) | Temporal Dark Forest |
|---|---|---|
| Source of mismatch | Light-speed delay + tech explosion | Asynchronous cognitive speed + hidden policy drift |
| Stakes | Existential elimination (`-12` vs `+3.5` peace) | Repeated Stag Hunt + zero-sum per-round squeeze |
| At `delay = 0` | Peace holds (`0%` strikes, `100%` survival) | Speed **helps** cooperation (`+1.7%`, raw `p = 0.0016`, `p_holm = 0.0081`) |
| At `delay > 0` | Benevolent civs strike (`97%`) when `k ≥ 1` | Speed **hurts** cooperation (`-5.9%` at `d=2`, raw `p = 0.0245`, `p_holm = 0.0982` — borderline) |
| Transparency fix | `p_hostile = 0` or `d = 0` eliminates strikes | `reveal_policy` restores `91.0%` cooperation |
| Scarcity role | Increases silent hiding (`0.128 → 0.284`) | Creates sharp knife-edge (`1.5 ≤ R < 2.0`) |

---

## 6. What This Proves—and What It Doesn't

These experiments are stylized, two-agent Bayesian simulations—not proofs that real-world AI systems will automatically become hostile. A finite 25-policy grid saturates above `ratio = 25`, and discrete resource costs create sharp thresholds.

What the simulations *do* establish cleanly is a testable mechanism: **neither space nor speed automatically breeds conflict on its own.** In the *Three-Body Problem*, hostility requires both communication lag and recursive doubt. In the Temporal Dark Forest, faster thinking is genuinely helpful when feedback is immediate or intentions are transparent—and becomes a coordination hazard only when paired with **delayed information** and **incentives sitting on a defensive knife-edge**.

In both universes, the real enemy isn't malice or intelligence. It's making high-stakes decisions about a neighbor whose state has already moved on while the light—or the message—was still in transit.
