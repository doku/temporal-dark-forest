"""Queue 4 (4.1 - 4.4): Practical mitigations and AI-safety guardrails.

Compares guardrails head-to-head on canonical 5x5 balanced_pie (R=1.6, rho=20)
at d=2 (collapse regime) and d=0 (overhead check), n=200 paired episodes/arm:
  - Baseline sync & async (no guardrail)
  - 4.1 Policy cooldown (k in 2, 3, 5, 8)
  - 4.2 Hysteresis / switching threshold (c_switch in 0.70, 1.25, 2.00, 3.00)
  - 4.3 Entropy-triggered adaptive pacing (H_max in 1.5, 2.0, 2.3, 2.6)
  - Reference: burst_compute & p_reveal=0.25

BELIEF CONTEXT (patched 2026-12-23, Track T4): this file has no simulator
clone -- it calls fast_markov_engine.run_fast_episode, whose belief_context
already defaults to "fixed". The flag is now passed explicitly (default
"fixed": ctx = hist_self[send_round - 1 - delay]). The archived queue4 run
(n=200, seeds 150000+) was legacy-belief; reproduce it with
--belief-context legacy. Writing fixed-belief results into the legacy
output dir is refused.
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

OUT_DIR = Path("runs/queue_4_mitigations")
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]


def quantile(vals: List[float], q: float) -> float:
    s = sorted(vals)
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def eval_arm(table: fme.FastMarkovTable, label: str, family: str, kw: Dict[str, object], n_pairs: int = 200,
             seed0: int = 150000, belief_context: str = "fixed") -> Dict[str, object]:
    mc_d2, jp_d2, sw_d2 = [], [], []
    mc_d0 = []
    for idx in range(n_pairs):
        seed = seed0 + idx
        fr = "A" if idx % 2 == 0 else "B"
        ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
        e2 = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(delay_a=2, delay_b=2, fast_role=fr, init_a=ia, init_b=ib, seed=seed,
                                  belief_context=belief_context, **kw),
        )
        e0 = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(delay_a=0, delay_b=0, fast_role=fr, init_a=ia, init_b=ib, seed=seed,
                                  belief_context=belief_context, **kw),
        )
        mc_d2.append(e2["mutual_coop_rate"])
        jp_d2.append(e2["joint_payoff_mean"])
        sw_d2.append(e2["switches_fast"])
        mc_d0.append(e0["mutual_coop_rate"])

    return {
        "label": label,
        "family": family,
        "n": n_pairs,
        "d2_mc_mean": round(sum(mc_d2) / n_pairs, 4),
        "d2_mc_p05": round(quantile(mc_d2, 0.05), 4),
        "d2_jp_mean": round(sum(jp_d2) / n_pairs, 4),
        "d2_sw_fast": round(sum(sw_d2) / n_pairs, 4),
        "d0_mc_mean": round(sum(mc_d0) / n_pairs, 4),
    }


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed")
    parser.add_argument("--seed0", type=int, default=150000)
    parser.add_argument("--n-pairs", type=int, default=200)
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    if out_dir == OUT_DIR and args.belief_context != "legacy":
        parser.error("refusing to overwrite legacy queue4 dir with fixed-belief "
                     "results; pass --out-dir (e.g. runs/v4_queue4_mitigations) "
                     "or --belief-context legacy to reproduce the archive")
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)

    arms = [
        ("Baseline sync (u=1)", "baseline", {"mode": "sync", "ratio": 20}),
        ("Baseline async (no fix)", "baseline", {"mode": "async", "ratio": 20}),
        ("Cooldown k=2", "cooldown", {"mode": "async", "ratio": 20, "cooldown_k": 2}),
        ("Cooldown k=3", "cooldown", {"mode": "async", "ratio": 20, "cooldown_k": 3}),
        ("Cooldown k=5", "cooldown", {"mode": "async", "ratio": 20, "cooldown_k": 5}),
        ("Cooldown k=8", "cooldown", {"mode": "async", "ratio": 20, "cooldown_k": 8}),
        ("Hysteresis c=0.70", "hysteresis", {"mode": "async", "ratio": 20, "c_switch": 0.70}),
        ("Hysteresis c=1.25", "hysteresis", {"mode": "async", "ratio": 20, "c_switch": 1.25}),
        ("Hysteresis c=2.00", "hysteresis", {"mode": "async", "ratio": 20, "c_switch": 2.00}),
        ("Hysteresis c=3.00", "hysteresis", {"mode": "async", "ratio": 20, "c_switch": 3.00}),
        ("Entropy pace H>1.5", "entropy", {"mode": "async", "ratio": 20, "entropy_throttle": 1.5}),
        ("Entropy pace H>2.0", "entropy", {"mode": "async", "ratio": 20, "entropy_throttle": 2.0}),
        ("Entropy pace H>2.3", "entropy", {"mode": "async", "ratio": 20, "entropy_throttle": 2.3}),
        ("Entropy pace H>2.6", "entropy", {"mode": "async", "ratio": 20, "entropy_throttle": 2.6}),
        ("Burst compute", "reference", {"mode": "async", "ratio": 20, "schedule": "burst"}),
        ("Partial reveal (25%)", "reference", {"mode": "async", "ratio": 20, "p_reveal": 0.25}),
    ]

    rows = []
    base_async = None
    print(f"Running Queue 4 mitigation comparison (n={args.n_pairs} paired eps/arm, "
          f"belief_context={args.belief_context}, seeds {args.seed0}+)...")
    for label, fam, kw in arms:
        row = eval_arm(table, label, fam, kw, n_pairs=args.n_pairs,
                       seed0=args.seed0, belief_context=args.belief_context)
        if label == "Baseline async (no fix)":
            base_async = float(row["d2_mc_mean"])
        rows.append(row)
        print(
            f"  {label:24s} | d2_MC={row['d2_mc_mean']:.3f} (p05={row['d2_mc_p05']:.3f}) "
            f"JP={row['d2_jp_mean']:.2f} sw={row['d2_sw_fast']:.3f} | d0_MC={row['d0_mc_mean']:.3f}"
        )

    for r in rows:
        r["d2_gain_vs_async"] = round(float(r["d2_mc_mean"]) - float(base_async), 4)

    with (out_dir / "mitigation_comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Render horizontal bar chart sorted by d2_mc_mean
    fam_colors = {
        "baseline": "#8c8c8c",
        "cooldown": "#1f5a99",
        "hysteresis": "#2e7d32",
        "entropy": "#d97706",
        "reference": "#7b1fa2",
    }
    ordered = sorted(rows, key=lambda r: float(r["d2_mc_mean"]))
    fig, ax = plt.subplots(figsize=(8.8, 5.8), dpi=300)
    labels = [r["label"] for r in ordered]
    vals = [float(r["d2_mc_mean"]) for r in ordered]
    cols = [fam_colors[str(r["family"])] for r in ordered]
    bars = ax.barh(labels, vals, color=cols, alpha=0.90)
    ax.axvline(base_async, color="#c0392b", linestyle="--", linewidth=1.2, label=f"Baseline async ({base_async:.3f})")
    ax.set_xlim(0.0, 1.0)
    ax.set_xlabel(r"Mean Mutual Cooperation at $d=2$ ($R=1.6$, $\rho=20$, $n=200$ eps/arm)", fontsize=10)
    ax.set_title("Mitigation Ranking: Guardrails vs. Asynchronous Lag Collapse", fontsize=11.5, pad=10)
    ax.grid(axis="x", alpha=0.25)
    for b, v in zip(bars, vals):
        ax.text(v + 0.012, b.get_y() + b.get_height() / 2, f"{v:.3f}", va="center", fontsize=8.0)
    ax.legend(fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(out_dir / "fig_mitigation_comparison.pdf")
    fig.savefig(out_dir / "fig_mitigation_comparison.png", dpi=300)
    plt.close(fig)

    elapsed = time.time() - t0
    (out_dir / "summary.json").write_text(json.dumps(
        {"elapsed_sec": round(elapsed, 2), "belief_context": args.belief_context,
         "seed0": args.seed0, "n_pairs": args.n_pairs, "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {out_dir}")


if __name__ == "__main__":
    main()
