# Temporal Dark Forest: When AI Chooses to Cooperate
*Why thinking faster can break trust—and how calmer pacing brings it back*

*By Jason Wang*

> **HISTORICAL / SUPERSEDED — v4 correction (2026-12-23).** This v2
> post is retained for provenance only; do not cite its findings as
> current. Its headline — faster thinking breaks trust under short
> lag, calmer pacing / burst compute brings it back, 25% disclosure
> fixes it, and the classical 97%→0% strike switch — is **retracted**.
> The lag harm was an artefact of a belief-update bug: delayed
> observations were conditioned on the wrong own-action history, so
> agents misattributed stale moves. Under corrected beliefs faster
> search helps at every delay tested in the canonical design
> (Δ = +0.0247/+0.0213/+0.0214 at d = 0/1/2, interaction −0.0033 ns;
> cooperative initialisations, fixed beliefs, delay-aware planner,
> n = 500 pairs/cell, seeds 550000–550499;
> `runs/v4_headline/headline_table.md`), commit pacing slightly
> *hurts* at d = 2, and oracle disclosure lowers absolute
> cooperation. Current post:
> [`TEMPORAL_DARK_FOREST_BLOG_POST_V4.md`](TEMPORAL_DARK_FOREST_BLOG_POST_V4.md);
> current paper: `temporal_dark_forest_paper_v4.tex`. The v2 title's
> agency framing ("When AI Chooses to Cooperate") is also retired:
> these are 25-policy Bayesian agents in one game family, no LLM
> agents were run.

In Liu Cixin’s sci-fi classic *The Dark Forest*, two alien civilizations meet across the void of space. Neither wants war. Both might even be genuinely peaceful. Yet they still end up shooting first.

The culprit isn’t malice—it’s **waiting in the dark**. Because light travels slowly across galaxies, a message asking “Are you friendly?” can take years or centuries to arrive. In that silence, a **chain of distrust** takes over: *I know I’m peaceful, but I can’t prove it to you. Even if you seem calm today, you might doubt me—or worry that I’ll doubt you—so you might attack first just to stay safe. Knowing that, my safest move is to strike first.*

I wanted to know if something similar could happen between **AI agents**—not because they’re separated by light-years of space, but because they’re separated by **thinking speed**. I call this the **Temporal Dark Forest**: two AIs share the same room and take the exact same number of physical turns, except one reconsiders its strategy much faster than the other.

## First, Checking the Classic Story

Before touching AI speed gaps, I built a simple simulation of the original *Three-Body Problem* scenario using pairs of strictly peaceful civilizations. Neither was programmed to be aggressive.

Still, whenever messages arrived late and there was even a small chance the stranger might be hostile, **at least one peaceful side fired preemptively 97% of the time**, leaving only 12% mutual survival. Remove the communication delay, and preemptive strikes drop to **0%**. Remove the starting suspicion, and strikes also drop to **0%**. The chain of distrust alone is enough to turn peace into war.

## Speed Alone Doesn’t Cause Conflict—Old News Does

Next, I moved to repeated trust games between AI agents—specifically a resource-constrained version of **Stag Hunt**, where cooperating gives both sides the best reward, playing it safe protects you from being burned, and if both play defensively at the same time they collide over a tight shared budget. (Earlier tests with Prisoner’s Dilemma turned out to be a misleading trap: cheating paid better even with total honesty, so conflict wasn’t driven by fear.)

What came out was cleaner than I expected. **Thinking faster is like a volume knob, not a weapon.**

![Does Thinking Faster Help or Hurt Cooperation?](blog_plots/blog_plot1_delay_vs_speed.png)

In the heatmap above, each row shows how old the other agent’s latest move is when it finally arrives, and each column shows how much faster one agent thinks than the other. Blue means faster thinking *helped* both sides cooperate; red means it *hurt*.

