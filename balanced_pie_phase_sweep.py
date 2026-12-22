"""High-powered phase-boundary sweep around balanced_pie (R = 1.4 .. 1.8).

Uses 25 paired seeds (200 paired episodes per (R, delay) cell) to test the
exact shape and statistical significance of the async-vs-sync sign flip
across communication delays (0, 2, 8) and pie sizes (1.4, 1.5, 1.6, 1.7, 1.8).
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import exp1_simulator as sim
import fixed_pie_stag_hunt as fp

# Register the fine pie grid cleanly
PIE_GRID: Tuple[float, ...] = (1.4, 1.5, 1.6, 1.7, 1.8)
for r_val in PIE_GRID:
    fp.PIE_REGIMES[f"pie_{r_val:.1f}"] = r_val


def paired_stats(diffs: Sequence[float]) -> Tuple[float, float, float, float, float]:
    """Return (mean, ci95_lo, ci95_hi, t_stat, p_two_sided_normal_approx)."""
    n = len(diffs)
    m = sum(diffs) / n
    var = sum((x - m) ** 2 for x in diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n) if n > 0 else 0.0
    # Use z=1.96 (virtually identical to t_199=1.972 at n=200)
    ci_half = 1.972 * se
    if se <= 1e-12:
        t_stat = 0.0
        p_val = 1.0 if abs(m) <= 1e-12 else 0.0
    else:
        t_stat = m / se
        p_val = math.erfc(abs(t_stat) / math.sqrt(2.0))
    return m, m - ci_half, m + ci_half, t_stat, p_val


def run_phase_sweep(
    out_dir: Path,
    pie_values: Sequence[float] = PIE_GRID,
    delays: Sequence[int] = (0, 2, 8),
    seeds: int = 25,
    ratio: int = 20,
    horizon: int = 240,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    episodes: List[Dict[str, object]] = []

    for r_val in pie_values:
        reg_name = f"pie_{r_val:.1f}"
        for delay in delays:
            for ia, ib in fp.INIT_PAIRS:
                for role in ("A", "B"):
                    for seed in range(seeds):
                        for mode in ("sync", "async"):
                            ep = fp.run_pie_episode(
                                reg_name, mode, ratio, delay, role, ia, ib, seed, horizon
                            )
                            ep["pie_R"] = r_val
                            episodes.append(ep)

    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)

    ep_idx = {
        (e["regime"], e["mode"], e["delay"], e["init_pair"], e["fast_role"], e["seed"]): e
        for e in episodes
    }

    contrast_rows: List[Dict[str, object]] = []
    for r_val in pie_values:
        reg_name = f"pie_{r_val:.1f}"
        for delay in delays:
            dc, dd, ds, dp = [], [], [], []
            mc_sync, mc_async = [], []
            jp_sync, jp_async = [], []
            for ia, ib in fp.INIT_PAIRS:
                pair = f"{ia}_{ib}"
                for role in ("A", "B"):
                    for seed in range(seeds):
                        ea = ep_idx[(reg_name, "async", delay, pair, role, seed)]
                        es = ep_idx[(reg_name, "sync", delay, pair, role, seed)]
                        mc_sync.append(float(es["mutual_coop_rate"]))
                        mc_async.append(float(ea["mutual_coop_rate"]))
                        jp_sync.append(float(es["joint_payoff_mean"]))
                        jp_async.append(float(ea["joint_payoff_mean"]))
                        dc.append(float(ea["mutual_coop_rate"]) - float(es["mutual_coop_rate"]))
                        dd.append(float(ea["mutual_defect_rate"]) - float(es["mutual_defect_rate"]))
                        ds.append(float(ea["squeeze_rate"]) - float(es["squeeze_rate"]))
                        dp.append(float(ea["joint_payoff_mean"]) - float(es["joint_payoff_mean"]))

            mc_m, mc_lo, mc_hi, mc_t, mc_p = paired_stats(dc)
            md_m, md_lo, md_hi, md_t, md_p = paired_stats(dd)
            ms_m, ms_lo, ms_hi, ms_t, ms_p = paired_stats(ds)
            mp_m, mp_lo, mp_hi, mp_t, mp_p = paired_stats(dp)
            contrast_rows.append({
                "pie_R": r_val,
                "delay": delay,
                "n_pairs": len(dc),
                "sync_coop": round(sum(mc_sync) / len(mc_sync), 4),
                "async_coop": round(sum(mc_async) / len(mc_async), 4),
                "delta_coop": round(mc_m, 4),
                "delta_coop_lo": round(mc_lo, 4),
                "delta_coop_hi": round(mc_hi, 4),
                "delta_coop_p": mc_p,
                "delta_def": round(md_m, 4),
                "delta_def_lo": round(md_lo, 4),
                "delta_def_hi": round(md_hi, 4),
                "delta_squeeze": round(ms_m, 4),
                "sync_payoff": round(sum(jp_sync) / len(jp_sync), 4),
                "async_payoff": round(sum(jp_async) / len(jp_async), 4),
                "delta_payoff": round(mp_m, 4),
                "delta_payoff_lo": round(mp_lo, 4),
                "delta_payoff_hi": round(mp_hi, 4),
                "delta_payoff_p": mp_p,
            })

    with (out_dir / "contrasts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(contrast_rows[0].keys()))
        w.writeheader()
        w.writerows(contrast_rows)

    def fmt_p(p: float) -> str:
        if p < 1e-4:
            return "<0.0001"
        return f"{p:.4f}"

    lines = [
        "# Balanced-Pie Phase-Boundary Sweep (High-Powered)",
        "",
        f"- **Total main episodes:** {len(episodes)} (`{len(pie_values)}` pie sizes × `2` modes × `{len(delays)}` delays × `4` init pairs × `2` roles × `{seeds}` seeds)",
        f"- **Pairs per `(R, delay)` cell:** {4 * 2 * seeds} | **Ratio:** `{ratio}` | **Horizon:** `{horizon}` rounds",
        "- **Costs:** `C = 0.5`, `D = 1.0` (so `CC = 1.0` always fits, `CD = 1.5` contends when `R < 1.5`, `DD = 2.0` contends across all tested `R`).",
        "",
        "## Paired `Async − Sync` Contrasts (n = 200 pairs per cell)",
        "",
        "| Pie `R` | Delay | Sync Coop | Async Coop | Δ Mutual Coop [95% CI] | p (Coop) | Δ Joint Payoff [95% CI] | p (Payoff) | Δ Squeeze |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            f"| {row['pie_R']:.1f} | {row['delay']} "
            f"| {row['sync_coop']:.3f} | {row['async_coop']:.3f} "
            f"| {row['delta_coop']:+.3f} [{row['delta_coop_lo']:+.3f}, {row['delta_coop_hi']:+.3f}] "
            f"| {fmt_p(float(row['delta_coop_p']))} "
            f"| {row['delta_payoff']:+.3f} [{row['delta_payoff_lo']:+.3f}, {row['delta_payoff_hi']:+.3f}] "
            f"| {fmt_p(float(row['delta_payoff_p']))} "
            f"| {row['delta_squeeze']:+.3f} |"
        )

    # Reveal policy sanity check at delay=2 (n=40 per R for speed)
    lines += [
        "",
        "## `reveal_policy` Sanity Check (`async`, `ratio = 20`, `delay = 2`, n = 40/cell)",
        "",
        "| Pie `R` | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff |",
        "|---:|---:|---:|---:|---:|",
    ]
    for r_val in pie_values:
        reg_name = f"pie_{r_val:.1f}"
        sub = [
            fp.run_pie_episode(reg_name, "async", ratio, 2, role, ia, ib, seed, horizon, reveal_policy=True)
            for ia, ib in fp.INIT_PAIRS for role in ("A", "B") for seed in range(5)
        ]
        def avg(k: str) -> float:
            return sum(float(x[k]) for x in sub) / len(sub)
        lines.append(
            f"| {r_val:.1f} | {avg('mutual_coop_rate'):.3f} | {avg('mutual_defect_rate'):.3f} "
            f"| {avg('squeeze_rate'):.3f} | {avg('joint_payoff_mean'):.3f} |"
        )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run_phase_sweep(Path("runs/balanced_pie_phase_sweep"))
    print("Completed phase sweep -> runs/balanced_pie_phase_sweep")
