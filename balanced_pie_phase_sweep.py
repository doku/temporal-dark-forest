"""Balanced-pie phase-boundary sweep around R = 1.4 .. 1.8.

v4 fixed-belief rerun (2026-12-23). Costs C=0.5, D=1.0, so CC=1.0 always
fits, CD=1.5 contends iff R<1.5, DD=2.0 contends iff R<2.0. Hence every
R in [1.5, 2.0) is *the same game*: identical expected payoffs
(``fixed_pie_stag_hunt.expected_pie_payoffs``) and identical squeeze
dynamics. The archived sweep reported R=1.5/1.6/1.7/1.8 as four rows that
were exact copies (3,600 of 6,000 episode rows). This rerun computes only
the two distinct conditions in the archived grid -- R=1.4 and R=1.6 as the
representative of [1.5, 2.0) -- and expands the contrast table back to the
archived R list with ``duplicate_of`` labels, so the copies are visible as
one condition, not four. Degeneracy is regression-tested
(test_queue1_boundary_belief_context.py: payoff equality on [1.5, 2.0) and
bit-identical episodes at R=1.5 vs R=1.8).

Design: rho=20, delays {0, 2, 8}, 4 init pairs x 2 roles x 64 seed
clusters (fresh seeds 503000-503063) = 512 pairs per distinct (R, delay)
cell (archived: 25 seeds 0-24, 200 pairs/cell). Seeds are the clustering
unit: CIs are seed-clustered percentile bootstrap (B=4000) and p-values
seed-cluster sign-flip (stats_helper), not the archived i.i.d. t interval.

Belief context: ``belief_context="fixed"`` (default) conditions each
Bayesian update on ``hist_self[send_round-1-d]``; ``"legacy"`` conditions on
``hist_self[send_round-1]`` and, with archived parameters, reproduces the
archived legacy contrasts exactly (episodes.csv then contains only the
distinct conditions, where the archive duplicated them):

    python3 balanced_pie_phase_sweep.py --belief-context legacy \
        --seeds 25 --seed-start 0 --reveal-seed-start 0 \
        --out-dir runs/balanced_pie_phase_sweep

(Do not run that into the archived folder unless you mean to overwrite it.)
The default run writes to ``runs/v4_balanced_pie/``.

Declared Holm family (declared before the v4 run): m=7 two-sided tests =
the 6 distinct-condition cell deltas (R in {1.4, 1.6=[1.5,2.0)} x
d in {0, 2, 8}) plus the interaction Delta(d=2)-Delta(d=0) at R=1.6,
rho=20. Duplicate R rows share the representative's p-values and are not
additional tests. Payoff/squeeze/defect deltas are secondary descriptives
outside the family. The reveal-policy sanity check (async, rho=20, d=2,
n=40 per distinct R, seeds 504000-504004) is descriptive only.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import archive_utils
import exp1_simulator as sim
import fixed_pie_stag_hunt as fp
import stats_helper as sh

OUT_DIR = Path("runs/v4_balanced_pie")
PIE_GRID: Tuple[float, ...] = (1.4, 1.5, 1.6, 1.7, 1.8)
# Distinct games in PIE_GRID: R<1.5 (CD contends) and [1.5, 2.0) (only DD
# contends), represented by 1.4 and 1.6 respectively.
DISTINCT_R: Tuple[float, ...] = (1.4, 1.6)
REPRESENTATIVE = {1.4: 1.4, 1.5: 1.6, 1.6: 1.6, 1.7: 1.6, 1.8: 1.6}
N_BOOT = 4000
N_PERM = 5000
HOLM_FAMILY = (
    "m=7: 6 distinct-condition cell deltas (R=1.4 and R=1.6 representing "
    "[1.5,2.0), d in {0,2,8}) + interaction Delta(d=2)-Delta(d=0) at "
    "R=1.6 rho=20; two-sided seed-cluster sign-flip p; duplicate R rows "
    "are not additional tests"
)


def _register_pie_grid() -> None:
    for r_val in PIE_GRID:
        fp.PIE_REGIMES[f"pie_{r_val:.1f}"] = r_val


_register_pie_grid()


def _episode(task) -> Dict[str, object]:
    (r_val, mode, ratio, delay, role, ia, ib, seed, horizon,
     reveal, belief_context) = task
    ep = fp.run_pie_episode(
        f"pie_{r_val:.1f}", mode, ratio, delay, role, ia, ib, seed, horizon,
        reveal_policy=reveal, belief_context=belief_context)
    ep["pie_R"] = r_val
    return ep


def _run_tasks(tasks, workers: int):
    if workers > 1:
        with Pool(workers, initializer=_register_pie_grid) as pool:
            return pool.map(_episode, tasks, chunksize=16)
    return [_episode(t) for t in tasks]


def run_phase_sweep(
    out_dir: Path = OUT_DIR,
    pie_values: Sequence[float] = PIE_GRID,
    delays: Sequence[int] = (0, 2, 8),
    seeds: int = 64,
    seed_start: int = 503000,
    reveal_seed_start: int = 504000,
    ratio: int = 20,
    horizon: int = 240,
    belief_context: str = "fixed",
    workers: int = 4,
) -> Dict[str, object]:
    sim.belief_context_action([], 0, 0, belief_context)  # validate flag
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    distinct = sorted({REPRESENTATIVE[r] for r in pie_values})
    seed_list = list(range(seed_start, seed_start + seeds))

    tasks = [
        (r_val, mode, ratio, delay, role, ia, ib, seed, horizon, False,
         belief_context)
        for r_val in distinct for delay in delays
        for ia, ib in fp.INIT_PAIRS for role in ("A", "B")
        for seed in seed_list for mode in ("sync", "async")
    ]
    episodes = _run_tasks(tasks, workers)
    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)
    ep_idx = {
        (e["pie_R"], e["mode"], e["delay"], e["init_pair"], e["fast_role"],
         e["seed"]): e for e in episodes
    }

    pair_rows: List[Dict[str, object]] = []
    distinct_rows: Dict[Tuple[float, int], Dict[str, object]] = {}
    cell_index = 0
    for r_val in distinct:
        for delay in delays:
            cell_pair_rows = []
            for ia, ib in fp.INIT_PAIRS:
                pair = f"{ia}_{ib}"
                for role in ("A", "B"):
                    for seed in seed_list:
                        ea = ep_idx[(r_val, "async", delay, pair, role, seed)]
                        es = ep_idx[(r_val, "sync", delay, pair, role, seed)]
                        cell_pair_rows.append({
                            "seed": seed, "init": pair, "role": role,
                            "delay": delay, "arm": f"R{r_val:.1f}",
                            "mc_async": float(ea["mutual_coop_rate"]),
                            "mc_sync": float(es["mutual_coop_rate"]),
                            "diff": (float(ea["mutual_coop_rate"])
                                     - float(es["mutual_coop_rate"])),
                            "pie_R": r_val,
                            "condition": ("R<1.5" if r_val < 1.5
                                          else "R in [1.5,2.0)"),
                            "belief_context": belief_context,
                            "delta_defect": (float(ea["mutual_defect_rate"])
                                             - float(es["mutual_defect_rate"])),
                            "delta_squeeze": (float(ea["squeeze_rate"])
                                              - float(es["squeeze_rate"])),
                            "payoff_async": float(ea["joint_payoff_mean"]),
                            "payoff_sync": float(es["joint_payoff_mean"]),
                            "delta_payoff": (float(ea["joint_payoff_mean"])
                                             - float(es["joint_payoff_mean"])),
                        })
            pair_rows.extend(cell_pair_rows)
            n = len(cell_pair_rows)
            boot_seed = 507000 + cell_index
            ci = sh.clustered_bootstrap_ci(
                cell_pair_rows, n_boot=N_BOOT, seed=boot_seed)
            diffs = [float(r["diff"]) for r in cell_pair_rows]
            clusters = [r["seed"] for r in cell_pair_rows]
            p_raw, _ = sh.sign_flip_p(diffs, clusters=clusters,
                                      n_perm=N_PERM, seed=boot_seed)
            defect_ci = sh.clustered_bootstrap_ci(
                cell_pair_rows, value="delta_defect",
                n_boot=N_BOOT, seed=boot_seed + 250)
            payoff_diffs = [float(r["delta_payoff"]) for r in cell_pair_rows]
            payoff_ci = sh.clustered_bootstrap_ci(
                cell_pair_rows, value="delta_payoff",
                n_boot=N_BOOT, seed=boot_seed + 500)
            p_payoff, _ = sh.sign_flip_p(payoff_diffs, clusters=clusters,
                                         n_perm=N_PERM, seed=boot_seed + 500)
            distinct_rows[(r_val, delay)] = {
                "pie_R": r_val,
                "condition": ("R<1.5" if r_val < 1.5 else "R in [1.5,2.0)"),
                "delay": delay, "n_pairs": n, "n_seeds": seeds,
                "sync_coop": round(sum(float(r["mc_sync"])
                                       for r in cell_pair_rows) / n, 4),
                "async_coop": round(sum(float(r["mc_async"])
                                        for r in cell_pair_rows) / n, 4),
                "delta_coop": round(sum(diffs) / n, 5),
                "delta_coop_lo": round(ci.lo, 5),
                "delta_coop_hi": round(ci.hi, 5),
                "delta_coop_p": p_raw,
                "delta_def": round(sum(float(r["delta_defect"])
                                       for r in cell_pair_rows) / n, 5),
                "delta_def_lo": round(defect_ci.lo, 5),
                "delta_def_hi": round(defect_ci.hi, 5),
                "delta_squeeze": round(sum(float(r["delta_squeeze"])
                                           for r in cell_pair_rows) / n, 5),
                "sync_payoff": round(sum(float(r["payoff_sync"])
                                         for r in cell_pair_rows) / n, 4),
                "async_payoff": round(sum(float(r["payoff_async"])
                                          for r in cell_pair_rows) / n, 4),
                "delta_payoff": round(sum(payoff_diffs) / n, 5),
                "delta_payoff_lo": round(payoff_ci.lo, 5),
                "delta_payoff_hi": round(payoff_ci.hi, 5),
                "delta_payoff_p": p_payoff,
                "belief_context": belief_context,
            }
            cell_index += 1
            print(f"  R={r_val:.1f} d={delay}: "
                  f"delta={distinct_rows[(r_val, delay)]['delta_coop']:+.4f} "
                  f"CI=[{ci.lo:+.4f},{ci.hi:+.4f}] p={p_raw:.5f}", flush=True)

    res = sh.interaction_test(
        pair_rows, delay_low=0, delay_high=2, arm="R1.6",
        n_boot=10000, n_perm=20000, seed=507999)
    interaction = res.as_dict()
    print(f"  interaction R=1.6 rho=20: {res}")

    family_keys = [(r, d) for r in distinct for d in delays]
    family_p = [float(distinct_rows[k]["delta_coop_p"]) for k in family_keys]
    family_p.append(float(interaction["p_sign_flip"]))
    holm = sh.holm_adjust(family_p)
    for key, p_holm in zip(family_keys, holm):
        distinct_rows[key]["p_holm"] = round(p_holm, 6)
        distinct_rows[key]["delta_coop_p"] = round(
            float(distinct_rows[key]["delta_coop_p"]), 6)
        distinct_rows[key]["delta_payoff_p"] = round(
            float(distinct_rows[key]["delta_payoff_p"]), 6)
    interaction["p_holm"] = holm[-1]

    # Expand to the archived R list, labelling copies as duplicates of the
    # representative condition (same numbers, not independent evidence).
    contrast_rows = []
    for r_val in pie_values:
        rep = REPRESENTATIVE[r_val]
        for delay in delays:
            row = dict(distinct_rows[(rep, delay)])
            row["pie_R"] = r_val
            row["representative_R"] = rep
            row["duplicate_of"] = "" if r_val == rep else f"R={rep:.1f} condition"
            contrast_rows.append(row)
    with (out_dir / "contrasts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(contrast_rows[0].keys()))
        w.writeheader()
        w.writerows(contrast_rows)
    archive_utils.write_pair_deltas(out_dir, pair_rows)

    def fmt_p(p: float) -> str:
        return "<0.0001" if p < 1e-4 else f"{p:.4f}"

    n_pairs_cell = 4 * 2 * seeds
    lines = [
        "# Balanced-Pie Phase-Boundary Sweep (v4, fixed beliefs)"
        if belief_context == "fixed" else
        "# Balanced-Pie Phase-Boundary Sweep (legacy beliefs)",
        "",
        f"- **Belief context:** `{belief_context}` | **Ratio:** `{ratio}` | "
        f"**Horizon:** `{horizon}` rounds",
        f"- **Distinct conditions computed:** R=1.4 and R=1.6 (representative "
        f"of [1.5, 2.0)); R=1.5/1.7/1.8 rows below are labelled duplicates "
        f"of the R=1.6 condition, not independent evidence.",
        f"- **Pairs per distinct (R, delay) cell:** {n_pairs_cell} "
        f"(4 init pairs x 2 roles x {seeds} seed clusters, seeds "
        f"{seed_start}-{seed_start + seeds - 1}) | **Main episodes:** "
        f"{len(episodes)}",
        "- **Costs:** `C = 0.5`, `D = 1.0` (CC = 1.0 always fits, CD = 1.5 "
        "contends iff R < 1.5, DD = 2.0 contends iff R < 2.0).",
        f"- **Inference:** seed-clustered bootstrap CIs (B={N_BOOT}), "
        f"seed-cluster sign-flip p; Holm family: {HOLM_FAMILY}.",
        "",
        f"## Paired `Async - Sync` Contrasts (n = {n_pairs_cell} pairs / "
        f"{seeds} seed clusters per distinct cell)",
        "",
        "| Pie `R` | Condition | Delay | Sync Coop | Async Coop | "
        "Δ Mutual Coop [95% CI] | p (Coop) | p Holm | Δ Joint Payoff [95% CI] | Δ Squeeze |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        dup = f" (= {row['duplicate_of']})" if row["duplicate_of"] else ""
        lines.append(
            f"| {row['pie_R']:.1f}{dup} | {row['condition']} | {row['delay']} "
            f"| {row['sync_coop']:.3f} | {row['async_coop']:.3f} "
            f"| {row['delta_coop']:+.3f} [{row['delta_coop_lo']:+.3f}, "
            f"{row['delta_coop_hi']:+.3f}] "
            f"| {fmt_p(float(row['delta_coop_p']))} "
            f"| {fmt_p(float(row['p_holm']))} "
            f"| {row['delta_payoff']:+.3f} [{row['delta_payoff_lo']:+.3f}, "
            f"{row['delta_payoff_hi']:+.3f}] "
            f"| {row['delta_squeeze']:+.3f} |")
    lines += [
        "",
        f"Interaction Δ(d=2)-Δ(d=0) at R=1.6, ρ={ratio}: "
        f"{interaction['interaction']['estimate']:+.4f} "
        f"[{interaction['interaction']['lo']:+.4f}, "
        f"{interaction['interaction']['hi']:+.4f}] (seed-clustered bootstrap), "
        f"sign-flip p={fmt_p(float(interaction['p_sign_flip']))}, "
        f"p Holm={fmt_p(float(interaction['p_holm']))}.",
        "",
        "## `reveal_policy` Sanity Check (`async`, `ratio = 20`, `delay = 2`, "
        "n = 40/distinct R, descriptive)",
        "",
        "| Pie `R` | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff |",
        "|---:|---:|---:|---:|---:|",
    ]
    reveal_tasks = [
        (r_val, "async", ratio, 2, role, ia, ib, seed, horizon, True,
         belief_context)
        for r_val in distinct for ia, ib in fp.INIT_PAIRS
        for role in ("A", "B")
        for seed in range(reveal_seed_start, reveal_seed_start + 5)
    ]
    reveal_eps = _run_tasks(reveal_tasks, workers)
    for r_val in pie_values:
        rep = REPRESENTATIVE[r_val]
        sub = [e for e in reveal_eps if e["pie_R"] == rep]
        def avg(k: str) -> float:
            return sum(float(x[k]) for x in sub) / len(sub)
        dup = f" (= R={rep:.1f} condition)" if r_val != rep else ""
        lines.append(
            f"| {r_val:.1f}{dup} | {avg('mutual_coop_rate'):.3f} "
            f"| {avg('mutual_defect_rate'):.3f} "
            f"| {avg('squeeze_rate'):.3f} | {avg('joint_payoff_mean'):.3f} |")
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    elapsed = time.time() - t0
    summary = {
        "elapsed_sec": round(elapsed, 2), "belief_context": belief_context,
        "game": "balanced_pie fixed_pie_stag_hunt, sim.POLICIES 5x5",
        "pie_grid_reported": list(pie_values), "distinct_R": distinct,
        "representative": {str(k): v for k, v in REPRESENTATIVE.items()},
        "delays": list(delays), "ratio": ratio, "horizon": horizon,
        "n_pairs_per_distinct_cell": n_pairs_cell, "n_seed_clusters": seeds,
        "seed_range": [seed_start, seed_start + seeds - 1],
        "reveal_seed_range": [reveal_seed_start, reveal_seed_start + 4],
        "holm_family_declared": HOLM_FAMILY, "holm_m": len(family_p),
        "interaction_R1.6_rho20": interaction,
        "contrast_rows": contrast_rows,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    archive_utils.write_config(
        out_dir, script="balanced_pie_phase_sweep.py",
        params={"belief_context": belief_context,
                "pie_grid_reported": list(pie_values),
                "distinct_R": distinct,
                "representative": {str(k): v
                                   for k, v in REPRESENTATIVE.items()},
                "delays": list(delays), "ratio": ratio, "horizon": horizon,
                "init_pairs": [list(p) for p in fp.INIT_PAIRS],
                "n_seed_clusters": seeds,
                "n_pairs_per_distinct_cell": n_pairs_cell,
                "holm_family_declared": HOLM_FAMILY,
                "bootstrap": f"seed-clustered percentile B={N_BOOT}",
                "p_value": f"seed-cluster sign-flip, Monte Carlo B={N_PERM}",
                "inference_rng_seeds": "507000+cell_index (+250 defect, +500 payoff); interaction 507999"},
        seed_ranges={"cells": [seed_start, seed_start + seeds - 1],
                     "reveal": [reveal_seed_start, reveal_seed_start + 4]},
        outputs=["contrasts.csv", "episodes.csv", "pair_deltas.csv",
                 "report.md", "summary.json", "config.json"])
    print(f"DONE in {elapsed:.1f}s -> {out_dir}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--seeds", type=int, default=64,
                    help="number of seed clusters (archived: 25)")
    ap.add_argument("--seed-start", type=int, default=503000)
    ap.add_argument("--reveal-seed-start", type=int, default=504000)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    run_phase_sweep(out_dir=args.out_dir, seeds=args.seeds,
                    seed_start=args.seed_start,
                    reveal_seed_start=args.reveal_seed_start,
                    belief_context=args.belief_context, workers=args.workers)


if __name__ == "__main__":
    main()
