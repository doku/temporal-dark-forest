# Temporal Dark Forest: Spatial vs. Asynchronous-Cognition Experiments

Reproducible pure-Python implementation of the **Classical (*Three-Body Problem*) Dark Forest baseline** and the **Temporal Dark Forest** repeated-game experiments, ablations, robustness checks, and paper.

The project asks whether asynchronous cognition — agents updating beliefs and policies at different rates, under communication delay — can destabilize cooperation in the same way spatial separation and suspicion destabilize contact in the classical Dark Forest setting.

## Quick Start

The simulations use **Python 3.10+** and the standard library. `matplotlib` is only needed to regenerate the robustness figures.

Run the tests:

```bash
python3 -m unittest -v test_resource_game_experiment.py
python3 -m unittest -v test_exp1_simulator.py
```

Install the optional plotting dependency and reproduce the archived experiment suite:

```bash
python3 -m pip install -r requirements.txt
python3 run_all.py
```

> **Note:** `run_all.py` reruns the experiments and writes into `runs/`, replacing the archived outputs and figures in a local checkout. Copy or commit anything you want to preserve before rerunning it.

## Key Results Summary

- **Classical baseline (`classical_dark_forest.py`, 3,300 encounters):** Strictly benevolent pairs still strike **97.0%** of the time at `d=8, k=(2,2)`, vs. **0.0%** at `d=0` or `p_hostile=0`.
- **Shared-pool resource pilot (`resource_game_experiment.py`, 288 episodes):** Documents the exhaustion trap (89.5%–98.4% no-op rounds).
- **Prisoner's Dilemma (`exp1_simulator.py`, 792 episodes):** `reveal_policy` increases mutual defection (0.831 → 0.931), showing finite-horizon dominance rather than uncertainty alone.
- **Stag Hunt ablations (`stag_hunt_ablation_sweep.py`, 1,440 episodes):** `reveal_policy` achieves **91.0%** mutual cooperation at `ρ=20, d=2`; opaque `baseline` collapses to **0.2%**; `burst_compute` recovers **8.1%**.
- **Fixed-pie knife-edge sweep (`balanced_pie_phase_sweep.py`, 6,000 main episodes, n=200 pairs/cell):** In `1.5 ≤ R < 2.0`, async cognition (`ρ=20`) **helps** at `d=0` (`Δ=+0.0167, p_holm=0.0081`) and **hurts** at `d=2` (`Δ=-0.0588, bootstrap 95% CI [-0.1101, -0.0086], p_raw=0.0245, p_holm=0.0982`).
- **Robustness suite (`robustness_pipeline.py`):** **15/15** parameter-sensitivity settings preserve the sign flip across lookahead, discount, switching cost, hazard, and tremble.

## Experiments

| Script | Purpose |
| --- | --- |
| `classical_dark_forest.py` | Classical spatial Dark Forest baseline |
| `resource_game_experiment.py` | Asynchronous strategy evolution under shared-resource constraints |
| `exp1_simulator.py` | Temporal Dark Forest Prisoner's Dilemma simulator and ablations |
| `stag_hunt_experiment.py` | Stag Hunt coordination experiment |
| `stag_hunt_ablation_sweep.py` | Stag Hunt ablation sweep across speed ratios and delays |
| `fixed_pie_stag_hunt.py` | Stag Hunt with a fixed-pie, rivalrous resource claim |
| `balanced_pie_phase_sweep.py` | High-powered phase-boundary sweep around the balanced-pie regime |
| `robustness_pipeline.py` | Sensitivity checks, statistical audit, and publication figures |
| `run_all.py` | One-command test and experiment reproduction runner |

## Repository Layout

- `docs/temporal_dark_forest_paper_v2.pdf` — Compiled 6-page research paper with embedded vector figures
- `docs/temporal_dark_forest_paper_v2.tex` — LaTeX source for the paper
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST.md` — Detailed public-facing blog post
- `docs/TEMPORAL_DARK_FOREST_RESULTS_ARCHIVE.md` — Verified numerical archive
- `docs/TEMPORAL_DARK_FOREST_THEORY_HANDOFF.md` — Theory-first experimental reconstruction guide
- `runs/` — Pre-computed CSVs, Markdown reports, a sample JSONL trace, and vector PDF/PNG figures
- `test_exp1_simulator.py` — Unit tests for the Prisoner's Dilemma simulator
- `test_resource_game_experiment.py` — Unit tests for the shared-resource experiment

## Documentation

Start with the [blog post](docs/TEMPORAL_DARK_FOREST_BLOG_POST.md) for the narrative version, the [results archive](docs/TEMPORAL_DARK_FOREST_RESULTS_ARCHIVE.md) for the verified numbers, or the [theory handoff](docs/TEMPORAL_DARK_FOREST_THEORY_HANDOFF.md) for the full reconstruction guide.

## License

No license has been selected for this repository yet.
