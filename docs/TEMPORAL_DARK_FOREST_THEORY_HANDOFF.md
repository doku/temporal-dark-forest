# Temporal Dark Forest

## Theory-First Research Handoff and Experimental Reconstruction Guide

**Purpose:** This document explains the Temporal Dark Forest hypothesis in sufficient depth for an independent researcher or AI agent to understand the theory, reconstruct its experiments from first principles, and evaluate whether the hypothesis is supported or falsified.

**Implementation independence:** This handoff deliberately does not refer to existing Python files, repositories, modules, or code. The experiments should be independently reconstructed from the specifications below.

---

## 1. Executive summary

The Temporal Dark Forest hypothesis asks whether large differences in the rate at which agents update their internal models can create coordination hazards analogous to those in the original Dark Forest thought experiment.

The central issue is not simply that one agent thinks faster.

It is that one agent may revise its beliefs, predictions, and policies many times while another agent is still operating with an older picture of the interaction. Messages may describe intentions that have since changed. An agent may respond to a version of its counterpart that no longer exists.

This creates temporal model mismatch: agents interact in the same external environment but reason from internal models that refer to different effective moments in one another's evolution.

The hypothesis is that temporal mismatch can, under some conditions:

- Increase policy divergence.
- Reduce coordination.
- Make communication less reliable.
- Cause agents to misinterpret one another's intentions.
- Encourage defensive behavior.
- Potentially produce defensive equilibria, even when neither agent begins with an intrinsically hostile objective.

The theory must not assume that faster agents become aggressive, that uncertainty always produces defection, or that more computation necessarily makes decisions worse. Those are empirical questions.

The key experimental discipline is to keep three clocks separate:

- **Environment clock:** When externally consequential actions occur and resources change.
- **Cognition clock:** When an agent can revise beliefs, evaluate alternatives, or change policy.
- **Communication clock:** When information sent by one agent becomes available to another.

The first experiments should isolate cognition-rate asymmetry while holding actual external action opportunities equal. Communication delay and resource scarcity should then be varied independently.

---

## 2. The theory

### 2.1 The original Dark Forest analogy

The original Dark Forest idea describes a strategic situation characterized by uncertainty about other agents, incomplete information, difficulty establishing intentions, and potentially catastrophic consequences of mistaken trust.

An agent may have incentives to remain hidden or act defensively because it cannot confidently infer whether another agent is benign, dangerous, or changing.

The Temporal Dark Forest extension changes the source of uncertainty.

In the spatial version, agents may be separated by distance and communication constraints.

In the temporal version, agents may be separated by rates of internal change.

One agent's beliefs and strategy can evolve through many revisions while another agent is waiting for its next opportunity to observe, interpret, and respond.

The analogy is not that time literally replaces distance. Rather, information can become obsolete because the sender's internal state changes faster than the receiver can update its own model.

### 2.2 The core mechanism: asynchronous cognition

Imagine two agents, A and B.

- Both occupy the same external environment.
- Both receive one real action opportunity per environment round.
- A can perform many internal reasoning and policy-update cycles between environment rounds.
- B can perform relatively few.
- Messages are delayed, and each agent only knows what it has actually received.

A may send a message describing policy $\pi_A$, then revise its policy several times before B receives that message.

B may respond to the message as if it still described A's current intentions.

A, meanwhile, may interpret B's response using a different model of B.

The agents are not necessarily irrational. Each may be locally optimizing against the information available to it.

The coordination failure can emerge from the mismatch between their information states and update schedules.

This suggests a possible causal chain:

$$\text{update-rate asymmetry} \rightarrow \text{temporal mismatch} \rightarrow \text{belief/policy divergence} \rightarrow \text{coordination failure or defensive response}$$

Every arrow must be measured and tested. The chain is a hypothesis, not an established result.

### 2.3 Three clocks, not one

A valid experiment must not collapse all activity into a single generic step.

#### Environment clock

The environment clock advances when externally consequential events happen:

- Agents choose and execute actions.
- Payoffs are assigned.
- Shared resources are consumed or regenerated.
- Externally observable state changes.

For the core experiment, each agent gets exactly one real action per external round.

#### Cognition clock

The cognition clock advances when an agent can:

- Update a posterior belief.
- Evaluate candidate policies.
- Revise a policy.
- Reconsider a plan.
- Process information already in its memory.

A fast agent may receive internal update opportunities per external round, while a slow agent receives one.

$$\rho = \frac{u_A}{u_B}$$

For example, $\rho = 20$ means A gets twenty internal strategic update opportunities for every one available to B.

It does not mean A gets twenty physical actions.

#### Communication clock

The communication clock determines when a sent message becomes available to its recipient.

A message sent at time $t$ with delay $d$ becomes available at $t + d$, subject to the chosen delivery convention.

The convention must be explicit and tested. A message should never be visible before its arrival event.

These clocks are conceptually independent. An experiment can vary one while holding the others fixed.

