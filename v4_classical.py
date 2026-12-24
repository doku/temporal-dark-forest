"""v4 classical Dark Forest: paired legacy-vs-fixed rerun on fresh seeds.

Same condition grid as the archived legacy suite (core delay x p_boom x
k-profile, plus the 9 one-at-a-time ablations; all pairs truly benevolent),
but every condition is run under BOTH modes on the same fresh seeds
(560000-569299, disjoint blocks per condition), so legacy-vs-fixed is a
paired comparison. Outputs to runs/v4_classical/; the archived
runs/classical_dark_forest/ is never touched.

Legacy mode is the archived illustrative-oracle model (FTL coordinate
revelation, ground-truth exposure, hand-built suspicion). Fixed mode is
the leakage fix described in classical_dark_forest.py's module docstring,
including its remaining assumed ingredients.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from classical_dark_forest import CosmicConfig, run_cosmic_episode

OUT = Path(__file__).resolve().parent / "runs" / "v4_classical"
SEED_START = 560000
CORE_N = 100        # per core cell (legacy archive used 50)
ABLATION_N = 500    # per ablation (legacy archive used 100)

CORE = [
    (f"core_d{d}_boom{pb}_k{ka}{kb}",
     dict(delay=d, p_boom=pb, p_hostile=0.25, k_a=ka, k_b=kb,
          p_detect=1.0, resource_regime="fixed_pie"))
    for d in (0, 2, 8, 20) for pb in (0.0, 0.02, 0.10)
    for ka, kb in ((0, 0), (1, 1), (2, 2), (2, 0))
]
ABLATIONS = [
    ("baseline_fixed_pie", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
    ("abundant_resources", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="abundant")),
    ("zero_delay", dict(delay=0, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
    ("zero_tech_boom", dict(delay=8, p_boom=0.00, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
    ("zero_hostile_prior", dict(delay=8, p_boom=0.02, p_hostile=0.00, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
    ("high_hostile_prior_50", dict(delay=8, p_boom=0.02, p_hostile=0.50, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
    ("naive_k0", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=0, k_b=0, p_detect=1.0, resource_regime="fixed_pie")),
    ("low_detect_10pct", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=0.10, resource_regime="fixed_pie")),
    ("asym_intel_k2_k0", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=0, p_detect=1.0, resource_regime="fixed_pie")),
]


def wilson(k: int, n: int, z: float = 1.959964) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def paired_ci(diffs: Sequence[float]) -> Tuple[float, float, float]:
    n = len(diffs)
    m = sum(diffs) / n
    if n <= 1:
        return m, m, m
    var = sum((x - m) ** 2 for x in diffs) / (n - 1)
    half = 1.959964 * math.sqrt(var / n)
    return m, m - half, m + half


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    conditions = ([("core", name, kw, CORE_N) for name, kw in CORE]
                  + [("ablation", name, kw, ABLATION_N) for name, kw in ABLATIONS])
    episodes: List[Dict[str, object]] = []
    pairs: List[Dict[str, object]] = []
    summary: List[Dict[str, object]] = []
    seed_cursor = SEED_START
    seed_blocks = {}
    for ctype, name, kw, n in conditions:
        seeds = list(range(seed_cursor, seed_cursor + n))
        seed_blocks[name] = [seeds[0], seeds[-1]]
        seed_cursor += n
        by_mode: Dict[str, List[Dict[str, object]]] = {}
        for mode in ("legacy", "fixed"):
            rows = []
            for seed in seeds:
                r = run_cosmic_episode(CosmicConfig(
                    mode=mode, seed=seed, force_both_benevolent=True, **kw))
                row = {
                    "condition_type": ctype, "condition": name, "mode": mode,
                    "delay": r["delay"], "p_boom": r["p_boom"],
                    "p_hostile": r["p_hostile"], "k_profile": r["k_profile"],
                    "p_detect": r["p_detect"],
                    "resource_regime": r["resource_regime"],
                    "seed": seed, "any_strike": r["any_strike"],
                    "mutual_survival": r["mutual_survival"],
                    "mutual_survival_eventual": r.get("mutual_survival_eventual", ""),
                    "eliminated_any": r["eliminated_any"],
                    "peace_frac": r["peace_frac"], "hide_frac": r["hide_frac"],
                    "dark_forest_eq": r["dark_forest_eq"],
                    "boom_events": r["boom_events"],
                    "first_strike_round": r["first_strike_round"],
                    "first_signal_round": r.get("first_signal_round", ""),
                    "rounds_played": r.get("rounds_played", ""),
                }
                rows.append(row)
                episodes.append(row)
            by_mode[mode] = rows
            k = sum(int(r["any_strike"]) for r in rows)
            lo, hi = wilson(k, n)
            summary.append({
                "condition_type": ctype, "condition": name, "mode": mode,
                "n": n, "strikes": k, "strike_rate": round(k / n, 4),
                "strike_wilson_lo": round(lo, 4), "strike_wilson_hi": round(hi, 4),
                "mutual_survival": round(sum(float(r["mutual_survival"]) for r in rows) / n, 4),
                "peace_frac": round(sum(float(r["peace_frac"]) for r in rows) / n, 4),
                "hide_frac": round(sum(float(r["hide_frac"]) for r in rows) / n, 4),
                "dark_forest_eq": round(sum(float(r["dark_forest_eq"]) for r in rows) / n, 4),
            })
        diffs = []
        for leg, fix in zip(by_mode["legacy"], by_mode["fixed"]):
            assert leg["seed"] == fix["seed"]
            d = int(fix["any_strike"]) - int(leg["any_strike"])
            diffs.append(float(d))
            pairs.append({
                "condition_type": ctype, "condition": name, "seed": leg["seed"],
                "legacy_any_strike": leg["any_strike"],
                "fixed_any_strike": fix["any_strike"],
                "strike_diff_fixed_minus_legacy": d,
                "legacy_peace_frac": leg["peace_frac"],
                "fixed_peace_frac": fix["peace_frac"],
                "peace_diff_fixed_minus_legacy": round(
                    float(fix["peace_frac"]) - float(leg["peace_frac"]), 6),
            })
        m, lo, hi = paired_ci(diffs)
        summary.append({
            "condition_type": ctype, "condition": name, "mode": "paired_diff",
            "n": n, "strikes": "", "strike_rate": round(m, 4),
            "strike_wilson_lo": round(lo, 4), "strike_wilson_hi": round(hi, 4),
            "mutual_survival": "", "peace_frac": "", "hide_frac": "",
            "dark_forest_eq": "",
        })
        print(f"{name}: legacy {summary[-3]['strike_rate']} "
              f"fixed {summary[-2]['strike_rate']} diff {m:+.3f} [{lo:+.3f},{hi:+.3f}]")

    def write_csv(fname: str, rows: List[Dict[str, object]]) -> None:
        with (OUT / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    write_csv("episodes.csv", episodes)
    write_csv("pair_diffs.csv", pairs)
    write_csv("summary.csv", summary)

    archived = OUT.parent / "classical_dark_forest"
    config = {
        "experiment": "v4 classical Dark Forest paired legacy-vs-fixed",
        "seed_range": [SEED_START, seed_cursor - 1],
        "seed_blocks_per_condition": seed_blocks,
        "core_n_per_cell": CORE_N, "ablation_n_per_condition": ABLATION_N,
        "modes": ["legacy", "fixed"],
        "force_both_benevolent": True,
        "paired": "same seed + condition under both modes; disjoint seed block per condition",
        "cis": "Wilson 95% for strike rates; paired normal-approx 95% CI on per-seed strike diffs (summary mode=paired_diff, lo/hi columns)",
        "legacy_archive_md5": {
            name: hashlib.md5((archived / name).read_bytes()).hexdigest()
            for name in ("ablations.csv", "episodes.csv", "report.md")
        } if archived.exists() else None,
        "fixed_mode_definition": "see classical_dark_forest.py module docstring",
    }
    (OUT / "config.json").write_text(json.dumps(config, indent=2) + "\n",
                                     encoding="utf-8")

    def get(cond: str, mode: str) -> Dict[str, object]:
        return next(r for r in summary
                    if r["condition"] == cond and r["mode"] == mode)

    lines = [
        "# v4 Classical Dark Forest — paired legacy-vs-fixed (fresh seeds)",
        "",
        f"- Seeds {SEED_START}–{seed_cursor - 1}, disjoint block per condition; "
        f"same seed under both modes (paired). Core n={CORE_N}/cell, "
        f"ablations n={ABLATION_N}/condition. All pairs truly benevolent.",
        "- Legacy = archived illustrative-oracle model (FTL revelation, "
        "ground-truth exposure, hand-built suspicion). Fixed = leakage fix "
        "(see `classical_dark_forest.py` docstring for definition + "
        "remaining assumptions).",
        "- Strike-rate CIs are Wilson 95%; paired-diff CIs are normal-approx "
        "on per-seed diffs.",
        "",
        "## Ablations: strike rate legacy -> fixed",
        "",
        "| Ablation | Legacy [Wilson] | Fixed [Wilson] | Paired diff [95% CI] | Fixed peace | Legacy peace |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, _ in ABLATIONS:
        leg, fix, dif = get(name, "legacy"), get(name, "fixed"), get(name, "paired_diff")
        lines.append(
            f"| {name} | {leg['strike_rate']:.3f} [{leg['strike_wilson_lo']:.3f}, {leg['strike_wilson_hi']:.3f}] "
            f"| {fix['strike_rate']:.3f} [{fix['strike_wilson_lo']:.3f}, {fix['strike_wilson_hi']:.3f}] "
            f"| {dif['strike_rate']:+.3f} [{dif['strike_wilson_lo']:+.3f}, {dif['strike_wilson_hi']:+.3f}] "
            f"| {fix['peace_frac']:.3f} | {leg['peace_frac']:.3f} |")
    lines += ["", "## Core matrix: strike rate (legacy / fixed)", "",
              "| Delay | p_boom | k=(0,0) | k=(1,1) | k=(2,2) | k=(2,0) |",
              "|---:|---:|---:|---:|---:|---:|"]
    for d in (0, 2, 8, 20):
        for pb in (0.0, 0.02, 0.10):
            cells = []
            for ka, kb in ((0, 0), (1, 1), (2, 2), (2, 0)):
                name = f"core_d{d}_boom{pb}_k{ka}{kb}"
                cells.append(f"{get(name, 'legacy')['strike_rate']:.2f} / "
                             f"{get(name, 'fixed')['strike_rate']:.2f}")
            lines.append(f"| {d} | {pb:.2f} | " + " | ".join(cells) + " |")
    base_l, base_f = get("baseline_fixed_pie", "legacy"), get("baseline_fixed_pie", "fixed")
    zero_l, zero_f = get("zero_delay", "legacy"), get("zero_delay", "fixed")
    lines += [
        "", "## Headline contrast (baseline d=8 vs zero delay, k=(2,2))", "",
        f"- Legacy: {base_l['strike_rate']:.3f} at d=8 -> {zero_l['strike_rate']:.3f} at d=0.",
        f"- Fixed: {base_f['strike_rate']:.3f} at d=8 -> {zero_f['strike_rate']:.3f} at d=0; "
        f"peace_frac {base_f['peace_frac']:.3f} (d=8) vs {zero_f['peace_frac']:.3f} (d=0).",
        "",
        "See REPORT.md (repo root of this track) for interpretation, "
        "mechanism, and what remains assumed.",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(episodes)} episodes, {len(pairs)} pairs)")


if __name__ == "__main__":
    main()
