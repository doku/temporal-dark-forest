"""Queue 2.1: Continuous (p_C, p_D) in [0, 1]^2 policy dynamics (no discrete grid).

Tests whether the d=1..2 asynchronous-cognition penalty is driven by
large-jump strategy updates (step radius eta) rather than discrete grid spacing.
Sweeps eta in {0.05, 0.15, 0.30, 0.50, 1.00 (global)} x delay d in {0, 1, 2, 4}.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/queue_2_1_continuous_policies")
ETAS = [0.05, 0.15, 0.30, 0.50, 1.00]
DELAYS = [0, 1, 2, 4]
INIT_PAIRS = [
    ((1.0, 1.0), (1.0, 1.0)),  # ALL_C
    ((0.0, 0.0), (0.0, 0.0)),  # ALL_D
    ((1.0, 0.0), (1.0, 0.0)),  # TFT
    ((1.0, 0.25), (1.0, 0.25)),  # GENEROUS
    ((0.75, 0.0), (0.75, 0.0)),  # CAUTIOUS
]

# Belief discretization (fixed 5x5 reference posterior over opponent types;
# agents' OWN policies are strictly continuous in [0, 1]^2!)
REF_OPP = [(p.p_c, p.p_d) for p in sim.POLICIES]
N_OPP = len(REF_OPP)
PAY0, PAY1, PAY2, PAY3 = fp.expected_pie_payoffs(1.6)


def exact_cont_markov(
    my_pc: float,
    my_pd: float,
    op_pc: float,
    op_pd: float,
    ml: Optional[int],
    ol: Optional[int],
    lookahead: int = 12,
    discount: float = 0.95,
    tremble: float = 0.02,
) -> float:
    def eff(p: float) -> float:
        return (1.0 - tremble) * p + tremble * (1.0 - p)

    pm_c = eff(my_pc)
    pm_d = eff(my_pd)
    pm_i = eff(1.0)
    po_c = eff(op_pc)
    po_d = eff(op_pd)
    po_i = eff(1.0)

    def mprob(last: Optional[int]) -> float:
        if last is None:
            return pm_i
        return pm_c if last == sim.COOP else pm_d

    def oprob(last: Optional[int]) -> float:
        if last is None:
            return po_i
        return po_c if last == sim.COOP else po_d

    pm0 = mprob(ol)
    po0 = oprob(ml)
    d0 = pm0 * po0
    d1 = pm0 * (1.0 - po0)
    d2 = (1.0 - pm0) * po0
    d3 = (1.0 - pm0) * (1.0 - po0)

    t00 = pm_c * po_c; t01 = pm_c * (1.0 - po_c); t02 = (1.0 - pm_c) * po_c; t03 = (1.0 - pm_c) * (1.0 - po_c)
    t10 = pm_d * po_c; t11 = pm_d * (1.0 - po_c); t12 = (1.0 - pm_d) * po_c; t13 = (1.0 - pm_d) * (1.0 - po_c)
    t20 = pm_c * po_d; t21 = pm_c * (1.0 - po_d); t22 = (1.0 - pm_c) * po_d; t23 = (1.0 - pm_c) * (1.0 - po_d)
    t30 = pm_d * po_d; t31 = pm_d * (1.0 - po_d); t32 = (1.0 - pm_d) * po_d; t33 = (1.0 - pm_d) * (1.0 - po_d)

    total = 0.0
    disc = 1.0
    for _ in range(lookahead):
        total += disc * (d0 * PAY0 + d1 * PAY1 + d2 * PAY2 + d3 * PAY3)
        disc *= discount
        n0 = d0 * t00 + d1 * t10 + d2 * t20 + d3 * t30
        n1 = d0 * t01 + d1 * t11 + d2 * t21 + d3 * t31
        n2 = d0 * t02 + d1 * t12 + d2 * t22 + d3 * t32
        n3 = d0 * t03 + d1 * t13 + d2 * t23 + d3 * t33
        d0, d1, d2, d3 = n0, n1, n2, n3
    return total


def eval_cont(
    cand_pc: float,
    cand_pd: float,
    cur_pc: float,
    cur_pd: float,
    post: Sequence[float],
    ml: Optional[int],
    ol: Optional[int],
    c_switch: float = 0.35,
) -> float:
    val = 0.0
    for j, w in enumerate(post):
        if w > 1e-4:
            opc, opd = REF_OPP[j]
            val += w * exact_cont_markov(cand_pc, cand_pd, opc, opd, ml, ol)
    if (cand_pc != cur_pc) or (cand_pd != cur_pd):
        val -= c_switch
    return val


def run_cont_episode(
    eta: float,
    mode: str,
    delay: int,
    fast_role: str,
    init_a: Tuple[float, float],
    init_b: Tuple[float, float],
    seed: int,
    ratio: int = 20,
    horizon: int = 180,
    hazard: float = 0.08,
    tremble: float = 0.02,
) -> Dict[str, float]:
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)

    pc_a, pd_a = init_a
    pc_b, pd_b = init_b
    post_a = [1.0 / N_OPP] * N_OPP
    post_b = [1.0 / N_OPP] * N_OPP

    inbox_a: Dict[int, List[Tuple[int, int]]] = {}
    inbox_b: Dict[int, List[Tuple[int, int]]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    mutual_c = mutual_d = 0
    sw_fast = sw_slow = 0
    jump_fast = 0.0

    for t in range(horizon):
        del_a = inbox_a.pop(t, ())
        del_b = inbox_b.pop(t, ())
        post_a = sim.apply_hazard(post_a, hazard)
        post_b = sim.apply_hazard(post_b, hazard)
        for sr, ob in del_a:
            ctx = hist_a[sr - 1] if sr > 0 else None
            post_a = sim.bayesian_update(post_a, ob, ctx, tremble)
            last_obs_b_for_a = ob
        for sr, oa in del_b:
            ctx = hist_b[sr - 1] if sr > 0 else None
            post_b = sim.bayesian_update(post_b, oa, ctx, tremble)
            last_obs_a_for_b = oa

        bud_a = ratio if (mode == "async" and fast_role == "A") else 1
        bud_b = ratio if (mode == "async" and fast_role == "B") else 1

        def pick(cur_pc: float, cur_pd: float, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random) -> Tuple[float, float]:
            best_pc, best_pd = cur_pc, cur_pd
            best_val = eval_cont(cur_pc, cur_pd, cur_pc, cur_pd, post, ml, ol)
            for _ in range(bud):
                if eta >= 1.0:
                    cpc = srng.random()
                    cpd = srng.random()
                else:
                    cpc = max(0.0, min(1.0, cur_pc + srng.uniform(-eta, eta)))
                    cpd = max(0.0, min(1.0, cur_pd + srng.uniform(-eta, eta)))
                v = eval_cont(cpc, cpd, cur_pc, cur_pd, post, ml, ol)
                if v > best_val + 1e-6:
                    best_val = v
                    best_pc, best_pd = cpc, cpd
            return best_pc, best_pd

        npc_a, npd_a = pick(pc_a, pd_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a)
        npc_b, npd_b = pick(pc_b, pd_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b)

        da = math.hypot(npc_a - pc_a, npd_a - pd_a)
        db = math.hypot(npc_b - pc_b, npd_b - pd_b)
        if fast_role == "A":
            sw_fast += (1 if da > 0 else 0)
            sw_slow += (1 if db > 0 else 0)
            jump_fast += da
        else:
            sw_fast += (1 if db > 0 else 0)
            sw_slow += (1 if da > 0 else 0)
            jump_fast += db
        pc_a, pd_a = npc_a, npd_a
        pc_b, pd_b = npc_b, npd_b

        def act(pc: float, pd: float, ol: Optional[int], rng: random.Random) -> int:
            base = 1.0 if ol is None else (pc if ol == sim.COOP else pd)
            eff = (1.0 - tremble) * base + tremble * (1.0 - base)
            return sim.COOP if rng.random() < eff else sim.DEFECT

        aa = act(pc_a, pd_a, last_obs_b_for_a, act_rng_a)
        ab = act(pc_b, pd_b, last_obs_a_for_b, act_rng_b)
        hist_a.append(aa)
        hist_b.append(ab)
        fp.resolve_fixed_pie_round(aa, ab, 1.6, order_rng)
        if aa == sim.COOP and ab == sim.COOP:
            mutual_c += 1
        elif aa == sim.DEFECT and ab == sim.DEFECT:
            mutual_d += 1

        arr = t + 1 + delay
        inbox_b.setdefault(arr, []).append((t, aa))
        inbox_a.setdefault(arr, []).append((t, ab))

    h = float(horizon)
    return {
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "sw_fast": sw_fast / h,
        "sw_slow": sw_slow / h,
        "jump_fast": jump_fast / h,
    }


def paired_t_pvalue(diffs: List[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_pairs = 60
    rows = []

    print(f"Running continuous (p_C, p_D) sweep: {len(ETAS)} etas x {len(DELAYS)} delays x {n_pairs} paired eps...")
    for eta in ETAS:
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = sw_s = sw_a = jf_a = 0.0
            for idx in range(n_pairs):
                seed = 80000 + idx
                fast_role = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = run_cont_episode(eta, "sync", d, fast_role, ia, ib, seed)
                ea = run_cont_episode(eta, "async", d, fast_role, ia, ib, seed)
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
                sw_s += es["sw_fast"]
                sw_a += ea["sw_fast"]
                jf_a += ea["jump_fast"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            row = {
                "eta": eta,
                "delay": d,
                "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4),
                "sw_fast_sync": round(sw_s / n_pairs, 4),
                "sw_fast_async": round(sw_a / n_pairs, 4),
                "jump_fast_async": round(jf_a / n_pairs, 4),
                "p_raw": round(pv, 6),
            }
            rows.append(row)
            star = "*" if pv < 0.05 else " "
            print(
                f"  eta={eta:.2f} d={d}: delta={md:+.4f}{star} "
                f"(sync={row['mc_sync']:.3f}, async={row['mc_async']:.3f}) "
                f"sw={row['sw_fast_sync']:.3f}->{row['sw_fast_async']:.3f} p={pv:.5f}"
            )

    with (OUT_DIR / "continuous_policy_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