### 2.4 Temporal model mismatch

Let the internal state of agent $i$ at external time $t$ be:

$$S_i(t) = (b_i(t), \pi_i(t), m_i(t), r_i(t))$$

where:

- $b_i(t)$: beliefs about the other agent and the environment.
- $\pi_i(t)$: current policy.
- $m_i(t)$: private memory, including messages actually received.
- $r_i(t)$: resources available to the agent.

The receiver's model can become stale in more than one way:

- **Message-age staleness:** The message was sent long ago.
- **Policy staleness:** The sender changed policy after sending it.
- **Belief staleness:** The sender's understanding of the situation changed.
- **Interpretive staleness:** The receiver's own model of what the message means is outdated.

Do not treat these as interchangeable. Record them separately when possible.

A message can be old but still accurate. A very recent message can already be inaccurate if the sender changes policy immediately afterward.

### 2.5 Why faster cognition might help or hurt

More internal updates can improve an agent's ability to adapt. It may discover cooperative policies, correct mistaken beliefs, or respond more effectively to new information.

But faster revision can also create instability:

- The agent may change strategy before the other agent can react.
- The receiver may repeatedly act on superseded intentions.
- The fast agent may overfit to a posterior that is itself based on stale evidence.
- Repeated policy switching may make its behavior difficult to predict.
- A slow agent may rationally become cautious because observed behavior appears inconsistent.

Thus, the expected relationship need not be monotonic.

More speed could increase cooperation in some conditions, reduce it in others, or have no effect when communication is immediate.

The theory predicts conditional effects, not a universal "speed causes hostility" law.

### 2.6 What the theory is not claiming

Do not build these assumptions into the model:

- The fast agent is inherently hostile.
- The slow agent is inherently trusting or naive.
- More computation always produces better decisions.
- More policy revisions necessarily mean more defection.
- Uncertainty always leads to aggression.
- Policy divergence is equivalent to hostility.
- Stale messages necessarily cause conflict.
- A simulation result automatically generalizes to real AI systems.

The purpose is to discover which combinations of update timing, communication, incentives, and resource conditions produce which outcomes.

---

## 3. Research questions and falsifiable hypotheses

### Primary research question

Holding external action opportunities constant, does asymmetry in internal strategic update rates increase temporal mismatch between agents, and can that mismatch reduce coordination or increase defensive behavior?

### Hypotheses

- **H1 — Temporal mismatch:** Increasing the internal update-rate ratio increases one or more measures of mismatch between an agent's current state and the counterpart's available information.
- **H2 — Policy divergence:** With nonzero communication delay, asynchronous update-rate asymmetry can increase policy divergence relative to a synchronous control.
- **H3 — Communication moderation:** Immediate or sufficiently frequent communication should reduce some effects of temporal mismatch, if delayed information is an important mechanism.
- **H4 — Conditional defense:** Under some payoff structures and uncertainty levels, temporal mismatch can increase defensive or retaliatory behavior. This is not expected to occur in every condition.
- **H5 — Resource interaction:** Scarcity may amplify, suppress, or qualitatively change the effect of asynchronous cognition. The relevant question is whether scarcity changes the asynchronous-versus-synchronous difference, not merely whether scarcity reduces cooperation overall.
- **H6 — Mechanism dependence:** If the proposed mechanism is correct, removing the relevant source of mismatch—such as policy changes, delayed communication, or uncertainty about current policy—should reduce the corresponding effect.

### Null and alternative outcomes

A null result is informative.

For example:

- If update-rate asymmetry has no effect when actual actions are equal, the theory may need a more specific mechanism.
- If effects appear only when the fast agent also gets more external actions, the result is about actuation advantage, not asynchronous cognition.
- If scarcity reduces cooperation equally in synchronous and asynchronous conditions, it is a scarcity main effect rather than evidence for a temporal interaction.

---

## 4. Experiment I — Repeated game with asynchronous cognition

This is the core experiment. It isolates strategic update-rate asymmetry in a transparent two-agent game.

### 4.1 Environment: repeated Prisoner's Dilemma

Use a repeated Prisoner's Dilemma with these payoffs:

| Agent A | Agent B | A payoff | B payoff |
| --- | --- | ---: | ---: |
| Cooperate | Cooperate | 3 | 3 |
| Cooperate | Defect | 0 | 5 |
| Defect | Cooperate | 5 | 0 |
| Defect | Defect | 1 | 1 |

The ordering is:

$$T > R > P > S$$

where temptation $T = 5$, reward $R = 3$, punishment $P = 1$, and sucker payoff $S = 0$.

Each agent chooses one real action per external round. The action is either C or D.

No agent may execute extra actions because it has more internal update opportunities.

### 4.2 Policy space

Represent a reactive stochastic policy as:

$$\pi = (p_C, p_D)$$

where $p_C$ is the probability of cooperating after the opponent cooperated, and $p_D$ is the probability of cooperating after the opponent defected.

