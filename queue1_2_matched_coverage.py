"""Queue 1.2: Matched-coverage grid sweep (5x5, 7x7, 9x9) vs. fixed rho=20.

Uses the verified precomputed FastMarkovTable engine to test whether the
balanced_pie (R=1.6) sign flip (d=0 > 0, d=2 < 0) is a coarse-grid artifact
or a search-coverage (rho / |Pi|) phenomenon.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import fast_markov_engine as fme

OUT_DIR = Path("runs/queue_1_2_matched_coverage")
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]


def bootstrap_ci(values: Sequence[float], n_boot: int = 3000, seed: int = 2026) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += values[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    return means[int(0.025 * (n_boot - 1))], means[int(0.975 * (n_boot - 1))]


def quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def paired_t_pvalue(diffs: Sequence[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    z = abs(mean / se)
    return math.erfc(z / math.sqrt(2.0))


def holm_bonferroni(p_vals: Sequence[float]) -> List[float]:
    m = len(p_vals)
    order = sorted(range(m), key=lambda i: p_vals[i])
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p_vals[idx])
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj


def eval_cell(
    table: fme.FastMarkovTable,
    grid_k: int,
    ratio: int,
    delay: int,
    n_pairs: int,
    seed_start: int,
    stage: str,
) -> Dict[str, object]:
    diffs, role_a, role_b = [], [], []
    sw_sync, sw_async = [], []
    mc_sync, mc_async = [], []

    for idx in range(n_pairs):
        seed = seed_start + idx
        fast_role = "A" if idx % 2 == 0 else "B"
        init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
        es = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(
                mode="sync", ratio=ratio, delay_a=delay, delay_b=delay,
                fast_role=fast_role, init_a=init_a, init_b=init_b, seed=seed,
            ),
        )
        ea = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(
                mode="async", ratio=ratio, delay_a=delay, delay_b=delay,
                fast_role=fast_role, init_a=init_a, init_b=init_b, seed=seed,
            ),
        )
        d = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
        diffs.append(d)
        (role_a if fast_role == "A" else role_b).append(d)
        sw_sync.append(es["switches_fast"])
        sw_async.append(ea["switches_fast"])
        mc_sync.append(es["mutual_coop_rate"])
        mc_async.append(ea["mutual_coop_rate"])

    s = sorted(diffs)
    lo, hi = bootstrap_ci(diffs)
    p_raw = paired_t_pvalue(diffs)
    n_pol = grid_k * grid_k
    return {
        "stage": stage,
        "grid": f"{grid_k}x{grid_k}",
        "n_policies": n_pol,
        "ratio": ratio,
        "coverage": round(ratio / n_pol, 3),
        "delay": delay,
        "n_pairs": n_pairs,
        "mc_sync": round(sum(mc_sync) / n_pairs, 4),
        "mc_async": round(sum(mc_async) / n_pairs, 4),
        "mean_delta": round(sum(diffs) / n_pairs, 5),
        "median_delta": round(quantile(s, 0.50), 5),
        "iqr_lo": round(quantile(s, 0.25), 4),
        "iqr_hi": round(quantile(s, 0.75), 4),
        "boot_lo": round(lo, 5),
        "boot_hi": round(hi, 5),
        "role_a": round(sum(role_a) / len(role_a), 5),
        "role_b": round(sum(role_b) / len(role_b), 5),
        "sw_fast_sync": round(sum(sw_sync) / n_pairs, 4),
        "sw_fast_async": round(sum(sw_async) / n_pairs, 4),
        "p_raw": p_raw,
    }


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tables = {k: fme.FastMarkovTable(fme.build_uniform_grid(k), pie=1.6) for k in (5, 7, 9)}

    print("=== Stage A: Screen (n=80 pairs/cell) ===")
    screen_configs = [
        (5, 20),  # 80% coverage (baseline)
        (7, 20),  # 41% coverage (fixed rho)
        (9, 20),  # 25% coverage (fixed rho)
        (7, 39),  # 80% coverage (matched)
        (9, 65),  # 80% coverage (matched)
    ]
    screen_rows = []
    for k, ratio in screen_configs:
        for delay in (0, 2):
            row = eval_cell(tables[k], k, ratio, delay, n_pairs=80, seed_start=50000, stage="screen")
            screen_rows.append(row)
            print(
                f"  {row['grid']} r={ratio:2d} (cov={row['coverage']:.2f}) d={delay}: "
                f"delta={row['mean_delta']:+.4f} CI=[{row['boot_lo']:+.4f},{row['boot_hi']:+.4f}] "
                f"sw={row['sw_fast_sync']:.3f}->{row['sw_fast_async']:.3f} p={row['p_raw']:.5f}"
            )

    print("\n=== Stage B: Fresh-Seed Matched-Coverage Holdout (n=300 pairs/cell) ===")
    holdout_configs = [(5, 20), (7, 39), (9, 65)]
    holdout_rows = []
    for k, ratio in holdout_configs:
        for delay in (0, 2):
            row = eval_cell(tables[k], k, ratio, delay, n_pairs=300, seed_start=60000, stage="holdout")
            holdout_rows.append(row)

    holms = holm_bonferroni([float(r["p_raw"]) for r in holdout_rows])
    for r, ph in zip(holdout_rows, holms):
        r["p_holm"] = round(ph, 6)
        r["p_raw"] = round(float(r["p_raw"]), 6)
        print(
            f"  {r['grid']} r={r['ratio']:2d} (cov={r['coverage']:.2f}) d={r['delay']}: "
            f"delta={r['mean_delta']:+.4f} med={r['median_delta']:+.4f} "
            f"CI=[{r['boot_lo']:+.4f},{r['boot_hi']:+.4f}] "
            f"roles=({r['role_a']:+.4f},{r['role_b']:+.4f}) "
            f"p_raw={r['p_raw']:.5f} p_holm={r['p_holm']:.5f}"
        )

    for r in screen_rows:
        r["p_raw"] = round(float(r["p_raw"]), 6)
        r["p_holm"] = ""

    all_rows = screen_rows + holdout_rows
    fields = list(all_rows[0].keys())
    with (OUT_DIR / "matched_coverage_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)

    elapsed = time.time() - t0
    summary = {
        "elapsed_sec": round(elapsed, 2),
        "screen_rows": screen_rows,
        "holdout_rows": holdout_rows,
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