- **When news is instant (top row):** Faster thinking consistently helps—adding up to 3 percentage points more cooperation as the speed gap grows. With fresh information, extra brainpower finds trust faster.
- **The moment news is even one turn late (red band):** The pattern flips sharply negative. One-turn-old news produces nearly a 12-point drop in cooperation when one side thinks 16 or 25 times faster. That same danger zone lingers all the way through six-turn delays.
- **When news is very old (bottom row):** At a 12-turn delay, the penalty eases and turns slightly positive again. When information is only *slightly* stale, the fast agent mistakes outdated moves for current intent and overreacts. When information is *ancient*, both sides recognize they’re guessing and slow down.

Tracking what happened inside the agents’ heads confirmed the mechanism: with a two-turn lag, the fast agent changed strategies **nearly twice as often**, grew more confused about what its partner was doing, and dragged both sides into defensive play. Even more telling, in an asymmetric test where the *fast* agent got fresher news than the slow one, cooperation fell—whereas flipping it so the *slow* agent had fresher eyes made faster thinking *helpful* again.

## When the Danger Disappears

To avoid overclaiming, I tried hard to break my own result—and found clear boundaries where a Temporal Dark Forest simply **doesn’t** happen:

- **Small, gradual adjustments instead of big leaps:** On finer strategy menus, or in continuous tests where agents can only nudge their strategy slightly each turn instead of slamming straight into full defense, the delay penalty vanished completely. Faster thinking helped at every delay.
- **Forgiving habits:** When classic forgiving strategies (like generous tit-for-tat) were available, overall cooperation jumped past 90% even with lag, while rigid strategies like “win-stay, lose-shift” fell off a cliff the instant feedback lagged by a single turn.
- **Shorter memory and fuzzier boundaries:** Stubborn agents that clung tightly to old evidence suffered the worst collapses. When agents forgot stale evidence faster, or perceived resource costs with a bit of everyday uncertainty, the sharp overreaction faded away.

## How to Fix It (Even in Networks)

If the core problem is fast overreaction to stale news, the fix shouldn’t require making agents equally slow—or forcing everyone to reveal everything all the time.

![Sharing Plans Just 1 in 4 Turns Fixes the Delay Penalty](blog_plots/blog_plot2_transparency.png)

The chart above shows what happens when agents occasionally share their current plan with each other. Below the dashed line, faster thinking hurts; above it, faster thinking helps. With **zero sharing**, both the one-turn and two-turn delay lines sit underwater. Yet you don’t need total honesty—**sharing plans just one out of every four turns** lifts both delayed lines cleanly above zero and restores cooperation above 80%.

Even better, you can fix the problem *without* sharing plans at all:

![Which Fixes Work Best When Feedback Arrives Late?](blog_plots/blog_plot3_fixes_ranking.png)

This bar chart ranks every guardrail I tested when feedback arrived two turns late. With no fix, mutual cooperation sat right around **50%**. The clear winner—beating even two agents thinking at the exact same speed—was **thinking in calm bursts**: giving the fast agent the exact same total thinking budget, just bunched into periodic deep reviews instead of twitching on every single turn. It jumped cooperation to **80%**, cut strategy switches by more than tenfold, and lifted the worst-case episodes dramatically. By contrast, a very short cooldown (forcing an agent to wait only two turns before switching again) actually *backfired* by trapping it inside a bad defensive jump.

The same lesson held when I expanded from pairs to small networks of three and five agents. One twitchy fast agent dragged down cooperation even between neighbors it never directly interacted with—and switching just that one fast agent to calm bursts turned the entire network more cooperative than when everyone thought slowly.

## The Takeaway

A Temporal Dark Forest isn’t inevitable, and intelligence speed by itself isn’t the enemy. Conflict erupts when **four things line up at once**: slightly outdated feedback, hidden current intent, sharp defensive stakes, and a fast agent allowed to take big, stubborn leaps based on old news.

Give fast systems a calmer review cadence—or let them occasionally show their hand—and the dark forest clears right up.

---

*All simulations, unit tests, raw data, vector plots, and code are open-source and reproducible on [GitHub (doku/temporal-dark-forest)](https://github.com/doku/temporal-dark-forest). You can also read the full plain-language research paper directly here: [Download the Paper PDF (v3.0, by Jason Wang)](https://github.com/doku/temporal-dark-forest/blob/main/docs/temporal_dark_forest_paper_v3.pdf).*
