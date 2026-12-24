"""Queue 3.4: Noisy cost planning threshold sweep (sigma_plan in 0.00..0.25).

sigma_plan = SD of noise in agents' PERCEIVED planning costs (plan_cost_sigma
in solidification_suite.run_pie_episode_diag); actual resolution costs are
unchanged. This is NOT sigma_exec (robustness_pipeline cost_jitter, noise in
actual executed costs; owned by the robustness track). The two sigma results
must be reported separately.

Expands the sigma=0.15 check from solidification_suite.py into a full sweep
across sigma in {0.00, 0.02, 0.05, 0.10, 0.15, 0.25} and delays d in {0, 1, 2}.
"""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import json
import math
import time
from pathlib import Path
from typing import Dict, List

import archive_utils
import solidification_suite as ss
import stats_helper

OUT_DIR = Path("runs/v4_queue3_4")  # v4 fixed-belief rerun; legacy untouched
SEED_BASE = 516880  # cell c: +c*120..+119
SIGMAS = [0.00, 0.02, 0.05, 0.10, 0.15, 0.25]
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


def _run_cell(args):
    """One (sigma_plan, delay) cell; deterministic regardless of workers."""
    cell, sig, d, n_pairs = args
    diffs = []
    pair_rows = []
    mc_s = mc_a = 0.0
    for idx in range(n_pairs):
        seed = SEED_BASE + cell * n_pairs + idx
        fr = "A" if idx % 2 == 0 else "B"
        ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
        es = ss.run_pie_episode_diag(1.6, "sync", 20, d, fr, ia, ib, seed, plan_cost_sigma=sig, belief_context="fixed", likelihood="legacy_clone")
        ea = ss.run_pie_episode_diag(1.6, "async", 20, d, fr, ia, ib, seed, plan_cost_sigma=sig, belief_context="fixed", likelihood="legacy_clone")
        diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
        pair_rows.append({"sigma_plan": sig, "delay": d, "pair_idx": idx, "seed": seed,
                          "fast_role": fr, "init_a": ia, "init_b": ib,
                          "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                          "delta": ea["mutual_coop_rate"] - es["mutual_coop_rate"]})
        mc_s += es["mutual_coop_rate"]; mc_a += ea["mutual_coop_rate"]
    md = sum(diffs) / n_pairs
    ci = stats_helper.bootstrap_ci(diffs, n_boot=10000)
    row = {"sigma_plan": sig, "delay": d, "n_pairs": n_pairs,
           "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
           "mean_delta": round(md, 4), "ci_lo": round(ci.lo, 4), "ci_hi": round(ci.hi, 4),
           "p_raw": paired_t_pvalue(diffs)}
    return row, pair_rows


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_pairs = 120  # original cell n, unchanged
    rows: List[Dict[str, object]] = []
    pair_rows = []
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4)
    workers = ap.parse_args().workers
    print(f"Sweeping {len(SIGMAS)} sigma_plan values x {len(DELAYS)} delays x {n_pairs} paired eps [fixed beliefs], workers={workers}...", flush=True)
    cells = [(c, sig, d, n_pairs) for c, (sig, d) in enumerate((sg, d) for sg in SIGMAS for d in DELAYS)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_run_cell, cells))
    else:
        results = [_run_cell(c) for c in cells]
    for row, prs in results:
        rows.append(row); pair_rows.extend(prs)
        print(f"  sigma_plan={row['sigma_plan']:.2f} d={row['delay']}: delta={row['mean_delta']:+.4f} "
              f"[{row['ci_lo']:+.4f},{row['ci_hi']:+.4f}] (sync={row['mc_sync']:.3f})", flush=True)
    # Declared Holm family: all 18 sigma_plan x delay cells.
    for row, p_holm in zip(rows, stats_helper.holm_adjust([r["p_raw"] for r in rows])):
        row["p_raw"] = round(row["p_raw"], 6); row["p_holm"] = round(p_holm, 6)
    with (OUT_DIR / "noisy_planning_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    archive_utils.write_pair_deltas(OUT_DIR, pair_rows)
    archive_utils.write_config(
        OUT_DIR, script="queue3_4_noisy_planning_sweep.py",
        params={"belief_context": "fixed", "sigma_plan_values": SIGMAS, "delays": DELAYS,
                "n_pairs_per_cell": n_pairs, "ratio": 20, "pie_R": 1.6,
                "sigma_plan_definition": "SD of Gaussian noise in perceived planning costs (plan_cost_sigma); actual costs unchanged",
                "sigma_exec_note": "distinct quantity: robustness_pipeline cost_jitter (noise in actual executed costs), robustness track owns it; do not merge conclusions",
                "holm_family": "all 18 sigma_plan x delay cells", "workers": workers,
                "ci": "percentile bootstrap B=10000 (iid pairs; disjoint seeds per cell)",
                "note": "diag simulator: perceived-cost payoff table is a step function of costs, so sigma_plan acts via threshold crossings (audit 03)"},
        seed_ranges={"cells_disjoint": [SEED_BASE, SEED_BASE + len(SIGMAS) * len(DELAYS) * n_pairs - 1]},
        outputs=["noisy_planning_results.csv", "pair_deltas.csv", "summary.json", "config.json"])
    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "belief_context": "fixed", "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
