"""One-command reproduction runner for the original (pre-v3) Temporal &
Classical Dark Forest experiments: all 15 unit tests, the pilot/baseline
experiments, and the robustness pipeline. Expect ~11-13 min on a modest
VM (robustness_pipeline alone ~3 min); this is not a quick smoke test.
For the v3 queue + solidification layer, see run_all_v3.py (~44 min on
the same VM). WARNING: overwrites archived outputs under runs/ in place.
"""

import subprocess
import sys

COMMANDS = [
    [sys.executable, "-m", "unittest", "-v", "test_resource_game_experiment.py"],
    [sys.executable, "-m", "unittest", "-v", "test_exp1_simulator.py"],
    [sys.executable, "-m", "unittest", "-v", "test_fast_markov_engine.py"],
    [sys.executable, "classical_dark_forest.py"],
    [sys.executable, "resource_game_experiment.py", "--out", "runs/resource_game_pilot", "--seeds", "2", "--horizon", "240"],
    [sys.executable, "exp1_simulator.py", "--out", "runs/exp1_pilot", "--seeds", "3", "--horizon", "240"],
    [sys.executable, "stag_hunt_experiment.py", "--out", "runs/stag_hunt_pilot", "--seeds", "3", "--horizon", "240"],
    [sys.executable, "stag_hunt_ablation_sweep.py"],
    [sys.executable, "fixed_pie_stag_hunt.py"],
    [sys.executable, "balanced_pie_phase_sweep.py"],
    [sys.executable, "robustness_pipeline.py"],
]

def main() -> None:
    for cmd in COMMANDS:
        print(f"\n>>> Running: {' '.join(cmd)}", flush=True)
        subprocess.run(cmd, check=True)
    print("\nAll tests, experiments, robustness checks, and figures completed.")

if __name__ == "__main__":
    main()
