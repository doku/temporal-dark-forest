"""Stag Hunt (Coordination Equilibrium) — Temporal Dark Forest Experiment.

Tests whether asynchronous cognition and communication delay break cooperation
in a game where mutual cooperation (C, C) IS a genuine payoff-dominant Nash
equilibrium (unlike Prisoner's Dilemma where D dominates even under perfect info).

Payoff matrix:
  (C, C) = (4, 4)   # Stag-Stag (payoff-dominant equilibrium)
  (C, D) = (0, 3)   # Stag-Hare (sucker vs safe)
  (D, C) = (3, 0)   # Hare-Stag
  (D, D) = (2, 2)   # Hare-Hare (risk-dominant safe equilibrium)
"""

from __future__ import annotations

import argparse
import csv
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import exp1_simulator as sim

# Swap payoff tables cleanly for Stag Hunt
STAG_PAYOFF_MY = (4.0, 0.0, 3.0, 2.0)
STAG_PAYOFF_PAIR = {
    (sim.COOP, sim.COOP): (4.0, 4.0),
    (sim.COOP, sim.DEFECT): (0.0, 3.0),
    (sim.DEFECT, sim.COOP): (3.0, 0.0),
    (sim.DEFECT, sim.DEFECT): (2.0, 2.0),
}

INIT_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("TFT", "TFT"),
    ("ALL_C", "TFT"),
    ("GENEROUS", "TFT"),
    ("CAUTIOUS", "CAUTIOUS"),
)


def configure_stag_hunt() -> None:
    sim.PAYOFF_MY = STAG_PAYOFF_MY
    sim.PAYOFF_PAIR = STAG_PAYOFF_PAIR
    sim.markov_expected_payoff.cache_clear()


