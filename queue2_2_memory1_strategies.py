"""Queue 2.2: Memory-1 joint-state strategies (p_CC, p_CD, p_DC, p_DD).

Tests classic repeated-game strategies (ALL_C, ALL_D, TFT, GTFT, GRIM, WSLS,
STFT, TTFT, SOFT_GRIM) on balanced_pie (R=1.6) across delays d in {0, 1, 2, 4}:
  Part A: Fixed self-play survival under tremble (eps=0.02) and delay.
  Part B: Adaptive Bayesian sync vs. async selection over the 9-strategy library.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import archive_utils
import exp1_simulator as sim
import stats_helper
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/v4_queue2_2")  # v4 fixed-belief rerun; legacy untouched
SEED_BASE_SELF = 511200  # cell c: +c*60..+59
SEED_BASE_ADAPT = 513360  # delay i: +i*160..+159
DELAYS = [0, 1, 2, 4]
PAY0, PAY1, PAY2, PAY3 = fp.expected_pie_payoffs(1.6)


@dataclass(frozen=True)
class Mem1Policy:
    index: int
    name: str
    p_cc: float
    p_cd: float
    p_dc: float
    p_dd: float
    p_init: float = 1.0

    def base_prob(self, my_last: Optional[int], opp_last: Optional[int]) -> float:
        if my_last is None or opp_last is None:
            return self.p_init
        if my_last == sim.COOP and opp_last == sim.COOP:
            return self.p_cc
        if my_last == sim.COOP and opp_last == sim.DEFECT:
            return self.p_cd
        if my_last == sim.DEFECT and opp_last == sim.COOP:
            return self.p_dc
        return self.p_dd

    def coop_prob(self, my_last: Optional[int], opp_last: Optional[int], tremble: float = 0.02) -> float:
        p = self.base_prob(my_last, opp_last)
        return (1.0 - tremble) * p + tremble * (1.0 - p)


LIBRARY: Tuple[Mem1Policy, ...] = (
    Mem1Policy(0, "ALL_C", 1.0, 1.0, 1.0, 1.0, 1.0),
    Mem1Policy(1, "ALL_D", 0.0, 0.0, 0.0, 0.0, 0.0),
    Mem1Policy(2, "TFT", 1.0, 0.0, 1.0, 0.0, 1.0),
    Mem1Policy(3, "GTFT", 1.0, 0.3, 1.0, 0.3, 1.0),
    Mem1Policy(4, "GRIM", 1.0, 0.0, 0.0, 0.0, 1.0),
    Mem1Policy(5, "WSLS", 1.0, 0.0, 0.0, 1.0, 1.0),
    Mem1Policy(6, "STFT", 1.0, 0.0, 1.0, 0.0, 0.0),
    Mem1Policy(7, "FORGIVING_TFT", 1.0, 0.5, 1.0, 0.0, 1.0),
    Mem1Policy(8, "SOFT_GRIM", 1.0, 0.0, 0.0, 0.25, 1.0),
)
N_LIB = len(LIBRARY)


def build_mem1_table(lookahead: int = 12, discount: float = 0.95, tremble: float = 0.02) -> List[List[List[float]]]:
    """Precompute exact 4x4 Markov discounted payoffs for all (ml, ol) in {0,1,None}^2."""
    tables: List[List[List[float]]] = [[[0.0] * N_LIB for _ in range(N_LIB)] for _ in range(9)]
    vals = [None, 0, 1]
    states = [(sim.COOP, sim.COOP), (sim.COOP, sim.DEFECT), (sim.DEFECT, sim.COOP), (sim.DEFECT, sim.DEFECT)]

    for i, ps in enumerate(LIBRARY):
        for j, po in enumerate(LIBRARY):
            t_rows = []
            for ms, os_ in states:
                pm = ps.coop_prob(ms, os_, tremble)
                po_c = po.coop_prob(os_, ms, tremble)
                t_rows.append((pm * po_c, pm * (1.0 - po_c), (1.0 - pm) * po_c, (1.0 - pm) * (1.0 - po_c)))
            for mci, ml in enumerate((0, 1, None)):
                for oci, ol in enumerate((0, 1, None)):
                    pm0 = ps.coop_prob(ml, ol, tremble)
                    po0 = po.coop_prob(ol, ml, tremble)
                    d0 = pm0 * po0
                    d1 = pm0 * (1.0 - po0)
                    d2 = (1.0 - pm0) * po0
                    d3 = (1.0 - pm0) * (1.0 - po0)
                    total = 0.0
                    disc = 1.0
                    for _ in range(lookahead):
                        total += disc * (d0 * PAY0 + d1 * PAY1 + d2 * PAY2 + d3 * PAY3)
                        disc *= discount
                        n0 = d0 * t_rows[0][0] + d1 * t_rows[1][0] + d2 * t_rows[2][0] + d3 * t_rows[3][0]
                        n1 = d0 * t_rows[0][1] + d1 * t_rows[1][1] + d2 * t_rows[2][1] + d3 * t_rows[3][1]
                        n2 = d0 * t_rows[0][2] + d1 * t_rows[1][2] + d2 * t_rows[2][2] + d3 * t_rows[3][2]
                        n3 = d0 * t_rows[0][3] + d1 * t_rows[1][3] + d2 * t_rows[2][3] + d3 * t_rows[3][3]
                        d0, d1, d2, d3 = n0, n1, n2, n3
                    tables[mci * 3 + oci][i][j] = total
    return tables


def run_mem1_episode(
    tables: List[List[List[float]]],
    mode: str,
    delay: int,
    fast_role: str,
    init_a: int,
    init_b: int,
    seed: int,
    adaptive: bool = True,
    ratio: int = 7,
    horizon: int = 240,
    hazard: float = 0.08,
    tremble: float = 0.02,
    c_switch: float = 0.35,
    belief_context: str = "fixed",
) -> Dict[str, float]:
    # Memory-1 likelihood context is (opp's own prev action, self action opp
    # had received). "fixed": self part = hist_self[sr-1-delay]; "legacy":
    # hist_self[sr-1] (pre-fix). Opp's own prev (hist_opp[sr-1]) is unchanged:
    # opponent knows it, and it has been delivered to the observer by then.
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)

    pol_a, pol_b = init_a, init_b
    post_a = [1.0 / N_LIB] * N_LIB
    post_b = [1.0 / N_LIB] * N_LIB
    inbox_a: Dict[int, List[Tuple[int, int]]] = {}
    inbox_b: Dict[int, List[Tuple[int, int]]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    mutual_c = mutual_d = sw_fast = sw_slow = 0
    payoff_a = payoff_b = 0.0

    def code(v: Optional[int]) -> int:
        return 2 if v is None else v

    def bayesian_update_mem1(post: List[float], obs_opp: int, ctx_opp_prev: Optional[int], ctx_self_prev: Optional[int]) -> List[float]:
        out = [0.0] * N_LIB
        s = 0.0
        for i, p in enumerate(LIBRARY):
            pc = p.coop_prob(ctx_opp_prev, ctx_self_prev, tremble)
            lk = pc if obs_opp == sim.COOP else (1.0 - pc)
            v = post[i] * lk
            out[i] = v
            s += v
        if s <= 0.0:
            return [1.0 / N_LIB] * N_LIB
        inv = 1.0 / s
        return [v * inv for v in out]

    for t in range(horizon):
        del_a = inbox_a.pop(t, ())
        del_b = inbox_b.pop(t, ())
        if adaptive:
            post_a = sim.apply_hazard(post_a, hazard)
            post_b = sim.apply_hazard(post_b, hazard)
        for sr, ob in del_a:
            if adaptive:
                opp_prev = hist_b[sr - 1] if sr > 0 else None
                self_prev = sim.belief_context_action(hist_a, sr, delay, belief_context)
                post_a = bayesian_update_mem1(post_a, ob, opp_prev, self_prev)
            last_obs_b_for_a = ob
        for sr, oa in del_b:
            if adaptive:
                opp_prev = hist_a[sr - 1] if sr > 0 else None
                self_prev = sim.belief_context_action(hist_b, sr, delay, belief_context)
                post_b = bayesian_update_mem1(post_b, oa, opp_prev, self_prev)
            last_obs_a_for_b = oa

        if adaptive:
            bud_a = ratio if (mode == "async" and fast_role == "A") else 1
            bud_b = ratio if (mode == "async" and fast_role == "B") else 1

            def pick(cur: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random) -> int:
                mat = tables[code(ml) * 3 + code(ol)]
                best_i = cur
                best_v = sum(w * mat[cur][j] for j, w in enumerate(post) if w > 1e-6)
                for ci in srng.sample(range(N_LIB), min(bud, N_LIB)):
                    v = sum(w * mat[ci][j] for j, w in enumerate(post) if w > 1e-6)
                    if ci != cur:
                        v -= c_switch
                    if v > best_v + 1e-6:
                        best_v = v
                        best_i = ci
                return best_i

            na = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a)
            nb = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b)
            if fast_role == "A":
                sw_fast += int(na != pol_a); sw_slow += int(nb != pol_b)
            else:
                sw_fast += int(nb != pol_b); sw_slow += int(na != pol_a)
            pol_a, pol_b = na, nb

        ml_a = hist_a[-1] if hist_a else None
        ml_b = hist_b[-1] if hist_b else None
        pa_c = LIBRARY[pol_a].coop_prob(ml_a, last_obs_b_for_a, tremble)
        pb_c = LIBRARY[pol_b].coop_prob(ml_b, last_obs_a_for_b, tremble)
        aa = sim.COOP if act_rng_a.random() < pa_c else sim.DEFECT
        ab = sim.COOP if act_rng_b.random() < pb_c else sim.DEFECT
        hist_a.append(aa)
        hist_b.append(ab)
        rpa, rpb, _, _, _ = fp.resolve_fixed_pie_round(aa, ab, 1.6, order_rng)
        payoff_a += rpa
        payoff_b += rpb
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
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "sw_fast": sw_fast / h,
        "sw_slow": sw_slow / h,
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
    tables = build_mem1_table()

    print("=== Part A: Fixed self-play mutual cooperation under delay (n=60 seeds/cell; no beliefs, belief fix n/a) ===")
    self_rows = []
    cell = 0
    for p in LIBRARY:
        line = []
        for d in DELAYS:
            mcs = [
                run_mem1_episode(tables, "sync", d, "A", p.index, p.index,
                                 SEED_BASE_SELF + cell * 60 + s, adaptive=False)["mutual_coop_rate"]
                for s in range(60)
            ]
            mc = sum(mcs) / len(mcs)
            self_rows.append({"strategy": p.name, "delay": d, "n_seeds": 60, "self_play_mc": round(mc, 4)})
            line.append(f"d={d}:{mc:.3f}")
            cell += 1
        print(f"  {p.name:14s} | " + "  ".join(line), flush=True)
    with (OUT_DIR / "self_play_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(self_rows[0].keys())); w.writeheader(); w.writerows(self_rows)

    print("\n=== Part B: Adaptive sync vs. async over 9-strategy library [fixed beliefs] (n=160 paired eps, rho=7) ===")
    init_list = [(p.index, p.index) for p in LIBRARY]
    adapt_rows = []
    pair_rows = []
    for di, d in enumerate(DELAYS):
        diffs = []
        mc_s = mc_a = sw_s = sw_a = 0.0
        n_pairs = 160  # original cell n, unchanged
        for idx in range(n_pairs):
            seed = SEED_BASE_ADAPT + di * n_pairs + idx
            fast_role = "A" if idx % 2 == 0 else "B"
            ia, ib = init_list[idx % len(init_list)]
            es = run_mem1_episode(tables, "sync", d, fast_role, ia, ib, seed, adaptive=True, ratio=7, belief_context="fixed")
            ea = run_mem1_episode(tables, "async", d, fast_role, ia, ib, seed, adaptive=True, ratio=7, belief_context="fixed")
            diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
            pair_rows.append({"delay": d, "pair_idx": idx, "seed": seed, "fast_role": fast_role,
                              "init_strategy": LIBRARY[ia].name,
                              "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                              "delta": ea["mutual_coop_rate"] - es["mutual_coop_rate"]})
            mc_s += es["mutual_coop_rate"]; mc_a += ea["mutual_coop_rate"]
            sw_s += es["sw_fast"]; sw_a += ea["sw_fast"]
        md = sum(diffs) / n_pairs
        pv = paired_t_pvalue(diffs)
        ci = stats_helper.bootstrap_ci(diffs, n_boot=10000)
        adapt_rows.append({"delay": d, "n_pairs": n_pairs,
                           "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
                           "mean_delta": round(md, 4), "ci_lo": round(ci.lo, 4), "ci_hi": round(ci.hi, 4),
                           "sw_fast_sync": round(sw_s / n_pairs, 4), "sw_fast_async": round(sw_a / n_pairs, 4),
                           "p_raw": pv})
        print(f"  d={d}: delta={md:+.4f} [{ci.lo:+.4f},{ci.hi:+.4f}] (sync={adapt_rows[-1]['mc_sync']:.3f}, async={adapt_rows[-1]['mc_async']:.3f}) p={pv:.5f}", flush=True)
    # Declared Holm family: the 4 adaptive delay cells. Part A is descriptive (no tests).
    for row, p_holm in zip(adapt_rows, stats_helper.holm_adjust([r["p_raw"] for r in adapt_rows])):
        row["p_raw"] = round(row["p_raw"], 6); row["p_holm"] = round(p_holm, 6)
    with (OUT_DIR / "adaptive_mem1_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(adapt_rows[0].keys())); w.writeheader(); w.writerows(adapt_rows)
    archive_utils.write_pair_deltas(OUT_DIR, pair_rows)
    archive_utils.write_config(
        OUT_DIR, script="queue2_2_memory1_strategies.py",
        params={"belief_context": "fixed", "pie_R": 1.6, "delays": DELAYS, "tremble": 0.02,
                "lookahead": 12, "discount": 0.95, "horizon": 240, "hazard": 0.08, "c_switch": 0.35,
                "self_play": {"n_seeds": 60, "strategies": [p.name for p in LIBRARY], "note": "fixed strategies, no beliefs; descriptive only"},
                "adaptive": {"n_pairs": 160, "ratio": 7},
                "holm_family": "4 adaptive delay cells (Part A descriptive, untested)",
                "ci": "percentile bootstrap B=10000 (iid pairs; disjoint seeds per cell)"},
        seed_ranges={"self_play": [SEED_BASE_SELF, SEED_BASE_SELF + 36 * 60 - 1],
                     "adaptive": [SEED_BASE_ADAPT, SEED_BASE_ADAPT + 4 * 160 - 1]},
        outputs=["self_play_results.csv", "adaptive_mem1_results.csv", "pair_deltas.csv", "summary.json", "config.json"])
    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "belief_context": "fixed", "self_play": self_rows, "adaptive": adapt_rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
