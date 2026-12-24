# Changelog — Temporal Dark Forest

All notable changes to this repository. Dates are publication dates on
GitHub (`doku/temporal-dark-forest`).

## v4.0 — correction / retraction — 2026-12-23

**The v2/v3 headline is retracted.** The sign flip (faster search
helps at d=0, harms under short lag), critical delay `d*=1` / danger
zone, burst-compute "#1 mitigation" ranking, all v3 queue numbers,
the classical 97%→0% strike switch, and the unit-mixed simulation
aggregate were artefacts of (a) a belief-update bug — delayed
observations conditioned on `hist_self[send_round-1]` instead of
`hist_self[send_round-1-d]` in the main simulator and every cloned
simulator — and (b) an oracle/leakage classical model. Corrected
canonical headline (cooperative inits, fixed beliefs, delay-aware
planner, n=500 pairs/cell, seeds 550000–550499):
Δ = +0.0247 / +0.0213 / +0.0214 at d=0/1/2, interaction −0.0033
[−0.0112, +0.0047], ns (`runs/v4_headline/headline_table.md`).

- **Code:** `belief_context="fixed"|"legacy"` (default fixed) threaded
  through all cloned simulators; classical `mode="fixed"|"legacy"`
  (legacy = archived oracle, byte-identical reproduction); σ_plan
  (planning-cost noise) vs σ_exec (execution-cost noise) named
  distinctly; "burst compute" retired in favour of commit
  pacing/cooldown with period + evaluation budget. 83 unit tests,
  including legacy-pinning regression tests.
- **Evidence:** every queue/boundary/mitigation/network/classical arm
  rerun under fixed beliefs on fresh seeds into `runs/v4_*/` with
  `config.json` + pair-level `pair_deltas.csv` + `summary.json`;
  legacy `runs/` folders untouched, labelled retracted/historical.
  Per-experiment simulation accounting in `README.md` (units never
  summed across kinds; no aggregate total).
- **Documents:** paper v4 (scoped title, correction note §2), blog v4
  (single current post, correction-first), README rewritten
  correction-first with pillar table and canonical conditions box,
  `REPRODUCING.md` updated for v4 dirs / legacy flags,
  `CITATION.cff` title + version 4.0, `LICENSE` CC-BY clause names
  the v4 manuscript. v2/v3 papers moved to `docs/archive/` with
  SUPERSEDED banner files; blog v1/v2 (+HTML) and results archive
  bannered historical in place with the v4 correction.
- **Surviving scoped harms** (not a delay sign flip): adaptive
  memory-1 at d≥2, abundant-pie R≥2.0 under σ_exec, resource-pool
  burn, extreme perceived sucker penalty at d=0, extreme flip noise
  at d=0. Commit pacing helps at d=0, hurts slightly at d=2; oracle
  disclosure lowers absolute cooperation; network cascade 0/6;
  classical fixed-model strike rate 0.000 at the reference prior at
  both d=0 and d=8.

## Unreleased / audit fixes

Documentation-consistency fixes from the 2026-12-23 audit
(`02-claims-consistency.md` §5, "seven cheap numeric fixes" + document
roles). No experiment code, data, or paper text was changed in this pass;
headline-dependent edits are flagged below for integration after the
settling checks (belief-context fix, equal-compute / honest-burst controls,
one-simulator replication) report.

- **Blog v1** (`docs/TEMPORAL_DARK_FOREST_BLOG_POST.md`): added
  superseded/pre-queue banner; fixed the flagship conflation — "91.0% to
  0.2%" mixed `reveal_policy` at `d=2` (0.910) with `baseline` at `d=2`
  (0.002). Delay effect is `0.209 (d=0) -> 0.002 (d=2)`; `91% vs 0.2%` is
  the transparency contrast at fixed delay. Classical strike-rate CIs
  replaced with Wilson intervals from
  `runs/solidification_suite/classical_wilson_cis.csv` (e.g. baseline
  `[0.916, 0.990]`, zero-delay `[0.000, 0.037]`; previously
  normal-approximation intervals exceeding 1.0 / zero-width). Balanced-pie
  `d=2` relabelled raw `p=0.0245`, Holm `p_holm=0.0982` (borderline).
  Burst number now carries its game (plain Stag Hunt, 0.081).
