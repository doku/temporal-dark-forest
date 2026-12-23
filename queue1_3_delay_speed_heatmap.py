"""Queue 1.3: Fine-grained critical delay x speed heatmap (d x rho).

Sweeps d in {0, 1, 2, 3, 4, 6, 8, 12} x rho in {1, 2, 4, 8, 16, 25} on the
canonical 5x5 (25-policy) balanced_pie (R=1.6) Stag Hunt using the precomputed
FastMarkovTable engine, and renders a diverging heatmap figure (PDF + 300 DPI PNG).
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
import matplotlib.colors as mcolors

import exp1_simulator as sim
import fast_markov_engine as fme

OUT_DIR = Path("runs/queue_1_3_delay_speed_heatmap")
DELAYS = [0, 1, 2, 3, 4, 6, 8, 12]
RATIOS = [1, 2, 4, 8, 16, 25]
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
    z = abs(mean / se)
    return math.erfc(z / math.sqrt(2.0))


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    n_pairs = 120

    rows: List[Dict[str, object]] = []
    delta_mat: List[List[float]] = []
    pval_mat: List[List[float]] = []

    print(f"Sweeping {len(DELAYS)} delays x {len(RATIOS)} ratios x {n_pairs} paired eps...")
    for d in DELAYS:
        d_row: List[float] = []
        p_row: List[float] = []
        for r in RATIOS:
            diffs = []
            mc_s = 0.0
            mc_a = 0.0
            sw_a = 0.0
            sw_s = 0.0
            for idx in range(n_pairs):
                seed = 70000 + idx
                fast_role = "A" if idx % 2 == 0 else "B"
                init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
                es = fme.run_fast_episode(
                    table,
                    fme.FastEpisodeParams(
                        mode="sync", ratio=r, delay_a=d, delay_b=d,
                        fast_role=fast_role, init_a=init_a, init_b=init_b, seed=seed,
                    ),
                )
                ea = fme.run_fast_episode(
                    table,
                    fme.FastEpisodeParams(
                        mode="async", ratio=r, delay_a=d, delay_b=d,
                        fast_role=fast_role, init_a=init_a, init_b=init_b, seed=seed,
                    ),
                )
                diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                diffs.append(diff)
                mc_s += es["mutual_coop_rate"]
                mc_a += ea["mutual_coop_rate"]
                sw_s += es["switches_fast"]
                sw_a += ea["switches_fast"]
            mean_d = sum(diffs) / n_pairs
            p_raw = paired_t_pvalue(diffs)
            d_row.append(mean_d)
            p_row.append(p_raw)
            rows.append({
                "delay": d,
                "ratio": r,
                "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4),
                "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(mean_d, 5),
                "sw_fast_sync": round(sw_s / n_pairs, 4),
                "sw_fast_async": round(sw_a / n_pairs, 4),
                "p_raw": round(p_raw, 6),
            })
        delta_mat.append(d_row)
        pval_mat.append(p_row)
        formatted = "  ".join(f"r={r:2d}:{val:+.3f}{'*' if pv < 0.05 else ' '}" for r, val, pv in zip(RATIOS, d_row, p_row))
        print(f"  d={d:2d} | {formatted}")

    with (OUT_DIR / "heatmap_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Render diverging heatmap figure
    fig, ax = plt.subplots(figsize=(8.2, 5.2), dpi=300)
    vmax = max(0.08, max(abs(v) for row in delta_mat for v in row))
    norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0.0, vmax=vmax)
    cmap = plt.get_cmap("RdBu")
    im = ax.imshow(delta_mat, cmap=cmap, norm=norm, aspect="auto")

    ax.set_xticks(range(len(RATIOS)))
    ax.set_xticklabels([str(r) for r in RATIOS], fontsize=10)
    ax.set_yticks(range(len(DELAYS)))
    ax.set_yticklabels([str(d) for d in DELAYS], fontsize=10)
    ax.set_xlabel(r"Cognitive speed ratio $\rho$ (fast evaluations / round; $|\Pi|=25$)", fontsize=11)
    ax.set_ylabel(r"Communication delay $d$ (rounds)", fontsize=11)
    ax.set_title(
        r"Critical Delay $\times$ Speed Map: $\Delta$ Mutual Cooperation (async $-$ sync)" "\n"
        r"Balanced-pie Stag Hunt ($R=1.6$, $5\times5$ grid, $n=120$ paired episodes/cell)",
        fontsize=11.5, pad=10,
    )

    for i, d in enumerate(DELAYS):
        for j, r in enumerate(RATIOS):
            val = delta_mat[i][j]
            pv = pval_mat[i][j]
            star = "*" if pv < 0.05 else ""
            if pv < 0.001:
                star = "**"
            txt_color = "white" if abs(val) > vmax * 0.55 else "#1a1a1a"
            ax.text(j, i, f"{val:+.3f}{star}", ha="center", va="center", fontsize=8.5, color=txt_color, fontweight="bold" if pv < 0.05 else "normal")

    cbar = fig.colorbar(im, ax=ax, shrink=0.92, pad=0.03)
    cbar.set_label(r"$\Delta$ Mutual Cooperation (blue = speed helps, red = speed hurts)", fontsize=9.5)
    fig.text(0.5, 0.01, r"* $p_{\mathrm{raw}}<0.05$, ** $p_{\mathrm{raw}}<0.001$ (paired $t$-test, unadjusted for exploratory map).", ha="center", fontsize=8.0, color="#555555")
    fig.tight_layout(rect=[0, 0.035, 1, 1])
    fig.savefig(OUT_DIR / "fig_d_by_rho_heatmap.pdf")
    fig.savefig(OUT_DIR / "fig_d_by_rho_heatmap.png", dpi=300)
    plt.close(fig)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "delays": DELAYS, "ratios": RATIOS, "n_pairs": n_pairs, "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
