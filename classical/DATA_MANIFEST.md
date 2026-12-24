# Classical subtree — data manifest

This `classical/` subtree contains the book-faithful model
(`book_dark_forest.py`, design in `MODEL.md`, findings in `FINDINGS.md`),
its tests, figures, and for each run in `runs/01..15_*`: the run/analysis
code, `REPORT.md`, `config.json`, and summary/cell-level CSVs.

Episode-level and checkpoint bulk data (48.35 MiB in the working tree) is
**not** included here, to keep the repository small. It is regenerable by
re-running each run's script (seeds are recorded in each `config.json` /
`REPORT.md`); note that some `analyze.py` scripts read the episode files
and therefore need the run script re-run first. Excluded:

| Excluded | Files | Size |
|---|---:|---:|
| `runs/04_tech_resources/episodes.csv.gz` | 1 | 1.62 MiB |
| `runs/05_population/episodes.csv` | 1 | 4.55 MiB |
| `runs/06_heterogeneity/episodes.csv` | 1 | 6.63 MiB |
| `runs/07_edge_analytic/checkpoint.jsonl` | 1 | 0.06 MiB |
| `runs/10_headline_phase_sensitivity/episodes_*.csv.gz` | 4 | 6.43 MiB |
| `runs/12_population_tau/episodes.csv` | 1 | 12.13 MiB |
| `runs/12_population_tau/checkpoints/` + `checkpoints_fast/` | 262 | 13.69 MiB |
| `runs/13_verification_cliff/trace_episodes.csv` | 1 | 0.31 MiB |
| `runs/14_boom_mad_deception/episodes.csv.gz` | 1 | 2.24 MiB |
| `runs/15_communication_v2/checkpoint_cells.jsonl`, `checkpoint_trace.jsonl` | 2 | 0.53 MiB |

Archived provenance is left as recorded: `runs/08_sensitivity/config.json`
still names the shipped model's pre-publication working-tree path, and
`runs/04_tech_resources/run.log` still contains absolute working-tree
paths in a traceback. Current code resolves the shipped model at
`../classical_dark_forest.py` (repository root); see `run_shipped_null()`
in `book_dark_forest.py` (`$TDF_SHIPPED_MODEL` overrides).