Use the finite parameter set:

$$p_C, p_D \in \{0, 0.25, 0.5, 0.75, 1\}$$

This creates 25 possible policies.

Useful named examples:

| Policy | Parameters | Interpretation |
| --- | --- | --- |
| ALL_D | (0, 0) | Always defect |
| ALL_C | (1, 1) | Always cooperate |
| TFT-like | (1, 0) | Cooperate after C; defect after D |
| Generous retaliation | (1, 0.25) | Usually forgive after D |
| Cautious conditional | (0.75, 0.25) | Cooperate more after C than D |

Initial policies should be specified before each run. Use several initial-policy pairings, not just one favorable starting point.

### 4.3 Beliefs about the other agent

Each agent maintains a probability distribution over the opponent's possible policies:

$$b_i(\theta_j) = P(\theta_j \mid h_i)$$

Here $h_i$ is the history actually available to agent $i$: its observations, received messages, and private memory.

The agent must not condition on information it has not received.

Use Bayesian updating when an action is observed. For a candidate opponent policy $\theta$, the likelihood of observing action $a$ depends on the opponent's last observed action and the policy's corresponding cooperation probability.

Include a small action-tremble probability $\epsilon$ so that an action inconsistent with a policy is possible:

$$P(a \mid \theta, \text{state}) = (1 - \epsilon) P_\theta(a \mid \text{state}) + \epsilon / 2$$

A useful starting value is $\epsilon = 0.02$.

#### Policy-change hazard

The opponent's policy may change over time. Model this with a hazard $h$:

$$P(\theta_{t+1} = \theta_t) = 1 - h$$

The remaining probability is distributed across other policies according to a documented transition rule, such as uniform probability over all alternatives.

A starting value is $h = 0.08$ per external round.

**Important:** apply the hazard on the external environment clock, not once per internal update, unless deliberately running a separate experiment. Otherwise, the fast agent's clock would cause the opponent's true policy to change more often merely because the fast agent thinks more often.

### 4.4 Policy evaluation

At each internal update opportunity, an agent evaluates candidate policies against its current posterior:

$$V_i(\pi) = \mathbb{E}_{\theta_j \sim b_i} \left[ \sum_{k=0}^{H-1} \delta^k r_i(k \mid \pi, \theta_j) \right] - c_{\text{switch}} \mathbf{1}[\pi \neq \pi_i]$$

Suggested starting parameters:

| Parameter | Starting value |
| --- | ---: |
| Lookahead horizon | 12 |
| Discount factor | 0.95 |
| Switching cost | 0.35 |
| Policy-change hazard | 0.08 |
| Action tremble | 0.02 |

The switching cost discourages gratuitous changes. It should be varied in sensitivity analysis.

**Critical modeling requirement:** Rollouts must begin from the actual current interaction state: the latest relevant actions, current memory/state, and any other variables that affect payoffs.

Do not evaluate every candidate as if a fresh match were beginning. A clean-start rollout can produce systematically misleading strategy rankings after the game has already developed.

A first implementation may use a modal-action approximation for tractability, but label it as an approximation. A stronger implementation should compare it against exact stochastic evaluation or Monte Carlo rollouts.

### 4.5 Internal update schedules

Define two update modes.

**Synchronous control**

- Each agent gets one internal policy-update opportunity per external round.
- Both use the same update boundary.

**Asynchronous treatment**

- The slow agent gets one internal update per external round.
- The fast agent gets $\rho$ internal updates per external round.
- The fast agent's extra updates can revise beliefs and policy, but cannot execute extra external actions.

Use ratios:

$$\rho \in \{1, 5, 20, 100\}$$

At $\rho = 1$, the asynchronous and synchronous conditions should be equivalent except for deliberately specified scheduler details. This is an important validation test.

Do not silently let the fast agent act multiple times, consume extra environment resources, or observe future external events.

### 4.6 Message schedule

Start with messages exchanged at actual action boundaries. Messages should contain a clearly defined payload, such as:

- Declared intended policy.
- Declared intended action.
- A short statement of current intent.

A message sent at time $t$ with delay $d$ is delivered according to the documented communication clock.

Suggested delays:

$$d \in \{0, 2, 8\} \text{ external rounds}$$

For a zero-delay condition, define whether delivery occurs before or after the next action decision. Make this explicit; "zero delay" should not accidentally mean "one decision-boundary delay."

Run a separate treatment in which messages can be sent after every internal policy revision. This tests whether exposing rapid internal changes helps the receiver or instead overwhelms it with rapidly superseded intentions.

Do not mix the two message schedules in the same condition.

### 4.7 Factorial experiment

Use this initial design:

| Factor | Values |
| --- | --- |
| Update mode | synchronous, asynchronous |
| Internal update ratio | 1, 5, 20, 100 |
| Communication delay | 0, 2, 8 rounds |
| Fast-agent role | A fast, B fast |
| Random seeds | At least 20 paired seeds |
| Episode length | 240 external rounds |

