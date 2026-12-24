"""One-command runner for the v3 (queue + solidification) layer.

Runs the 11 queue scripts, then solidification_suite.py, then
holm_audit.py (which aggregates the queue summary.json files), in
dependency order, printing per-step progress with elapsed vs. expected
runtime. Stops at the first failing step.

Expected runtimes below are from the 2026-12-23 reproducibility audit:
measured on a modest VM (1.5 shared CPUs, Python 3.12) and, in
parentheses, the ``elapsed_sec`` recorded in the archived summary.json
files on the author's machine (roughly 2x faster). queue2_1 exceeded
the audit's 600 s cap on the VM; its VM estimate (~930 s) extrapolates
the author's 466 s at the observed ~2x slowdown. Total v3 layer:
~44 min on the audit VM, ~21 min of queue time on the author's machine
(plus solidification). This is NOT a quick smoke test.

Dependency note: solidification_suite.py reads
``runs/classical_dark_forest/ablations.csv`` (produced by
classical_dark_forest.py, part of the original suite in run_all.py).
The archived copy is committed, so this works out of the box; on a
clean tree with runs/ deleted, run ``python3 run_all.py`` (or at
least ``python3 classical_dark_forest.py``) first. queue3_4 imports
solidification_suite as a module, which is why it is listed after the
other queue scripts but does not need solidification's outputs.

Usage:
    python3 run_all_v3.py             # run everything, in order
    python3 run_all_v3.py --list      # list steps + expected runtimes
    python3 run_all_v3.py --dry-run   # same as --list, runs nothing
    python3 run_all_v3.py --only queue2_2,solidification
    python3 run_all_v3.py --only queue2_2 --only holm_audit

Step names for --only are the short names shown by --list (the script
filename without .py also works). WARNING: like run_all.py, this
overwrites the archived outputs under runs/ in place.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import List, NamedTuple, Optional

ROOT = Path(__file__).resolve().parent
CLASSICAL_ABLATIONS = ROOT / "runs" / "classical_dark_forest" / "ablations.csv"


class Step(NamedTuple):
    name: str            # short name for --only
    script: str          # filename in repo root
    expected_vm_s: float     # audit VM seconds (queue2_1 extrapolated)
    expected_author_s: Optional[float]  # archived elapsed_sec, if any
    note: str = ""


STEPS: List[Step] = [
    Step("queue1_2", "queue1_2_matched_coverage.py", 200, 98.7),
    Step("queue1_3", "queue1_3_delay_speed_heatmap.py", 147, 76.3, "figures; needs matplotlib"),
    Step("queue2_1", "queue2_1_continuous_policies.py", 930, 466.4,
         "longest step; VM time extrapolated (audit capped at 600 s)"),
    Step("queue2_2", "queue2_2_memory1_strategies.py", 9, 5.4),
    Step("queue2_3", "queue2_3_belief_stress_test.py", 81, 42.2),
    Step("queue3_1", "queue3_1_partial_transparency.py", 92, 45.1, "figures; needs matplotlib"),
    Step("queue3_2", "queue3_2_channel_noise.py", 108, 55.8),
    Step("queue3_3", "queue3_3_asymmetry.py", 72, 37.3),
    Step("queue3_4", "queue3_4_noisy_planning_sweep.py", 545, 285.3,
         "imports solidification_suite as a module"),
    Step("queue4", "queue4_mitigations.py", 115, 55.7, "figures; needs matplotlib"),
    Step("queue5_1", "queue5_1_multiagent_ring.py", 176, 90.2),
    Step("solidification", "solidification_suite.py", 193, None,
         "reads runs/classical_dark_forest/ablations.csv (run_all.py output)"),
    Step("holm_audit", "holm_audit.py", 1, None,
         "aggregates queue summary.json files -> runs/v3_holm_audit/"),
]


def fmt_duration(seconds: float) -> str:
    if seconds < 90:
        return f"{seconds:.0f}s"
    return f"{seconds / 60:.1f} min"


def resolve_only(values: List[str]) -> List[Step]:
    wanted: List[str] = []
    for v in values:
        wanted.extend(part.strip() for part in v.split(",") if part.strip())
    by_key = {}
    for s in STEPS:
        by_key[s.name] = s
        by_key[s.script] = s
        by_key[s.script[:-3]] = s  # filename without .py
    selected, unknown = [], []
    for w in wanted:
        step = by_key.get(w)
        if step is None:
            unknown.append(w)
        elif step not in selected:
            selected.append(step)
    if unknown:
        valid = ", ".join(s.name for s in STEPS)
        raise SystemExit(f"Unknown step(s): {', '.join(unknown)}\nValid steps: {valid}")
    # Preserve canonical dependency order regardless of --only order.
    return [s for s in STEPS if s in selected]


def print_plan(steps: List[Step]) -> None:
    total_vm = sum(s.expected_vm_s for s in steps)
    print(f"v3 layer: {len(steps)} step(s), expected ~{fmt_duration(total_vm)} "
          f"on the audit VM (author's machine roughly 2x faster).")
    for i, s in enumerate(steps, 1):
        author = f", author {fmt_duration(s.expected_author_s)}" if s.expected_author_s else ""
        note = f"  [{s.note}]" if s.note else ""
        print(f"  {i:2d}. {s.name:15s} {s.script:40s} ~{fmt_duration(s.expected_vm_s)} VM{author}{note}")


def preflight(steps: List[Step]) -> None:
    if any(s.name == "solidification" for s in steps) and not CLASSICAL_ABLATIONS.exists():
        raise SystemExit(
            "ERROR: solidification_suite.py needs "
            "runs/classical_dark_forest/ablations.csv, which is missing.\n"
            "Run the original suite first:  python3 run_all.py\n"
            "(or just:  python3 classical_dark_forest.py)"
        )


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="list steps and expected runtimes, run nothing")
    ap.add_argument("--dry-run", action="store_true", help="alias for --list")
    ap.add_argument("--only", action="append", default=[], metavar="STEP[,STEP...]",
                    help="run only these steps (repeatable, comma-separated); "
                         "canonical order is preserved")
    args = ap.parse_args(argv)

    steps = resolve_only(args.only) if args.only else list(STEPS)
    print_plan(steps)
    if args.list or args.dry_run:
        return 0
    preflight(steps)

    total_expected = sum(s.expected_vm_s for s in steps)
    t_start = time.time()
    for i, step in enumerate(steps, 1):
        elapsed_total = time.time() - t_start
        print(f"\n>>> [{i}/{len(steps)}] {step.name} ({step.script}) "
              f"expected ~{fmt_duration(step.expected_vm_s)} VM; "
              f"{fmt_duration(elapsed_total)} elapsed, "
              f"~{fmt_duration(max(total_expected - elapsed_total, 0))} expected remaining",
              flush=True)
        t0 = time.time()
        # -u: unbuffered child output so progress is visible live.
        proc = subprocess.run([sys.executable, "-u", step.script], cwd=ROOT)
        dt = time.time() - t0
        if proc.returncode != 0:
            print(f"\nFAILED at step {i}/{len(steps)}: {step.name} ({step.script}) "
                  f"exited with code {proc.returncode} after {fmt_duration(dt)}. "
                  f"Stopping; later steps were not run. "
                  f"Fix the failure, then resume with e.g. "
                  f"--only {','.join(s.name for s in steps[i - 1:])}",
                  file=sys.stderr)
            return proc.returncode
        print(f"<<< [{i}/{len(steps)}] {step.name} done in {fmt_duration(dt)} "
              f"(expected ~{fmt_duration(step.expected_vm_s)} VM)", flush=True)

    print(f"\nAll {len(steps)} v3 step(s) completed in {fmt_duration(time.time() - t_start)} "
          f"(expected ~{fmt_duration(total_expected)} VM).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
