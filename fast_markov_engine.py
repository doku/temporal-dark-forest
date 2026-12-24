"""Precomputed |Pi| x |Pi| exact 4x4 Markov payoff engine for fast sweeps.

Pure Python 3.10+ standard library. Produces exact numerical agreement with
`fixed_pie_stag_hunt.markov_pie_payoff` and `run_pie_episode`, while replacing
per-call tuple hashing and repeated 4x4 rollouts with a flat precomputed table.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim
import fixed_pie_stag_hunt as fp


def build_grid_policies(levels: Sequence[float]) -> Tuple[sim.Policy, ...]:
    """Build a |levels|^2 reactive (p_C, p_D) policy grid."""
    pols: List[sim.Policy] = []
    idx = 0
    for pc in levels:
        for pd in levels:
            pols.append(sim.Policy(index=idx, p_c=float(pc), p_d=float(pd), p_init=1.0))
            idx += 1
    return tuple(pols)


def build_uniform_grid(k: int) -> Tuple[sim.Policy, ...]:
    """Build a uniform k x k grid over [0, 1]^2 (k=5 -> 25, k=7 -> 49, k=9 -> 81)."""
    if k < 2:
        raise ValueError("Grid size k must be >= 2")
    return build_grid_policies([i / float(k - 1) for i in range(k)])


def nearest_policy_index(policies: Sequence[sim.Policy], ref_name: str) -> int:
    ref = sim.POLICIES[sim.NAMED_POLICIES[ref_name]]
    return min(
        range(len(policies)),
        key=lambda i: (policies[i].p_c - ref.p_c) ** 2 + (policies[i].p_d - ref.p_d) ** 2,
    )


def expected_fixed_pie_payoffs(
    pie: float,
    c_c: float = 0.5,
    c_d: float = 1.0,
) -> Tuple[float, float, float, float]:
    """Exact expected Stag Hunt payoffs under fixed-pie random-priority allocation."""
    if abs(c_c - 0.5) < 1e-12 and abs(c_d - 1.0) < 1e-12:
        return fp.expected_pie_payoffs(pie)
    p_cc = 4.0 if (c_c + c_c) <= pie else 2.0
    if (c_c + c_d) <= pie:
        p_cd, p_dc = 0.0, 3.0
    else:
        p_cd, p_dc = 0.0, 1.5
    p_dd = 2.0 if (c_d + c_d) <= pie else 1.0
    return p_cc, p_cd, p_dc, p_dd


class FastMarkovTable:
    """Flat precomputed table of exact 4x4 Markov discounted expected payoffs.

    Indexed as table[state][self_idx][opp_idx] where state = s_self * 2 + s_opp.
    This layout gives sequential inner-loop access across opp_idx during belief
    expectation dot products.
    """

    def __init__(
        self,
        policies: Sequence[sim.Policy],
        pie: float,
        horizon_lookahead: int = 12,
        discount: float = 0.95,
        tremble: float = 0.02,
        c_c: float = 0.5,
        c_d: float = 1.0,
    ) -> None:
        self.policies = tuple(policies)
        self.n = len(self.policies)
        self.pie = float(pie)
        self.horizon_lookahead = int(horizon_lookahead)
        self.discount = float(discount)
        self.tremble = float(tremble)
        self.c_c = float(c_c)
        self.c_d = float(c_d)
        self.payoffs = expected_fixed_pie_payoffs(self.pie, self.c_c, self.c_d)

        # State encoding matches fp.markov_pie_payoff:
        # 0 -> 0 (D/C per sim constant), 1 -> 1, 2 -> None (initial round)
        n = self.n
        pay0, pay1, pay2, pay3 = self.payoffs
        tables: List[List[List[float]]] = [[[0.0] * n for _ in range(n)] for _ in range(9)]
        pols = self.policies
        eff_states = [
            [p.coop_prob(0, tremble), p.coop_prob(1, tremble), p.coop_prob(None, tremble)]
            for p in pols
        ]

        for i in range(n):
            ps_all = eff_states[i]
            for j in range(n):
                po_all = eff_states[j]
                # Exact 4-state transition matrix rows matching fp.markov_pie_payoff:
                # s in 0..3: sm = s >> 1 (my last), so = s & 1 (opp last)
                pm_0 = ps_all[0]
                pm_1 = ps_all[1]
                po_0 = po_all[0]
                po_1 = po_all[1]
                t0 = (pm_0 * po_0, pm_0 * (1.0 - po_0), (1.0 - pm_0) * po_0, (1.0 - pm_0) * (1.0 - po_0))
                t1 = (pm_1 * po_0, pm_1 * (1.0 - po_0), (1.0 - pm_1) * po_0, (1.0 - pm_1) * (1.0 - po_0))
                t2 = (pm_0 * po_1, pm_0 * (1.0 - po_1), (1.0 - pm_0) * po_1, (1.0 - pm_0) * (1.0 - po_1))
                t3 = (pm_1 * po_1, pm_1 * (1.0 - po_1), (1.0 - pm_1) * po_1, (1.0 - pm_1) * (1.0 - po_1))

                for ml_code in range(3):
                    po_init = po_all[ml_code]
                    for ol_code in range(3):
                        pm_init = ps_all[ol_code]
                        d0 = pm_init * po_init
                        d1 = pm_init * (1.0 - po_init)
                        d2 = (1.0 - pm_init) * po_init
                        d3 = (1.0 - pm_init) * (1.0 - po_init)
                        total = 0.0
                        disc = 1.0
                        for _ in range(horizon_lookahead):
                            total += disc * (d0 * pay0 + d1 * pay1 + d2 * pay2 + d3 * pay3)
                            disc *= discount
                            n0 = d0 * t0[0] + d1 * t1[0] + d2 * t2[0] + d3 * t3[0]
                            n1 = d0 * t0[1] + d1 * t1[1] + d2 * t2[1] + d3 * t3[1]
                            n2 = d0 * t0[2] + d1 * t1[2] + d2 * t2[2] + d3 * t3[2]
                            n3 = d0 * t0[3] + d1 * t1[3] + d2 * t2[3] + d3 * t3[3]
                            d0, d1, d2, d3 = n0, n1, n2, n3
                        tables[ml_code * 3 + ol_code][i][j] = total

        self.tables = tables

    def lookup(self, self_idx: int, opp_idx: int, s_self: Optional[int], s_opp: Optional[int]) -> float:
        mc = 2 if s_self is None else s_self
        oc = 2 if s_opp is None else s_opp
        return self.tables[mc * 3 + oc][self_idx][opp_idx]

    def eval_policy(
        self,
        cand_idx: int,
        cur_idx: int,
        post: Sequence[float],
        ml: Optional[int],
        ol: Optional[int],
        c_switch: float = 0.35,
    ) -> float:
        mc = 2 if ml is None else ml
        oc = 2 if ol is None else ol
        row = self.tables[mc * 3 + oc][cand_idx]
        val = 0.0
        for j, w in enumerate(post):
            if w > 1e-6:
                val += w * row[j]
        if cand_idx != cur_idx:
            val -= c_switch
        return val


@dataclass(frozen=True)
class FastEpisodeParams:
    mode: str = "async"
    ratio: int = 20
    delay_a: int = 2
    delay_b: int = 2
    fast_role: str = "A"
    init_a: str = "TFT"
    init_b: str = "TFT"
    seed: int = 0
    horizon: int = 240
    c_switch: float = 0.35
    hazard: float = 0.08
    tremble: float = 0.02
    p_reveal: float = 0.0
    obs_flip_prob: float = 0.0
    msg_drop_prob: float = 0.0
    cooldown_k: int = 0
    entropy_throttle: Optional[float] = None
    schedule: str = "even"
    # "fixed" (default): belief update conditions on the self-action the
    # opponent had received (sr-1-delay_other_direction); "legacy": sr-1.
    # NOTE: the precomputed table is a zero-delay planner rollout; there is
    # no planner_delay_aware option in this engine (use fixed_pie_stag_hunt).
    belief_context: str = "fixed"


def _bayesian_update_fast(
    post: List[float],
    obs_action: int,
    prev_ctx: Optional[int],
    policies: Sequence[sim.Policy],
    tremble: float,
) -> List[float]:
    n = len(post)
    out = [0.0] * n
    s = 0.0
    if obs_action == sim.COOP:
        for i in range(n):
            v = post[i] * policies[i].coop_prob(prev_ctx, tremble)
            out[i] = v
            s += v
    else:
        for i in range(n):
            v = post[i] * (1.0 - policies[i].coop_prob(prev_ctx, tremble))
            out[i] = v
            s += v
    if s <= 0.0:
        inv = 1.0 / n
        return [inv] * n
    inv_s = 1.0 / s
    return [v * inv_s for v in out]


def run_fast_episode(table: FastMarkovTable, params: FastEpisodeParams) -> Dict[str, float]:
    """Run one paired episode using a precomputed FastMarkovTable."""
    sim.belief_context_action([], 0, params.delay_a, params.belief_context)  # validate flag
    policies = table.policies
    n_pol = table.n
    eff_c = [
        (
            p.coop_prob(sim.COOP, params.tremble),
            p.coop_prob(sim.DEFECT, params.tremble),
        )
        for p in policies
    ]

    seed = params.seed
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)
    chan_rng = random.Random(seed * 1009 + 131)

    pol_a = nearest_policy_index(policies, params.init_a)
    pol_b = nearest_policy_index(policies, params.init_b)
    inv_n = 1.0 / n_pol
    post_a = [inv_n] * n_pol
    post_b = [inv_n] * n_pol

    inbox_a: Dict[int, List[Tuple[int, int]]] = {}
    inbox_b: Dict[int, List[Tuple[int, int]]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    last_switch_a = -9999
    last_switch_b = -9999
    mutual_c = mutual_d = squeeze_events = 0
    switches_fast = switches_slow = 0
    bacc_fast = bacc_slow = 0.0
    ent_fast = ent_slow = 0.0
    payoff_a = payoff_b = 0.0

    for t in range(params.horizon):
        del_a = inbox_a.pop(t, ())
        del_b = inbox_b.pop(t, ())

        if params.p_reveal < 1.0:
            post_a = sim.apply_hazard(post_a, params.hazard)
            post_b = sim.apply_hazard(post_b, params.hazard)

        for send_round, obs_b in del_a:
            ctx_a = sim.belief_context_action(hist_a, send_round, params.delay_b, params.belief_context)
            if params.p_reveal < 1.0:
                post_a = _bayesian_update_fast(post_a, obs_b, ctx_a, policies, params.tremble)
            last_obs_b_for_a = obs_b
        for send_round, obs_a in del_b:
            ctx_b = sim.belief_context_action(hist_b, send_round, params.delay_a, params.belief_context)
            if params.p_reveal < 1.0:
                post_b = _bayesian_update_fast(post_b, obs_a, ctx_b, policies, params.tremble)
            last_obs_a_for_b = obs_a

        if params.p_reveal >= 1.0 or (params.p_reveal > 0.0 and chan_rng.random() < params.p_reveal):
            post_a = [1.0 if i == pol_b else 0.0 for i in range(n_pol)]
            post_b = [1.0 if i == pol_a else 0.0 for i in range(n_pol)]

        acc_a = post_a[pol_b]
        acc_b = post_b[pol_a]
        ea = sim.belief_entropy(post_a)
        eb = sim.belief_entropy(post_b)
        if params.fast_role == "A":
            bacc_fast += acc_a
            bacc_slow += acc_b
            ent_fast += ea
            ent_slow += eb
        else:
            bacc_fast += acc_b
            bacc_slow += acc_a
            ent_fast += eb
            ent_slow += ea

        bud_a = sim.scheduled_budget(params.mode, params.fast_role == "A", params.ratio, t, params.schedule, n_pol)
        bud_b = sim.scheduled_budget(params.mode, params.fast_role == "B", params.ratio, t, params.schedule, n_pol)

        if params.entropy_throttle is not None:
            if params.fast_role == "A" and ea > params.entropy_throttle:
                bud_a = 1
            elif params.fast_role == "B" and eb > params.entropy_throttle:
                bud_b = 1

        def pick(
            cur_idx: int,
            post: Sequence[float],
            bud: int,
            ml: Optional[int],
            ol: Optional[int],
            srng: random.Random,
            can_switch: bool,
        ) -> int:
            if not can_switch or bud <= 0:
                return cur_idx
            best_idx = cur_idx
            best_val = table.eval_policy(cur_idx, cur_idx, post, ml, ol, params.c_switch)
            for ci in srng.sample(range(n_pol), min(bud, n_pol)):
                v = table.eval_policy(ci, cur_idx, post, ml, ol, params.c_switch)
                if v > best_val + 1e-6:
                    best_val = v
                    best_idx = ci
            return best_idx

        can_a = (t - last_switch_a) >= params.cooldown_k
        can_b = (t - last_switch_b) >= params.cooldown_k
        new_a = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a, can_a)
        new_b = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b, can_b)
        sw_a = 1 if new_a != pol_a else 0
        sw_b = 1 if new_b != pol_b else 0
        if sw_a:
            last_switch_a = t
        if sw_b:
            last_switch_b = t
        if params.fast_role == "A":
            switches_fast += sw_a
            switches_slow += sw_b
        else:
            switches_fast += sw_b
            switches_slow += sw_a
        pol_a, pol_b = new_a, new_b

        act_a = policies[pol_a].choose_action(last_obs_b_for_a, params.tremble, act_rng_a)
        act_b = policies[pol_b].choose_action(last_obs_a_for_b, params.tremble, act_rng_b)
        hist_a.append(act_a)
        hist_b.append(act_b)

        pa, pb, sq_a, sq_b, _ = fp.resolve_fixed_pie_round(act_a, act_b, table.pie, order_rng)
        payoff_a += pa
        payoff_b += pb
        if sq_a or sq_b:
            squeeze_events += 1
        if act_a == sim.COOP and act_b == sim.COOP:
            mutual_c += 1
        elif act_a == sim.DEFECT and act_b == sim.DEFECT:
            mutual_d += 1

        if params.msg_drop_prob <= 0.0 or chan_rng.random() >= params.msg_drop_prob:
            tx_a = (1 - act_a) if (params.obs_flip_prob > 0.0 and chan_rng.random() < params.obs_flip_prob) else act_a
            inbox_b.setdefault(t + 1 + params.delay_b, []).append((t, tx_a))
        if params.msg_drop_prob <= 0.0 or chan_rng.random() >= params.msg_drop_prob:
            tx_b = (1 - act_b) if (params.obs_flip_prob > 0.0 and chan_rng.random() < params.obs_flip_prob) else act_b
            inbox_a.setdefault(t + 1 + params.delay_a, []).append((t, tx_b))

    h = float(params.horizon)
    return {
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "squeeze_rate": squeeze_events / h,
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "bacc_fast": bacc_fast / h,
        "bacc_slow": bacc_slow / h,
        "ent_fast": ent_fast / h,
        "ent_slow": ent_slow / h,
        "switches_fast": switches_fast / h,
        "switches_slow": switches_slow / h,
    }