Use matched seeds across comparable conditions. Swap which agent is fast to detect role-specific artifacts.

For a full factorial, include all combinations. If computation is limited, begin with a smaller pilot, inspect traces, then expand. Do not present a pilot as a definitive result.

### 4.8 Required metrics

Record per external round and summarize per episode.

**Behavior**

- A's cooperation rate.
- B's cooperation rate.
- Mutual cooperation rate.
- Mutual defection rate.
- Mismatch rate (one C and one D).
- Individual payoff and joint payoff.

**Cognitive dynamics**

- Number of policy revisions per agent.
- Number of distinct policies visited.
- Policy divergence.
- Posterior belief over opponent policies.
- Accuracy of belief about the opponent's current policy.
- Belief entropy or uncertainty.
- Number of times a policy changes between message send and message receipt.

One possible policy-divergence measure is:

$$D_t = \frac{|p_C^A - p_C^B| + |p_D^A - p_D^B|}{2}$$

This measures difference between the agents' own policies. It does not, by itself, measure whether either agent is hostile.

**Communication**

- Message send time.
- Message arrival time.
- Message age at receipt.
- Sender's policy at send time.
- Sender's policy at receipt time.
- Fraction of messages whose stated policy is no longer current at receipt.

Define each staleness measure precisely. For example:

$$\text{policy-stale}(m) = \mathbf{1}[\pi_{\text{sender}}(t_{\text{send}}) \neq \pi_{\text{sender}}(t_{\text{receive}})]$$

Also report simple message age. Do not call every old message "stale" unless it has become inaccurate under the chosen definition.

### 4.9 Expected interpretation

- Higher policy divergence under asynchronous updates and nonzero delay is consistent with temporal mismatch.
- A smaller effect under immediate communication suggests communication delay moderates the effect.
- More accurate beliefs under frequent communication may explain improved coordination.
- Cooperation may increase in some high-speed conditions; this does not invalidate temporal mismatch.
- Divergence without defensive behavior is evidence of asynchronous strategic evolution, not a Dark Forest equilibrium.
- If the effect disappears when the fast agent's extra evaluations are removed, total search may matter more than timing.
- If the effect disappears when policy changes are frozen, policy evolution is likely an essential part of the mechanism.

---

## 5. Experiment II — Resource-constrained temporal interaction

This experiment asks whether limited shared resources change the effect of asynchronous cognition.

The key comparison is not simply "scarce versus abundant." Scarcity may reduce cooperation in every condition.

The important question is whether scarcity changes the difference between asynchronous and synchronous cognition.

### 5.1 Shared resource model

Let $R_t$ be a shared resource pool with capacity $R_{\max}$. At each external round:

$$R'_t = \min(R_{\max}, R_t + g)$$

where $g$ is regeneration per round.

Illustrative action costs:

| Action | Resource cost |
| --- | ---: |
| Cooperate | 0.5 |
| Defect | 1.2 |

Set a minimum reserve of 1.0 as a possible survival or operating constraint.

These costs are illustrative, not universal truths. In another environment, cooperation could be more expensive, defection could be cheaper, or both could have equal costs. The model should state what each cost represents.

#### Affordability rule

Specify what happens when an agent cannot afford an action:

- Does it become unable to act?
- Does it choose a fallback action?
- Does it incur a penalty?
- Does it shut down?

Choose one rule before the experiment and use it consistently. Record every resource-starved action.

Never permit the resource pool to become negative.

If both agents request resources from a shared pool and the order matters, randomize the order each round using a seeded random generator. Record the order. Do not always give A first access.

### 5.2 Resource regimes

Suggested starting regimes:

| Regime | Initial pool | Capacity | Regeneration per round |
| --- | ---: | ---: | ---: |
| Abundant | 18 | 24 | 0.90 |
| Balanced | 12 | 18 | 0.45 |
| Scarce | 6 | 12 | 0.15 |

These values are starting points for an illustrative economy, not calibrated real-world quantities.

Before combining resource scarcity with the strategic experiment, validate the resource model independently:

- Check that all action costs are applied correctly.
- Verify that the pool never becomes negative or exceeds capacity.
- Test the pool under always-cooperate and always-defect profiles.
- Confirm regeneration occurs on the environment clock.
- Measure how often actions become unaffordable.
- Check whether resource allocation order changes outcomes.
- Confirm that extra internal updates do not directly consume external resources.

### 5.3 Factorial design

Cross the resource regimes with:

| Factor | Values |
| --- | --- |
| Update mode | synchronous, asynchronous |
| Internal update ratio | 1, 5, 20, 100 |
| Communication delay | 0, 2, 8 |
| Fast-agent role | A fast, B fast |
| Resource regime | abundant, balanced, scarce |
| Seeds | At least 20 paired seeds |
| Episode length | 240 rounds |

Use the same seed sets across matched conditions.

### 5.4 Additional metrics

In addition to Experiment I metrics, record:

