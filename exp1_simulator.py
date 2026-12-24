"""Experiment I & Ablations — Temporal Dark Forest Simulator.

Reconstructed from first principles per TEMPORAL_DARK_FOREST_THEORY_HANDOFF.md.
Zero external dependencies (pure Python 3.10+ stdlib).

Key implementation decisions documented explicitly:
- Policy space: 25 stochastic reactive policies (p_C, p_D) in {0, 0.25, 0.5, 0.75, 1}^2.
- Action tremble: epsilon = 0.02 applied to both execution and Bayesian likelihood.
- Policy-change hazard: h = 0.08 applied once per external environment round.
- Switching cost: c_switch = 0.35 charged relative to the agent's last externally
  executed policy (never multiple times across intermediate internal candidates).
- Policy evaluator: exact 4x4 Markov-chain discounted expected payoff over joint
  action states (CC, CD, DC, DD), initialized from the current interaction state.
- Internal update unit: 1 update opportunity = evaluate 1 distinct candidate policy
  sampled from the 25-policy space (so ratio=1 evaluates 1, ratio=5 evaluates 5,
  ratio=20 evaluates 20, ratio=100 saturates at 25; actual counts are audited).
- Message & observation delay convention:
  A message/observation generated at the end of round t with delay d is delivered
  at the start of round (t + 1 + d), before step 4 (decisions). Thus delay=0 means
  the previous round's action/message is immediately available on the very next
  decision boundary with zero extra lag; delay=2 adds 2 full rounds of lag.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

COOP = 0
DEFECT = 1
ACTION_CHAR = {COOP: "C", DEFECT: "D"}

# Joint state index: s = my_action * 2 + opp_action
# 0: CC, 1: CD, 2: DC, 3: DD
PAYOFF_MY = (3.0, 0.0, 5.0, 1.0)
PAYOFF_PAIR = {
    (COOP, COOP): (3.0, 3.0),
    (COOP, DEFECT): (0.0, 5.0),
    (DEFECT, COOP): (5.0, 0.0),
    (DEFECT, DEFECT): (1.0, 1.0),
}

PROBS = (0.0, 0.25, 0.5, 0.75, 1.0)


@dataclass(frozen=True)
class Policy:
    index: int
    p_c: float  # P(C | opponent played C)
    p_d: float  # P(C | opponent played D)
    p_init: float = 0.5

    def coop_prob(self, opp_last: Optional[int], tremble: float = 0.0) -> float:
        base = self.p_init if opp_last is None else (self.p_c if opp_last == COOP else self.p_d)
        if tremble <= 0.0:
            return base
        return (1.0 - tremble) * base + 0.5 * tremble

    def choose_action(self, opp_last: Optional[int], tremble: float, rng: random.Random) -> int:
        return COOP if rng.random() < self.coop_prob(opp_last, tremble) else DEFECT


def build_policy_space() -> Tuple[Policy, ...]:
    policies: List[Policy] = []
    idx = 0
    for pc in PROBS:
        for pd in PROBS:
            policies.append(Policy(index=idx, p_c=pc, p_d=pd))
            idx += 1
    return tuple(policies)


POLICIES: Tuple[Policy, ...] = build_policy_space()


def find_policy_idx(p_c: float, p_d: float) -> int:
    for p in POLICIES:
        if p.p_c == p_c and p.p_d == p_d:
            return p.index
    raise ValueError(f"Policy ({p_c}, {p_d}) not in policy space")


NAMED_POLICIES: Dict[str, int] = {
    "ALL_D": find_policy_idx(0.0, 0.0),
    "ALL_C": find_policy_idx(1.0, 1.0),
    "TFT": find_policy_idx(1.0, 0.0),
    "GENEROUS": find_policy_idx(1.0, 0.25),
    "CAUTIOUS": find_policy_idx(0.75, 0.25),
}

DEFAULT_INIT_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("TFT", "TFT"),
    ("TFT", "ALL_D"),
    ("ALL_C", "ALL_D"),
    ("GENEROUS", "TFT"),
)


@dataclass(frozen=True)
class Message:
    sender: str
    send_round: int
    arrival_round: int
    declared_policy_idx: int
    declared_action: int


@dataclass(frozen=True)
class EpisodeConfig:
    mode: str = "async"  # "sync" or "async"
    ratio: int = 20  # 1, 5, 20, 100
    delay: int = 2  # 0, 2, 8
    fast_role: str = "A"  # "A" or "B"
    init_a: str = "TFT"
    init_b: str = "TFT"
    seed: int = 0
    horizon: int = 240
    lookahead: int = 12
    discount: float = 0.95
    switching_cost: float = 0.35
    hazard: float = 0.08
    tremble: float = 0.02
    # Stage 6 ablation flags
    freeze_policy: bool = False
    freeze_belief: bool = False
    reveal_policy: bool = False
    zero_hazard: bool = False
    fixed_opponent_policy: Optional[str] = None  # Fixes the slow agent's policy
    compute_schedule: str = "even"  # "even" or "burst"
    record_trace: bool = False
    # Belief-context fix (audit 03 §1.1): "fixed" conditions the Bayesian
    # update on the self-action the opponent had actually received when it
    # chose the observed action, hist_self[send_round-1-delay]; "legacy"
    # reproduces the original hist_self[send_round-1] (correct only at d=0).
    belief_context: str = "fixed"  # "fixed" or "legacy"
    # Planner ablation: False = original zero-delay Markov rollout;
    # True = lagged-reaction rollout (see delayed_markov_expected_payoff).
    planner_delay_aware: bool = False


def _normalize(weights: List[float]) -> List[float]:
    total = sum(weights)
    if total <= 0.0 or not math.isfinite(total):
        u = 1.0 / len(weights)
        return [u] * len(weights)
    return [w / total for w in weights]


def apply_hazard(posterior: List[float], hazard: float) -> List[float]:
    """Apply policy-change hazard once per external environment round."""
    if hazard <= 0.0:
        return list(posterior)
    n = len(posterior)
    u = 1.0 / n
    return _normalize([(1.0 - hazard) * p + hazard * u for p in posterior])


def bayesian_update(
    posterior: List[float],
    opp_action: int,
    my_prev_action_seen_by_opp: Optional[int],
    tremble: float,
) -> List[float]:
    updated: List[float] = []
    for i, pol in enumerate(POLICIES):
        pc = pol.coop_prob(my_prev_action_seen_by_opp, tremble)
        lik = pc if opp_action == COOP else (1.0 - pc)
        updated.append(posterior[i] * lik)
    return _normalize(updated)


def belief_context_action(
    hist_self: Sequence[int],
    send_round: int,
    delay: int,
    belief_context: str = "fixed",
) -> Optional[int]:
    """Self-action the opponent was reacting to when it acted at send_round.

    An action taken at round s is delivered at s+1+delay, so at decision
    round sr the opponent's latest received self-action is from round
    sr-1-delay (None if that round does not exist yet: opponent used
    p_init). "legacy" reproduces the pre-fix sr-1 context, which peeks at
    a self-action the opponent could not have seen when delay >= 1.
    """
    if belief_context == "fixed":
        ctx_round = send_round - 1 - delay
    elif belief_context == "legacy":
        ctx_round = send_round - 1
    else:
        raise ValueError(f"belief_context must be 'fixed' or 'legacy', got {belief_context!r}")
    if ctx_round < 0:
        return None
    return hist_self[ctx_round]


def my_history_tail(hist_self: Sequence[int], delay: int) -> Tuple[int, ...]:
    """My actions for rounds t-2d-1 .. t-1 (t = len(hist_self)), -1 = no round.

    This is exactly the own-history a delay-aware planner needs at round t:
    tail[:d] are the contexts that generated the opponent's still-unobserved
    actions, tail[d:] are the contexts the opponent will react to over the
    next d+1 rounds.
    """
    t = len(hist_self)
    return tuple(hist_self[r] if 0 <= r < t else -1 for r in range(t - 2 * delay - 1, t))


@lru_cache(maxsize=None)
def delayed_markov_expected_payoff(
    my_idx: int,
    opp_idx: int,
    payoff_my: Tuple[float, float, float, float],
    delay: int,
    my_tail: Tuple[int, ...],
    opp_last_obs: int,  # opponent action at round t-1-delay; -1 = none
    lookahead: int,
    discount: float,
    tremble: float,
) -> float:
    """Delay-aware planner rollout: lagged reactions, exact given fixed policies.

    At rollout step k (round t+k) I react to the opponent's action from
    round t+k-1-delay and the opponent reacts to mine from the same round,
    matching the delivery rule (action at s arrives s+1+delay). Both
    contexts therefore come from the joint action at step k-1-delay, so
    the rollout decomposes into delay+1 independent 4-state Markov chains
    (residue classes mod delay+1) sharing the zero-delay transition matrix;
    only their initial context distributions differ. The opponent's
    unobserved actions from rounds t-delay..t-1 are integrated out under
    the hypothesised opponent policy (they reacted to my known actions
    my_tail[:delay]); my own past actions are known. Policies are held
    fixed over the rollout, as in the zero-delay planner. At delay=0 this
    reduces exactly to markov_expected_payoff.
    """
    if delay < 0 or delay > 3:
        raise ValueError(f"planner_delay_aware supports delay 0..3, got {delay}")
    if len(my_tail) != 2 * delay + 1:
        raise ValueError(f"my_tail must have length {2 * delay + 1}, got {len(my_tail)}")
    my_p = POLICIES[my_idx]
    op_p = POLICIES[opp_idx]

    # Transition rows over joint states s = my*2+opp, as in the legacy rollout.
    t_rows = []
    for s_ in range(4):
        pm = my_p.coop_prob(s_ & 1, tremble)
        po = op_p.coop_prob(s_ >> 1, tremble)
        t_rows.append((pm * po, pm * (1.0 - po), (1.0 - pm) * po, (1.0 - pm) * (1.0 - po)))

    # Initial context joint actions (my_ctx_for_opp, opp_ctx_for_me) per
    # residue class r = 0..delay, as distributions over (my_act, opp_act)
    # with -1 = no such round. Class r's first step (round t+r) reacts to
    # the joint action of round t-1-delay+r.
    ctx_dists: List[List[Tuple[int, int, float]]] = []
    ctx_dists.append([(my_tail[delay], opp_last_obs, 1.0)])
    for j in range(delay):
        my_act = my_tail[delay + 1 + j]  # my action at round t-delay+j
        if my_act < 0:
            ctx_dists.append([(-1, -1, 1.0)])
            continue
        # Opponent's unobserved action that round reacted to my_tail[j].
        gen_ctx = my_tail[j] if my_tail[j] >= 0 else None
        p_opp_c = op_p.coop_prob(gen_ctx, tremble)
        ctx_dists.append([(my_act, COOP, p_opp_c), (my_act, DEFECT, 1.0 - p_opp_c)])

    total = 0.0
    for r in range(delay + 1):
        if r >= lookahead:
            break
        # First-step joint distribution for this class.
        dist = [0.0, 0.0, 0.0, 0.0]
        for my_ctx_act, opp_ctx_act, w in ctx_dists[r]:
            if w <= 0.0:
                continue
            pm = my_p.coop_prob(opp_ctx_act if opp_ctx_act >= 0 else None, tremble)
            po = op_p.coop_prob(my_ctx_act if my_ctx_act >= 0 else None, tremble)
            dist[0] += w * pm * po
            dist[1] += w * pm * (1.0 - po)
            dist[2] += w * (1.0 - pm) * po
            dist[3] += w * (1.0 - pm) * (1.0 - po)
        step = r
        while step < lookahead:
            total += (discount ** step) * sum(dist[s_] * payoff_my[s_] for s_ in range(4))
            nxt = [0.0, 0.0, 0.0, 0.0]
            for s_ in range(4):
                if dist[s_] == 0.0:
                    continue
                row = t_rows[s_]
                for s2 in range(4):
                    nxt[s2] += dist[s_] * row[s2]
            dist = nxt
            step += delay + 1
    return total


def belief_entropy(posterior: Sequence[float]) -> float:
    return -sum(p * math.log(p) for p in posterior if p > 1e-15)


# Precompute 4x4 Markov rollout cache: (my_idx, opp_idx, tremble, init_state, lookahead, discount)
@lru_cache(maxsize=None)
def markov_expected_payoff(
    my_policy: Policy,
    opp_policy: Policy,
    my_last: Optional[int],
    opp_last: Optional[int],
    lookahead: int,
    discount: float,
    tremble: float,
) -> float:
    """Exact discounted expected payoff using 4-state joint-action Markov chain."""
    # Compute initial next-round state distribution from actual last actions
    p_my_c = my_policy.coop_prob(opp_last, tremble)
    p_op_c = opp_policy.coop_prob(my_last, tremble)
    dist = [
        p_my_c * p_op_c,
        p_my_c * (1.0 - p_op_c),
        (1.0 - p_my_c) * p_op_c,
        (1.0 - p_my_c) * (1.0 - p_op_c),
    ]

    # Build 4x4 transition rows once for this policy pair
    t_rows = []
    for s in range(4):
        s_my = s >> 1
        s_op = s & 1
        pm = my_policy.coop_prob(s_op, tremble)
        po = opp_policy.coop_prob(s_my, tremble)
        t_rows.append((
            pm * po,
            pm * (1.0 - po),
            (1.0 - pm) * po,
            (1.0 - pm) * (1.0 - po),
        ))

    total = 0.0
    disc = 1.0
    for _ in range(lookahead):
        total += disc * (
            dist[0] * PAYOFF_MY[0]
            + dist[1] * PAYOFF_MY[1]
            + dist[2] * PAYOFF_MY[2]
            + dist[3] * PAYOFF_MY[3]
        )
        disc *= discount
        nxt = [0.0, 0.0, 0.0, 0.0]
        for s in range(4):
            ds = dist[s]
            if ds == 0.0:
                continue
            r = t_rows[s]
            nxt[0] += ds * r[0]
            nxt[1] += ds * r[1]
            nxt[2] += ds * r[2]
            nxt[3] += ds * r[3]
        dist = nxt
    return total


def evaluate_policy(
    cand_idx: int,
    current_external_idx: int,
    posterior: Sequence[float],
    my_last: Optional[int],
    opp_last: Optional[int],
    lookahead: int,
    discount: float,
    tremble: float,
    switching_cost: float,
    planner_delay_aware: bool = False,
    delay: int = 0,
    my_tail: Optional[Tuple[int, ...]] = None,
) -> float:
    cand = POLICIES[cand_idx]
    val = 0.0
    for opp_idx, prob in enumerate(posterior):
        if prob < 1e-6:
            continue
        if planner_delay_aware:
            if my_tail is None:
                raise ValueError("planner_delay_aware requires my_tail")
            val += prob * delayed_markov_expected_payoff(
                cand_idx, opp_idx, PAYOFF_MY, delay, my_tail,
                -1 if opp_last is None else opp_last,
                lookahead, discount, tremble,
            )
        else:
            val += prob * markov_expected_payoff(
                cand, POLICIES[opp_idx], my_last, opp_last, lookahead, discount, tremble
            )
    if cand_idx != current_external_idx:
        val -= switching_cost
    return val


def policy_divergence(idx_a: int, idx_b: int) -> float:
    pa = POLICIES[idx_a]
    pb = POLICIES[idx_b]
    return 0.5 * (abs(pa.p_c - pb.p_c) + abs(pa.p_d - pb.p_d))


def scheduled_budget(
    mode: str,
    is_fast: bool,
    ratio: int,
    t: int,
    compute_schedule: str,
    policy_space_size: int,
) -> int:
    """Return number of internal candidate evaluations allowed on external round t."""
    if mode == "sync" or not is_fast:
        return 1
    if compute_schedule == "burst":
        # Same total budget as ratio distributed unevenly: burst every `ratio` rounds
        # (capped at policy space per burst, or split cleanly to keep fair audit).
        effective = min(ratio, policy_space_size)
        return effective if (t % effective == 0) else 0
    return min(ratio, policy_space_size)


def run_episode(cfg: EpisodeConfig) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Run one episode with independent environment, cognition, and communication clocks."""
    belief_context_action([], 0, cfg.delay, cfg.belief_context)  # validate flag early
    if cfg.planner_delay_aware and not 0 <= cfg.delay <= 3:
        raise ValueError(f"planner_delay_aware supports delay 0..3, got {cfg.delay}")
    n_pol = len(POLICIES)
    act_rng_a = random.Random(cfg.seed * 1009 + 11)
    act_rng_b = random.Random(cfg.seed * 1009 + 23)
    search_rng_a = random.Random(cfg.seed * 1009 + 37)
    search_rng_b = random.Random(cfg.seed * 1009 + 59)

    pol_a = NAMED_POLICIES[cfg.init_a]
    pol_b = NAMED_POLICIES[cfg.init_b]

    # Fixed-opponent ablation locks the slow agent
    lock_a = cfg.fixed_opponent_policy is not None and cfg.fast_role == "B"
    lock_b = cfg.fixed_opponent_policy is not None and cfg.fast_role == "A"
    if lock_a:
        pol_a = NAMED_POLICIES[cfg.fixed_opponent_policy]  # type: ignore[index]
    if lock_b:
        pol_b = NAMED_POLICIES[cfg.fixed_opponent_policy]  # type: ignore[index]

    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol

    # Queued messages indexed by arrival round
    inbox_a: Dict[int, List[Message]] = {}
    inbox_b: Dict[int, List[Message]] = {}

    hist_a: List[int] = []
    hist_b: List[int] = []
    pol_hist_a: List[int] = []
    pol_hist_b: List[int] = []

    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None
    # Track what each agent last received as opponent's previous action to avoid peeking
    last_sent_a_for_b_ctx: Optional[int] = None
    last_sent_b_for_a_ctx: Optional[int] = None

    eff_hazard = 0.0 if cfg.zero_hazard else cfg.hazard

    # Counters
    mutual_c = mutual_d = mismatch = 0
    coop_a = coop_b = 0
    payoff_a = payoff_b = 0.0
    rev_a = rev_b = 0
    visited_a = {pol_a}
    visited_b = {pol_b}
    actual_upd_a = actual_upd_b = 0
    div_sum = 0.0
    curr_acc_a_sum = curr_acc_b_sum = 0.0
    entropy_a_sum = entropy_b_sum = 0.0

    # Message metrics
    msg_delivered_a = msg_delivered_b = 0
    msg_stale_a = msg_stale_b = 0
    msg_age_sum = 0
    msg_count_total = 0

    traces: List[Dict[str, object]] = []

    for t in range(cfg.horizon):
        pol_hist_a.append(pol_a)
        pol_hist_b.append(pol_b)

        # Step 2: Deliver messages & observations whose arrival boundary == t
        delivered_a = inbox_a.pop(t, [])
        delivered_b = inbox_b.pop(t, [])

        # Step 3: Policy-change hazard on external environment clock
        if not cfg.freeze_belief and not cfg.reveal_policy:
            post_a = apply_hazard(post_a, eff_hazard)
            post_b = apply_hazard(post_b, eff_hazard)

        # Update beliefs from delivered action observations
        for msg in delivered_a:
            msg_delivered_a += 1
            msg_age_sum += t - msg.send_round
            msg_count_total += 1
            if msg.declared_policy_idx != pol_b:
                msg_stale_a += 1
            obs_b = hist_b[msg.send_round]
            ctx_a = belief_context_action(hist_a, msg.send_round, cfg.delay, cfg.belief_context)
            if not cfg.freeze_belief and not cfg.reveal_policy:
                post_a = bayesian_update(post_a, obs_b, ctx_a, cfg.tremble)
            last_obs_b_for_a = obs_b
            last_sent_b_for_a_ctx = obs_b

        for msg in delivered_b:
            msg_delivered_b += 1
            msg_age_sum += t - msg.send_round
            msg_count_total += 1
            if msg.declared_policy_idx != pol_a:
                msg_stale_b += 1
            obs_a = hist_a[msg.send_round]
            ctx_b = belief_context_action(hist_b, msg.send_round, cfg.delay, cfg.belief_context)
            if not cfg.freeze_belief and not cfg.reveal_policy:
                post_b = bayesian_update(post_b, obs_a, ctx_b, cfg.tremble)
            last_obs_a_for_b = obs_a
            last_sent_a_for_b_ctx = obs_a

        # Full-information reveal ablation
        if cfg.reveal_policy:
            post_a = [1.0 if i == pol_b else 0.0 for i in range(n_pol)]
            post_b = [1.0 if i == pol_a else 0.0 for i in range(n_pol)]

        # Step 4: Scheduled internal cognition updates (cannot take external actions)
        is_fast_a = cfg.fast_role == "A"
        is_fast_b = cfg.fast_role == "B"
        bud_a = scheduled_budget(cfg.mode, is_fast_a, cfg.ratio, t, cfg.compute_schedule, n_pol)
        bud_b = scheduled_budget(cfg.mode, is_fast_b, cfg.ratio, t, cfg.compute_schedule, n_pol)

        def run_search(
            cur_idx: int,
            post: List[float],
            budget: int,
            my_last: Optional[int],
            opp_last: Optional[int],
            srng: random.Random,
            frozen: bool,
            my_hist: List[int],
        ) -> Tuple[int, bool, int]:
            my_tail = my_history_tail(my_hist, cfg.delay) if cfg.planner_delay_aware else None
            if budget <= 0:
                return cur_idx, False, 0
            candidates = srng.sample(range(n_pol), budget)
            if frozen:
                return cur_idx, False, len(candidates)
            best_idx = cur_idx
            best_val = evaluate_policy(
                cur_idx, cur_idx, post, my_last, opp_last,
                cfg.lookahead, cfg.discount, cfg.tremble, cfg.switching_cost,
                planner_delay_aware=cfg.planner_delay_aware, delay=cfg.delay, my_tail=my_tail,
            )
            for cand_idx in candidates:
                val = evaluate_policy(
                    cand_idx, cur_idx, post, my_last, opp_last,
                    cfg.lookahead, cfg.discount, cfg.tremble, cfg.switching_cost,
                    planner_delay_aware=cfg.planner_delay_aware, delay=cfg.delay, my_tail=my_tail,
                )
                if val > best_val + 1e-6:
                    best_val = val
                    best_idx = cand_idx
            return best_idx, (best_idx != cur_idx), len(candidates)

        new_pol_a, chg_a, upd_a = run_search(
            pol_a, post_a, bud_a,
            hist_a[-1] if hist_a else None,
            last_obs_b_for_a,
            search_rng_a,
            frozen=cfg.freeze_policy or lock_a,
            my_hist=hist_a,
        )
        new_pol_b, chg_b, upd_b = run_search(
            pol_b, post_b, bud_b,
            hist_b[-1] if hist_b else None,
            last_obs_a_for_b,
            search_rng_b,
            frozen=cfg.freeze_policy or lock_b,
            my_hist=hist_b,
        )
        actual_upd_a += upd_a
        actual_upd_b += upd_b
        if chg_a:
            pol_a = new_pol_a
            rev_a += 1
            visited_a.add(pol_a)
        if chg_b:
            pol_b = new_pol_b
            rev_b += 1
            visited_b.add(pol_b)

        # Record beliefs at the decision boundary (before simultaneous opponent switch)
        curr_acc_a_sum += post_a[pol_hist_b[-1]]
        curr_acc_b_sum += post_b[pol_hist_a[-1]]
        entropy_a_sum += belief_entropy(post_a)
        entropy_b_sum += belief_entropy(post_b)
        div_t = policy_divergence(pol_a, pol_b)
        div_sum += div_t

        # Step 5: Collect exactly one real action per agent
        act_a = POLICIES[pol_a].choose_action(last_obs_b_for_a, cfg.tremble, act_rng_a)
        act_b = POLICIES[pol_b].choose_action(last_obs_a_for_b, cfg.tremble, act_rng_b)
        hist_a.append(act_a)
        hist_b.append(act_b)

        # Step 6: Resolve payoffs
        pa, pb = PAYOFF_PAIR[(act_a, act_b)]
        payoff_a += pa
        payoff_b += pb
        if act_a == COOP:
            coop_a += 1
        if act_b == COOP:
            coop_b += 1
        if act_a == COOP and act_b == COOP:
            mutual_c += 1
        elif act_a == DEFECT and act_b == DEFECT:
            mutual_d += 1
        else:
            mismatch += 1

        # Step 7: Queue action-boundary messages with arrival = t + 1 + delay
        arr = t + 1 + cfg.delay
        inbox_b.setdefault(arr, []).append(
            Message(sender="A", send_round=t, arrival_round=arr, declared_policy_idx=pol_a, declared_action=act_a)
        )
        inbox_a.setdefault(arr, []).append(
            Message(sender="B", send_round=t, arrival_round=arr, declared_policy_idx=pol_b, declared_action=act_b)
        )

        if cfg.record_trace:
            traces.append({
                "round": t,
                "act_a": ACTION_CHAR[act_a],
                "act_b": ACTION_CHAR[act_b],
                "pol_a": [POLICIES[pol_a].p_c, POLICIES[pol_a].p_d],
                "pol_b": [POLICIES[pol_b].p_c, POLICIES[pol_b].p_d],
                "divergence": round(div_t, 4),
                "acc_a": round(post_a[pol_b], 4),
                "acc_b": round(post_b[pol_a], 4),
                "last_obs_b_for_a": None if last_obs_b_for_a is None else ACTION_CHAR[last_obs_b_for_a],
                "last_obs_a_for_b": None if last_obs_a_for_b is None else ACTION_CHAR[last_obs_a_for_b],
                "upd_a": upd_a,
                "upd_b": upd_b,
                "payoff_a": pa,
                "payoff_b": pb,
            })

    h = float(cfg.horizon)
    if cfg.fast_role == "A":
        fast_coop, slow_coop = coop_a / h, coop_b / h
        fast_pay, slow_pay = payoff_a / h, payoff_b / h
        fast_rev, slow_rev = rev_a, rev_b
        fast_upd, slow_upd = actual_upd_a, actual_upd_b
        fast_stale = (msg_stale_b / msg_delivered_b) if msg_delivered_b else 0.0
        slow_stale = (msg_stale_a / msg_delivered_a) if msg_delivered_a else 0.0
    else:
        fast_coop, slow_coop = coop_b / h, coop_a / h
        fast_pay, slow_pay = payoff_b / h, payoff_a / h
        fast_rev, slow_rev = rev_b, rev_a
        fast_upd, slow_upd = actual_upd_b, actual_upd_a
        fast_stale = (msg_stale_a / msg_delivered_a) if msg_delivered_a else 0.0
        slow_stale = (msg_stale_b / msg_delivered_b) if msg_delivered_b else 0.0

    summary: Dict[str, object] = {
        "mode": cfg.mode,
        "ratio": cfg.ratio,
        "delay": cfg.delay,
        "fast_role": cfg.fast_role,
        "init_pair": f"{cfg.init_a}_{cfg.init_b}",
        "seed": cfg.seed,
        "horizon": cfg.horizon,
        "freeze_policy": cfg.freeze_policy,
        "freeze_belief": cfg.freeze_belief,
        "reveal_policy": cfg.reveal_policy,
        "zero_hazard": cfg.zero_hazard,
        "fixed_opponent_policy": cfg.fixed_opponent_policy or "",
        "compute_schedule": cfg.compute_schedule,
        "belief_context": cfg.belief_context,
        "planner_delay_aware": cfg.planner_delay_aware,
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "mismatch_rate": mismatch / h,
        "coop_a_rate": coop_a / h,
        "coop_b_rate": coop_b / h,
        "fast_coop_rate": fast_coop,
        "slow_coop_rate": slow_coop,
        "payoff_a_mean": payoff_a / h,
        "payoff_b_mean": payoff_b / h,
        "fast_payoff_mean": fast_pay,
        "slow_payoff_mean": slow_pay,
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "revisions_a": rev_a,
        "revisions_b": rev_b,
        "fast_revisions": fast_rev,
        "slow_revisions": slow_rev,
        "distinct_policies_a": len(visited_a),
        "distinct_policies_b": len(visited_b),
        "policy_divergence_mean": div_sum / h,
        "curr_belief_acc_a": curr_acc_a_sum / h,
        "curr_belief_acc_b": curr_acc_b_sum / h,
        "entropy_a_mean": entropy_a_sum / h,
        "entropy_b_mean": entropy_b_sum / h,
        "msg_age_mean": (msg_age_sum / msg_count_total) if msg_count_total else 0.0,
        "msg_stale_rate_overall": ((msg_stale_a + msg_stale_b) / msg_count_total) if msg_count_total else 0.0,
        "fast_msg_stale_rate": fast_stale,
        "slow_msg_stale_rate": slow_stale,
        "actual_updates_a": actual_upd_a,
        "actual_updates_b": actual_upd_b,
        "fast_actual_updates": fast_upd,
        "slow_actual_updates": slow_upd,
        "external_actions_a": len(hist_a),
        "external_actions_b": len(hist_b),
    }
    return summary, traces


