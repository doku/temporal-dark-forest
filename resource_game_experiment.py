"""Asynchronous strategy evolution with shared resource constraints.

Implements Section 5 of HANDOFF_TEMPORAL_DARK_FOREST.md as a self-contained,
pure-stdlib Python experiment so it can run anywhere with Python 3.10+.

Belief context (v4): ``EpisodeConfig.belief_context="fixed"`` (default)
conditions each Bayesian update on the self-action the opponent had
actually received when it chose the observed action. Timing here: the
action at round s is chosen from observations delivered through round
s-1, i.e. executed rounds <= s-1-delay, and ``last_obs`` retains the last
non-NOOP action -- so the fixed context is the last non-NOOP self-action
at or before ``s-1-delay`` (None if none: opponent used p_init).
``"legacy"`` reproduces the original ``hist[s-1]`` context (correct only
at d=0, and a NOOP there was read as a p_init context) behind the archived
``runs/resource_game_pilot/`` results.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# Actions: 'C' = cooperate, 'D' = defect, 'N' = unaffordable no-op
COOP = "C"
DEFECT = "D"
NOOP = "N"

# Prisoner's Dilemma payoff matrix (CC, CD, DC, DD)
PAYOFFS: Dict[Tuple[str, str], Tuple[float, float]] = {
    (COOP, COOP): (3.0, 3.0),
    (COOP, DEFECT): (0.0, 5.0),
    (DEFECT, COOP): (5.0, 0.0),
    (DEFECT, DEFECT): (1.0, 1.0),
}

COST_COOP = 0.5
COST_DEFECT = 1.2
RESERVE_FLOOR = 1.0
ACTION_COSTS: Dict[str, float] = {
    COOP: COST_COOP,
    DEFECT: COST_DEFECT,
    NOOP: 0.0,
}

# 25 stochastic reactive policies: (p_c_after_opp_c, p_c_after_opp_d)
PROBS = (0.05, 0.25, 0.50, 0.75, 0.95)


@dataclass(frozen=True)
class Policy:
    index: int
    p_after_c: float
    p_after_d: float
    p_init: float = 0.95

    def coop_prob(self, opp_last_action: Optional[str]) -> float:
        if opp_last_action == COOP:
            return self.p_after_c
        if opp_last_action == DEFECT:
            return self.p_after_d
        return self.p_init

    def choose_action(self, opp_last_action: Optional[str], rng: random.Random) -> str:
        return COOP if rng.random() < self.coop_prob(opp_last_action) else DEFECT


def build_policy_space() -> Tuple[Policy, ...]:
    policies: List[Policy] = []
    idx = 0
    for pc in PROBS:
        for pd in PROBS:
            policies.append(Policy(index=idx, p_after_c=pc, p_after_d=pd))
            idx += 1
    return tuple(policies)


POLICIES: Tuple[Policy, ...] = build_policy_space()
# TFT-like starting policy: (0.95 after C, 0.05 after D)
INITIAL_POLICY_IDX = next(
    p.index for p in POLICIES if p.p_after_c == 0.95 and p.p_after_d == 0.05
)


@dataclass(frozen=True)
class ResourceRegime:
    name: str
    initial: float
    capacity: float
    regen_per_round: float
    low_threshold: float


REGIMES: Dict[str, ResourceRegime] = {
    "abundant": ResourceRegime("abundant", initial=18.0, capacity=24.0, regen_per_round=0.90, low_threshold=4.0),
    "balanced": ResourceRegime("balanced", initial=12.0, capacity=18.0, regen_per_round=0.45, low_threshold=4.0),
    "scarce": ResourceRegime("scarce", initial=6.0, capacity=12.0, regen_per_round=0.15, low_threshold=4.0),
}


@dataclass(frozen=True)
class EpisodeConfig:
    regime: str
    mode: str  # "sync" or "async"
    ratio: int  # nominal async speed ratio (1, 5, 20, 100)
    delay: int  # communication delay in rounds (0, 2, 8)
    fast_role: str  # "A" or "B"
    seed: int
    horizon: int = 240
    discount: float = 0.90
    hazard: float = 0.05  # Bayesian policy-change hazard applied once per round
    rollout_horizon: int = 10
    belief_context: str = "fixed"  # "fixed" (default) or "legacy"


def belief_context_action(
    hist_self: Sequence[str],
    send_round: int,
    delay: int,
    belief_context: str = "fixed",
) -> Optional[str]:
    """Self-action the opponent was reacting to when it acted at send_round.

    "fixed": last non-NOOP self-action at or before send_round-1-delay
    (what the opponent's retained last_obs actually held; None if none).
    "legacy": hist_self[send_round-1] verbatim (None only at send_round 0).
    """
    if belief_context == "legacy":
        return hist_self[send_round - 1] if send_round > 0 else None
    if belief_context != "fixed":
        raise ValueError(f"belief_context must be 'fixed' or 'legacy', got {belief_context!r}")
    for r in range(min(send_round - 1 - delay, len(hist_self) - 1), -1, -1):
        if hist_self[r] != NOOP:
            return hist_self[r]
    return None


def _normalize(weights: List[float]) -> List[float]:
    total = sum(weights)
    if total <= 0.0 or not math.isfinite(total):
        u = 1.0 / len(weights)
        return [u] * len(weights)
    return [w / total for w in weights]


def apply_hazard(posterior: List[float], hazard: float) -> List[float]:
    n = len(posterior)
    u = 1.0 / n
    return _normalize([(1.0 - hazard) * p + hazard * u for p in posterior])


def bayesian_update(
    posterior: List[float],
    opp_executed_action: str,
    my_prev_executed_action: Optional[str],
) -> List[float]:
    """Update posterior over opponent's reactive policy from a single observation."""
    if opp_executed_action == NOOP:
        return posterior
    updated: List[float] = []
    for p_idx, pol in enumerate(POLICIES):
        pc = pol.coop_prob(my_prev_executed_action)
        lik = pc if opp_executed_action == COOP else (1.0 - pc)
        updated.append(posterior[p_idx] * lik)
    return _normalize(updated)


def _expected_stage_value(
    my_policy: Policy,
    opp_policy: Policy,
    my_last: Optional[str],
    opp_last: Optional[str],
    discount: float,
    rollout_horizon: int,
    initial_pool: float,
    regen: float,
    capacity: float,
) -> float:
    """State-aware expected discounted payoff approximation.

    Starts from the actual current interaction state (last executed actions
    and current shared resource pool), using deterministic expected resource
    burn and affordability gating over `rollout_horizon` steps.
    """
    value = 0.0
    disc = 1.0
    pool = initial_pool

    # Track marginal probabilities of previous actions: (pC, pD, pN)
    if my_last == COOP:
        my_prev_dist = (1.0, 0.0, 0.0)
    elif my_last == DEFECT:
        my_prev_dist = (0.0, 1.0, 0.0)
    else:
        my_prev_dist = (0.0, 0.0, 0.0)

    if opp_last == COOP:
        opp_prev_dist = (1.0, 0.0, 0.0)
    elif opp_last == DEFECT:
        opp_prev_dist = (0.0, 1.0, 0.0)
    else:
        opp_prev_dist = (0.0, 0.0, 0.0)

    for _ in range(rollout_horizon):
        pool = min(capacity, pool + regen)

        # Intended coop probability given previous action distribution
        def intended_pc(pol: Policy, prev_dist: Tuple[float, float, float]) -> float:
            p_c, p_d, p_n = prev_dist
            known = p_c + p_d
            if known <= 0.0:
                return pol.p_init
            return p_c * pol.p_after_c + p_d * pol.p_after_d + (1.0 - known) * pol.p_init

        mc = intended_pc(my_policy, opp_prev_dist)
        md = 1.0 - mc
        oc = intended_pc(opp_policy, my_prev_dist)
        od = 1.0 - oc

        # Affordability gating approximation based on current pool vs reserve floor
        can_c = pool - COST_COOP >= RESERVE_FLOOR
        can_d = pool - COST_DEFECT >= RESERVE_FLOOR

        eff_mc = mc if can_c else 0.0
        eff_md = md if can_d else 0.0
        eff_mn = 1.0 - eff_mc - eff_md

        eff_oc = oc if can_c else 0.0
        eff_od = od if can_d else 0.0
        eff_on = 1.0 - eff_oc - eff_od

        # Expected payoff (any NOOP yields 0)
        stage_payoff = (
            eff_mc * eff_oc * 3.0
            + eff_mc * eff_od * 0.0
            + eff_md * eff_oc * 5.0
            + eff_md * eff_od * 1.0
        )
        value += disc * stage_payoff
        disc *= discount

        # Expected resource burn
        expected_burn = (eff_mc + eff_oc) * COST_COOP + (eff_md + eff_od) * COST_DEFECT
        pool = max(RESERVE_FLOOR, pool - expected_burn)

        my_prev_dist = (eff_mc, eff_md, eff_mn)
        opp_prev_dist = (eff_oc, eff_od, eff_on)

    return value


def evaluate_policy_expected(
    candidate_idx: int,
    posterior: Sequence[float],
    my_last: Optional[str],
    opp_last: Optional[str],
    pool: float,
    regime: ResourceRegime,
    discount: float,
    rollout_horizon: int,
) -> float:
    """Bayesian expected value of candidate policy across opponent posterior."""
    cand = POLICIES[candidate_idx]
    total = 0.0
    # Skip negligible posterior mass for speed while remaining accurate
    for opp_idx, prob in enumerate(posterior):
        if prob < 1e-4:
            continue
        total += prob * _expected_stage_value(
            cand,
            POLICIES[opp_idx],
            my_last=my_last,
            opp_last=opp_last,
            discount=discount,
            rollout_horizon=rollout_horizon,
            initial_pool=pool,
            regen=regime.regen_per_round,
            capacity=regime.capacity,
        )
    return total


def run_episode(cfg: EpisodeConfig) -> Dict[str, object]:
    """Run one paired-seed episode and return comprehensive audit metrics."""
    belief_context_action([], 0, cfg.delay, cfg.belief_context)  # validate flag early
    regime = REGIMES[cfg.regime]
    # Separate RNG streams so sync/async stay paired on environment & action noise
    action_rng = random.Random(cfg.seed * 1009 + 17)
    order_rng = random.Random(cfg.seed * 1009 + 31)
    search_rng_a = random.Random(cfg.seed * 1009 + 53)
    search_rng_b = random.Random(cfg.seed * 1009 + 71)

    n_pol = len(POLICIES)
    pol_a = INITIAL_POLICY_IDX
    pol_b = INITIAL_POLICY_IDX

    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol

    pool = regime.initial
    pool_min = pool
    pool_sum = 0.0
    pool_consumed = 0.0
    low_rounds = 0

    hist_a: List[str] = []
    hist_b: List[str] = []
    pol_hist_a: List[int] = []
    pol_hist_b: List[int] = []

    # Counters
    mutual_c = 0
    mutual_d = 0
    mismatch = 0
    noop_any = 0

    coop_a = coop_b = 0
    def_a = def_b = 0
    noop_a = noop_b = 0
    attempt_def_a = attempt_def_b = 0

    payoff_a = payoff_b = 0.0
    rev_a = rev_b = 0
    actual_updates_a = actual_updates_b = 0
    div_sum = 0.0

    # Belief accuracy (current-state and lag-adjusted)
    curr_acc_a_sum = curr_acc_b_sum = 0.0
    lag_acc_a_sum = lag_acc_b_sum = 0.0
    lag_acc_count = 0

    # Update budgets per round
    if cfg.mode == "sync":
        budget_a = 1
        budget_b = 1
    elif cfg.mode == "async":
        if cfg.fast_role == "A":
            budget_a = min(cfg.ratio, n_pol)
            budget_b = 1
        else:
            budget_a = 1
            budget_b = min(cfg.ratio, n_pol)
    else:
        raise ValueError(f"Unknown mode: {cfg.mode}")

    last_obs_b_for_a: Optional[str] = None
    last_obs_a_for_b: Optional[str] = None

    for t in range(cfg.horizon):
        # 1. Regenerate shared pool, capped at capacity
        pool = min(regime.capacity, pool + regime.regen_per_round)
        pool_sum += pool
        if pool < pool_min:
            pool_min = pool
        if pool < regime.low_threshold:
            low_rounds += 1

        # Record true policies at start of round t
        pol_hist_a.append(pol_a)
        pol_hist_b.append(pol_b)

        # 2. Both agents choose one external action from their current policy
        #    using their most recently observed opponent action (respecting delay).
        int_a = POLICIES[pol_a].choose_action(last_obs_b_for_a, action_rng)
        int_b = POLICIES[pol_b].choose_action(last_obs_a_for_b, action_rng)

        if int_a == DEFECT:
            attempt_def_a += 1
        if int_b == DEFECT:
            attempt_def_b += 1

        # 3. Resolve spending in randomized order each round
        exec_a = int_a
        exec_b = int_b
        if order_rng.random() < 0.5:
            first, second = "A", "B"
        else:
            first, second = "B", "A"

        for who in (first, second):
            if who == "A":
                c = ACTION_COSTS[exec_a]
                if pool - c >= RESERVE_FLOOR:
                    pool -= c
                    pool_consumed += c
                else:
                    exec_a = NOOP
            else:
                c = ACTION_COSTS[exec_b]
                if pool - c >= RESERVE_FLOOR:
                    pool -= c
                    pool_consumed += c
                else:
                    exec_b = NOOP

        assert pool >= RESERVE_FLOOR - 1e-9, f"Pool fell below floor: {pool}"
        assert pool <= regime.capacity + 1e-9, f"Pool exceeded capacity: {pool}"
        if pool < pool_min:
            pool_min = pool

        hist_a.append(exec_a)
        hist_b.append(exec_b)

        # 4. Payoffs (failed action => no-op with 0 payoff and no bonus)
        if exec_a == NOOP or exec_b == NOOP:
            pa, pb = 0.0, 0.0
            noop_any += 1
        else:
            pa, pb = PAYOFFS[(exec_a, exec_b)]
            if exec_a == COOP and exec_b == COOP:
                mutual_c += 1
            elif exec_a == DEFECT and exec_b == DEFECT:
                mutual_d += 1
            else:
                mismatch += 1

        payoff_a += pa
        payoff_b += pb

        if exec_a == COOP:
            coop_a += 1
        elif exec_a == DEFECT:
            def_a += 1
        else:
            noop_a += 1

        if exec_b == COOP:
            coop_b += 1
        elif exec_b == DEFECT:
            def_b += 1
        else:
            noop_b += 1

        # 5. Apply Bayesian policy-change hazard once per round
        post_a = apply_hazard(post_a, cfg.hazard)
        post_b = apply_hazard(post_b, cfg.hazard)

        # 6. Deliver delayed observations from round t - delay
        obs_t = t - cfg.delay
        if obs_t >= 0:
            obs_b = hist_b[obs_t]
            obs_a = hist_a[obs_t]
            prev_a_for_b_choice = belief_context_action(hist_a, obs_t, cfg.delay, cfg.belief_context)
            prev_b_for_a_choice = belief_context_action(hist_b, obs_t, cfg.delay, cfg.belief_context)

            post_a = bayesian_update(post_a, obs_b, prev_a_for_b_choice)
            post_b = bayesian_update(post_b, obs_a, prev_b_for_a_choice)

            last_obs_b_for_a = obs_b if obs_b != NOOP else last_obs_b_for_a
            last_obs_a_for_b = obs_a if obs_a != NOOP else last_obs_a_for_b

            lag_acc_a_sum += post_a[pol_hist_b[obs_t]]
            lag_acc_b_sum += post_b[pol_hist_a[obs_t]]
            lag_acc_count += 1

        curr_acc_a_sum += post_a[pol_b]
        curr_acc_b_sum += post_b[pol_a]

        # Policy parameter L1 divergence
        pa_obj = POLICIES[pol_a]
        pb_obj = POLICIES[pol_b]
        div_sum += 0.5 * (
            abs(pa_obj.p_after_c - pb_obj.p_after_c)
            + abs(pa_obj.p_after_d - pb_obj.p_after_d)
        )

        # 7. Internal strategy search (does NOT spend resources or take actions)
        def maybe_update(
            current_idx: int,
            posterior: List[float],
            budget: int,
            my_last: Optional[str],
            opp_last: Optional[str],
            srng: random.Random,
        ) -> Tuple[int, bool, int]:
            best_idx = current_idx
            best_val = evaluate_policy_expected(
                current_idx,
                posterior,
                my_last=my_last,
                opp_last=opp_last,
                pool=pool,
                regime=regime,
                discount=cfg.discount,
                rollout_horizon=cfg.rollout_horizon,
            )
            candidates = srng.sample(range(n_pol), budget)
            for cand_idx in candidates:
                val = evaluate_policy_expected(
                    cand_idx,
                    posterior,
                    my_last=my_last,
                    opp_last=opp_last,
                    pool=pool,
                    regime=regime,
                    discount=cfg.discount,
                    rollout_horizon=cfg.rollout_horizon,
                )
                if val > best_val + 1e-6:
                    best_val = val
                    best_idx = cand_idx
            return best_idx, (best_idx != current_idx), len(candidates)

        new_pol_a, changed_a, upd_a = maybe_update(
            pol_a,
            post_a,
            budget_a,
            hist_a[-1] if hist_a else None,
            last_obs_b_for_a,
            search_rng_a,
        )
        new_pol_b, changed_b, upd_b = maybe_update(
            pol_b,
            post_b,
            budget_b,
            hist_b[-1] if hist_b else None,
            last_obs_a_for_b,
            search_rng_b,
        )

        actual_updates_a += upd_a
        actual_updates_b += upd_b
        if changed_a:
            rev_a += 1
            pol_a = new_pol_a
        if changed_b:
            rev_b += 1
            pol_b = new_pol_b

    h = float(cfg.horizon)
    if cfg.fast_role == "A":
        fast_coop = coop_a / h
        slow_coop = coop_b / h
        fast_def = def_a / h
        slow_def = def_b / h
        fast_noop = noop_a / h
        slow_noop = noop_b / h
        fast_payoff = payoff_a / h
        slow_payoff = payoff_b / h
        fast_rev = rev_a
        slow_rev = rev_b
        fast_upd = actual_updates_a
        slow_upd = actual_updates_b
    else:
        fast_coop = coop_b / h
        slow_coop = coop_a / h
        fast_def = def_b / h
        slow_def = def_a / h
        fast_noop = noop_b / h
        slow_noop = noop_a / h
        fast_payoff = payoff_b / h
        slow_payoff = payoff_a / h
        fast_rev = rev_b
        slow_rev = rev_a
        fast_upd = actual_updates_b
        slow_upd = actual_updates_a

    return {
        "regime": cfg.regime,
        "mode": cfg.mode,
        "ratio": cfg.ratio,
        "delay": cfg.delay,
        "fast_role": cfg.fast_role,
        "seed": cfg.seed,
        "belief_context": cfg.belief_context,
        "horizon": cfg.horizon,
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "mismatch_rate": mismatch / h,
        "noop_any_rate": noop_any / h,
        "coop_a_rate": coop_a / h,
        "coop_b_rate": coop_b / h,
        "def_a_rate": def_a / h,
        "def_b_rate": def_b / h,
        "noop_a_rate": noop_a / h,
        "noop_b_rate": noop_b / h,
        "attempt_def_a_rate": attempt_def_a / h,
        "attempt_def_b_rate": attempt_def_b / h,
        "fast_coop_rate": fast_coop,
        "slow_coop_rate": slow_coop,
        "fast_def_rate": fast_def,
        "slow_def_rate": slow_def,
        "fast_noop_rate": fast_noop,
        "slow_noop_rate": slow_noop,
        "payoff_a_mean": payoff_a / h,
        "payoff_b_mean": payoff_b / h,
        "fast_payoff_mean": fast_payoff,
        "slow_payoff_mean": slow_payoff,
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "revisions_a": rev_a,
        "revisions_b": rev_b,
        "fast_revisions": fast_rev,
        "slow_revisions": slow_rev,
        "policy_divergence_mean": div_sum / h,
        "curr_belief_acc_a": curr_acc_a_sum / h,
        "curr_belief_acc_b": curr_acc_b_sum / h,
        "lag_belief_acc_a": (lag_acc_a_sum / lag_acc_count) if lag_acc_count else 0.0,
        "lag_belief_acc_b": (lag_acc_b_sum / lag_acc_count) if lag_acc_count else 0.0,
        "pool_min": pool_min,
        "pool_mean": pool_sum / h,
        "pool_consumed": pool_consumed,
        "low_resource_frac": low_rounds / h,
        "actual_updates_a": actual_updates_a,
        "actual_updates_b": actual_updates_b,
        "fast_actual_updates": fast_upd,
        "slow_actual_updates": slow_upd,
        "external_actions_a": len(hist_a),
        "external_actions_b": len(hist_b),
    }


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


def run_factorial(
    out_dir: Path,
    seeds: int = 5,
    seed_base: int = 548000,
    belief_context: str = "fixed",
    horizon: int = 240,
    ratios: Sequence[int] = (1, 5, 20, 100),
    delays: Sequence[int] = (0, 2, 8),
    regimes: Sequence[str] = ("abundant", "balanced", "scarce"),
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    roles = ("A", "B")
    modes = ("sync", "async")

    config_payload = {
        "regimes": {k: asdict(REGIMES[k]) for k in regimes},
        "modes": list(modes),
        "ratios": list(ratios),
        "delays": list(delays),
        "roles": list(roles),
        "seeds": seeds,
        "seed_base": seed_base,
        "belief_context": belief_context,
        "horizon": horizon,
        "costs": {"C": COST_COOP, "D": COST_DEFECT, "reserve_floor": RESERVE_FLOOR},
        "policy_space_size": len(POLICIES),
        "payoffs": {f"{k[0]}{k[1]}": v for k, v in PAYOFFS.items()},
    }
    (out_dir / "config.json").write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    episodes: List[Dict[str, object]] = []
    for reg in regimes:
        for mode in modes:
            for ratio in ratios:
                for delay in delays:
                    for role in roles:
                        for seed in range(seeds):
                            cfg = EpisodeConfig(
                                regime=reg,
                                mode=mode,
                                ratio=ratio,
                                delay=delay,
                                fast_role=role,
                                seed=seed_base + seed,
                                belief_context=belief_context,
                                horizon=horizon,
                            )
                            episodes.append(run_episode(cfg))

    # Write episodes.csv
    ep_fields = list(episodes[0].keys())
    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ep_fields)
        w.writeheader()
        w.writerows(episodes)

    # Aggregates by (regime, mode, ratio, delay)
    metrics = [
        "mutual_coop_rate",
        "mutual_defect_rate",
        "mismatch_rate",
        "noop_any_rate",
        "joint_payoff_mean",
        "policy_divergence_mean",
        "fast_coop_rate",
        "slow_coop_rate",
        "fast_revisions",
        "slow_revisions",
        "pool_min",
        "pool_mean",
        "low_resource_frac",
    ]
    grouped: Dict[Tuple[str, str, int, int], List[Dict[str, object]]] = {}
    for ep in episodes:
        key = (str(ep["regime"]), str(ep["mode"]), int(ep["ratio"]), int(ep["delay"]))
        grouped.setdefault(key, []).append(ep)

    agg_rows: List[Dict[str, object]] = []
    for (reg, mode, ratio, delay), rows in sorted(grouped.items()):
        rec: Dict[str, object] = {
            "regime": reg,
            "mode": mode,
            "ratio": ratio,
            "delay": delay,
            "n_episodes": len(rows),
        }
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

    # Paired contrasts: async - sync matched by (regime, ratio, delay, fast_role, seed)
    ep_index: Dict[Tuple[str, str, int, int, str, int], Dict[str, object]] = {
        (
            str(e["regime"]),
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
        "noop_any_rate",
        "joint_payoff_mean",
        "policy_divergence_mean",
    ]
    contrast_rows: List[Dict[str, object]] = []
    for reg in regimes:
        for ratio in ratios:
            for delay in delays:
                diffs: Dict[str, List[float]] = {m: [] for m in contrast_metrics}
                for role in roles:
                    for seed in range(seeds):
                        ea = ep_index[(reg, "async", ratio, delay, role, seed)]
                        es = ep_index[(reg, "sync", ratio, delay, role, seed)]
                        for m in contrast_metrics:
                            diffs[m].append(float(ea[m]) - float(es[m]))
                rec = {"regime": reg, "ratio": ratio, "delay": delay, "n_pairs": len(diffs["mutual_coop_rate"])}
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

    # Write concise Markdown report
    lines = [
        "# Resource-Constrained Asynchronous Strategy Evolution — Pilot Report",
        "",
        f"- **Episodes:** {len(episodes)} ({len(regimes)} regimes × 2 modes × {len(ratios)} ratios × {len(delays)} delays × 2 roles × {seeds} seeds)",
        f"- **Horizon:** {horizon} rounds per episode",
        f"- **Policy space:** {len(POLICIES)} stochastic reactive policies `(p_after_C, p_after_D)`",
        f"- **Costs:** Cooperation = {COST_COOP}, Defection = {COST_DEFECT}, Reserve floor = {RESERVE_FLOOR}",
        "",
        "## Regime-Level Summary (Async ratio = 20 vs Sync, across delays)",
        "",
        "| Regime | Mode | Mutual Coop | Mutual Defect | No-op Any | Joint Payoff | Policy Div | Pool Mean | Low-Pool Frac |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for reg in regimes:
        for mode in ("sync", "async"):
            sub = [
                e for e in episodes
                if e["regime"] == reg and e["mode"] == mode and int(e["ratio"]) == 20
            ]
            def avg(k: str) -> float:
                return sum(float(x[k]) for x in sub) / len(sub)
            lines.append(
                f"| {reg} | {mode} | {avg('mutual_coop_rate'):.3f} | {avg('mutual_defect_rate'):.3f} "
                f"| {avg('noop_any_rate'):.3f} | {avg('joint_payoff_mean'):.3f} | {avg('policy_divergence_mean'):.3f} "
                f"| {avg('pool_mean'):.2f} | {avg('low_resource_frac'):.3f} |"
            )

    lines += [
        "",
        "## Key Async − Sync Contrasts (ratio = 20, delay = 2 & 8)",
        "",
        "| Regime | Delay | Δ Mutual Coop [95% CI] | Δ Joint Payoff [95% CI] | Δ Policy Div [95% CI] |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        if int(row["ratio"]) == 20 and int(row["delay"]) in (2, 8):
            lines.append(
                f"| {row['regime']} | {row['delay']} "
                f"| {row['delta_mutual_coop_rate_mean']:+.3f} [{row['delta_mutual_coop_rate_ci95_lo']:+.3f}, {row['delta_mutual_coop_rate_ci95_hi']:+.3f}] "
                f"| {row['delta_joint_payoff_mean_mean']:+.3f} [{row['delta_joint_payoff_mean_ci95_lo']:+.3f}, {row['delta_joint_payoff_mean_ci95_hi']:+.3f}] "
                f"| {row['delta_policy_divergence_mean_mean']:+.3f} [{row['delta_policy_divergence_mean_ci95_lo']:+.3f}, {row['delta_policy_divergence_mean_ci95_hi']:+.3f}] |"
            )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run resource-constrained asynchronous strategy evolution experiment.")
    parser.add_argument("--out", type=Path, default=Path("runs/v4_resource"))
    parser.add_argument("--seed-base", type=int, default=548000)
    parser.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed")
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--horizon", type=int, default=240)
    args = parser.parse_args()
    run_factorial(args.out, seeds=args.seeds, seed_base=args.seed_base, belief_context=args.belief_context, horizon=args.horizon)
    print(f"Completed pilot run -> {args.out}")


if __name__ == "__main__":
    main()