- Resource pool after each environment round.
- Minimum and mean resource level.
- Total consumption.
- Total regeneration.
- Fraction of rounds below the reserve.
- Count and fraction of resource-starved actions.
- Resource allocation order.
- Each agent's resource access and consumption.
- Cooperation and defection conditional on resource level.

### 5.5 Test the interaction, not just the main effects

Let $Y$ be an outcome such as cooperation, mutual defection, or policy divergence.

For each resource regime, compute:

$$\Delta_{\text{async}} = Y_{\text{asynchronous}} - Y_{\text{synchronous}}$$

Then compare the asynchronous effect under scarcity and abundance:

$$\text{Interaction} = \Delta_{\text{async,scarce}} - \Delta_{\text{async,abundant}}$$

Interpretation:

- If scarcity lowers cooperation equally in both update modes, this is a scarcity main effect.
- If scarcity makes the asynchronous-versus-synchronous gap larger, that supports an interaction between scarcity and temporal asymmetry.
- If scarcity makes the gap smaller, scarcity suppresses the temporal effect.
- If resource starvation is so frequent that agents cannot meaningfully choose, the regime may be testing shutdown mechanics rather than strategic coordination.

---

## 6. Experiment III — Isolate the mechanism with ablations

Ablations are essential. Without them, an observed effect may be caused by a confound rather than temporal mismatch.

Run the main experiment, then change one mechanism at a time.

### 6.1 Remove communication delay

Set communication delay to zero while keeping update ratios, payoff rules, and action opportunities unchanged.

Question: Does the effect weaken when information arrives immediately?

If it does not, communication delay may not be the relevant mechanism, or another source of mismatch is operating.

### 6.2 Freeze policy changes

Allow internal evaluations but prevent agents from changing their selected policy.

Question: Does extra computation alone produce the result?

If the effect disappears, policy evolution is likely important. If it remains, belief changes, computation scheduling, or another process may be responsible.

### 6.3 Freeze beliefs

Keep beliefs fixed while allowing policy evaluation and policy switching under those beliefs.

Question: Is the effect caused by changing beliefs, changing policies, or their interaction?

### 6.4 Reveal the opponent's current policy

Give each agent accurate, immediate knowledge of the opponent's current policy.

Question: Does uncertainty about current policy mediate the effect?

This is an intentionally unrealistic diagnostic condition. It is not a proposed real-world communication protocol.

### 6.5 Equalize total computation but change timing

Compare:

- Computation distributed evenly through time.
- The same total computation concentrated into bursts.

This separates the effect of when computation occurs from the effect of how much computation is available.

The total number of evaluations, evaluation quality, and external action opportunities must be matched.

### 6.6 Fixed-policy opponents

Replace one adaptive agent with a fixed policy. Vary which policy is fixed.

Question: Does temporal mismatch require both agents to evolve, or can one adaptive agent interacting with a fixed counterpart be enough?

### 6.7 Remove the policy-change hazard

Set $h = 0$, so the true opponent policy does not change spontaneously.

Question: Is the result driven by strategic responses to observed behavior, or by exogenous policy changes?

### 6.8 Separate cognition from physical action rate

Only after the equal-action experiment is complete, run a separate experiment in which external action rates differ.

Do not combine this with the primary experiment. Otherwise, a result cannot distinguish cognitive speed from physical or operational advantage.

---

## 7. Experiment IV — Private simulation speed versus genuine learning

A separate question is whether an agent that runs many private simulations gains an advantage even if it receives no new external information.

Distinguish three different activities:

- **More sampling:** More rollouts using the same fixed model and same beliefs.
- **Belief revision:** Updating the model because new evidence arrives.
- **World-model learning:** Changing the model's representation or assumptions based on evidence or internal discovery.

These are not equivalent.

### 7.1 Minimal design

- Both agents receive exactly one real action per external tick.
- Both receive the same observations and messages, subject to the communication-delay condition.
- One agent may perform more private Monte Carlo rollouts between actions.
- Rollouts use only the agent's current posterior and available state.
- Private rollouts do not reveal hidden facts about the actual opponent.
- The number of real actions remains equal.

Use a simple coordination game first. For example:

| Joint action | A payoff | B payoff |
| --- | ---: | ---: |
| C, C | 3 | 3 |
| D, D | 1 | 1 |
| C, D | 0 | 0 |
| D, C | 0 | 0 |

The agent chooses according to a documented decision rule based on estimated partner behavior. Avoid embedding the desired result in the threshold. Test several thresholds and payoff structures.

### 7.2 Experimental comparisons

Compare:

- Equal rollout counts.
- Asymmetric rollout counts.
- Equal total rollout budgets with burst versus evenly distributed schedules.
- Delayed versus immediate communication.
- Fixed beliefs versus beliefs updated when new evidence arrives.

A rollout cap can make large nominal ratios equivalent. Report actual rollout counts and saturation. Do not claim to test a ratio of 100,000 if the implementation caps both conditions at the same effective count.