- **README**: `d*=1, -0.119` now states `rho=16, n=120`/cell (Queue 1.3
  heatmap; `rho=20` is not in that grid) and is separated from the
  fresh-seed holdout (`rho=20`, `d in {0,2}` only, `n=500`/delay,
  `+0.0244` / `-0.0731`). Burst numbers always with game + baseline
  (balanced-pie `0.496 -> 0.804`; plain Stag Hunt `0.081`). Added canonical
  conditions box (`R=1.6, rho=20, 5x5 grid, h=0.08, epsilon=0.02,
  c_switch=0.35, T=240`, verified against code defaults), a simulation-count
  accounting section (units differ; no naive total), and a Python-version
  note (3.10+ required, 3.11 reported in papers, no 3.11-only features).
- **Results archive** (`docs/TEMPORAL_DARK_FOREST_RESULTS_ARCHIVE.md`):
  superseded/historical banner (2026-12-22, raw-p era); "significantly
  hurts" corrected to raw `p=0.0245` / Holm `0.0982` borderline; executive
  summary ranges fixed to match its own tables (reveal `0.764->0.919` is
  `d=0`; baseline `0.002-0.013` across `d>=2`).
- **Blog v2 images**: generated the three missing charts into
  `docs/blog_plots/` from archived CSVs (heatmap from Queue 1.3,
  transparency from Queue 3.1, fixes ranking from Queue 4), matching the
  filenames referenced by `TEMPORAL_DARK_FOREST_BLOG_POST_V2.md`. The HTML
  version embeds its images as base64 and needed no change.
- **LICENSE**: CC-BY-4.0 clause now names the v3 manuscript
  (`docs/temporal_dark_forest_paper_v3.pdf` / `.tex`) alongside v2.
- **Master queue / Q5 plan**: statuses updated to executed reality
  (executed grids recorded where they differed from plan: heatmap
  `rho in {1,2,4,8,16,25}`, matched-coverage Stage B `n=300` not 400,
  cooldown `k in {2,3,5,8}`, hysteresis up to `c=3.00`, Queue 5.1 done).
  Q5 cascade criterion accounting added: indirect `Delta < -0.05` met only
  by `triangle_3` at `d=1` (-0.061); `ring_5`/`complete_5` (-0.017) and
  `triangle_3` at `d=2` (-0.041) fail it; mitigation-win criterion met in
  all delayed cells.

### Flagged for integration (settling results may force text changes)

These claims depend on the `d=2` harm / burst-compute results under
re-check; they were deliberately **not** rewritten in this pass:

- `docs/temporal_dark_forest_paper_v3.tex` abstract: ">35,000 paired
  simulations" (unit-mixed; see README accounting), `d=1: -0.119` without
  `rho=16`, burst `0.496->0.804` framing, "speed alone never causes
  hostility". Paper rewrite is out of scope for the doc-fix pass.
- `README.md` Key Finding: holdout/heatmap deltas, lag-penalty boundary
  list, burst ranking — numbers will need updating if settling runs move
  `d=2` or re-rank mitigations; "same total compute" wording for
  `burst_compute` was already softened to "periodic-burst schedule"
  pending the compute-matching check.
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST_V2.md` (and `.html`): "exact same
  total thinking budget" burst claim, "~50% -> 80%", network spillover
  wording (criterion met only by `triangle_3` at `d=1`), `d=12` rebound
  stated without exploratory caveat. Blog charts in `docs/blog_plots/`
  will need regeneration if Queue 1.3/3.1/4 numbers change.
- `docs/TEMPORAL_DARK_FOREST_BLOG_POST.md` and results archive: historical,
  bannered; update only if integration decides to regenerate rather than
  keep as snapshots.
- Open packaging items from the audit, not addressed here: one-command v3
  runner (`run_all.py` is original-suite only, 10/15 tests), paper figure
  paths, related-work section, limitations depth in v3.

## v3.0 retitle + blog v2 — 2026-12-23

- Retitled to "Temporal Dark Forest: When AI Chooses to Cooperate"
  (README, CITATION.cff, paper v3 title).
- Added public-facing blog post v2 (Markdown + standalone HTML) and
  updated paper v3 PDF/TeX.

## v3.0 — 2026-12-23

- Queue experiments 1.1–5.1 executed and folded into paper v3: fast Markov
  engine, matched-coverage grids, delay x speed heatmap (`d*=1`),
  continuous policies, memory-1 strategies, belief stress test, partial
  transparency, channel noise, asymmetry, noisy planning, mitigation
  ranking (burst compute first), multi-agent cascades, Holm audit.
- 15/15 unit tests; CITATION.cff version 3.0.

## v2 — 2026-12-22

- Initial public release: paper v2 ("Asynchronous Cognition Under Delayed
  Communication" framing), classical Dark Forest baseline, PD / Stag Hunt /
  balanced-pie experiments, fresh-seed holdout, blog post v1, results
  archive. MIT (code) / CC-BY-4.0 (paper & data) licensing.
