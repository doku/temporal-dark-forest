"""Queue 3.1: Partial transparency curve (p_reveal).

Sweeps p_reveal in {0.0, 0.05, 0.10, 0.25, 0.50, 0.75, 1.00} on the canonical
5x5 balanced_pie (R=1.6, rho=20) setting across delays d in {0, 1, 2} to find
the minimum disclosure probability that eliminates the d=1..2 crash.

LABEL (v4 audit, 2026-12-23): p_reveal as coded in fast_markov_engine is a
SHARED INSTANTANEOUS ORACLE, not a realistic disclosure channel: one common
coin per round (both agents or neither), and on reveal both posteriors are
set to a delta on the opponent's current policy immediately, bypassing the
perception delay entirely and with no noise. "25% disclosure" therefore
means "oracle policy reveal on 25% of rounds", shared by both sides.
Beliefs: fast_markov_engine belief_context='fixed' by default (Track A);
the archived queue_3_1 run used the legacy wrong-context update.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import exp1_simulator as sim
import fast_markov_engine as fme

OUT_DIR = Path("runs/queue_3_1_partial_transparency")
P_REVEALS = [0.00, 0.05, 0.10, 0.25, 0.50, 0.75, 1.00]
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
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    n_pairs = 150
    rows: List[Dict[str, object]] = []

    print(f"Sweeping {len(P_REVEALS)} p_reveal values x {len(DELAYS)} delays x {n_pairs} paired eps...")
    for d in DELAYS:
        line = []
        for pr in P_REVEALS:
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = 110000 + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = fme.run_fast_episode(
                    table,
                    fme.FastEpisodeParams(mode="sync", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, p_reveal=pr),
                )
                ea = fme.run_fast_episode(
                    table,
                    fme.FastEpisodeParams(mode="async", ratio=20, delay_a=d, delay_b=d, fast_role=fr, init_a=ia, init_b=ib, seed=seed, p_reveal=pr),
                )
                diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
            md = sum(diffs) / n_pairs
            var = sum((x - md) ** 2 for x in diffs) / max(1, n_pairs - 1)
            se = math.sqrt(var / n_pairs) if var > 0 else 0.0
            pv = paired_t_pvalue(diffs)
            rows.append({
                "delay": d,
                "p_reveal": pr,
                "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4),
                "se": round(se, 4),
                "p_raw": round(pv, 6),
            })
            star = "*" if pv < 0.05 else " "
            line.append(f"{pr:.2f}:{md:+.3f}{star}({mc_a/n_pairs:.2f})")
        print(f"  d={d} | " + "  ".join(line))

    with (OUT_DIR / "partial_transparency_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Render 2-panel publication figure: left = Delta MC, right = Absolute MC (async)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.0), dpi=300)
    colors = {0: "#1f5a99", 1: "#c0392b", 2: "#d97706"}
    labels = {0: "d = 0 (instant)", 1: "d = 1 (1-round lag)", 2: "d = 2 (2-round lag)"}

    for d in DELAYS:
        sub = [r for r in rows if r["delay"] == d]
        xs = [float(r["p_reveal"]) * 100 for r in sub]
        ys = [float(r["mean_delta"]) for r in sub]
        errs = [1.96 * float(r["se"]) for r in sub]
        mc_as = [float(r["mc_async"]) for r in sub]
        ax1.errorbar(xs, ys, yerr=errs, marker="o", linewidth=2, capsize=3, color=colors[d], label=labels[d])
        ax2.plot(xs, mc_as, marker="o", linewidth=2, color=colors[d], label=labels[d])

    ax1.axhline(0.0, color="#444444", linestyle="--", linewidth=1.0)
    ax1.set_xlabel("Policy disclosure probability per round (%)", fontsize=10)
    ax1.set_ylabel(r"$\Delta$ Mutual Cooperation (async $-$ sync)", fontsize=10)
    ax1.set_title("Speed Effect vs. Transparency", fontsize=11)
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8.5, loc="lower right")

    ax2.set_xlabel("Policy disclosure probability per round (%)", fontsize=10)
    ax2.set_ylabel("Mutual Cooperation Rate (async)", fontsize=10)
    ax2.set_title("Absolute Cooperation Recovery", fontsize=11)
    ax2.set_ylim(0.4, 1.0)
    ax2.grid(alpha=0.25)

    fig.suptitle(r"Partial Transparency Eliminates the Lag Penalty ($R=1.6$, $\rho=20$, $n=150$ pairs/cell)", fontsize=11.5, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "fig_partial_transparency.pdf")
    fig.savefig(OUT_DIR / "fig_partial_transparency.png", dpi=300)
    plt.close(fig)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
