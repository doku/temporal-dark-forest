"""Queue 1.3: Fine-grained critical delay x speed heatmap (d x rho).

v4 fixed-belief rerun (2026-12-23): sweeps d in {0, 1, 2, 3, 4, 6, 8, 12} x
rho in {1, 2, 4, 8, 16, 20, 25} (rho=20 added; it was missing from the
archived heatmap) on the canonical 5x5 (25-policy) balanced_pie (R=1.6)
Stag Hunt using the precomputed FastMarkovTable engine, n=500 paired
episodes/cell on fresh seeds 500000-500499.

Belief context: ``belief_context="fixed"`` (default) conditions each
Bayesian belief update on the self-action the opponent had actually
received, ``hist_self[send_round-1-d]``. ``belief_context="legacy"``
conditions on ``hist_self[send_round-1]`` and, with the archived
parameters below, reproduces the archived legacy run exactly:

    python3 queue1_3_delay_speed_heatmap.py --belief-context legacy \
        --n-pairs 120 --seed-start 70000 \
        --ratios 1,2,4,8,16,25 --out-dir runs/queue_1_3_delay_speed_heatmap

(Do not run that into the archived folder unless you mean to overwrite it;
it is given as the reproducibility recipe.) The default run writes to
``runs/v4_queue1_3/`` and never touches the archived legacy folder.

Declared Holm family (declared before the v4 run): m=49 two-sided tests =
the 48 cell deltas with rho>1 (rho=1 is structurally delta=0: async and
sync budgets are identical, so it is reported but not tested) plus the
interaction Delta(d=2)-Delta(d=0) at rho=20. Cell p-values are seed-cluster
sign-flip p-values (stats_helper); CIs are seed-clustered percentile
bootstrap (B=4000). Each seed contributes exactly one pair per cell, so
within a cell clustering coincides with i.i.d.; the same seed set is reused
across cells, which is what makes the interaction a paired contrast.

Sync episodes are cached per (delay, unit): the sync budget is 1
evaluation/round for both agents regardless of rho
(``exp1_simulator.scheduled_budget``), and episode RNGs are seeded per
episode, so the cached sync result is bit-identical to recomputing it in
every rho cell (regression-tested in
test_queue1_boundary_belief_context.py).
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

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

import archive_utils
import exp1_simulator as sim
import fast_markov_engine as fme
import stats_helper as sh

OUT_DIR = Path("runs/v4_queue1_3")
DELAYS = [0, 1, 2, 3, 4, 6, 8, 12]
RATIOS = [1, 2, 4, 8, 16, 20, 25]
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]
N_BOOT = 4000
N_PERM = 5000
HOLM_FAMILY = (
    "m=49: 48 cell deltas (8 delays x rho in {2,4,8,16,20,25}; rho=1 "
    "structurally delta=0, reported untested) + interaction "
    "Delta(d=2)-Delta(d=0) at rho=20; two-sided seed-cluster sign-flip p"
)


def paired_t_pvalue(diffs: List[float]) -> float:
    """Archived normal-approx paired p, kept for comparability only."""
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    z = abs(mean / se)
    return math.erfc(z / math.sqrt(2.0))


_TABLE = None


def _init_worker() -> None:
    global _TABLE
    _TABLE = fme.FastMarkovTable(sim.POLICIES, pie=1.6)


def _episode(task: Tuple[str, int, int, str, str, str, int, str]) -> Dict[str, float]:
    mode, ratio, delay, fast_role, init_a, init_b, seed, belief_context = task
    return fme.run_fast_episode(
        _TABLE,
        fme.FastEpisodeParams(
            mode=mode, ratio=ratio, delay_a=delay, delay_b=delay,
            fast_role=fast_role, init_a=init_a, init_b=init_b, seed=seed,
            belief_context=belief_context,
        ),
    )


def run_heatmap(
    out_dir: Path = OUT_DIR,
    delays: Sequence[int] = DELAYS,
    ratios: Sequence[int] = RATIOS,
    n_pairs: int = 500,
    seed_start: int = 500000,
    belief_context: str = "fixed",
    workers: int = 4,
) -> Dict[str, object]:
    sim.belief_context_action([], 0, 0, belief_context)  # validate flag
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    units = []
    for idx in range(n_pairs):
        init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
        units.append((seed_start + idx, "A" if idx % 2 == 0 else "B", init_a, init_b))

    # Tasks: one sync per (delay, unit) [cached across rho, see docstring]
    # plus one async per (delay, rho, unit).
    sync_tasks = [
        ("sync", 1, d, role, ia, ib, seed, belief_context)
        for d in delays for (seed, role, ia, ib) in units
    ]
    async_tasks = [
        ("async", r, d, role, ia, ib, seed, belief_context)
        for d in delays for r in ratios for (seed, role, ia, ib) in units
    ]
    if workers > 1:
        with Pool(workers, initializer=_init_worker) as pool:
            sync_eps = pool.map(_episode, sync_tasks, chunksize=32)
            async_eps = pool.map(_episode, async_tasks, chunksize=32)
    else:
        _init_worker()
        sync_eps = [_episode(t) for t in sync_tasks]
        async_eps = [_episode(t) for t in async_tasks]
    sync_by = {}
    for task, ep in zip(sync_tasks, sync_eps):
        _, _, d, role, ia, ib, seed, _ = task
        sync_by[(d, seed, role, ia, ib)] = ep
    async_by = {}
    for task, ep in zip(async_tasks, async_eps):
        _, r, d, role, ia, ib, seed, _ = task
        async_by[(d, r, seed, role, ia, ib)] = ep

    pair_rows: List[Dict[str, object]] = []
    rows: List[Dict[str, object]] = []
    cell_index = 0
    for d in delays:
        for r in ratios:
            diffs = []
            mc_s = mc_a = sw_s = sw_a = 0.0
            cell_pair_rows = []
            for seed, role, ia, ib in units:
                es = sync_by[(d, seed, role, ia, ib)]
                ea = async_by[(d, r, seed, role, ia, ib)]
                diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                diffs.append(diff)
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
                sw_s += es["switches_fast"]
                sw_a += ea["switches_fast"]
                cell_pair_rows.append({
                    "seed": seed, "init": f"{ia}_{ib}", "role": role,
                    "delay": d, "arm": f"rho{r}",
                    "mc_async": ea["mutual_coop_rate"],
                    "mc_sync": es["mutual_coop_rate"], "diff": diff,
                    "ratio": r, "belief_context": belief_context,
                    "sw_fast_sync": es["switches_fast"],
                    "sw_fast_async": ea["switches_fast"],
                })
            pair_rows.extend(cell_pair_rows)
            boot_seed = 505000 + cell_index
            if r == 1:
                # Structurally zero: async budget == sync budget at rho=1.
                ci_lo = ci_hi = 0.0
                p_raw = None
            else:
                ci = sh.clustered_bootstrap_ci(
                    cell_pair_rows, n_boot=N_BOOT, seed=boot_seed)
                ci_lo, ci_hi = ci.lo, ci.hi
                p_raw, _ = sh.sign_flip_p(
                    diffs, clusters=[u[0] for u in units],
                    n_perm=N_PERM, seed=boot_seed)
            rows.append({
                "delay": d, "ratio": r, "n_pairs": n_pairs,
                "n_seeds": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(sum(diffs) / n_pairs, 5),
                "boot_lo": round(ci_lo, 5), "boot_hi": round(ci_hi, 5),
                "sw_fast_sync": round(sw_s / n_pairs, 4),
                "sw_fast_async": round(sw_a / n_pairs, 4),
                "p_raw": ("" if p_raw is None else p_raw),
                "p_t_archived_method": round(paired_t_pvalue(diffs), 6),
                "belief_context": belief_context,
            })
            cell_index += 1
        print("  d=%2d | %s" % (d, "  ".join(
            f"r={row['ratio']:2d}:{row['mean_delta']:+.3f}"
            for row in rows if row["delay"] == d)), flush=True)

    # Interaction Delta(d=2)-Delta(d=0) at rho=20, seed-clustered bootstrap.
    interaction = None
    if 20 in ratios and 0 in delays and 2 in delays:
        res = sh.interaction_test(
            pair_rows, delay_low=0, delay_high=2, arm="rho20",
            n_boot=10000, n_perm=20000, seed=505999)
        interaction = res.as_dict()
        print(f"  interaction rho=20: {res}")

    # Declared Holm family: rho>1 cells + interaction (see module docstring).
    family_keys = [(row["delay"], row["ratio"]) for row in rows if row["ratio"] > 1]
    family_p = [float(row["p_raw"]) for row in rows if row["ratio"] > 1]
    if interaction is not None:
        family_keys.append(("interaction_rho20", ""))
        family_p.append(float(interaction["p_sign_flip"]))
    holm = sh.holm_adjust(family_p)
    holm_by_key = dict(zip(family_keys, holm))
    for row in rows:
        key = (row["delay"], row["ratio"])
        row["p_holm"] = holm_by_key.get(key, "")
        if row["p_raw"] != "":
            row["p_raw"] = round(float(row["p_raw"]), 6)
        if row["p_holm"] != "":
            row["p_holm"] = round(float(row["p_holm"]), 6)
    if interaction is not None:
        interaction["p_holm"] = holm_by_key[("interaction_rho20", "")]

    with (out_dir / "heatmap_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    archive_utils.write_pair_deltas(out_dir, pair_rows)

    # Render diverging heatmap figure (stars = Holm-adjusted p).
    delta_mat = [[next(row["mean_delta"] for row in rows
                        if row["delay"] == d and row["ratio"] == r)
                  for r in ratios] for d in delays]
    holm_mat = [[next(row["p_holm"] for row in rows
                       if row["delay"] == d and row["ratio"] == r)
                 for r in ratios] for d in delays]
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=300)
    vmax = max(0.08, max(abs(v) for row in delta_mat for v in row))
    norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0.0, vmax=vmax)
    im = ax.imshow(delta_mat, cmap=plt.get_cmap("RdBu"), norm=norm, aspect="auto")
    ax.set_xticks(range(len(ratios)))
    ax.set_xticklabels([str(r) for r in ratios], fontsize=10)
    ax.set_yticks(range(len(delays)))
    ax.set_yticklabels([str(d) for d in delays], fontsize=10)
    ax.set_xlabel(r"Cognitive speed ratio $\rho$ (fast evaluations / round; $|\Pi|=25$)", fontsize=11)
    ax.set_ylabel(r"Communication delay $d$ (rounds)", fontsize=11)
    ax.set_title(
        r"Delay $\times$ Speed Map: $\Delta$ Mutual Cooperation (async $-$ sync)" "\n"
        rf"Balanced-pie Stag Hunt ($R=1.6$, $5\times5$ grid, $n={n_pairs}$ paired "
        rf"episodes/cell, {belief_context} beliefs)",
        fontsize=11.5, pad=10)
    for i, d in enumerate(delays):
        for j, r in enumerate(ratios):
            val, pv = delta_mat[i][j], holm_mat[i][j]
            star = ""
            if pv != "" and pv < 0.05:
                star = "*"
            if pv != "" and pv < 0.001:
                star = "**"
            txt_color = "white" if abs(val) > vmax * 0.55 else "#1a1a1a"
            ax.text(j, i, f"{val:+.3f}{star}", ha="center", va="center",
                    fontsize=8.5, color=txt_color,
                    fontweight="bold" if star else "normal")
    cbar = fig.colorbar(im, ax=ax, shrink=0.92, pad=0.03)
    cbar.set_label(r"$\Delta$ Mutual Cooperation (blue = speed helps, red = speed hurts)", fontsize=9.5)
    fig.text(0.5, 0.01,
             r"* $p_{\mathrm{Holm}}<0.05$, ** $p_{\mathrm{Holm}}<0.001$ "
             rf"(declared family m={len(family_p)}"
             + (r" incl. $\rho=20$ interaction" if interaction is not None else "")
             + r"; $\rho=1$ structural zero).",
             ha="center", fontsize=8.0, color="#555555")
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(out_dir / "fig_d_by_rho_heatmap.pdf")
    fig.savefig(out_dir / "fig_d_by_rho_heatmap.png", dpi=300)
    plt.close(fig)

    elapsed = time.time() - t0
    summary = {
        "elapsed_sec": round(elapsed, 2), "belief_context": belief_context,
        "game": "balanced_pie R=1.6, 5x5 sim.POLICIES grid, fast_markov_engine",
        "delays": list(delays), "ratios": list(ratios), "n_pairs": n_pairs,
        "seed_range": [seed_start, seed_start + n_pairs - 1],
        "holm_family_declared": HOLM_FAMILY, "holm_m": len(family_p),
        "interaction_rho20": interaction, "rows": rows,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    archive_utils.write_config(
        out_dir, script="queue1_3_delay_speed_heatmap.py",
        params={"belief_context": belief_context, "delays": list(delays),
                "ratios": list(ratios), "n_pairs": n_pairs,
                "pie_R": 1.6, "grid": "5x5 sim.POLICIES",
                "init_pairs": [list(p) for p in INIT_PAIRS],
                "holm_family_declared": HOLM_FAMILY,
                "bootstrap": f"seed-clustered percentile B={N_BOOT}",
                "p_value": f"seed-cluster sign-flip, Monte Carlo B={N_PERM}",
                "sync_cached_across_rho": True,
                "inference_rng_seeds": "505000+cell_index; interaction 505999"},
        seed_ranges={"cells": [seed_start, seed_start + n_pairs - 1]},
        outputs=["heatmap_results.csv", "pair_deltas.csv", "summary.json",
                 "fig_d_by_rho_heatmap.pdf", "fig_d_by_rho_heatmap.png",
                 "config.json"])
    print(f"\nDONE in {elapsed:.1f}s -> {out_dir}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--n-pairs", type=int, default=500)
    ap.add_argument("--seed-start", type=int, default=500000)
    ap.add_argument("--ratios", default=",".join(str(r) for r in RATIOS))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    run_heatmap(out_dir=args.out_dir,
                ratios=[int(x) for x in args.ratios.split(",")],
                n_pairs=args.n_pairs, seed_start=args.seed_start,
                belief_context=args.belief_context, workers=args.workers)


if __name__ == "__main__":
    main()
