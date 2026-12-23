"""Queue 3.4: Noisy cost planning threshold sweep (sigma in 0.00..0.25).

Expands the sigma=0.15 check from solidification_suite.py into a full sweep
across sigma in {0.00, 0.02, 0.05, 0.10, 0.15, 0.25} and delays d in {0, 1, 2}.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Dict, List

import solidification_suite as ss

OUT_DIR = Path("runs/queue_3_4_noisy_planning_sweep")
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


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_pairs = 120
    rows: List[Dict[str, object]] = []

    print(f"Sweeping {len(SIGMAS)} planning-cost sigmas x {len(DELAYS)} delays x {n_pairs} paired eps...")
    for sig in SIGMAS:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = 140000 + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = ss.run_pie_episode_diag(1.6, "sync", 20, d, fr, ia, ib, seed, plan_cost_sigma=sig)
                ea = ss.run_pie_episode_diag(1.6, "async", 20, d, fr, ia, ib, seed, plan_cost_sigma=sig)
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            star = "*" if pv < 0.05 else " "
            rows.append({
                "plan_cost_sigma": sig,
                "delay": d,
                "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4),
                "p_raw": round(pv, 6),
            })
            line.append(f"d={d}:{md:+.3f}{star}(sync={mc_s/n_pairs:.2f})")
        print(f"  sigma={sig:.2f} | " + "  ".join(line))

    with (OUT_DIR / "noisy_planning_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