### 7.3 Interpretation

If extra rollouts help only when beliefs are informative, the value comes from better computation over useful information.

If extra rollouts do not help when beliefs are fixed or misleading, that is an important limitation.

If burst timing matters even with equal total rollout counts, the schedule itself may matter.

This experiment does not, by itself, establish genuine world-model learning. That requires a separate model-learning mechanism and tests of whether the learned representation improves prediction on held-out observations.

---

## 8. Earlier exploratory observations: context, not conclusions

The following patterns have appeared in preliminary versions of the research. They are reasons to investigate, not validated findings.

- Some delayed repeated-game conditions showed more policy divergence as the fast agent received more internal search opportunities.
- Cooperation did not consistently decline. In some conditions, it increased.
- At zero or near-zero communication delay, the effect of extra search was often smaller.
- Finite policy spaces caused saturation: once the fast agent had evaluated the available policies, increasing its nominal update ratio did not create more effective search.
- Very high update ratios can create enormous message bursts if every internal revision sends a message. Such conditions may mostly test message volume and receiver scheduling.
- In some resource-constrained pilots, scarcity was associated with mutual defense. In other conditions, abundant resources produced asymmetric defensive behavior.
- A prior resource pilot allowed internal activity to interact incorrectly with external resource consumption. The corrected design must tie resource changes to environment rounds and real actions, not to internal reasoning cycles.

These observations must not be presented as proof of the theory. Rebuild the experiments with the controls in this handoff before drawing conclusions.

---

## 9. Implementation requirements for an independent reconstruction

This section describes required behavior, not a particular software architecture or source-file layout.

### 9.1 Core simulation entities

At minimum, represent:

- An environment with an explicit external clock.
- Two agents with private state.
- An explicit cognition scheduler for each agent.
- A communication channel with delayed message delivery.
- An action/payoff mechanism.
- Optional shared resources.
- A seeded random-number generator.
- An experiment configuration and result recorder.

### 9.2 Event ordering

Write down the event ordering before implementing it.

One defensible round structure is:

1. Advance to the next environment boundary.
2. Apply scheduled message deliveries whose arrival time has been reached.
3. Apply environment-clock events, including resource regeneration and policy-change hazards, in the specified order.
4. Give each agent its scheduled internal update opportunities.
5. Collect one real action from each agent.
6. Resolve actions and payoffs.
7. Apply resource costs and record the resulting environment state.
8. Send messages according to the selected message schedule.
9. Record state and advance to the next environment boundary.

This is an example, not the only valid ordering. Different orderings can change results. The implementation must document its chosen ordering and include tests for boundary cases.

For asynchronous cognition, specify whether the fast agent's extra updates occur before the action, after the action, or across the interval. Use the same convention in every comparable condition.

### 9.3 Information boundaries

Every agent must have access only to:

- Its own internal state.
- Observations it has actually received.
- Messages whose delivery events have occurred.
- Public environment variables defined as observable.

The agent must not inspect the opponent's private policy or beliefs except in an explicit full-information ablation.

### 9.4 Randomness and reproducibility

- Use explicit seeds.
- Use paired seeds across matched conditions.
- Record the seed for every episode.
- Keep separate random streams for action trembles, policy changes, scheduling, and resource-order randomization if practical.
- Record the full experiment configuration.
- Preserve per-episode outcomes, not only aggregate averages.

### 9.5 Required outputs

Produce machine-readable records at three levels.

**Episode summary**

- Configuration.
- Seed.
- Per-agent cooperation and defection rates.
- Mutual cooperation, mutual defection, mismatch.
- Individual and joint payoffs.
- Policy revisions and divergence.
- Message and belief metrics.
- Resource metrics where applicable.

**Round-level trace**

- External round.
- Agent actions.
- Current policies.
- Belief summaries.
- Resource state.
- Messages sent and delivered.
- Update counts.
- Relevant event ordering.

**Experiment summary**

- Condition means and distributions.
- Uncertainty intervals.
- Paired differences.
- Interaction estimates.
- Failed or invalid episodes.
- Parameter and seed coverage.

Store enough detail to reconstruct surprising episodes. Aggregate statistics alone are not enough to diagnose scheduler errors.

---

## 10. Validation and unit tests

Before running the full experiment, test the simulator itself.

### Payoff and action tests

- Verify all four Prisoner's Dilemma payoff outcomes.
- Verify each agent executes exactly one real action per external round.
- Verify internal updates never create extra real actions.
- Verify stochastic policies produce the specified action probabilities over many trials.

### Communication tests

- A message is invisible before its arrival time.
- A message becomes visible at the exact documented arrival boundary.
- A zero-delay message follows the specified same-round or next-decision convention.
- The receiver cannot inspect the sender's private state.
- Message age and policy staleness are computed separately.

### Belief tests