def _mean_ci95(values: Sequence[float]) -> Tuple[float, float, float]:
    n = len(values)
    if n == 0:
        return 0.0, 0.0, 0.0
    m = sum(values) / n
    if n == 1:
        return m, m, m
    var = sum((x - m) ** 2 for x in values) / (n - 1)
    half = 1.96 * math.sqrt(var / n)
    return m, m - half, m + half


def run_suite(
    out_dir: Path,
    seeds: int = 5,
    horizon: int = 240,
    ratios: Sequence[int] = (1, 5, 20, 100),
    delays: Sequence[int] = (0, 2, 8),
    init_pairs: Sequence[Tuple[str, str]] = DEFAULT_INIT_PAIRS,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_dir = out_dir / "traces"
    trace_dir.mkdir(exist_ok=True)

    config_payload = {
        "experiment": "Experiment I + Stage 6 Ablations",
        "modes": ["sync", "async"],
        "ratios": list(ratios),
        "delays": list(delays),
        "roles": ["A", "B"],
        "init_pairs": [list(p) for p in init_pairs],
        "seeds": seeds,
        "horizon": horizon,
        "policy_space_size": len(POLICIES),
        "parameters": {
            "lookahead": 12,
            "discount": 0.95,
            "switching_cost": 0.35,
            "hazard": 0.08,
            "tremble": 0.02,
        },
        "delay_convention": "arrival = t + 1 + delay (delay=0 delivers before next round decision)",
        "switching_cost_reference": "last externally executed policy",
    }
    (out_dir / "config.json").write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    # 1. Main Experiment I sweep
    episodes: List[Dict[str, object]] = []
    trace_saved = False
    for init_a, init_b in init_pairs:
        for mode in ("sync", "async"):
            for ratio in ratios:
                for delay in delays:
                    for role in ("A", "B"):
                        for seed in range(seeds):
                            want_trace = (
                                not trace_saved
                                and init_a == "TFT"
                                and init_b == "TFT"
                                and mode == "async"
                                and ratio == 20
                                and delay == 2
                                and role == "A"
                                and seed == 0
                            )
                            cfg = EpisodeConfig(
                                mode=mode,
                                ratio=ratio,
                                delay=delay,
                                fast_role=role,
                                init_a=init_a,
                                init_b=init_b,
                                seed=seed,
                                horizon=horizon,
                                record_trace=want_trace,
                            )
                            summary, traces = run_episode(cfg)
                            episodes.append(summary)
                            if want_trace and traces:
                                trace_path = trace_dir / "sample_async_r20_d2_tft_seed0.jsonl"
                                with trace_path.open("w", encoding="utf-8") as tf:
                                    for row in traces:
                                        tf.write(json.dumps(row) + "\n")
                                trace_saved = True

    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)

    # Aggregates by (mode, ratio, delay)
    metrics = [
        "mutual_coop_rate",
        "mutual_defect_rate",
        "mismatch_rate",
        "joint_payoff_mean",
        "policy_divergence_mean",
        "msg_stale_rate_overall",
        "fast_msg_stale_rate",
        "slow_msg_stale_rate",
        "fast_revisions",
        "slow_revisions",
    ]
    grouped: Dict[Tuple[str, int, int], List[Dict[str, object]]] = {}
    for ep in episodes:
        key = (str(ep["mode"]), int(ep["ratio"]), int(ep["delay"]))
        grouped.setdefault(key, []).append(ep)

    agg_rows: List[Dict[str, object]] = []
    for (mode, ratio, delay), rows in sorted(grouped.items()):
        rec: Dict[str, object] = {"mode": mode, "ratio": ratio, "delay": delay, "n_episodes": len(rows)}
        for m in metrics:
            mean, lo, hi = _mean_ci95([float(r[m]) for r in rows])
            rec[f"{m}_mean"] = round(mean, 4)
            rec[f"{m}_ci95_lo"] = round(lo, 4)
            rec[f"{m}_ci95_hi"] = round(hi, 4)
        agg_rows.append(rec)

    with (out_dir / "aggregates.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(agg_rows[0].keys()))
        w.writeheader()
        w.writerows(agg_rows)

    # Paired contrasts: async - sync matched by (init_pair, ratio, delay, fast_role, seed)
    ep_idx = {
        (
            str(e["init_pair"]),
            str(e["mode"]),
            int(e["ratio"]),
            int(e["delay"]),
            str(e["fast_role"]),
            int(e["seed"]),
        ): e
        for e in episodes
    }
    contrast_metrics = [
        "mutual_coop_rate",
        "mutual_defect_rate",
        "joint_payoff_mean",
        "policy_divergence_mean",
        "msg_stale_rate_overall",
    ]
    contrast_rows: List[Dict[str, object]] = []
    for ratio in ratios:
        for delay in delays:
            diffs: Dict[str, List[float]] = {m: [] for m in contrast_metrics}
            for init_a, init_b in init_pairs:
                pair_name = f"{init_a}_{init_b}"
                for role in ("A", "B"):
                    for seed in range(seeds):
                        ea = ep_idx[(pair_name, "async", ratio, delay, role, seed)]
                        es = ep_idx[(pair_name, "sync", ratio, delay, role, seed)]
                        for m in contrast_metrics:
                            diffs[m].append(float(ea[m]) - float(es[m]))
            rec = {"ratio": ratio, "delay": delay, "n_pairs": len(diffs["mutual_coop_rate"])}
            for m in contrast_metrics:
                mean, lo, hi = _mean_ci95(diffs[m])
                rec[f"delta_{m}_mean"] = round(mean, 4)
                rec[f"delta_{m}_ci95_lo"] = round(lo, 4)
                rec[f"delta_{m}_ci95_hi"] = round(hi, 4)
            contrast_rows.append(rec)

    with (out_dir / "contrasts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(contrast_rows[0].keys()))
        w.writeheader()
        w.writerows(contrast_rows)

    # 2. Stage 6 Ablations at matched reference point (async, ratio=20, delay=2)
    ablation_specs = [
        ("baseline", {}),
        ("zero_delay", {"delay": 0}),
        ("freeze_policy", {"freeze_policy": True}),
        ("freeze_belief", {"freeze_belief": True}),
        ("reveal_policy", {"reveal_policy": True}),
        ("zero_hazard", {"zero_hazard": True}),
        ("fixed_opp_TFT", {"fixed_opponent_policy": "TFT"}),
        ("fixed_opp_ALL_D", {"fixed_opponent_policy": "ALL_D"}),
        ("burst_compute", {"compute_schedule": "burst"}),
    ]
    abl_rows: List[Dict[str, object]] = []
    for name, overrides in ablation_specs:
        runs = []
        for init_a, init_b in init_pairs:
            for role in ("A", "B"):
                for seed in range(seeds):
                    base_kwargs = dict(
                        mode="async",
                        ratio=20,
                        delay=2,
                        fast_role=role,
                        init_a=init_a,
                        init_b=init_b,
                        seed=seed,
                        horizon=horizon,
                    )
                    base_kwargs.update(overrides)
                    summary, _ = run_episode(EpisodeConfig(**base_kwargs))  # type: ignore[arg-type]
                    runs.append(summary)
        rec = {"ablation": name, "n_episodes": len(runs)}
        for m in ("mutual_coop_rate", "mutual_defect_rate", "joint_payoff_mean", "policy_divergence_mean", "msg_stale_rate_overall"):
            mean, lo, hi = _mean_ci95([float(r[m]) for r in runs])
            rec[f"{m}_mean"] = round(mean, 4)
            rec[f"{m}_ci95_lo"] = round(lo, 4)
            rec[f"{m}_ci95_hi"] = round(hi, 4)
        abl_rows.append(rec)

    with (out_dir / "ablations.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(abl_rows[0].keys()))
        w.writeheader()
        w.writerows(abl_rows)

    # 3. Markdown Report
    lines = [
        "# Experiment I & Stage 6 Ablations — Pilot Report",
        "",
        f"- **Main episodes:** {len(episodes)} (2 modes × {len(ratios)} ratios × {len(delays)} delays × 2 roles × {len(init_pairs)} init pairs × {seeds} seeds)",
        f"- **Horizon:** {horizon} rounds | **Policy space:** 25 exact reactive policies | **Evaluator:** exact 4×4 Markov rollout (`H=12`, `δ=0.95`, `c_switch=0.35`, `h=0.08`, `ε=0.02`)",
        "",
        "## Experiment I — Main Table (Async vs Sync by Delay & Ratio)",
        "",
        "| Ratio | Delay | Mode | Mutual Coop | Mutual Defect | Joint Payoff | Policy Div | Stale Msg Rate | Fast Rev | Slow Rev |",
        "|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in agg_rows:
        if int(row["ratio"]) in (1, 5, 20, 100):
            lines.append(
                f"| {row['ratio']} | {row['delay']} | {row['mode']} "
                f"| {row['mutual_coop_rate_mean']:.3f} | {row['mutual_defect_rate_mean']:.3f} "
                f"| {row['joint_payoff_mean_mean']:.3f} | {row['policy_divergence_mean_mean']:.3f} "
                f"| {row['msg_stale_rate_overall_mean']:.3f} | {row['fast_revisions_mean']:.1f} | {row['slow_revisions_mean']:.1f} |"
            )

    lines += [
        "",
        "## Paired Contrasts (Async − Sync)",
        "",
        "| Ratio | Delay | Δ Mutual Coop [95% CI] | Δ Joint Payoff [95% CI] | Δ Policy Div [95% CI] | Δ Stale Msg [95% CI] |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            f"| {row['ratio']} | {row['delay']} "
            f"| {row['delta_mutual_coop_rate_mean']:+.3f} [{row['delta_mutual_coop_rate_ci95_lo']:+.3f}, {row['delta_mutual_coop_rate_ci95_hi']:+.3f}] "
            f"| {row['delta_joint_payoff_mean_mean']:+.3f} [{row['delta_joint_payoff_mean_ci95_lo']:+.3f}, {row['delta_joint_payoff_mean_ci95_hi']:+.3f}] "
            f"| {row['delta_policy_divergence_mean_mean']:+.3f} [{row['delta_policy_divergence_mean_ci95_lo']:+.3f}, {row['delta_policy_divergence_mean_ci95_hi']:+.3f}] "
            f"| {row['delta_msg_stale_rate_overall_mean']:+.3f} [{row['delta_msg_stale_rate_overall_ci95_lo']:+.3f}, {row['delta_msg_stale_rate_overall_ci95_hi']:+.3f}] |"
        )

    lines += [
        "",
        "## Stage 6 Ablations (Async, ratio = 20, delay = 2)",
        "",
        "| Ablation | Mutual Coop | Mutual Defect | Joint Payoff | Policy Div | Stale Msg Rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in abl_rows:
        lines.append(
            f"| {row['ablation']} | {row['mutual_coop_rate_mean']:.3f} | {row['mutual_defect_rate_mean']:.3f} "
            f"| {row['joint_payoff_mean_mean']:.3f} | {row['policy_divergence_mean_mean']:.3f} "
            f"| {row['msg_stale_rate_overall_mean']:.3f} |"
        )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Temporal Dark Forest Experiment I + Ablations.")
    parser.add_argument("--out", type=Path, default=Path("runs/exp1_pilot"))
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--horizon", type=int, default=240)
    args = parser.parse_args()
    run_suite(args.out, seeds=args.seeds, horizon=args.horizon)
    print(f"Completed Experiment I + Ablations -> {args.out}")


if __name__ == "__main__":
    main()
