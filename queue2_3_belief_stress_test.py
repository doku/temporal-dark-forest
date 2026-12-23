"""Queue 2.3: Bayesian belief-model & hazard-rate stress test.

Sweeps assumed hazard rate h in {0.00, 0.01, 0.04, 0.08, 0.20, 0.40} on the
canonical 5x5 balanced_pie (R=1.6, rho=20) setting across delays d in {0, 1, 2},
plus an asymmetric paranoia check (fast vs. slow hazard mismatch).
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/queue_2_3_belief_stress_test")
HAZARDS = [0.00, 0.01, 0.04, 0.08, 0.20, 0.40]
DELAYS = [0, 1, 2]
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]


def paired_t_pvalue(diffs: List[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


def run_asym_hazard_episode(
    table: fme.FastMarkovTable,
    mode: str,
    delay: int,
    fast_role: str,
    init_a: str,
    init_b: str,
    seed: int,
    h_fast: float,
    h_slow: float,
    ratio: int = 20,
    horizon: int = 240,
    tremble: float = 0.02,
) -> Dict[str, float]:
    policies = table.policies
    n_pol = table.n
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)

    pol_a = fme.nearest_policy_index(policies, init_a)
    pol_b = fme.nearest_policy_index(policies, init_b)
    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol
    h_a = h_fast if fast_role == "A" else h_slow
    h_b = h_fast if fast_role == "B" else h_slow

    inbox_a: Dict[int, List[Tuple[int, int]]] = {}
    inbox_b: Dict[int, List[Tuple[int, int]]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None
    mc = sw_fast = 0

    for t in range(horizon):
        del_a = inbox_a.pop(t, ())
        del_b = inbox_b.pop(t, ())
        post_a = sim.apply_hazard(post_a, h_a)
        post_b = sim.apply_hazard(post_b, h_b)
        for sr, ob in del_a:
            ctx = hist_a[sr - 1] if sr > 0 else None
            post_a = fme._bayesian_update_fast(post_a, ob, ctx, policies, tremble)
            last_obs_b_for_a = ob
        for sr, oa in del_b:
            ctx = hist_b[sr - 1] if sr > 0 else None
            post_b = fme._bayesian_update_fast(post_b, oa, ctx, policies, tremble)
            last_obs_a_for_b = oa

        bud_a = sim.scheduled_budget(mode, fast_role == "A", ratio, t, "even", n_pol)
        bud_b = sim.scheduled_budget(mode, fast_role == "B", ratio, t, "even", n_pol)

        def pick(cur: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random) -> int:
            bi = cur
            bv = table.eval_policy(cur, cur, post, ml, ol, 0.35)
            for ci in srng.sample(range(n_pol), min(bud, n_pol)):
                v = table.eval_policy(ci, cur, post, ml, ol, 0.35)
                if v > bv + 1e-6:
                    bv = v
                    bi = ci
            return bi

        na = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a)
        nb = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b)
        if fast_role == "A":
            sw_fast += int(na != pol_a)
        else:
            sw_fast += int(nb != pol_b)
        pol_a, pol_b = na, nb

        aa = policies[pol_a].choose_action(last_obs_b_for_a, tremble, act_rng_a)
        ab = policies[pol_b].choose_action(last_obs_a_for_b, tremble, act_rng_b)
        hist_a.append(aa)
        hist_b.append(ab)
        fp.resolve_fixed_pie_round(aa, ab, 1.6, order_rng)
        if aa == sim.COOP and ab == sim.COOP:
            mc += 1

        arr = t + 1 + delay
        inbox_b.setdefault(arr, []).append((t, aa))
        inbox_a.setdefault(arr, []).append((t, ab))

    return {"mutual_coop_rate": mc / horizon, "switches_fast": sw_fast / horizon}


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    n_pairs = 120

    print("=== Part A: Symmetric hazard sweep (h in 0.00..0.40, n=120 pairs/cell) ===")
    sym_rows = []
    for h in HAZARDS:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = sw_a = 0.0
            for idx in range(n_pairs):
                seed = 95000 + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, hazard=h))
                ea = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, hazard=h))
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
                sw_a += ea["switches_fast"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            star = "*" if pv < 0.05 else " "
            sym_rows.append({
                "hazard": h, "delay": d, "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4),
                "sw_fast_async": round(sw_a / n_pairs, 4),
                "p_raw": round(pv, 6),
            })
            line.append(f"d={d}:{md:+.3f}{star}(sync={mc_s/n_pairs:.2f})")
        print(f"  h={h:.2f} | " + "  ".join(line))

    with (OUT_DIR / "hazard_sweep_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sym_rows[0].keys()))
        w.writeheader()
        w.writerows(sym_rows)

    print("\n=== Part B: Asymmetric paranoia (h_fast vs h_slow, n=120 pairs/cell) ===")
    asym_configs = [
        ("fast_paranoid (0.25 vs 0.02)", 0.25, 0.02),
        ("slow_paranoid (0.02 vs 0.25)", 0.02, 0.25),
    ]
    asym_rows = []
    for label, hf, hs in asym_configs:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = 96000 + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = run_asym_hazard_episode(table, "sync", d, fr, ia, ib, seed, hf, hs)
                ea = run_asym_hazard_episode(table, "async", d, fr, ia, ib, seed, hf, hs)
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            star = "*" if pv < 0.05 else " "
            asym_rows.append({
                "config": label, "h_fast": hf, "h_slow": hs, "delay": d,
                "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4), "p_raw": round(pv, 6),
            })
            line.append(f"d={d}:{md:+.3f}{star}(sync={mc_s/n_pairs:.2f})")
        print(f"  {label:30s} | " + "  ".join(line))

    with (OUT_DIR / "asymmetric_hazard_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(asym_rows[0].keys()))
        w.writeheader()
        w.writerows(asym_rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "symmetric": sym_rows, "asymmetric": asym_rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