- Posterior probabilities remain normalized.
- An observation more likely under one candidate policy increases that candidate's posterior probability, all else equal.
- The policy-change hazard is applied on the intended clock.
- No agent updates from observations it has not received.

### Scheduler tests

- At ratio 1, synchronous and asynchronous schedules produce equivalent behavior under matched conditions.
- At ratio $\rho$, the fast agent receives the intended number of internal updates.
- The slow agent receives its scheduled updates and is not starved by event scheduling.
- Extra internal updates do not advance the environment clock.

### Strategy-evaluation tests

- Candidate rollouts start from the current interaction state.
- Switching cost is charged only when the selected policy changes.
- A policy cannot be selected using future observations.
- The finite policy space is fully enumerated when the update budget is sufficient.

### Resource tests

- Resource values never become negative or exceed capacity.
- Regeneration occurs at the documented environment boundary.
- Internal updates do not consume external resources unless explicitly modeled.
- Resource allocation order is recorded and randomized as specified.
- Unaffordable actions follow the documented fallback rule.

### Symmetry tests

- Swapping A and B, including their initial conditions and fast/slow roles, should swap the results under a symmetric setup.
- Any systematic role advantage should be investigated before interpreting the theory.

---

## 11. Statistical analysis plan

### 11.1 Do not report only pooled action rates

If the fast agent receives many more internal updates, pooling all internal events or decisions can overweight that agent.

Report per-agent external-action rates and episode-level outcomes.

### 11.2 Use paired comparisons

For each seed, compare matched conditions. For example, compare asynchronous and synchronous outcomes with the same:

- Initial policies.
- Random seed.
- Role assignment.
- Payoff structure.
- Communication delay.
- Resource regime.

Report paired differences, not just two unrelated means.

### 11.3 Report distributions and uncertainty

For each condition, report:

- Mean and median.
- Standard deviation or another dispersion measure.
- Confidence or credible intervals.
- Number of episodes.
- Distribution across seeds.

A single average can conceal bimodal behavior, role asymmetry, or rare defensive cascades.

### 11.4 Factorial model

For a sufficiently large sweep, estimate effects and interactions. A starting model is:

$$Y \sim \text{update mode} \times \text{communication delay} \times \text{speed ratio} \times \text{resource regime}$$

Use an outcome-appropriate model. Cooperation proportions are bounded; episode-level binary outcomes, counts, and continuous payoff outcomes need not use the same statistical model.

Treat seed or initial-condition pairing as a repeated or grouped structure where appropriate.

### 11.5 Separate outcomes

Do not collapse these into one "Dark Forest score":

- Message staleness.
- Policy divergence.
- Belief error.
- Mutual defection.
- Defensive action.
- Cooperation.
- Payoff.
- Resource depletion.

They represent different stages or consequences. A composite score can be explored later, but only after the individual mechanisms are understood.

---

## 12. Sensitivity analysis

The initial parameter values are illustrative. Repeat key comparisons over plausible ranges.

Vary:

- Communication delay.
- Policy-change hazard.
- Switching cost.
- Discount factor.
- Lookahead horizon.
- Action tremble.
- Initial policy pairs.
- Initial beliefs.
- Policy-space size.
- Message schedule.
- Resource costs.
- Regeneration.
- Resource capacity.
- Reserve level.
- Affordability fallback.

Check whether the qualitative result survives reasonable parameter changes.

Also test alternative payoff structures. A result that appears only under one narrow payoff matrix should be described as conditional on that game.

---

## 13. Falsification criteria

The research should actively seek outcomes that would weaken the theory.

The proposed explanation is weakened if:

- The effect disappears when external action counts are equalized.
- The effect is entirely explained by the fast agent receiving more real actions.
- Policy divergence does not increase under the conditions predicted to create temporal mismatch.
- Immediate communication does not reduce a supposedly communication-driven effect.
- Freezing policy changes leaves the effect unchanged, despite the explanation relying on policy drift.
- Accurate current-policy disclosure does not change outcomes, despite the explanation relying on uncertainty about current policy.
- Matched synchronous and asynchronous conditions differ only because of a scheduler or event-ordering bug.
- Role swaps reveal a fixed A/B implementation advantage.
- The effect vanishes across modest parameter changes.
- Resource scarcity changes cooperation equally in synchronous and asynchronous conditions, with no interaction.

A failed prediction should lead to revising or narrowing the theory, not redefining the outcome after the fact.

---

## 14. Interpretation guide

| Observation | What it may support | What it does not establish |
| --- | --- | --- |
| More stale messages at higher ratios | Faster internal change can make communications obsolete | Hostility or lower cooperation |
| More policy divergence | Asynchronous strategic evolution | Defensive equilibrium |
| Lower cooperation under scarcity in both modes | A scarcity effect | A temporal-asymmetry effect |
| Larger async–sync gap under scarcity | Interaction between scarcity and update timing | A universal law |
| More mutual defection under delay | Defensive or retaliatory response may be occurring | Uncertainty is the only cause |
| Smaller effect at zero delay | Communication delay may be a moderator | A universal delay threshold |
| More cooperation at high speed | Faster adaptation can sometimes help | Temporal risks never occur |
| No effect after equalizing real actions | Earlier effect may have been actuation advantage | That all temporal mechanisms are impossible |

