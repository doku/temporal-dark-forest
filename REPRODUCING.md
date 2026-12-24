# Reproducing Temporal Dark Forest (v4)

Everything under `runs/` can be regenerated from this repository
alone. Simulation code is **pure Python 3.10+ standard library**
(v4 runs recorded under Python 3.12.3 in each `config.json`);
matplotlib (`requirements.txt`) is needed only for figures. No
network access, no hidden data; every random draw is seeded.

> **Warning:** reruns overwrite archived outputs under `runs/` in
> place. Work in a copy (or a clean checkout you can diff against)
> if you want to verify a recreation against the archive. Never
> point a legacy-mode run at an archived legacy folder.

## Fixed vs legacy — the one distinction that matters

v4 corrected a belief-update bug: under delay, the likelihood of a
delayed observation must be conditioned on
`hist_self[send_round-1-d]` (**fixed**, the default everywhere in
v4), not `hist_self[send_round-1]` (**legacy**, the retracted
v2/v3 behaviour, retained only so the historical results stay
reproducible and regression tests can pin them).

- Scripts with `--belief-context {fixed,legacy}` default to
  `fixed` and to their `runs/v4_*` output folder. Legacy
  reproduction must pass an explicit scratch `--out-dir`, e.g.
  `python3 queue4_mitigations.py --belief-context legacy --out-dir /tmp/legacy_q4`.
  Some runners refuse to write fixed-belief results into legacy
  folders (and vice versa); that refusal is intentional.
- Queue 3.1/3.2/3.3 v4 evidence was produced by
  `v4_queue3_rerun.py`, which runs **both** belief arms on the same
  seeds (legacy arm = replication of the retracted pattern, labelled
  as such in the outputs). It takes no `--help` flag; running it
  reruns the experiment.
- Classical model: `classical_dark_forest.py --mode {legacy,fixed}`
  defaults to **`legacy`** (the archived oracle model, preserved
  byte-for-byte; do not cite as emergence). The v4 classical
  evidence is the paired fixed-vs-legacy run:
  `python3 v4_classical.py` → `runs/v4_classical/`. It also takes
  no `--help` flag; running it reruns the experiment.
- `run_v4_t5.py [queue5|robustness|solidification|resource|all]`
  and the headline runner likewise run on invocation (no `--help`).

## Quick start

```bash
python3 -m unittest discover -p 'test_*.py'   # 83 tests, ~1 min
```

Canonical headline + planner ablation (equivalence gate first;
writes `runs/v4_headline/` and `runs/v4_planner_ablation/`):

```bash
python3 runs/v4_planner_ablation/run_v4_planner_ablation.py --check-only
python3 runs/v4_planner_ablation/run_v4_planner_ablation.py
```

## v4 entry points → output folders

All default to fixed beliefs (except the both-arms / paired runners
noted) and fresh v4 seed blocks; parameters and seeds are recorded
in each output folder's `config.json`.

| Command | Output | Notes |
|---|---|---|
| `python3 runs/v4_planner_ablation/run_v4_planner_ablation.py` | `runs/v4_headline/`, `runs/v4_planner_ablation/` | Canonical Δ; `--check-only` = exact-equivalence gate only |
| `python3 queue1_3_delay_speed_heatmap.py` | `runs/v4_queue1_3/` | `--belief-context`, `--out-dir`, `--n-pairs`, `--seed-start`, `--workers` |
| `python3 queue1_2_matched_coverage.py` | `runs/v4_queue1_2/` | `--belief-context`, `--out-dir` |
| `python3 balanced_pie_phase_sweep.py` | `runs/v4_balanced_pie/` | `--belief-context`, `--out-dir`, `--seeds`, `--seed-start`, `--workers` |
| `python3 queue2_1_continuous_policies.py` | `runs/v4_queue2_1/` | `--workers` |
| `python3 queue2_2_memory1_strategies.py` | `runs/v4_queue2_2/` | memory-1 context fix |
| `python3 queue2_3_belief_stress_test.py` | `runs/v4_queue2_3/` | hazard / forgetting |
| `python3 queue3_4_noisy_planning_sweep.py` | `runs/v4_queue3_4/` | σ_plan; `--workers` |
| `python3 v4_queue3_rerun.py` | `runs/v4_queue3_1/`, `runs/v4_queue3_2/`, `runs/v4_queue3_3/` | both belief arms, n=500/cell |
| `python3 v4_queue4_compute.py` | `runs/v4_queue4_mitigations/`, `runs/v4_equal_compute_fixed/` | one union run; `--seed0`, `--n-pairs`, `--workers`, `--from-episodes` rebuilds summaries |
| `python3 run_v4_t5.py all` | `runs/v4_queue5_1/`, `runs/v4_robustness/`, `runs/v4_solidification/`, `runs/v4_resource/` | or one suite name as argument |
| `python3 v4_classical.py` | `runs/v4_classical/` | paired fixed vs legacy |
| `python3 queue4_mitigations.py` / `python3 settling_b_equal_compute.py` | v4 folders by default | `--belief-context legacy --out-dir <scratch>` for retracted-behaviour reproduction |

Runtimes vary several-fold with CPU contention (the v4 tracks were
run in parallel on a shared VM); per-run `run.log` / `summary.json`
elapsed fields record what each archived run took and are not
intrinsic costs. The planner-ablation runner builds an exact payoff
table first (equivalence-checked, max |diff| = 0.0) — do not bypass
the `--check-only` gate when modifying it.

## Verifying without rerunning

Each `runs/v4_*/` folder contains `config.json` (script, params,
seed ranges, belief context, Python version), `pair_deltas.csv`
(one row per paired comparison at full precision; classical:
`pair_diffs.csv`), and `summary.json`. Every archived mean/CI/p in
the v4 paper, README, and blog recomputes from those pair rows;
conditions travel with the number via `config.json` (see
`docs/v4_claim_source_table.md`). Worked example in `README.md`
("How to verify a number").

Determinism caveats (unchanged from the v3 audit): `elapsed_sec` /
timestamps in `summary.json` / `config.json` differ by construction;
figure binaries differ across matplotlib versions; last-digit float
noise (~1e-15) can flip a 4-decimal rounded cell by 1e-4 across
Python/platform builds. Within one machine/Python build, reruns
should be byte-identical except for elapsed/timestamp fields and
figure binaries.

## Legacy reproduction (retracted / historical)

`run_all.py` (original suite) and `run_all_v3.py` (v3 queue layer)
regenerate the **legacy** archive under its original `runs/`
folders, overwriting it in place. They exist for provenance and
audit, not as current evidence: their delayed-feedback numbers
embody the belief bug, and the classical output is the oracle model.
Run them only in a disposable copy. `python3 holm_audit.py --check`
verifies the archived v3 Holm CSV without writing. Order
dependencies from the v3 audit still apply (solidification reads
`runs/classical_dark_forest/ablations.csv`; robustness reads
balanced-pie/classical/stag outputs; Holm audit runs last).

## Building the paper

Current manuscript: `docs/temporal_dark_forest_paper_v4.tex`
(standard `article` + geometry/amsmath/amssymb/booktabs/hyperref/
xcolor; references inline; compile from `docs/`). Superseded v2/v3
sources are in `docs/archive/` with SUPERSEDED banners — building
them reproduces historical documents whose headline is retracted.
No TeX toolchain was present on the authoring VM (checked
2026-12-23), so compilation must be verified on a TeX-capable
machine and the toolchain recorded in the file header.