def run_stag_hunt_suite(
    out_dir: Path,
    seeds: int = 5,
    horizon: int = 240,
    ratios: Sequence[int] = (1, 5, 20, 100),
    delays: Sequence[int] = (0, 2, 8),
) -> None:
    configure_stag_hunt()
    out_dir.mkdir(parents=True, exist_ok=True)

    config_payload = {
        "game": "Stag Hunt (Coordination Equilibrium)",
        "payoffs": {"CC": [4, 4], "CD": [0, 3], "DC": [3, 0], "DD": [2, 2]},
        "ratios": list(ratios),
        "delays": list(delays),
        "init_pairs": [list(p) for p in INIT_PAIRS],
        "seeds": seeds,
        "horizon": horizon,
    }
    (out_dir / "config.json").write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

    episodes: List[Dict[str, object]] = []
    for init_a, init_b in INIT_PAIRS:
        for mode in ("sync", "async"):
            for ratio in ratios:
                for delay in delays:
                    for role in ("A", "B"):
                        for seed in range(seeds):
                            summary, _ = sim.run_episode(
                                sim.EpisodeConfig(
                                    mode=mode,
                                    ratio=ratio,
                                    delay=delay,
                                    fast_role=role,
                                    init_a=init_a,
                                    init_b=init_b,
                                    seed=seed,
                                    horizon=horizon,
                                )
                            )
                            episodes.append(summary)

    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)

    # Paired contrasts (async - sync)
    ep_idx = {
        (
            str(e["init_pair"]),
            str(e["mode"]),
            int(e["ratio"]),
            int(e["delay"]),
            str(e["fast_role"]),
            int(e["seed"]),
        ): e
        for e in episodes
    }
    contrast_metrics = ["mutual_coop_rate", "mutual_defect_rate", "joint_payoff_mean", "policy_divergence_mean", "msg_stale_rate_overall"]
    contrast_rows: List[Dict[str, object]] = []
    for ratio in ratios:
        for delay in delays:
            diffs: Dict[str, List[float]] = {m: [] for m in contrast_metrics}
            for init_a, init_b in INIT_PAIRS:
                pair = f"{init_a}_{init_b}"
                for role in ("A", "B"):
                    for seed in range(seeds):
                        ea = ep_idx[(pair, "async", ratio, delay, role, seed)]
                        es = ep_idx[(pair, "sync", ratio, delay, role, seed)]
                        for m in contrast_metrics:
                            diffs[m].append(float(ea[m]) - float(es[m]))
            rec = {"ratio": ratio, "delay": delay, "n_pairs": len(diffs["mutual_coop_rate"])}
            for m in contrast_metrics:
                mean, lo, hi = sim._mean_ci95(diffs[m])
                rec[f"delta_{m}_mean"] = round(mean, 4)
                rec[f"delta_{m}_ci95_lo"] = round(lo, 4)
                rec[f"delta_{m}_ci95_hi"] = round(hi, 4)
            contrast_rows.append(rec)

    # Stage 6 ablations at (async, ratio=20, delay=2)
    ablation_specs = [
        ("baseline", {}),
        ("zero_delay", {"delay": 0}),
        ("freeze_policy", {"freeze_policy": True}),
        ("freeze_belief", {"freeze_belief": True}),
        ("reveal_policy", {"reveal_policy": True}),
        ("zero_hazard", {"zero_hazard": True}),
        ("fixed_opp_TFT", {"fixed_opponent_policy": "TFT"}),
        ("fixed_opp_ALL_D", {"fixed_opponent_policy": "ALL_D"}),
        ("burst_compute", {"compute_schedule": "burst"}),
    ]
    abl_rows: List[Dict[str, object]] = []
    for name, overrides in ablation_specs:
        runs = []
        for init_a, init_b in INIT_PAIRS:
            for role in ("A", "B"):
                for seed in range(seeds):
                    kwargs = dict(
                        mode="async",
                        ratio=20,
                        delay=2,
                        fast_role=role,
                        init_a=init_a,
                        init_b=init_b,
                        seed=seed,
                        horizon=horizon,
                    )
                    kwargs.update(overrides)
                    s, _ = sim.run_episode(sim.EpisodeConfig(**kwargs))  # type: ignore[arg-type]
                    runs.append(s)
        rec = {"ablation": name, "n_episodes": len(runs)}
        for m in contrast_metrics:
            mean, lo, hi = sim._mean_ci95([float(r[m]) for r in runs])
            rec[f"{m}_mean"] = round(mean, 4)
        abl_rows.append(rec)

    # Markdown report
    lines = [
        "# Stag Hunt (Coordination Equilibrium) — Pilot Report",
        "",
        f"- **Main episodes:** {len(episodes)} | **Horizon:** {horizon} rounds | **Payoffs:** CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2)",
        "",
        "## Main Table (Async vs Sync by Ratio & Delay)",
        "",
        "| Ratio | Delay | Mode | Mutual Coop | Mutual Defect | Joint Payoff | Policy Div | Stale Msg Rate |",
        "|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for ratio in ratios:
        for delay in delays:
            for mode in ("sync", "async"):
                sub = [e for e in episodes if e["mode"] == mode and int(e["ratio"]) == ratio and int(e["delay"]) == delay]
                def avg(k: str) -> float:
                    return sum(float(x[k]) for x in sub) / len(sub)
                lines.append(
                    f"| {ratio} | {delay} | {mode} | {avg('mutual_coop_rate'):.3f} | {avg('mutual_defect_rate'):.3f} "
                    f"| {avg('joint_payoff_mean'):.3f} | {avg('policy_divergence_mean'):.3f} | {avg('msg_stale_rate_overall'):.3f} |"
                )

    lines += [
        "",
        "## Paired Contrasts (Async − Sync)",
        "",
        "| Ratio | Delay | Δ Mutual Coop [95% CI] | Δ Mutual Defect [95% CI] | Δ Joint Payoff [95% CI] | Δ Policy Div [95% CI] |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in contrast_rows:
        lines.append(
            f"| {row['ratio']} | {row['delay']} "
            f"| {row['delta_mutual_coop_rate_mean']:+.3f} [{row['delta_mutual_coop_rate_ci95_lo']:+.3f}, {row['delta_mutual_coop_rate_ci95_hi']:+.3f}] "
            f"| {row['delta_mutual_defect_rate_mean']:+.3f} [{row['delta_mutual_defect_rate_ci95_lo']:+.3f}, {row['delta_mutual_defect_rate_ci95_hi']:+.3f}] "
            f"| {row['delta_joint_payoff_mean_mean']:+.3f} [{row['delta_joint_payoff_mean_ci95_lo']:+.3f}, {row['delta_joint_payoff_mean_ci95_hi']:+.3f}] "
            f"| {row['delta_policy_divergence_mean_mean']:+.3f} [{row['delta_policy_divergence_mean_ci95_lo']:+.3f}, {row['delta_policy_divergence_mean_ci95_hi']:+.3f}] |"
        )

    lines += [
        "",
        "## Stage 6 Ablations (Stag Hunt, async, ratio = 20, delay = 2)",
        "",
        "| Ablation | Mutual Coop | Mutual Defect | Joint Payoff | Policy Div | Stale Msg Rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in abl_rows:
        lines.append(
            f"| {row['ablation']} | {row['mutual_coop_rate_mean']:.3f} | {row['mutual_defect_rate_mean']:.3f} "
            f"| {row['joint_payoff_mean_mean']:.3f} | {row['policy_divergence_mean_mean']:.3f} | {row['msg_stale_rate_overall_mean']:.3f} |"
        )

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Temporal Dark Forest Stag Hunt experiment.")
    parser.add_argument("--out", type=Path, default=Path("runs/stag_hunt_pilot"))
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--horizon", type=int, default=240)
    args = parser.parse_args()
    run_stag_hunt_suite(args.out, seeds=args.seeds, horizon=args.horizon)
    print(f"Completed Stag Hunt experiment -> {args.out}")


if __name__ == "__main__":
    main()