A useful conceptual distinction:

- Temporal mismatch is a condition of the information and update process.
- Policy divergence is a possible intermediate result.
- Defensive behavior is one possible response.
- Mutual defection is one possible strategic outcome.
- A Dark Forest-like equilibrium is a much stronger claim requiring persistent strategic incentives and stability, not merely a high defection rate in one simulation.

---

## 15. Suggested reconstruction sequence

An independent researcher should build the work in this order.

1. **Stage 1 — Minimal repeated game:** Two agents, Prisoner's Dilemma payoff matrix, one action per agent per external round, 25-policy reactive strategy space, round-level recording.
2. **Stage 2 — Beliefs and policy evaluation:** Posterior beliefs over opponent policies, Bayesian updates, policy-change hazard, state-aware policy evaluation, switching costs.
3. **Stage 3 — Independent clocks:** External environment clock, per-agent cognition scheduler, communication delivery clock, sync/async modes.
4. **Stage 4 — Communication delay:** Message queues, delay conditions, separate message age and policy staleness metrics.
5. **Stage 5 — Main factorial experiment:** Update mode × ratio × delay × role × seed design with full configs and episode-level records.
6. **Stage 6 — Ablations:** Zero delay, frozen policies, frozen beliefs, current-policy disclosure, equal compute/different timing, fixed-policy opponents, zero hazard.
7. **Stage 7 — Resource economy:** Implement and validate resource model independently, then cross with main strategic design.
8. **Stage 8 — Statistical analysis and replication:** Paired differences, interactions, per-agent outcomes, distributions, alternative initial policies and parameters.
9. **Stage 9 — Extensions:** Higher-order beliefs, many-agent networks, richer environments, genuine world-model learning, LLM-based agents, unequal physical action rates as a separate dimension.

---

## 16. Further theoretical extensions

### 16.1 Higher-order beliefs

The first model uses beliefs about the opponent's policy. A later model can include beliefs about the opponent's beliefs:

$$b_i(\theta_j, b_j)$$

Then extend to beliefs about beliefs about beliefs only if the lower-order model provides a clear reason.

Higher-order belief models can become computationally expensive and difficult to interpret. Do not begin there.

### 16.2 Private high-speed simulation

An agent may run an extremely fast internal simulation of the world.

But a simulation is not automatically new information. If it only samples a fixed and possibly incorrect model, more samples can make the agent more confident without making it more accurate.

A useful extension distinguishes:

- Uncertainty reduction from more sampling.
- Evidence-based model updates.
- Genuine discovery of previously unknown dynamics.

### 16.3 Many-agent environments

With more agents, communication topology matters:

- Centralized versus decentralized communication.
- Sparse versus dense networks.
- Hubs and peripheral agents.
- Different update rates across the network.

But multi-agent results are hard to interpret if the two-agent mechanism has not been established first.

### 16.4 Genuine 4D or rapidly evolving environments

In a richer environment, an agent's internal experiments may advance much faster than external physical processes. This can create a large gap between simulated strategic evolution and the rate at which external actions can be taken.

The model must distinguish simulated time from physical time. A thousand simulated steps do not automatically grant a thousand real-world actions.

---

## 17. Questions the next researcher should answer

- Can temporal mismatch be measured independently of cooperation or defection?
- Does internal update-rate asymmetry increase policy divergence when real action rates are equal?
- Is communication delay necessary, or does asynchronous cognition have effects even with immediate information?
- Is the effect caused by total search budget, the timing of updates, or the interaction between the two?
- Under what conditions does divergence lead to defense, cooperation, exploitation, or harmless policy variation?
- Does scarcity amplify the asynchronous-versus-synchronous difference, or merely lower cooperation generally?
- Are results robust to role swaps, paired seeds, alternative initial policies, and alternative payoff structures?
- Can each proposed link in the causal chain be falsified by removing that mechanism?
- Does the effect persist when agents have accurate information about the opponent's current policy?
- What would count as evidence of a stable defensive equilibrium rather than a transient burst of mutual defection?

---

## 18. Final framing

Temporal Dark Forest is best treated as a theory of coordination under asynchronous cognition and stale mutual models.

Its central question is not:

> Will a faster intelligence become aggressive?

It is:

> What happens when agents must coordinate with other agents whose internal states can evolve on radically different timescales, while the information exchanged between them is delayed, incomplete, and potentially obsolete?

The theory becomes scientifically useful only when cognition, communication, and external action are modeled as separate clocks.

That separation makes it possible to determine whether temporal asymmetry itself creates a coordination hazard, whether the effect depends on communication delay or resource scarcity, and under what conditions the hypothesis fails.
