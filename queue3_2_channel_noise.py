"""Queue 3.2: Channel noise (action flips) and random packet drops.

Sweeps obs_flip_prob in {0.00, 0.05, 0.10, 0.15} and msg_drop_prob in
{0.00, 0.10, 0.25, 0.50} on canonical 5x5 balanced_pie (R=1.6, rho=20)
across delays d in {0, 1, 2}.

Beliefs: fast_markov_engine belief_context='fixed' by default (Track A);
the archived queue_3_2 run used the legacy wrong-context update. Note the
belief update does not model the flip/drop channel (agents update as if
observations were clean) -- that misspecification is part of the design.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Dict, List

import exp1_simulator as sim
import fast_markov_engine as fme

OUT_DIR = Path("runs/queue_3_2_channel_noise")
FLIPS = [0.00, 0.05, 0.10, 0.15]
DROPS = [0.00, 0.10, 0.25, 0.50]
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


def run_sweep(table: fme.FastMarkovTable, label: str, param_name: str, values: List[float], seed_base: int, n_pairs: int = 150) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    print(f"\n=== {label} (n={n_pairs} pairs/cell) ===")
    for val in values:
        line = []
        for d in DELAYS:
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = seed_base + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                kw = {param_name: val}
                es = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, **kw))
                ea = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, **kw))
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            star = "*" if pv < 0.05 else " "
            rows.append({
                "type": param_name, "value": val, "delay": d, "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4),
                "p_raw": round(pv, 6),
            })
            line.append(f"d={d}:{md:+.3f}{star}(sync={mc_s/n_pairs:.2f})")
        print(f"  {param_name}={val:.2f} | " + "  ".join(line))
    return rows


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)

    flip_rows = run_sweep(table, "Action-Flip Observation Noise", "obs_flip_prob", FLIPS, seed_base=120000)
    drop_rows = run_sweep(table, "Random Packet Drops", "msg_drop_prob", DROPS, seed_base=125000)
    all_rows = flip_rows + drop_rows

    with (OUT_DIR / "channel_noise_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "rows": all_rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
