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

import archive_utils
import exp1_simulator as sim
import stats_helper
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/v4_queue2_3")  # v4 fixed-belief rerun; legacy untouched
SEED_BASE_SYM = 514000  # cell c: +c*120..+119
SEED_BASE_ASYM = 516160  # cell c: +c*120..+119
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
    belief_context: str = "fixed",
) -> Dict[str, float]:
    # "fixed": ctx = hist_self[sr-1-delay]; "legacy": hist_self[sr-1] (pre-fix).
    # (Part A already runs fme.run_fast_episode, patched in settling checks;
    # it is passed belief_context explicitly below.)
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag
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
            ctx = sim.belief_context_action(hist_a, sr, delay, belief_context)
            post_a = fme._bayesian_update_fast(post_a, ob, ctx, policies, tremble)
            last_obs_b_for_a = ob
        for sr, oa in del_b:
            ctx = sim.belief_context_action(hist_b, sr, delay, belief_context)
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
    n_pairs = 120  # original cell n, unchanged
    pair_rows = []

    print("=== Part A: Symmetric hazard sweep [fixed beliefs] (h in 0.00..0.40, n=120 pairs/cell) ===")
    sym_rows = []
    cell = 0
    for h in HAZARDS:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = sw_a = 0.0
            for idx in range(n_pairs):
                seed = SEED_BASE_SYM + cell * n_pairs + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, hazard=h, belief_context="fixed"))
                ea = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, hazard=h, belief_context="fixed"))
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                pair_rows.append({"part": "symmetric", "hazard": h, "h_fast": h, "h_slow": h, "delay": d,
                                  "pair_idx": idx, "seed": seed, "fast_role": fr, "init_a": ia, "init_b": ib,
                                  "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                                  "delta": ea["mutual_coop_rate"] - es["mutual_coop_rate"]})
                mc_s += es["mutual_coop_rate"]; mc_a += ea["mutual_coop_rate"]; sw_a += ea["switches_fast"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            ci = stats_helper.bootstrap_ci(diffs, n_boot=10000)
            sym_rows.append({"hazard": h, "delay": d, "n_pairs": n_pairs,
                             "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
                             "mean_delta": round(md, 4), "ci_lo": round(ci.lo, 4), "ci_hi": round(ci.hi, 4),
                             "sw_fast_async": round(sw_a / n_pairs, 4), "p_raw": pv})
            line.append(f"d={d}:{md:+.3f}[{ci.lo:+.3f},{ci.hi:+.3f}](sync={mc_s/n_pairs:.2f})")
            cell += 1
        print(f"  h={h:.2f} | " + "  ".join(line), flush=True)
    # Declared Holm family A: all 18 symmetric hazard x delay cells.
    for row, p_holm in zip(sym_rows, stats_helper.holm_adjust([r["p_raw"] for r in sym_rows])):
        row["p_raw"] = round(row["p_raw"], 6); row["p_holm"] = round(p_holm, 6)
    with (OUT_DIR / "hazard_sweep_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sym_rows[0].keys())); w.writeheader(); w.writerows(sym_rows)

    print("\n=== Part B: Asymmetric paranoia [fixed beliefs] (h_fast vs h_slow, n=120 pairs/cell) ===")
    asym_configs = [
        ("fast_paranoid (0.25 vs 0.02)", 0.25, 0.02),
        ("slow_paranoid (0.02 vs 0.25)", 0.02, 0.25),
    ]
    asym_rows = []
    cell = 0
    for label, hf, hs in asym_configs:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = SEED_BASE_ASYM + cell * n_pairs + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = run_asym_hazard_episode(table, "sync", d, fr, ia, ib, seed, hf, hs, belief_context="fixed")
                ea = run_asym_hazard_episode(table, "async", d, fr, ia, ib, seed, hf, hs, belief_context="fixed")
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                pair_rows.append({"part": "asymmetric", "hazard": "", "h_fast": hf, "h_slow": hs, "delay": d,
                                  "pair_idx": idx, "seed": seed, "fast_role": fr, "init_a": ia, "init_b": ib,
                                  "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                                  "delta": ea["mutual_coop_rate"] - es["mutual_coop_rate"]})
                mc_s += es["mutual_coop_rate"]; mc_a += ea["mutual_coop_rate"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            ci = stats_helper.bootstrap_ci(diffs, n_boot=10000)
            asym_rows.append({"config": label, "h_fast": hf, "h_slow": hs, "delay": d, "n_pairs": n_pairs,
                              "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
                              "mean_delta": round(md, 4), "ci_lo": round(ci.lo, 4), "ci_hi": round(ci.hi, 4),
                              "p_raw": pv})
            line.append(f"d={d}:{md:+.3f}[{ci.lo:+.3f},{ci.hi:+.3f}](sync={mc_s/n_pairs:.2f})")
            cell += 1
        print(f"  {label:30s} | " + "  ".join(line), flush=True)
    # Declared Holm family B: the 6 asymmetric-config x delay cells.
    for row, p_holm in zip(asym_rows, stats_helper.holm_adjust([r["p_raw"] for r in asym_rows])):
        row["p_raw"] = round(row["p_raw"], 6); row["p_holm"] = round(p_holm, 6)
    with (OUT_DIR / "asymmetric_hazard_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(asym_rows[0].keys())); w.writeheader(); w.writerows(asym_rows)

    archive_utils.write_pair_deltas(OUT_DIR, pair_rows)
    archive_utils.write_config(
        OUT_DIR, script="queue2_3_belief_stress_test.py",
        params={"belief_context": "fixed", "hazards": HAZARDS, "delays": DELAYS, "n_pairs_per_cell": n_pairs,
                "ratio": 20, "horizon": 240, "pie_R": 1.6,
                "holm_families": {"A_symmetric": "18 hazard x delay cells", "B_asymmetric": "6 config x delay cells"},
                "ci": "percentile bootstrap B=10000 (iid pairs; disjoint seeds per cell)",
                "note": "Part A via fast_markov_engine (patched in settling checks); Part B clone patched here. Fast-engine p_init=1.0 grid."},
        seed_ranges={"symmetric": [SEED_BASE_SYM, SEED_BASE_SYM + 18 * n_pairs - 1],
                     "asymmetric": [SEED_BASE_ASYM, SEED_BASE_ASYM + 6 * n_pairs - 1]},
        outputs=["hazard_sweep_results.csv", "asymmetric_hazard_results.csv", "pair_deltas.csv", "summary.json", "config.json"])
    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "belief_context": "fixed", "symmetric": sym_rows, "asymmetric": asym_rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
