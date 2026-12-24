"""Queue 1.2: Matched-coverage grid sweep (5x5, 7x7, 9x9) vs. fixed rho=20.

v4 fixed-belief rerun (2026-12-23): tests whether the balanced_pie (R=1.6)
delay effect is a coarse-grid artifact or a search-coverage (rho / |Pi|)
phenomenon, under corrected belief conditioning. Screen stage: the five
archived (grid, rho) configs x d in {0, 2}, n=200 pairs/cell, fresh seeds
501000-501199 (archived: n=80, seeds 50000+). Holdout stage: matched ~80%
coverage configs {(5,20), (7,39), (9,65)} x d in {0, 2}, n=500 pairs/cell,
fresh seeds 502000-502499 (archived: n=300, seeds 60000+). The same seed set
is reused across cells within a stage (paired units across delays/grids).

Belief context: ``belief_context="fixed"`` (default) conditions each
Bayesian update on ``hist_self[send_round-1-d]``; ``"legacy"`` conditions on
``hist_self[send_round-1]`` and, with archived parameters, reproduces the
archived legacy run:

    python3 queue1_2_matched_coverage.py --belief-context legacy \
        --screen-n 80 --screen-seed-start 50000 \
        --holdout-n 300 --holdout-seed-start 60000 \
        --out-dir runs/queue_1_2_matched_coverage

(Do not run that into the archived folder unless you mean to overwrite it.)
The default run writes to ``runs/v4_queue1_2/``.

Declared Holm family (declared before the v4 run): m=17 two-sided tests =
all 16 reported cell deltas (10 screen + 6 holdout) plus the interaction
Delta(d=2)-Delta(d=0) for the holdout 5x5 rho=20 config. Screen cells are
included in the family rather than reported uncorrected. Cell p-values are
seed-cluster sign-flip p-values (stats_helper; one pair per seed per cell,
so clustering coincides with i.i.d. within a cell); CIs are seed-clustered
percentile bootstrap (B=4000), with the bootstrap seed varied per cell.

Sync episodes are cached per (grid, delay, unit): sync budget is
1 evaluation/round regardless of rho, and episode RNGs are seeded per
episode, so caching is bit-identical to recomputation (regression-tested).
Note the grids here are uniform [0,1]^2 grids with p_init=1.0
(``fast_markov_engine.build_uniform_grid``), unlike queue1_3 / balanced-pie
which use ``sim.POLICIES``; absolute MC levels are not comparable across
those designs, only within-design deltas are.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import archive_utils
import exp1_simulator as sim
import fast_markov_engine as fme
import stats_helper as sh

OUT_DIR = Path("runs/v4_queue1_2")
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]
SCREEN_CONFIGS = [(5, 20), (7, 20), (9, 20), (7, 39), (9, 65)]
HOLDOUT_CONFIGS = [(5, 20), (7, 39), (9, 65)]
DELAYS = (0, 2)
N_BOOT = 4000
N_PERM = 5000
HOLM_FAMILY = (
    "m=17: all 16 cell deltas (10 screen + 6 holdout) + interaction "
    "Delta(d=2)-Delta(d=0) at holdout 5x5 rho=20; two-sided seed-cluster "
    "sign-flip p"
)


def quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def paired_t_pvalue(diffs: Sequence[float]) -> float:
    """Archived normal-approx paired p, kept for comparability only."""
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


_TABLES: Dict[int, fme.FastMarkovTable] = {}


def _init_worker() -> None:
    global _TABLES
    _TABLES = {k: fme.FastMarkovTable(fme.build_uniform_grid(k), pie=1.6)
               for k in (5, 7, 9)}


def _episode(task) -> Dict[str, float]:
    grid_k, mode, ratio, delay, role, ia, ib, seed, belief_context = task
    return fme.run_fast_episode(
        _TABLES[grid_k],
        fme.FastEpisodeParams(
            mode=mode, ratio=ratio, delay_a=delay, delay_b=delay,
            fast_role=role, init_a=ia, init_b=ib, seed=seed,
            belief_context=belief_context))


def _units(n_pairs: int, seed_start: int):
    units = []
    for idx in range(n_pairs):
        ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
        units.append((seed_start + idx, "A" if idx % 2 == 0 else "B", ia, ib))
    return units


def run_matched_coverage(
    out_dir: Path = OUT_DIR,
    screen_n: int = 200,
    screen_seed_start: int = 501000,
    holdout_n: int = 500,
    holdout_seed_start: int = 502000,
    belief_context: str = "fixed",
    workers: int = 4,
) -> Dict[str, object]:
    sim.belief_context_action([], 0, 0, belief_context)  # validate flag
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stages = [
        ("screen", SCREEN_CONFIGS, _units(screen_n, screen_seed_start)),
        ("holdout", HOLDOUT_CONFIGS, _units(holdout_n, holdout_seed_start)),
    ]

    sync_tasks, async_tasks = [], []
    seen_sync = set()
    for stage, configs, units in stages:
        for grid_k, ratio in configs:
            for delay in DELAYS:
                for seed, role, ia, ib in units:
                    skey = (stage, grid_k, delay, seed, role, ia, ib)
                    if skey not in seen_sync:
                        seen_sync.add(skey)
                        sync_tasks.append((stage,) + (grid_k, "sync", 1, delay,
                                                      role, ia, ib, seed,
                                                      belief_context))
                    async_tasks.append((stage,) + (grid_k, "async", ratio, delay,
                                                   role, ia, ib, seed,
                                                   belief_context))
    if workers > 1:
        with Pool(workers, initializer=_init_worker) as pool:
            sync_eps = pool.map(_episode, [t[1:] for t in sync_tasks], chunksize=16)
            async_eps = pool.map(_episode, [t[1:] for t in async_tasks], chunksize=16)
    else:
        _init_worker()
        sync_eps = [_episode(t[1:]) for t in sync_tasks]
        async_eps = [_episode(t[1:]) for t in async_tasks]
    sync_by = {}
    for task, ep in zip(sync_tasks, sync_eps):
        stage, grid_k, _, _, delay, role, ia, ib, seed, _ = task
        sync_by[(stage, grid_k, delay, seed, role, ia, ib)] = ep
    async_by = {}
    for task, ep in zip(async_tasks, async_eps):
        stage, grid_k, _, ratio, delay, role, ia, ib, seed, _ = task
        async_by[(stage, grid_k, ratio, delay, seed, role, ia, ib)] = ep

    pair_rows: List[Dict[str, object]] = []
    rows: List[Dict[str, object]] = []
    cell_index = 0
    for stage, configs, units in stages:
        print(f"=== {stage} (n={len(units)} pairs/cell, seeds "
              f"{units[0][0]}-{units[-1][0]}) ===", flush=True)
        for grid_k, ratio in configs:
            for delay in DELAYS:
                diffs, role_a, role_b = [], [], []
                mc_sync, mc_async, sw_sync, sw_async = [], [], [], []
                cell_pair_rows = []
                for seed, role, ia, ib in units:
                    es = sync_by[(stage, grid_k, delay, seed, role, ia, ib)]
                    ea = async_by[(stage, grid_k, ratio, delay, seed, role, ia, ib)]
                    diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                    diffs.append(diff)
                    (role_a if role == "A" else role_b).append(diff)
                    mc_sync.append(es["mutual_coop_rate"])
                    mc_async.append(ea["mutual_coop_rate"])
                    sw_sync.append(es["switches_fast"])
                    sw_async.append(ea["switches_fast"])
                    cell_pair_rows.append({
                        "seed": seed, "init": f"{ia}_{ib}", "role": role,
                        "delay": delay,
                        "arm": f"{stage}_{grid_k}x{grid_k}_rho{ratio}",
                        "mc_async": ea["mutual_coop_rate"],
                        "mc_sync": es["mutual_coop_rate"], "diff": diff,
                        "stage": stage, "grid": f"{grid_k}x{grid_k}",
                        "ratio": ratio, "belief_context": belief_context,
                    })
                pair_rows.extend(cell_pair_rows)
                n = len(units)
                boot_seed = 506000 + cell_index
                ci = sh.clustered_bootstrap_ci(
                    cell_pair_rows, n_boot=N_BOOT, seed=boot_seed)
                p_raw, _ = sh.sign_flip_p(
                    diffs, clusters=[u[0] for u in units],
                    n_perm=N_PERM, seed=boot_seed)
                s = sorted(diffs)
                row = {
                    "stage": stage, "grid": f"{grid_k}x{grid_k}",
                    "n_policies": grid_k * grid_k, "ratio": ratio,
                    "coverage": round(ratio / (grid_k * grid_k), 3),
                    "delay": delay, "n_pairs": n, "n_seeds": n,
                    "mc_sync": round(sum(mc_sync) / n, 4),
                    "mc_async": round(sum(mc_async) / n, 4),
                    "mean_delta": round(sum(diffs) / n, 5),
                    "median_delta": round(quantile(s, 0.50), 5),
                    "iqr_lo": round(quantile(s, 0.25), 4),
                    "iqr_hi": round(quantile(s, 0.75), 4),
                    "boot_lo": round(ci.lo, 5), "boot_hi": round(ci.hi, 5),
                    "role_a": round(sum(role_a) / len(role_a), 5),
                    "role_b": round(sum(role_b) / len(role_b), 5),
                    "sw_fast_sync": round(sum(sw_sync) / n, 4),
                    "sw_fast_async": round(sum(sw_async) / n, 4),
                    "p_raw": p_raw,
                    "p_t_archived_method": round(paired_t_pvalue(diffs), 6),
                    "belief_context": belief_context,
                }
                rows.append(row)
                cell_index += 1
                print(f"  {stage} {row['grid']} r={ratio:2d} "
                      f"(cov={row['coverage']:.2f}) d={delay}: "
                      f"delta={row['mean_delta']:+.4f} "
                      f"CI=[{row['boot_lo']:+.4f},{row['boot_hi']:+.4f}] "
                      f"p={p_raw:.5f}", flush=True)

    res = sh.interaction_test(
        pair_rows, delay_low=0, delay_high=2, arm="holdout_5x5_rho20",
        n_boot=10000, n_perm=20000, seed=506999)
    interaction = res.as_dict()
    print(f"  interaction holdout 5x5 rho=20: {res}")

    family_p = [float(r["p_raw"]) for r in rows] + [float(interaction["p_sign_flip"])]
    holm = sh.holm_adjust(family_p)
    for row, p_holm in zip(rows, holm):
        row["p_holm"] = round(p_holm, 6)
        row["p_raw"] = round(float(row["p_raw"]), 6)
    interaction["p_holm"] = holm[-1]

    with (out_dir / "matched_coverage_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    archive_utils.write_pair_deltas(out_dir, pair_rows)

    elapsed = time.time() - t0
    summary = {
        "elapsed_sec": round(elapsed, 2), "belief_context": belief_context,
        "game": "balanced_pie R=1.6, uniform grids p_init=1.0, fast_markov_engine",
        "screen": {"configs": SCREEN_CONFIGS, "n_pairs": screen_n,
                   "seed_range": [screen_seed_start,
                                  screen_seed_start + screen_n - 1]},
        "holdout": {"configs": HOLDOUT_CONFIGS, "n_pairs": holdout_n,
                    "seed_range": [holdout_seed_start,
                                   holdout_seed_start + holdout_n - 1]},
        "holm_family_declared": HOLM_FAMILY, "holm_m": len(family_p),
        "interaction_holdout_5x5_rho20": interaction,
        "screen_rows": [r for r in rows if r["stage"] == "screen"],
        "holdout_rows": [r for r in rows if r["stage"] == "holdout"],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    archive_utils.write_config(
        out_dir, script="queue1_2_matched_coverage.py",
        params={"belief_context": belief_context, "pie_R": 1.6,
                "screen_configs": SCREEN_CONFIGS,
                "holdout_configs": HOLDOUT_CONFIGS, "delays": list(DELAYS),
                "screen_n_pairs": screen_n, "holdout_n_pairs": holdout_n,
                "init_pairs": [list(p) for p in INIT_PAIRS],
                "holm_family_declared": HOLM_FAMILY,
                "bootstrap": f"seed-clustered percentile B={N_BOOT}",
                "p_value": f"seed-cluster sign-flip, Monte Carlo B={N_PERM}",
                "sync_cached_across_rho": True,
                "inference_rng_seeds": "506000+cell_index; interaction 506999"},
        seed_ranges={"screen": [screen_seed_start,
                                screen_seed_start + screen_n - 1],
                     "holdout": [holdout_seed_start,
                                 holdout_seed_start + holdout_n - 1]},
        outputs=["matched_coverage_results.csv", "pair_deltas.csv",
                 "summary.json", "config.json"])
    print(f"\nDONE in {elapsed:.1f}s -> {out_dir}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--screen-n", type=int, default=200)
    ap.add_argument("--screen-seed-start", type=int, default=501000)
    ap.add_argument("--holdout-n", type=int, default=500)
    ap.add_argument("--holdout-seed-start", type=int, default=502000)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    run_matched_coverage(out_dir=args.out_dir, screen_n=args.screen_n,
                         screen_seed_start=args.screen_seed_start,
                         holdout_n=args.holdout_n,
                         holdout_seed_start=args.holdout_seed_start,
                         belief_context=args.belief_context,
                         workers=args.workers)


if __name__ == "__main__":
    main()
