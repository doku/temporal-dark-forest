"""Track C: one-simulator / one-population factorial replication.

2x2x2 factorial at balanced pie R=1.6, rho=20, delays {0,1,2}:
  factor E (evaluator/simulator): fixed_pie_stag_hunt.run_pie_episode
                                  vs fast_markov_engine.run_fast_episode (5x5 grid)
  factor P (p_init):              0.5 (exp1 canonical) vs 1.0 (fast-engine grid default)
  factor I (init population):     coop headline inits (fixed_pie_stag_hunt.INIT_PAIRS)
                                  vs symm holdout inits (solidification_suite/queue1_2 INIT_PAIRS)

How each factor is toggled (no source files modified):
  E: call the two episode functions directly. Fast engine uses a 5x5 grid over the
     same (p_c,p_d) levels as exp1 POLICIES, so grid size is held fixed; only the
     code path (precomputed table vs per-call cached Markov rollout) differs.
  P: fixed path has no p_init parameter: sim.POLICIES is monkeypatched to copies with
     p_init replaced (dataclasses.replace) and fp.markov_pie_payoff's lru_cache is
     cleared (its key is policy indices, not policy objects). bayesian_update,
     markov_pie_payoff and policy_divergence all read sim.POLICIES at call time.
     Fast path: policy tuple built explicitly with the requested p_init (the stock
     build_grid_policies hardcodes p_init=1.0) and passed to FastMarkovTable.
  I: init pair drawn from the population list; assignment idx -> init pairs[(idx//2)%len],
     fast_role = A if idx even else B, so every (init, role) combo is equally frequent
     when n is a multiple of 40. (The original holdout rotation idx%5/parity cannot be
     reused for the 4-pair coop population: it would confound init with role.)

Held fixed in all arms (cannot be toggled within these two code paths / out of scope):
  tremble form (1-eps)p+0.5eps, eps=0.02; hazard 0.08; c_switch 0.35; lookahead 12;
  discount 0.95; horizon 240; schedule "even"; wrong-context Bayes update (shared by
  both paths); 5x5 policy grid. The solidification diagnostic evaluator (flip tremble
  (1-eps)p+eps(1-p), rollout excluding the immediate round, None treated as COOP) is a
  third variant and is NOT one of the two levels of factor E here.

Pairing: within a cell, async and sync share seed/init/role. Across cells the same
seed sequence (400000+idx), role sequence and (within population) init sequence are
reused (common random numbers), so factorial contrasts are computed per-idx paired.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import math
import statistics
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List, Tuple

import exp1_simulator as sim
import fixed_pie_stag_hunt as fp
import fast_markov_engine as fme

SEED_START = 400000
DELAYS = (0, 1, 2)
RATIO = 20
PIE = 1.6

COOP_INITS: Tuple[Tuple[str, str], ...] = fp.INIT_PAIRS
SYMM_INITS: Tuple[Tuple[str, str], ...] = (
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
)
POPULATIONS = {"coop": COOP_INITS, "symm": SYMM_INITS}
EVALUATORS = ("fixed", "fast")
P_INITS = (0.5, 1.0)


def arm_name(evaluator: str, p_init: float, population: str) -> str:
    return f"{evaluator}_pinit{p_init}_{population}"


ARMS = [(e, p, pop) for e in EVALUATORS for p in P_INITS for pop in POPULATIONS]

# --- worker state (p_init currently installed in sim.POLICIES / cached fast table) ---
_worker_p_init = None
_worker_table = None
_worker_table_p_init = None


def _install_fixed_p_init(p_init: float) -> None:
    global _worker_p_init
    if _worker_p_init != p_init:
        sim.POLICIES = tuple(dataclasses.replace(pol, p_init=p_init) for pol in sim.POLICIES)
        fp.markov_pie_payoff.cache_clear()
        _worker_p_init = p_init


def _fast_table(p_init: float) -> fme.FastMarkovTable:
    global _worker_table, _worker_table_p_init
    if _worker_table_p_init != p_init:
        pols = tuple(
            sim.Policy(index=i, p_c=pc, p_d=pd, p_init=p_init)
            for i, (pc, pd) in enumerate((pc, pd) for pc in sim.PROBS for pd in sim.PROBS)
        )
        _worker_table = fme.FastMarkovTable(pols, pie=PIE)
        _worker_table_p_init = p_init
    return _worker_table


def run_chunk(task) -> List[dict]:
    """task = (evaluator, p_init, population, idx_lo, idx_hi). Returns pair rows."""
    evaluator, p_init, population, idx_lo, idx_hi = task
    inits = POPULATIONS[population]
    if evaluator == "fixed":
        _install_fixed_p_init(p_init)
        table = None
    else:
        table = _fast_table(p_init)
    rows = []
    for idx in range(idx_lo, idx_hi):
        seed = SEED_START + idx
        role = "A" if idx % 2 == 0 else "B"
        init_a, init_b = inits[(idx // 2) % len(inits)]
        for delay in DELAYS:
            mc = {}
            for mode in ("sync", "async"):
                if evaluator == "fixed":
                    ep = fp.run_pie_episode(
                        "balanced_pie", mode, RATIO, delay, role, init_a, init_b, seed
                    )
                else:
                    ep = fme.run_fast_episode(
                        table,
                        fme.FastEpisodeParams(
                            mode=mode, ratio=RATIO, delay_a=delay, delay_b=delay,
                            fast_role=role, init_a=init_a, init_b=init_b, seed=seed,
                        ),
                    )
                mc[mode] = float(ep["mutual_coop_rate"])
            rows.append({
                "seed": seed,
                "init": f"{init_a}/{init_b}",
                "role": role,
                "delay": delay,
                "arm": arm_name(evaluator, p_init, population),
                "mc_async": mc["async"],
                "mc_sync": mc["sync"],
                "diff": mc["async"] - mc["sync"],
                "_idx": idx,
            })
    return rows


# --- statistics helpers -------------------------------------------------------
def t_crit_975(df: int) -> float:
    try:
        from scipy import stats  # type: ignore
        return float(stats.t.ppf(0.975, df))
    except Exception:
        # Cornish-Fisher style expansion around z=1.959964; accurate to ~1e-4 for df>=30.
        z = 1.959963984540054
        return z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)


def summarize(values: List[float]) -> Dict[str, float]:
    n = len(values)
    mean = statistics.fmean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    tc = t_crit_975(n - 1)
    s = sorted(values)
    def q(p: float) -> float:
        pos = p * (n - 1)
        lo = int(math.floor(pos))
        hi = min(lo + 1, n - 1)
        return s[lo] + (pos - lo) * (s[hi] - s[lo])
    return {
        "n": n, "mean": mean, "sd": sd, "se": se,
        "ci95_lo": mean - tc * se, "ci95_hi": mean + tc * se,
        "median": q(0.5), "q1": q(0.25), "q3": q(0.75),
        "frac_pos": sum(1 for v in values if v > 0) / n,
        "frac_neg": sum(1 for v in values if v < 0) / n,
        "frac_zero": sum(1 for v in values if v == 0) / n,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000, help="pairs per cell (arm x delay)")
    ap.add_argument("--out", type=str, default="runs/settling_c_factorial")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    assert args.n % 40 == 0, "n must be a multiple of 40 for balanced init x role combos"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    chunk = 50
    tasks = [
        (e, p, pop, lo, min(lo + chunk, args.n))
        for (e, p, pop) in ARMS
        for lo in range(0, args.n, chunk)
    ]
    t0 = time.time()
    rows: List[dict] = []
    with Pool(args.workers) as pool:
        for part in pool.imap_unordered(run_chunk, tasks):
            rows.extend(part)
    runtime = time.time() - t0
    rows.sort(key=lambda r: (r["arm"], r["delay"], r["_idx"]))
    print(f"{len(rows)} pair rows in {runtime:.1f}s")

    fields = ["seed", "init", "role", "delay", "arm", "mc_async", "mc_sync", "diff"]
    with (out / "pair_diffs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.10f}" if isinstance(r[k], float) else r[k]) for k in fields})

    # index diffs[arm][delay] = list over idx; also mc levels
    diffs: Dict[str, Dict[int, List[float]]] = {}
    levels: Dict[str, Dict[int, Dict[str, List[float]]]] = {}
    for e, p, pop in ARMS:
        a = arm_name(e, p, pop)
        diffs[a] = {d: [0.0] * args.n for d in DELAYS}
        levels[a] = {d: {"async": [0.0] * args.n, "sync": [0.0] * args.n} for d in DELAYS}
    for r in rows:
        diffs[r["arm"]][r["delay"]][r["_idx"]] = r["diff"]
        levels[r["arm"]][r["delay"]]["async"][r["_idx"]] = r["mc_async"]
        levels[r["arm"]][r["delay"]]["sync"][r["_idx"]] = r["mc_sync"]

    cells = {}
    for e, p, pop in ARMS:
        a = arm_name(e, p, pop)
        cells[a] = {}
        for d in DELAYS:
            st = summarize(diffs[a][d])
            st["mc_async_mean"] = statistics.fmean(levels[a][d]["async"])
            st["mc_sync_mean"] = statistics.fmean(levels[a][d]["sync"])
            cells[a][str(d)] = st
        # sign-flip contrast Delta(d=2) - Delta(d=0), paired by idx
        flip = [diffs[a][2][i] - diffs[a][0][i] for i in range(args.n)]
        cells[a]["flip_d2_minus_d0"] = summarize(flip)
        flip1 = [diffs[a][1][i] - diffs[a][0][i] for i in range(args.n)]
        cells[a]["flip_d1_minus_d0"] = summarize(flip1)

    # Factorial effects per delay, per-idx paired contrasts.
    # Coding: E: fast=+1, fixed=-1; P: p_init 1.0=+1, 0.5=-1; I: symm=+1, coop=-1.
    # Main effect   = mean over other factors of (level+ - level-)      weights +-1/4
    # 2-way interact= mean over third factor of difference-in-differences weights +-1/2
    # 3-way         = difference of 2-way DiDs                            weights +-1
    def code(e, p, pop):
        return (1 if e == "fast" else -1, 1 if p == 1.0 else -1, 1 if pop == "symm" else -1)

    effect_defs = {
        "main_evaluator_fast_minus_fixed": ((1, 0, 0), 0.25),
        "main_pinit_1.0_minus_0.5": ((0, 1, 0), 0.25),
        "main_population_symm_minus_coop": ((0, 0, 1), 0.25),
        "interact_evaluator_x_pinit": ((1, 1, 0), 0.5),
        "interact_evaluator_x_population": ((1, 0, 1), 0.5),
        "interact_pinit_x_population": ((0, 1, 1), 0.5),
        "interact_evaluator_x_pinit_x_population": ((1, 1, 1), 1.0),
    }
    effects = {}
    for d in DELAYS:
        effects[str(d)] = {}
        for name, (mask, scale) in effect_defs.items():
            per_idx = []
            for i in range(args.n):
                total = 0.0
                for (e, p, pop) in ARMS:
                    c = code(e, p, pop)
                    sign = 1
                    for m, cv in zip(mask, c):
                        if m:
                            sign *= cv
                    total += sign * diffs[arm_name(e, p, pop)][d][i]
                per_idx.append(scale * total)
            effects[str(d)][name] = summarize(per_idx)

    # Equivalence check: fixed vs fast at matched p_init/population, episode level.
    equiv = {}
    for p in P_INITS:
        for pop in POPULATIONS:
            a_fixed = arm_name("fixed", p, pop)
            a_fast = arm_name("fast", p, pop)
            max_abs = 0.0
            n_unequal = 0
            for d in DELAYS:
                for i in range(args.n):
                    for mode in ("async", "sync"):
                        delta = abs(levels[a_fixed][d][mode][i] - levels[a_fast][d][mode][i])
                        max_abs = max(max_abs, delta)
                        if delta > 0:
                            n_unequal += 1
            equiv[f"pinit{p}_{pop}"] = {
                "max_abs_mc_diff": max_abs, "n_unequal_episodes": n_unequal,
                "n_episodes_compared": len(DELAYS) * args.n * 2,
            }

    # Per-init stratum means (within population), pooled over evaluator/p_init is NOT
    # done; report the two "as-published" corners plus full breakdown by arm.
    per_init = {}
    for e, p, pop in ARMS:
        a = arm_name(e, p, pop)
        per_init[a] = {}
        inits = POPULATIONS[pop]
        for d in DELAYS:
            per_init[a][str(d)] = {}
            for ia, ib in inits:
                vals = [diffs[a][d][i] for i in range(args.n)
                        if inits[(i // 2) % len(inits)] == (ia, ib)]
                sync_vals = [levels[a][d]["sync"][i] for i in range(args.n)
                             if inits[(i // 2) % len(inits)] == (ia, ib)]
                per_init[a][str(d)][f"{ia}/{ib}"] = {
                    "n": len(vals), "mean_diff": statistics.fmean(vals),
                    "mc_sync_mean": statistics.fmean(sync_vals),
                }

    summary = {
        "config": {
            "pie_R": PIE, "ratio_rho": RATIO, "delays": list(DELAYS),
            "n_pairs_per_cell": args.n, "seed_start": SEED_START,
            "seeds": f"{SEED_START}..{SEED_START + args.n - 1} (same sequence every cell; CRN)",
            "horizon": 240, "tremble": 0.02, "hazard": 0.08, "c_switch": 0.35,
            "lookahead": 12, "discount": 0.95, "schedule": "even",
            "policy_grid": "5x5 (p_c,p_d in {0,0.25,0.5,0.75,1}) in both evaluators",
            "coop_inits": [f"{a}/{b}" for a, b in COOP_INITS],
            "symm_inits": [f"{a}/{b}" for a, b in SYMM_INITS],
            "assignment": "idx: seed=400000+idx, role=A if idx even else B, init=pairs[(idx//2)%len(pairs)]",
            "runtime_seconds": runtime, "workers": args.workers,
            "total_pair_rows": len(rows),
            "total_episodes": len(rows) * 2,
        },
        "cells": cells,
        "factorial_effects": effects,
        "fixed_vs_fast_equivalence": equiv,
        "per_init": per_init,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Console table
    print(f"\n{'arm':28s} {'d':>2s} {'n':>5s} {'Delta':>8s} {'95% CI':>20s} {'MCsync':>7s} {'MCasync':>7s}")
    for e, p, pop in ARMS:
        a = arm_name(e, p, pop)
        for d in DELAYS:
            st = cells[a][str(d)]
            print(f"{a:28s} {d:2d} {st['n']:5d} {st['mean']:+8.4f} "
                  f"[{st['ci95_lo']:+.4f},{st['ci95_hi']:+.4f}] "
                  f"{st['mc_sync_mean']:.3f}  {st['mc_async_mean']:.3f}")
    print("\nFactorial effects (paired per-idx contrasts):")
    for d in DELAYS:
        print(f" delay {d}:")
        for name, st in effects[str(d)].items():
            print(f"   {name:45s} {st['mean']:+.4f} [{st['ci95_lo']:+.4f},{st['ci95_hi']:+.4f}]")
    print("\nEquivalence:", json.dumps(equiv, indent=2))


if __name__ == "__main__":
    main()
