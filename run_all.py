"""One-command reproduction runner for all Temporal & Classical Dark Forest experiments."""

import subprocess
import sys

COMMANDS = [
    [sys.executable, "-m", "unittest", "-v", "test_resource_game_experiment.py"],
    [sys.executable, "-m", "unittest", "-v", "test_exp1_simulator.py"],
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
