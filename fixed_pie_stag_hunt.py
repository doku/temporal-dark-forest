"""Stag Hunt + Fixed-Pie (Zero-Sum Per-Round) Resource Claim Experiment.

Combines a non-zero-sum coordination game (Stag Hunt) with a rivalrous,
fixed-pie per-round resource constraint so cooperation is ALWAYS affordable
(no permanent exhaustion trap) while defection/hoarding creates zero-sum
contention for the round's resource budget.

Action costs per round:
  C (Cooperate / Share) = 0.5
  D (Defect / Hoard)    = 1.0

Fixed-pie regimes (regenerated fresh every round, zero carryover):
  abundant_pie (R = 2.2): CC (1.0), CD/DC (1.5), DD (2.0) all fit.
  balanced_pie (R = 1.6): CC (1.0) & CD (1.5) fit; DD (2.0) contends randomly.
  tight_pie    (R = 1.2): CC (1.0) fits; CD (1.5) & DD (2.0) contend randomly.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim

COST_C = 0.5
COST_D = 1.0

PIE_REGIMES: Dict[str, float] = {
    "abundant_pie": 2.2,
    "balanced_pie": 1.6,
    "tight_pie": 1.2,
}

INIT_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("TFT", "TFT"),
    ("ALL_C", "TFT"),
    ("GENEROUS", "TFT"),
    ("CAUTIOUS", "CAUTIOUS"),
)


def resolve_fixed_pie_round(
    act_a: int,
    act_b: int,
    pie: float,
    order_rng: random.Random,
) -> Tuple[float, float, int, int, int]:
    """Resolve one round under fixed-pie allocation with randomized priority.

    Returns (payoff_a, payoff_b, squeezed_a, squeezed_b, a_first).
    Base Stag Hunt payoffs: CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2).
    Any agent whose requested cost does not fit in the remaining pie is
    squeezed out (receives 0 payoff for the round).
    """
    cost_a = COST_C if act_a == sim.COOP else COST_D
    cost_b = COST_C if act_b == sim.COOP else COST_D
    a_first = 1 if order_rng.random() < 0.5 else 0

    rem = pie
    ok_a = ok_b = False
    if a_first:
        if cost_a <= rem + 1e-9:
            ok_a = True
            rem -= cost_a
        if cost_b <= rem + 1e-9:
            ok_b = True
    else:
        if cost_b <= rem + 1e-9:
            ok_b = True
            rem -= cost_b
        if cost_a <= rem + 1e-9:
            ok_a = True

    if act_a == sim.COOP and act_b == sim.COOP:
        base_a, base_b = 4.0, 4.0
    elif act_a == sim.COOP and act_b == sim.DEFECT:
        base_a, base_b = 0.0, 3.0
    elif act_a == sim.DEFECT and act_b == sim.COOP:
        base_a, base_b = 3.0, 0.0
    else:
        base_a, base_b = 2.0, 2.0

    pa = base_a if ok_a else 0.0
    pb = base_b if ok_b else 0.0
    return pa, pb, (0 if ok_a else 1), (0 if ok_b else 1), a_first


def expected_pie_payoffs(pie: float) -> Tuple[float, float, float, float]:
    """Exact expected payoff to `my` for joint actions (CC, CD, DC, DD)."""
    def exp_my(ma: int, oa: int) -> float:
        total = 0.0
        for my_first in (True, False):
            cm = COST_C if ma == sim.COOP else COST_D
            co = COST_C if oa == sim.COOP else COST_D
            rem = pie
            ok_m = False
            if my_first:
                if cm <= rem + 1e-9:
                    ok_m = True
            else:
                if co <= rem + 1e-9:
                    rem -= co
                if cm <= rem + 1e-9:
                    ok_m = True
            if not ok_m:
                p = 0.0
            elif ma == sim.COOP and oa == sim.COOP:
                p = 4.0
            elif ma == sim.COOP and oa == sim.DEFECT:
                p = 0.0
            elif ma == sim.DEFECT and oa == sim.COOP:
                p = 3.0
            else:
                p = 2.0
            total += 0.5 * p
        return total

    return (
        exp_my(sim.COOP, sim.COOP),
        exp_my(sim.COOP, sim.DEFECT),
        exp_my(sim.DEFECT, sim.COOP),
        exp_my(sim.DEFECT, sim.DEFECT),
    )


@lru_cache(maxsize=None)
def markov_pie_payoff(
    my_idx: int,
    opp_idx: int,
    my_last: Optional[int],
    opp_last: Optional[int],
    pie: float,
    lookahead: int,
    discount: float,
    tremble: float,
) -> float:
    my_p = sim.POLICIES[my_idx]
    op_p = sim.POLICIES[opp_idx]
    exp_pay = expected_pie_payoffs(pie)

    pm0 = my_p.coop_prob(opp_last, tremble)
    po0 = op_p.coop_prob(my_last, tremble)
    dist = [pm0 * po0, pm0 * (1.0 - po0), (1.0 - pm0) * po0, (1.0 - pm0) * (1.0 - po0)]

    t_rows = []
    for s in range(4):
        sm = s >> 1
        so = s & 1
        pm = my_p.coop_prob(so, tremble)
        po = op_p.coop_prob(sm, tremble)
        t_rows.append((pm * po, pm * (1.0 - po), (1.0 - pm) * po, (1.0 - pm) * (1.0 - po)))

    total = 0.0
    disc = 1.0
    for _ in range(lookahead):
        total += disc * (
            dist[0] * exp_pay[0] + dist[1] * exp_pay[1] + dist[2] * exp_pay[2] + dist[3] * exp_pay[3]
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


def eval_pie_policy(
    cand_idx: int,
    cur_idx: int,
    post: Sequence[float],
    my_last: Optional[int],
    opp_last: Optional[int],
    pie: float,
    lookahead: int = 12,
    discount: float = 0.95,
    tremble: float = 0.02,
    switching_cost: float = 0.35,
    planner_delay_aware: bool = False,
    delay: int = 0,
    my_tail: Optional[Tuple[int, ...]] = None,
) -> float:
    # planner_delay_aware=False (default) is the original zero-delay rollout;
    # True uses sim.delayed_markov_expected_payoff (lagged reactions).
    val = 0.0
    for oi, prob in enumerate(post):
        if prob < 1e-6:
            continue
        if planner_delay_aware:
            if my_tail is None:
                raise ValueError("planner_delay_aware requires my_tail")
            val += prob * sim.delayed_markov_expected_payoff(
                cand_idx, oi, expected_pie_payoffs(pie), delay, my_tail,
                -1 if opp_last is None else opp_last,
                lookahead, discount, tremble,
            )
        else:
            val += prob * markov_pie_payoff(cand_idx, oi, my_last, opp_last, pie, lookahead, discount, tremble)
    if cand_idx != cur_idx:
        val -= switching_cost
    return val


def run_pie_episode(
    regime: str,
    mode: str,
    ratio: int,
    delay: int,
    fast_role: str,
    init_a: str,
    init_b: str,
    seed: int,
    horizon: int = 240,
    reveal_policy: bool = False,
    belief_context: str = "fixed",  # "fixed" (default) or "legacy"; see sim.belief_context_action
    planner_delay_aware: bool = False,  # False = original zero-delay planner rollout
) -> Dict[str, object]:
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag early
    if planner_delay_aware and not 0 <= delay <= 3:
        raise ValueError(f"planner_delay_aware supports delay 0..3, got {delay}")
    pie = PIE_REGIMES[regime]
    n_pol = len(sim.POLICIES)
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)

    pol_a = sim.NAMED_POLICIES[init_a]
    pol_b = sim.NAMED_POLICIES[init_b]
    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol

    inbox_a: Dict[int, List[sim.Message]] = {}
    inbox_b: Dict[int, List[sim.Message]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    mutual_c = mutual_d = squeeze_events = 0
    payoff_a = payoff_b = 0.0
    div_sum = 0.0

    for t in range(horizon):
        del_a = inbox_a.pop(t, [])
        del_b = inbox_b.pop(t, [])
        if not reveal_policy:
            post_a = sim.apply_hazard(post_a, 0.08)
            post_b = sim.apply_hazard(post_b, 0.08)

        for msg in del_a:
            obs_b = hist_b[msg.send_round]
            ctx_a = sim.belief_context_action(hist_a, msg.send_round, delay, belief_context)
            if not reveal_policy:
                post_a = sim.bayesian_update(post_a, obs_b, ctx_a, 0.02)
            last_obs_b_for_a = obs_b
        for msg in del_b:
            obs_a = hist_a[msg.send_round]
            ctx_b = sim.belief_context_action(hist_b, msg.send_round, delay, belief_context)
            if not reveal_policy:
                post_b = sim.bayesian_update(post_b, obs_a, ctx_b, 0.02)
            last_obs_a_for_b = obs_a

        if reveal_policy:
            post_a = [1.0 if i == pol_b else 0.0 for i in range(n_pol)]
            post_b = [1.0 if i == pol_a else 0.0 for i in range(n_pol)]

        bud_a = sim.scheduled_budget(mode, fast_role == "A", ratio, t, "even", n_pol)
        bud_b = sim.scheduled_budget(mode, fast_role == "B", ratio, t, "even", n_pol)

        def pick(cur_idx: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random, my_hist: List[int]) -> int:
            my_tail = sim.my_history_tail(my_hist, delay) if planner_delay_aware else None
            kw = dict(planner_delay_aware=planner_delay_aware, delay=delay, my_tail=my_tail)
            best_idx = cur_idx
            best_val = eval_pie_policy(cur_idx, cur_idx, post, ml, ol, pie, **kw)
            for ci in srng.sample(range(n_pol), bud):
                v = eval_pie_policy(ci, cur_idx, post, ml, ol, pie, **kw)
                if v > best_val + 1e-6:
                    best_val = v
                    best_idx = ci
            return best_idx

        pol_a = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a, hist_a)
        pol_b = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b, hist_b)
        div_sum += sim.policy_divergence(pol_a, pol_b)

        act_a = sim.POLICIES[pol_a].choose_action(last_obs_b_for_a, 0.02, act_rng_a)
        act_b = sim.POLICIES[pol_b].choose_action(last_obs_a_for_b, 0.02, act_rng_b)
        hist_a.append(act_a)
        hist_b.append(act_b)

        pa, pb, sq_a, sq_b, _ = resolve_fixed_pie_round(act_a, act_b, pie, order_rng)
        payoff_a += pa
        payoff_b += pb
        if sq_a or sq_b:
            squeeze_events += 1
        if act_a == sim.COOP and act_b == sim.COOP:
            mutual_c += 1
        elif act_a == sim.DEFECT and act_b == sim.DEFECT:
            mutual_d += 1

        arr = t + 1 + delay
        inbox_b.setdefault(arr, []).append(sim.Message("A", t, arr, pol_a, act_a))
        inbox_a.setdefault(arr, []).append(sim.Message("B", t, arr, pol_b, act_b))

    h = float(horizon)
    return {
        "regime": regime,
        "mode": mode,
        "ratio": ratio,
        "delay": delay,
        "fast_role": fast_role,
        "init_pair": f"{init_a}_{init_b}",
        "seed": seed,
        "reveal_policy": reveal_policy,
        "belief_context": belief_context,
        "planner_delay_aware": planner_delay_aware,
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "squeeze_rate": squeeze_events / h,
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "policy_divergence_mean": div_sum / h,
    }


def run_suite(out_dir: Path, seeds: int = 5, horizon: int = 240) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    regimes = ("abundant_pie", "balanced_pie", "tight_pie")
    ratios = (1, 5, 20)
    delays = (0, 2, 8)

    episodes: List[Dict[str, object]] = []
    for reg in regimes:
        for mode in ("sync", "async"):
            for ratio in ratios:
                for delay in delays:
                    for ia, ib in INIT_PAIRS:
                        for role in ("A", "B"):
                            for seed in range(seeds):
                                episodes.append(run_pie_episode(reg, mode, ratio, delay, role, ia, ib, seed, horizon))

    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)

    # Paired contrasts (async - sync)
    idx = {
        (e["regime"], e["mode"], e["ratio"], e["delay"], e["init_pair"], e["fast_role"], e["seed"]): e
        for e in episodes
    }

    lines = [
        "# Stag Hunt + Fixed-Pie (Zero-Sum Per-Round) Resource Report",
        "",
        f"- **Episodes:** {len(episodes)} (`3` pie regimes × `2` modes × `3` ratios × `3` delays × `4` init pairs × `2` roles × `{seeds}` seeds)",
        "- **Costs:** `C = 0.5`, `D = 1.0` | **Pies:** `abundant_pie = 2.2`, `balanced_pie = 1.6`, `tight_pie = 1.2`",
        "- **Key property:** `CC` (`1.0`) ALWAYS fits in every regime; only `D` triggers zero-sum contention.",
        "",
        "## Regime × Delay Summary (ratio = 20, Async vs Sync)",
        "",
        "| Regime | Delay | Mode | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff | Policy Div |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for reg in regimes:
        for delay in delays:
            for mode in ("sync", "async"):
                sub = [e for e in episodes if e["regime"] == reg and e["delay"] == delay and e["mode"] == mode and e["ratio"] == 20]
                def avg(k: str) -> float:
                    return sum(float(x[k]) for x in sub) / len(sub)
                lines.append(
                    f"| {reg} | {delay} | {mode} | {avg('mutual_coop_rate'):.3f} | {avg('mutual_defect_rate'):.3f} "
                    f"| {avg('squeeze_rate'):.3f} | {avg('joint_payoff_mean'):.3f} | {avg('policy_divergence_mean'):.3f} |"
                )

    lines += [
        "",
        "## Async − Sync Interaction Contrasts (ratio = 20)",
        "",
        "| Regime | Delay | Δ Mutual Coop [95% CI] | Δ Mutual Defect [95% CI] | Δ Joint Payoff [95% CI] |",
        "|---|---:|---:|---:|---:|",
    ]
    for reg in regimes:
        for delay in delays:
            dc, dd, dp = [], [], []
            for ia, ib in INIT_PAIRS:
                for role in ("A", "B"):
                    for seed in range(seeds):
                        ea = idx[(reg, "async", 20, delay, f"{ia}_{ib}", role, seed)]
                        es = idx[(reg, "sync", 20, delay, f"{ia}_{ib}", role, seed)]
                        dc.append(float(ea["mutual_coop_rate"]) - float(es["mutual_coop_rate"]))
                        dd.append(float(ea["mutual_defect_rate"]) - float(es["mutual_defect_rate"]))
                        dp.append(float(ea["joint_payoff_mean"]) - float(es["joint_payoff_mean"]))
            mc, lc, hc = sim._mean_ci95(dc)
            md, ld, hd = sim._mean_ci95(dd)
            mp, lp, hp = sim._mean_ci95(dp)
            lines.append(
                f"| {reg} | {delay} | {mc:+.3f} [{lc:+.3f}, {hc:+.3f}] "
                f"| {md:+.3f} [{ld:+.3f}, {hd:+.3f}] | {mp:+.3f} [{lp:+.3f}, {hp:+.3f}] |"
            )

    # Sanity check: reveal_policy at ratio=20, delay=2 across all 3 pie regimes
    lines += [
        "",
        "## Sanity Check: `reveal_policy` (async, ratio = 20, delay = 2)",
        "",
        "| Regime | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff |",
        "|---|---:|---:|---:|---:|",
    ]
    for reg in regimes:
        sub = [
            run_pie_episode(reg, "async", 20, 2, role, ia, ib, seed, horizon, reveal_policy=True)
            for ia, ib in INIT_PAIRS for role in ("A", "B") for seed in range(seeds)
        ]
        def avg(k: str) -> float:
            return sum(float(x[k]) for x in sub) / len(sub)
        lines.append(
            f"| {reg} | {avg('mutual_coop_rate'):.3f} | {avg('mutual_defect_rate'):.3f} "
            f"| {avg('squeeze_rate'):.3f} | {avg('joint_payoff_mean'):.3f} |"
        )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run_suite(Path("runs/fixed_pie_pilot"))
    print("Completed Fixed-Pie Stag Hunt experiment -> runs/fixed_pie_pilot")
