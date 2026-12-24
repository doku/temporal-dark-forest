"""Regenerate runs/v3_holm_audit/holm_audit_summary.csv.

This file was previously an orphan: archived with no generating script
and no documented family definitions. The definitions below were
reverse-engineered in the 2026-12-23 data audit (slice 4, section 2.7)
and reproduce the archived counts exactly:

- One family per queue experiment (Q2.3 and Q3.3 split into their two
  sub-sweeps, giving 11 families).
- Q1.3 excludes the rho=1 rows (48 cells -> m=40): at rho=1 sync and
  async are identical by construction, so those tests are degenerate.
- Q5.1 excludes the all_sync arm rows (27 cells -> m=18) and uses the
  ``p_net_vs_sync`` column (the other families use ``p_raw``); all_sync
  vs. itself has p=1 by construction.
- Q1.2 (matched coverage) and Q4 (mitigations) are not families: Q1.2
  already Holm-corrects its 6 holdout tests in its own output, and Q4
  archives no p-values.

For each family: m_tests, how many raw p < 0.05, and how many remain
< 0.05 after Holm-Bonferroni correction within the family. P-values are
read from the archived queue ``summary.json`` files (the same values
as the result CSVs), so this script is a pure aggregation step: it
runs in well under a second and needs no simulation.

Usage:
    python3 holm_audit.py           # rewrite the CSV in place
    python3 holm_audit.py --check   # compare against archived CSV, write nothing
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "runs" / "v3_holm_audit"
OUT_CSV = OUT_DIR / "holm_audit_summary.csv"


class Family(NamedTuple):
    label: str
    summary: str                 # runs/<folder>/summary.json
    key: str                     # list-of-rows key inside summary.json
    p_field: str = "p_raw"
    keep: Optional[Callable[[Dict[str, object]], bool]] = None


FAMILIES: List[Family] = [
    Family("Q1.3 d x rho heatmap (rho>1)", "queue_1_3_delay_speed_heatmap", "rows",
           keep=lambda r: float(r["ratio"]) > 1),
    Family("Q2.1 continuous eta", "queue_2_1_continuous_policies", "rows"),
    Family("Q2.2 adaptive mem1", "queue_2_2_memory1_strategies", "adaptive"),
    Family("Q2.3 symmetric hazard", "queue_2_3_belief_stress_test", "symmetric"),
    Family("Q2.3 asymmetric hazard", "queue_2_3_belief_stress_test", "asymmetric"),
    Family("Q3.1 partial transparency", "queue_3_1_partial_transparency", "rows"),
    Family("Q3.2 channel noise", "queue_3_2_channel_noise", "rows"),
    Family("Q3.3 asymmetric delay", "queue_3_3_asymmetry", "asym_delay"),
    Family("Q3.3 asymmetric stakes", "queue_3_3_asymmetry", "asym_stakes"),
    Family("Q3.4 noisy cost planning", "queue_3_4_noisy_planning_sweep", "rows"),
    Family("Q5.1 multi-agent cascades", "queue_5_1_multiagent_cascades", "rows",
           p_field="p_net_vs_sync", keep=lambda r: r["arm"] != "all_sync"),
]


def holm_bonferroni(pvals: List[float]) -> List[float]:
    """Holm step-down adjusted p-values, in the original order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * pvals[idx])
        running_max = max(running_max, val)
        adjusted[idx] = running_max
    return adjusted


def family_pvalues(fam: Family) -> List[float]:
    path = ROOT / "runs" / fam.summary / "summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data[fam.key]
    if fam.keep is not None:
        rows = [r for r in rows if fam.keep(r)]
    return [float(r[fam.p_field]) for r in rows]


def build_rows() -> List[Dict[str, object]]:
    rows = []
    for fam in FAMILIES:
        pvals = family_pvalues(fam)
        holm = holm_bonferroni(pvals)
        rows.append({
            "family": fam.label,
            "m_tests": len(pvals),
            "raw_lt_005": sum(1 for p in pvals if p < 0.05),
            "holm_lt_005": sum(1 for p in holm if p < 0.05),
        })
    return rows


def render_csv(rows: List[Dict[str, object]]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["family", "m_tests", "raw_lt_005", "holm_lt_005"],
                       lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="compare regenerated output to the archived CSV; write nothing")
    args = ap.parse_args(argv)

    text = render_csv(build_rows())
    if args.check:
        if not OUT_CSV.exists():
            print(f"MISSING: {OUT_CSV} does not exist; run without --check to create it.")
            return 1
        archived = OUT_CSV.read_text(encoding="utf-8")
        if archived == text:
            print(f"OK: regenerated output is byte-identical to {OUT_CSV.relative_to(ROOT)}")
            return 0
        print(f"DIFF: regenerated output differs from {OUT_CSV.relative_to(ROOT)}")
        arch = {r["family"]: r for r in csv.DictReader(io.StringIO(archived))}
        for r in csv.DictReader(io.StringIO(text)):
            a = arch.get(r["family"])
            if a != r:
                print(f"  {r['family']}: archived={a} regenerated={r}")
        for label in arch:
            if label not in text:
                print(f"  {label}: in archive only: {arch[label]}")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_CSV.write_text(text, encoding="utf-8")
    print(text, end="")
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    # Provenance record per the archiving convention (REPRODUCING.md).
    try:
        import archive_utils
        archive_utils.write_config(
            OUT_DIR,
            script="holm_audit.py",
            params={"alpha": 0.05, "correction": "holm-bonferroni within family",
                    "families": [f.label for f in FAMILIES]},
            seed_ranges={},
            inputs=[f"runs/{f.summary}/summary.json" for f in FAMILIES],
            outputs=["holm_audit_summary.csv", "config.json"],
        )
    except ImportError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
