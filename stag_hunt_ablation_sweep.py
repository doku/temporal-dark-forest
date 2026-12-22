"""Sweep key Stag Hunt ablations across speed ratios and communication delays."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List, Sequence

import exp1_simulator as sim
import stag_hunt_experiment as sh


def run_ablation_sweep(
    out_dir: Path,
    ratios: Sequence[int] = (1, 5, 20),
    delays: Sequence[int] = (0, 2, 8),
    seeds: int = 5,
    horizon: int = 240,
) -> None:
    sh.configure_stag_hunt()
    out_dir.mkdir(parents=True, exist_ok=True)

    ablations = [
        ("baseline", {}),
        ("reveal_policy", {"reveal_policy": True}),
        ("freeze_policy", {"freeze_policy": True}),
        ("burst_compute", {"compute_schedule": "burst"}),
    ]

    metrics = [
        "mutual_coop_rate",
        "mutual_defect_rate",
        "joint_payoff_mean",
        "policy_divergence_mean",
        "msg_stale_rate_overall",
    ]

    rows: List[Dict[str, object]] = []
    for name, overrides in ablations:
        for ratio in ratios:
            for delay in delays:
                runs = []
                for init_a, init_b in sh.INIT_PAIRS:
                    for role in ("A", "B"):
                        for seed in range(seeds):
                            kwargs = dict(
                                mode="async",
                                ratio=ratio,
                                delay=delay,
                                fast_role=role,
                                init_a=init_a,
                                init_b=init_b,
                                seed=seed,
                                horizon=horizon,
                            )
                            kwargs.update(overrides)
                            summary, _ = sim.run_episode(sim.EpisodeConfig(**kwargs))  # type: ignore[arg-type]
                            runs.append(summary)
                rec: Dict[str, object] = {
                    "ablation": name,
                    "ratio": ratio,
                    "delay": delay,
                    "n_episodes": len(runs),
                }
                for m in metrics:
                    mean, lo, hi = sim._mean_ci95([float(r[m]) for r in runs])
                    rec[f"{m}_mean"] = round(mean, 4)
                    rec[f"{m}_ci95_lo"] = round(lo, 4)
                    rec[f"{m}_ci95_hi"] = round(hi, 4)
                rows.append(rec)

    with (out_dir / "ablation_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = [
        "# Stag Hunt — Ablation Sweep (Ratio × Delay)",
        "",
        f"- **Episodes per cell:** {len(sh.INIT_PAIRS) * 2 * seeds} (`4` init pairs × `2` roles × `{seeds}` seeds) | **Total episodes:** {len(rows) * len(sh.INIT_PAIRS) * 2 * seeds}",
        f"- **Horizon:** {horizon} rounds | **Payoffs:** CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2)",
        "",
        "| Ablation | Ratio | Delay | Mutual Coop [95% CI] | Mutual Defect | Joint Payoff | Policy Div | Stale Msg |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['ablation']} | {r['ratio']} | {r['delay']} "
            f"| {r['mutual_coop_rate_mean']:.3f} [{r['mutual_coop_rate_ci95_lo']:.3f}, {r['mutual_coop_rate_ci95_hi']:.3f}] "
            f"| {r['mutual_defect_rate_mean']:.3f} | {r['joint_payoff_mean_mean']:.3f} "
            f"| {r['policy_divergence_mean_mean']:.3f} | {r['msg_stale_rate_overall_mean']:.3f} |"
        )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run_ablation_sweep(Path("runs/stag_hunt_ablation_sweep"))
    print("Completed Stag Hunt ablation sweep -> runs/stag_hunt_ablation_sweep")
