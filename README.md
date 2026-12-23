# Temporal Dark Forest: When AI Chooses to Cooperate (`v3.0`)

Reproducible simulation code, raw CSV outputs, vector figures, unit tests, and the plain-language research paper ([`docs/temporal_dark_forest_paper_v3.pdf`](docs/temporal_dark_forest_paper_v3.pdf)) investigating when **thinking faster than a counterpart** helps vs. hurts cooperation under delayed communication.

## Key Finding in Plain English

Speed alone never causes conflict — acting on **stale information** does.

- On balanced-pie Stag Hunt (`R=1.6`), extra thinking **helps** at instant feedback (`d=0`: `+0.0244`, `p_holm < 0.0001`, `n=500` unseen seed pairs) and **hurts** under `1–6` rounds of lag (`d*=1`: `-0.119`, `d=2`: `-0.0731`, `p_holm < 0.0001`).
- The lag penalty disappears on finer grids (`7x7`, `9x9`), small continuous steps (`eta <= 0.30`), noisy cost planning (`sigma >= 0.10`), fast-forgetting beliefs (`h >= 0.20`), and `25%` periodic disclosure.
- **`burst_compute`** (same total compute in periodic bursts) wins every mitigation metric in both two-agent (`0.496 -> 0.804` cooperation at `d=2`) and `3`/`5`-node networks.

## Quick Start

The simulations use **Python 3.10+** and the standard library. `matplotlib` is only needed to regenerate figures.

Verify all 15 unit tests:

```bash
python3 -m unittest test_resource_game_experiment.py test_exp1_simulator.py test_fast_markov_engine.py
```

Install the optional plotting dependency and reproduce the original experiment suite:

```bash
python3 -m pip install -r requirements.txt
python3 run_all.py
```

> **Note:** `run_all.py` reruns the original experiments and writes into `runs/`, replacing archived outputs and figures in a local checkout. The v3 queue scripts below each write to their own `runs/queue_*/` folder. Copy or commit anything you want to preserve before rerunning.

## Key Scripts & Run Folders

### v3 queue experiments

- `fast_markov_engine.py` — precomputed exact 4x4 Markov lookup engine (Queue 1.1)
- `queue1_2_matched_coverage.py` → `runs/queue_1_2_matched_coverage/`
- `queue1_3_delay_speed_heatmap.py` → `runs/queue_1_3_delay_speed_heatmap/`
- `queue2_1_continuous_policies.py` → `runs/queue_2_1_continuous_policies/`
- `queue2_2_memory1_strategies.py` → `runs/queue_2_2_memory1_strategies/`
- `queue2_3_belief_stress_test.py` → `runs/queue_2_3_belief_stress_test/`
- `queue3_1_partial_transparency.py` → `runs/queue_3_1_partial_transparency/`
- `queue3_2_channel_noise.py` → `runs/queue_3_2_channel_noise/`
- `queue3_3_asymmetry.py` → `runs/queue_3_3_asymmetry/`
- `queue3_4_noisy_planning_sweep.py` → `runs/queue_3_4_noisy_planning_sweep/`
- `queue4_mitigations.py` → `runs/queue_4_mitigations/`
- `queue5_1_multiagent_ring.py` → `runs/queue_5_1_multiagent_cascades/`
- `solidification_suite.py` → `runs/solidification_suite/`
- `docs/Q5_EXPERIMENT_PLAN.md` — deferred low-cost LLM-agent pilot protocol (Queue 5.2)
- `docs/TEMPORAL_DARK_FOREST_MASTER_QUEUE.md` — master experiment queue

### Original experiments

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

- `docs/temporal_dark_forest_paper_v3.pdf` / `.tex` — Current (v3) research paper and LaTeX source
- `docs/temporal_dark_forest_paper_v2.pdf` / `.tex` — Previous (v2) paper and LaTeX source
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST_V2.md` / `.html` — Current public-facing blog post (Markdown and standalone HTML)
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST.md` — Earlier detailed blog post
- `docs/TEMPORAL_DARK_FOREST_RESULTS_ARCHIVE.md` — Verified numerical archive
- `docs/TEMPORAL_DARK_FOREST_THEORY_HANDOFF.md` — Theory-first experimental reconstruction guide
- `runs/` — Pre-computed CSVs, JSON summaries, Markdown reports, a sample JSONL trace, and vector PDF/PNG figures
- `CITATION.cff` — Citation metadata

## License

MIT for code; CC-BY-4.0 for paper, figures, and CSV datasets (see [`LICENSE`](LICENSE)).
