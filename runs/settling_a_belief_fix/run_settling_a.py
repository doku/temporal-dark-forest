"""Track A settling rerun: belief-context fix, balanced pie R=1.6, rho=20.

Cells: population {cooperative headline inits, symmetric holdout inits}
x delay {0,1,2} x belief_context {legacy, fixed}; n=500 async-vs-sync
pairs per cell. Pair i (same i in every cell, so cells are paired with
each other as well): seed = 200000+i (fresh; disjoint from sweep 0-24,
holdout 10000+, queue 50000/60000), init = inits[i % len(inits)],
fast role alternates in blocks of len(inits). Planner is the original
zero-delay rollout in both arms (planner_delay_aware=False), isolating
the belief-context change. Horizon 240, as in the original.
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import fixed_pie_stag_hunt as fp  # noqa: E402

OUT = Path(__file__).resolve().parent
N_PAIRS = 500
SEED_BASE = 200000
DELAYS = (0, 1, 2)
POPULATIONS = {
    # fixed_pie_stag_hunt.py INIT_PAIRS (headline cooperative inits)
    "cooperative": list(fp.INIT_PAIRS),
    # solidification_suite.py INIT_PAIRS (symmetric holdout inits)
    "symmetric": [
        ("ALL_C", "ALL_C"),
        ("ALL_D", "ALL_D"),
        ("TFT", "TFT"),
        ("GENEROUS", "GENEROUS"),
        ("CAUTIOUS", "CAUTIOUS"),
    ],
}
ARMS = ("legacy", "fixed")


def run_pair(task):
    pop, delay, arm, i = task
    inits = POPULATIONS[pop]
    init_a, init_b = inits[i % len(inits)]
    role = "A" if (i // len(inits)) % 2 == 0 else "B"
    seed = SEED_BASE + i
    kw = dict(belief_context=arm, planner_delay_aware=False)
    ep_sync = fp.run_pie_episode("balanced_pie", "sync", 20, delay, role,
                                 init_a, init_b, seed, **kw)
    ep_async = fp.run_pie_episode("balanced_pie", "async", 20, delay, role,
                                  init_a, init_b, seed, **kw)
    mc_sync = float(ep_sync["mutual_coop_rate"])
    mc_async = float(ep_async["mutual_coop_rate"])
    return {
        "seed": seed,
        "init": f"{init_a}_{init_b}",
        "role": role,
        "delay": delay,
        "arm": f"{arm}_{pop}",
        "mc_async": mc_async,
        "mc_sync": mc_sync,
        "diff": mc_async - mc_sync,
        "_i": i,
        "_pop": pop,
        "_belief": arm,
    }


def summarize(diffs, boot_seed):
    n = len(diffs)
    mean = statistics.fmean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    rng = random.Random(boot_seed)
    boots = sorted(
        statistics.fmean(diffs[rng.randrange(n)] for _ in range(n))
        for _ in range(10000)
    )
    s = sorted(diffs)
    return {
        "n": n,
        "mean_diff": mean,
        "sd_diff": sd,
        "se_diff": se,
        "normal_ci95": [mean - 1.96 * se, mean + 1.96 * se],
        "bootstrap_ci95": [boots[int(0.025 * 9999)], boots[int(0.975 * 9999)]],
        "median_diff": statistics.median(diffs),
        "iqr_diff": [s[n // 4], s[(3 * n) // 4]],
        "p_normal_approx": math.erfc(abs(mean / se) / math.sqrt(2.0)) if se > 0 else 1.0,
    }


def main():
    tasks = [
        (pop, delay, arm, i)
        for pop in POPULATIONS
        for delay in DELAYS
        for arm in ARMS
        for i in range(N_PAIRS)
    ]
    t0 = time.time()
    with Pool(4) as pool:
        rows = pool.map(run_pair, tasks, chunksize=10)
    elapsed = time.time() - t0
    rows.sort(key=lambda r: (r["_pop"], r["delay"], r["_belief"], r["_i"]))

    fields = ["seed", "init", "role", "delay", "arm", "mc_async", "mc_sync", "diff"]
    with (OUT / "pair_diffs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})

    cells = {}
    boot = 20261223
    for pop in POPULATIONS:
        for delay in DELAYS:
            for arm in ARMS:
                sub = [r for r in rows if r["_pop"] == pop and r["delay"] == delay
                       and r["_belief"] == arm]
                boot += 1
                stat = summarize([r["diff"] for r in sub], boot)
                stat["mean_mc_async"] = statistics.fmean(r["mc_async"] for r in sub)
                stat["mean_mc_sync"] = statistics.fmean(r["mc_sync"] for r in sub)
                cells[f"{pop}|d={delay}|{arm}"] = stat

    # Paired fixed-minus-legacy (same pair index i in both arms) and the
    # delay interaction diff(d=2)-diff(d=0) within each arm.
    def diffs_by_i(pop, delay, arm):
        return {r["_i"]: r["diff"] for r in rows
                if r["_pop"] == pop and r["delay"] == delay and r["_belief"] == arm}

    fixed_minus_legacy = {}
    for pop in POPULATIONS:
        for delay in DELAYS:
            f_, l_ = diffs_by_i(pop, delay, "fixed"), diffs_by_i(pop, delay, "legacy")
            boot += 1
            fixed_minus_legacy[f"{pop}|d={delay}"] = summarize(
                [f_[i] - l_[i] for i in range(N_PAIRS)], boot)

    interaction = {}
    for pop in POPULATIONS:
        for arm in ARMS:
            d2, d0 = diffs_by_i(pop, 2, arm), diffs_by_i(pop, 0, arm)
            boot += 1
            interaction[f"{pop}|{arm}|d2_minus_d0"] = summarize(
                [d2[i] - d0[i] for i in range(N_PAIRS)], boot)

    summary = {
        "config": {
            "regime": "balanced_pie",
            "pie_R": 1.6,
            "ratio_rho": 20,
            "delays": list(DELAYS),
            "horizon": 240,
            "populations": {k: [list(p) for p in v] for k, v in POPULATIONS.items()},
            "belief_context_arms": list(ARMS),
            "planner_delay_aware": False,
            "planner_note": "original zero-delay rollout in both arms; isolates belief-context fix",
            "n_pairs_per_cell": N_PAIRS,
            "seed_base": SEED_BASE,
            "seed_range": [SEED_BASE, SEED_BASE + N_PAIRS - 1],
            "pairing": "pair i: seed=200000+i, init=inits[i%len], role alternates in blocks of len(inits); same i across all cells",
            "elapsed_seconds": elapsed,
        },
        "cells": cells,
        "fixed_minus_legacy_paired": fixed_minus_legacy,
        "interaction_d2_minus_d0": interaction,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"done {len(rows)} pairs in {elapsed:.1f}s")
    for key, stat in cells.items():
        lo, hi = stat["bootstrap_ci95"]
        print(f"{key:32s} n={stat['n']} mean={stat['mean_diff']:+.4f} "
              f"bootCI=[{lo:+.4f},{hi:+.4f}] sync={stat['mean_mc_sync']:.3f} "
              f"async={stat['mean_mc_async']:.3f}")
    for key, stat in fixed_minus_legacy.items():
        lo, hi = stat["bootstrap_ci95"]
        print(f"fixed-legacy {key:24s} mean={stat['mean_diff']:+.4f} bootCI=[{lo:+.4f},{hi:+.4f}]")
    for key, stat in interaction.items():
        lo, hi = stat["bootstrap_ci95"]
        print(f"interaction {key:28s} mean={stat['mean_diff']:+.4f} bootCI=[{lo:+.4f},{hi:+.4f}]")


if __name__ == "__main__":
    main()
