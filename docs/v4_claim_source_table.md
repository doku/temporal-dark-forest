# v4 Claim → Source Table (filled, Phase 2C, 2026-12-23)

Purpose: every quantitative claim in the v4 paper, README, and blog must
have exactly one row here, traceable to archived pair-level data. This is
the structural fix for the audit's core findings (spliced conditions,
four baselines for one condition, raw-p "significance", aggregate-only
runs, unit-mixed totals). **A claim with no row does not ship. A row
whose source is a v2/v3 document does not ship.**

Classical rows C1–C12 added 2026-12-24 (book-faithful variant;
sources under `classical/runs/…` as they will appear in the final
tree; conditions = book preset unless stated: cheap-talk signals,
silence_lr=1.05, L=200, unverified bonus 0, τ=0.1, k=2, delay 8,
lethality 0.95, retaliation certainty 0.1, boom anticipation α=1,
both truly benevolent). Filled 2026-12-23 from Track T1–T7 reports in `tdf-work2/T*/REPORT.md`
and the integrated `runs/v4_*/` folders. Locations below are the
*intended* v4 locations (paper § / README § / blog § per
`v4_readme_blog_outlines.md`); prose must be written from these rows,
not the reverse. Simulation counts are in
[`v4_counts_accounting.md`](v4_counts_accounting.md) (row S8).

## Rules

1. **One claim, one row, one source.** If a number appears in paper +
   README + blog, it is still one row; list all locations in the row.
   If the same sentence needs two conditions (e.g. holdout ρ=20 and
   heatmap ρ=16), that is two claims — never splice them into one.
2. **Source = data, not prose.** Source cell = run folder + file +
   column/field (e.g. `runs/<arm>/pair_deltas.csv:diff`), plus
   `config.json` in the same folder. "Paper v3 §5" is not a source.
3. **Conditions travel with the number.** Game, R, ρ, d, grid, h, ε,
   c_switch, T, belief context (`fixed`/`legacy`), planner
   (zero-delay/delay-aware), initialisation population + p_init,
   evaluation budget per agent. "Canonical" is allowed only if it means
   the canonical-conditions box below exactly; every deviation is
   spelled out in the row.
4. **Belief context is mandatory.** `legacy` rows may exist only in the
   correction note / historical appendix, labelled retracted. No
   headline, README, or blog claim may rest on a legacy row.
5. **Uncertainty as computed.** CI method named (seed-clustered
   bootstrap / Wilson / paired t), n stated as pairs *and* effective
   n where clustered, p raw and p adjusted both shown, family named.
   The word "significant" requires the adjusted value in the declared
   family; otherwise write "exploratory".
6. **Units never summed across kinds.** Encounters, episodes, pairs,
   and cell-pair counts are separate columns in the accounting table;
   no ">N paired simulations" aggregate.
7. **Status lifecycle.** `placeholder` → `filled-unverified` →
   `verified` (second person/script recomputed the number from the
   source file) → `shipped`. Only `verified` rows may enter final
   prose. Retracted v2/v3 claims stay in §C forever, marked retracted.
8. **Rounding.** Prose rounding must be reproducible from the row's
   full-precision value; store full precision in the row.

## Canonical conditions (the only meaning of "canonical" below)

Balanced-pie Stag Hunt, pie R=1.6, action costs C=0.5/D=1.0, base
payoffs CC=(4,4), CD=(0,3), DC=(3,0), DD=(2,2) before pie squeeze;
ρ=20 (sync 1 candidate eval/agent/round; async fast 20, slow 1,
capped at policy-space size); 5×5 policy grid (p_C,p_D)∈{0,.25,.5,.75,1}²,
p_init=0.5, uniform prior over 25; hazard h=0.08; tremble ε=0.02;
c_switch=0.35; horizon T=240; planner lookahead 12, discount 0.95;
action sent at round t delivered start of t+1+d; belief context
`fixed` = likelihood conditioned on `hist_self[send_round-1-d]`;
planner **delay-aware** (exact lagged-reaction rollout) for H1–H3,
**zero-delay** everywhere else unless the row says otherwise (all
queue reruns kept the zero-delay planner); cooperative init population
(TFT/TFT, ALL_C/TFT, GENEROUS/TFT, CAUTIOUS/CAUTIOUS) for H1–H3.
Δ always = async − sync mutual-cooperation (MC) rate, paired by seed/
pair unit, unless the row names another contrast. Several queue
experiments use the fast engine with p_init=1.0 grid inits or symmetric
diagonal inits — those deviations are in their rows; absolute MC
levels are not comparable across designs, only within-design Δs are.

**Verification (2026-12-23, Phase 2C script, §D):** every cell mean
below was recomputed from `pair_deltas.csv`/`episodes.csv` rows and
matched the archived aggregate/summary value. Aggregate CSVs in
queue1/queue2/classical-peace store 4–5 decimals, so recomputed means
differ from the stored aggregate by at most 5×10⁻⁵ (rounding, not
disagreement); values below are the recomputed/full-precision ones
where available. CIs and p-values are as archived in `summary.json`/
aggregate CSVs (bootstrap CIs were not re-run); `verified` therefore
means *point estimate + n + conditions recomputed from pair rows*,
CI/p transcribed from the named source field. Rows marked
`filled-unverified` have no archived pair rows and must not ship
until archived (see §D notes).

## A. Headline family (declared, m=3)

Declared before results were read (T6): cooperative inits, fixed
beliefs, delay-aware planner; family {Δ(0), Δ(2), interaction};
Δ(1) descriptive, outside the family. CIs seed-clustered percentile
bootstrap B=10000 (500 seed clusters); p seed-clustered sign-flip
B=20000 (Monte Carlo floor 5×10⁻⁵).

| ID | Claim (intended locations) | Value | CI / p (method, family) | Conditions | n pairs / eff. n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| H1 | "At zero delay, faster search raises MC by Δ(0)=+0.025 (sync 0.911 → async 0.936)" — paper abstract/§Results, README Key Finding, blog §5 | +0.024650 | [+0.01790, +0.03149] clustered bootstrap; p_raw=5.0×10⁻⁵ (MC floor), p_Holm=0.00015, m=3 | canonical, d=0 | 500 / 500 clusters / 550000–550499 | `runs/v4_headline/pair_deltas.csv:diff` (arm=fixed_delayaware_cooperative) + `summary.json:delta_by_delay` | fixed / delay-aware (=zero-delay at d=0, exact) | verified |
| H2 | "At d=2, faster search still raises MC by Δ(2)=+0.021 (sync 0.908 → async 0.929); there is no d=2 harm" — paper abstract/§Results, README Key Finding + Correction, blog §1/§5 | +0.021350 | [+0.01691, +0.02605]; p_raw=5.0×10⁻⁵ (floor), p_Holm=0.00015, m=3 | canonical, d=2 | 500 / 500 / 550000–550499 | `runs/v4_headline/pair_deltas.csv:diff` + `summary.json:delta_by_delay` | fixed / delay-aware | verified |
| H3 | "The interaction Δ(2)−Δ(0)=−0.003 [CI] is not distinguishable from zero: the benefit is flat across delay, neither growing nor flipping" — paper abstract/§Results, README Key Finding, blog §5 | −0.003300 | [−0.01120, +0.00471] clustered bootstrap; p_raw=p_Holm=0.414, m=3 | canonical, d∈{0,2}, paired by pair i | 500 pairs of Δs / 500 clusters / 550000–550499 | `runs/v4_headline/pair_deltas.csv:diff` (per-seed Δ(2)−Δ(0) recomputed) + `summary.json:interaction_d2_minus_d0` | fixed / delay-aware | verified |
| H1b | Descriptive Δ(1)=+0.021 (sync 0.915 → async 0.937), outside headline family — paper §Results table only | +0.021342 | [+0.01641, +0.02648]; p_raw=5.0×10⁻⁵, unadjusted (descriptive) | canonical, d=1 | 500 / 500 / 550000–550499 | `runs/v4_headline/pair_deltas.csv:diff` | fixed / delay-aware | verified |

## B. Supporting / exploratory claims

### B1. Planner ablation and belief mechanism (T6)

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S1a | Zero-delay-planner comparator: Δ=+0.025/+0.023/+0.032 at d=0/1/2, interaction +0.0074 — paper §Results (quote H1–H3 *or* this, never a splice) | +0.024650 / +0.022775 / +0.032067; interaction +0.007417 | Δ(2) [+0.02616,+0.03804]; interaction [−0.00080,+0.01560], p=0.075 unadjusted | canonical except zero-delay planner, cooperative | 500/cell / 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv:diff` + `runs/v4_headline/summary.json:comparator_*` | fixed / zero-delay | verified |
| S1b | Delay-aware planning shrinks the d=2 benefit by ~⅓, does not change its sign: paired aware−zero = −0.0107 at d=2, −0.0014 at d=1, exactly 0 at d=0 — paper §Results, blog §5 | −0.010717 (d=2); −0.001433 (d=1); 0 exact (d=0, all 500 pairs) | d=2 [−0.01668,−0.00458], p=0.0006 unadjusted; d=1 [−0.00709,+0.00413], p=0.63 | canonical, cooperative, paired planner contrast | 500/cell / 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv:diff` + `summary.json:paired_contrasts` | fixed / both | verified |
| S1c | Symmetric-population robustness: delay-aware Δ=+0.0295/+0.0223/+0.0291 (d=0/1/2), interaction −0.0005 ns; zero-delay Δ(2)=+0.0380 — paper §Results/supplement | +0.029533 / +0.022317 / +0.029083; interaction −0.000450 | interaction [−0.00896,+0.00808], p=0.919 unadjusted | canonical except symmetric inits (ALL_C/ALL_D/TFT/GENEROUS/CAUTIOUS vs self) | 500/cell / 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv:diff` | fixed / delay-aware (+zero-delay comparator) | verified |
| S1d | Mechanism exhibit: under legacy beliefs the delay-aware planner makes d=2 harm *worse*, Δ −0.079 (zero-delay) → −0.144 (delay-aware) cooperative; planner×belief interaction +0.054 — paper §2/§Mechanism, blog §4. Legacy numbers labelled retracted-model diagnostics, never findings | legacy Δ(2)=−0.078833 zero / −0.143642 aware; contrast −0.064808; interaction +0.054092 (symmetric: −0.069167 → −0.131775; interaction +0.053725) | contrast [−0.10555,−0.02241], p=0.0033; interaction [+0.01182,+0.09541], unadjusted | canonical conditions except belief/planner arms, d=2 only for legacy | 500/cell / 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv:diff` + `summary.json:paired_contrasts` | legacy vs fixed / both | verified |
| S1e | Belief-fix effect at d=2 (paired, same seeds): fixed−legacy Δ = +0.111 (zero-delay planner) / +0.165 (delay-aware), cooperative — paper §2/§Mechanism, blog §4 | +0.110900 / +0.164992 (symmetric +0.107133 / +0.160858) | [+0.08031,+0.14159] / [+0.13173,+0.19871] clustered bootstrap, unadjusted | canonical except arms, d=2 | 500/cell / 550000–550499 | `runs/v4_planner_ablation/pair_deltas.csv:diff` | fixed vs legacy / both | verified |

### B2. Equal compute, commit pacing, mitigations (T4; zero-delay planner)

Design for S2 rows: balanced pie R=1.6, T=240, symmetric queue4 inits,
26 arms × d∈{0,1,2} × n=500, seeds 530000–530499, same 500 pairs in
every arm/delay. CIs paired cluster-mean t (df=499); Holm families
declared pre-run: `queue4_d2_vs_async` m=15, `queue4_d0_vs_async`
m=15, `equal_compute` m=16, `commit_pacing` m=20 (d∈{0,2}); **d=1
exploratory/unadjusted**. Candidate-eval budgets per episode are part
of every pacing claim (async20 = 4800 fast / 240 slow).

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S2a | Search-intensity confound stated with every Δ: async20 vs sync at d=0/1/2 in this population — paper §Methods/§Results, README canonical box, blog §3/§5 | +0.02509 / +0.03248* / +0.03558 (*d=1 exploratory); interaction Δ(2)−Δ(0)=+0.0105 | d=2 [+0.02975,+0.04142]; interaction [+0.0024,+0.0187], sign-flip p=0.014 | R=1.6, ρ=20 vs 1 (≈20× fast-agent evals, 4800 vs 240), symmetric inits | 500/cell / 530000–530499 | `runs/v4_equal_compute_fixed/pair_deltas.csv:diff` + `contrasts.csv` (family=equal_compute) | fixed / zero-delay | verified |
| S2b | Equal compute: reallocating search to the slow agent beats asymmetry — both10−async20 = +0.019/+0.011 at d=0/2 (total evals 4800 ≈ async 5040); both20−async20 = +0.018/+0.014 (~1.9× total evals, labelled) — paper §Results, README §5, blog §5 | both10: +0.01873 / +0.01138; both20: +0.01824 / +0.01381 | d=2 both10 [+0.00928,+0.01348], both20 [+0.01174,+0.01588]; Holm p<10⁻⁸, m=16 | as S2a; evals both10 2400+2400, both20 4800+4800 | 500/cell / 530000–530499 | `runs/v4_equal_compute_fixed/episodes.csv:mc` + `contrasts.csv` | fixed / zero-delay | verified |
| S2c | Staggered commit is the best arm tested at every delay: MC 0.954/0.957*/0.953 (d=0/1/2); staggered−both20 = +0.0040 at d=2 — paper §Results, blog §6 | +0.00399 (d=2); +0.00420 (d=0); +0.00312* (d=1) | d=2 [+0.00346,+0.00453], Holm sig. m=16; d=0 [−0.00052,+0.00892], p_Holm=0.081 | as S2a; 4800+4800 evals, 1-round commit lag for one agent | 500/cell / 530000–530499 | `runs/v4_equal_compute_fixed/episodes.csv:mc` + `contrasts.csv` | fixed / zero-delay | verified |
| S2d | Commit pacing flips sign with delay (period-20, eval-matched): honest burst q20 − async20 = +0.018 (d=0), +0.003* (d=1), −0.005 (d=2); pure cooldown q20 = +0.017 / +0.002* / −0.006 — paper §Results, README §5, blog §6. Must carry period + budget (4800 fast evals, same as async20) | burst: +0.01771 / +0.00261* / −0.00524; cooldown: +0.01678 / +0.00232* / −0.00605 | d=0 Holm sig.; d=2 burst [−0.00910,−0.00138] p_Holm=0.075, cooldown [−0.00976,−0.00234] p_Holm=0.022, m=20 | as S2a; q20 = search concentrated/frozen in 20-round periods | 500/cell / 530000–530499 | `runs/v4_equal_compute_fixed/pair_deltas.csv:diff_vs_async20` + `contrasts.csv` (family=commit_pacing) | fixed / zero-delay | verified |
| S2e | Search concentration adds nothing: honest burst − pure cooldown = +0.0009 (d=0), +0.0008 (d=2), both ns; legacy burst (240 fast evals, 1/20 of honest) ties both at every delay — paper §Results/§2, blog §6 | +0.00092 / +0.00081; legacy burst MC 0.948/0.939*/0.929 vs honest 0.949/0.939*/0.930 | d=2 [−0.00121,+0.00283], p_Holm=1.0, m=20 | as S2a; evals honest=cooldown=4800, legacy burst=240 | 500/cell / 530000–530499 | `runs/v4_equal_compute_fixed/episodes.csv:cand_evals_fast` + `contrasts.csv` | fixed / zero-delay | verified |
| S2f | Nothing left to mitigate at d=2: 14 of 15 original queue4 arms are Holm-significantly *worse* than async20 (MC 0.935); only hysteresis c=0.70 is nominally above (+0.0018, ns). Harm monotone in cooldown k (k=2 −0.015 → k=8 −0.074), hysteresis c>0.70, every entropy threshold (−0.023…−0.036), reveal −0.025 — paper §Results, README §5, blog §6/§7 | async20 MC d=2 0.93485; hysteresis_c0.70 0.93668, Δ=+0.00182; cooldown_k8 Δ=−0.07385 | c=0.70 [−0.00007,+0.00372], p_Holm=0.059, m=15; 14/15 reject, all negative | as S2a, d=2 (d=0 same ordering except pacing arms on top, S2d); cooldown/c_switch apply to both agents, entropy throttle fast only | 500/cell / 530000–530499 | `runs/v4_queue4_mitigations/episodes.csv:mc` + `arm_summary.csv` + `contrasts.csv` | fixed / zero-delay | verified |
| S2g | Reveal p=0.25 hurts vs async at all delays (−0.021/−0.027*/−0.025), ≈sync at d=2 — paper §Results (see also S3a oracle label) | −0.02112 / −0.02744* / −0.02511 | d=2 [−0.03714,−0.01308], Holm sig. m=15/m=20 | as S2a; reveal = shared instantaneous oracle, 25% of rounds | 500/cell / 530000–530499 | `runs/v4_queue4_mitigations/pair_deltas.csv:diff_vs_async20` | fixed / zero-delay | verified |

### B3. Boundary map I: delay×speed, coverage, R (T1; zero-delay planner)

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S4a | Heatmap: Δ>0 in all 48 tested cells (d∈{0,1,2,3,4,6,8,12} × ρ∈{2,4,8,16,20,25}), range +0.005…+0.034, 47/48 Holm-significant (only d=0/ρ=2, +0.005, ns); Δ saturates ≈+0.03 for ρ≥8 at every d — paper §Results/figure, blog §7 | min +0.00498, max +0.03408; ρ=20: Δ(d=0)=+0.02659, Δ(d=2)=+0.03025, Δ(d=12)=+0.03358; sync MC 0.9017 (d=0) → 0.8437 (d=12) at ρ=20 | seed-clustered bootstrap B=4000; Holm m=49 (48 cells + interaction; ρ=1 structural Δ=0 untested); sign-flip floor p=0.0002 | balanced pie R=1.6, 5×5 POLICIES fast engine (p_init=1.0 grid), symmetric diagonal inits | 500/cell, same seeds all cells / 500000–500499 | `runs/v4_queue1_3/pair_deltas.csv:diff` + `heatmap_results.csv` | fixed / zero-delay | verified |
| S4b | Former headline cell inverts: d=1, ρ=16 Δ=+0.033 (sync MC 0.904), not −0.119 — paper §2, blog §4 | +0.03297 | [+0.02687,+0.03932], p_Holm=0.0098 (floor-limited), m=49 | as S4a, d=1, ρ=16 | 500 / 500000–500499 | `runs/v4_queue1_3/pair_deltas.csv:diff` | fixed / zero-delay | verified |
| S4c | Heatmap interaction Δ(2)−Δ(0) at ρ=20 = +0.0037 ns (small, sign-consistent with S1a, not established in this population) — paper §Results | +0.003658 | [−0.00517,+0.01256] clustered bootstrap B=10000; p=p_Holm=0.431, m=49 | as S4a, ρ=20 | 500 / 500000–500499 | `runs/v4_queue1_3/pair_deltas.csv:diff` + `summary.json:interaction_rho20` | fixed / zero-delay | verified |
| S4d | Matched coverage: Δ>0 in all 16 cells (grids 5×5/7×7/9×9, coverage 0.25–0.80, d∈{0,2}), all Holm-significant; holdout d=2: 5×5/ρ=20 +0.027, 7×7/ρ=39 +0.022, 9×9/ρ=65 +0.021 — no coverage boundary — paper §Results, blog §7 | range +0.01333…+0.02801; holdout d=2 +0.02722 / +0.02221 / +0.02139 | clustered bootstrap B=4000; Holm m=17 (16 cells + interaction +0.0045 [−0.00378,+0.01268], p_Holm=0.280) | balanced pie R=1.6, uniform grids p_init=1.0, fast engine; screen n=200, holdout n=500 | screen 501000–501199, holdout 502000–502499 | `runs/v4_queue1_2/pair_deltas.csv:diff` + `matched_coverage_results.csv` | fixed / zero-delay | verified |
| S4e | Balanced-pie R: only two distinct regimes exist — R=1.4 and R∈[1.5,2.0) (R=1.5/1.7/1.8 are the same condition). Δ>0 at both, all d∈{0,2,8}: R∈[1.5,2.0) +0.018/+0.029/+0.037; R=1.4 tiny +0.0035/+0.0030/+0.0036 (sync MC 0.967/0.959/0.935) — paper §Results, blog §7 | R=1.6-rep. +0.01841 / +0.02874 / +0.03680; R=1.4 +0.00354 / +0.00297 / +0.00355; interaction R=1.6 +0.01034 | clustered bootstrap B=4000; Holm m=7 (6 distinct cells + interaction p_Holm=0.076); duplicates are not tests | fixed-pie, 5×5 POLICIES, ρ=20, T=240, cooperative inits ×2 roles | 512/cell = 64 seed clusters (eff. n=64) / 503000–503063 | `runs/v4_balanced_pie/pair_deltas.csv:diff` + `contrasts.csv` (duplicate_of column) | fixed / zero-delay | verified |
| S4f | Reveal-policy descriptive check (async ρ=20 d=2 MC 0.861 at R∈[1.5,2.0), 0.956 at R=1.4) — **do not ship**: episodes not archived in `episodes.csv` (reveal_policy=False for all 6144 rows) | 0.861 / 0.956 as reported | none (descriptive) | as S4e + reveal | n=40/distinct R / 504000–504004 | T1 REPORT only; no pair rows in `runs/v4_balanced_pie/` | fixed / zero-delay | filled-unverified |

### B4. Boundary map II: step size, memory-1, hazard, planning noise (T2; zero-delay planner)

T2 reran at original cell n with fresh disjoint seeds per cell;
CIs percentile bootstrap B=10000 (iid pairs), p paired-t normal
approx., Holm per experiment. Legacy↔fixed cell differences mix the
fix with seed noise (disjoint seeds) — verdicts are claim-level.

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S5a | Step size η: no threshold; Δ≥0 at 19/20 (η,d) cells, large-η delay harm inverts (η=0.5 d=2 +0.111, η=1.0 d=1 +0.108); Δ U-shaped in η, confounded by flat c_switch freezing at small η (η=0.05 sync MC 0.61–0.64, Δ≈+0.065…+0.079 is freeze-escape) — paper §Results/supplement, blog §7 | range −0.0016…+0.1114; only negative η=0.3 d=0 −0.0016 ns | Holm m=20, 13/20 reject | continuous-policy clone: ρ=20, T=180, c_switch=0.35 flat, beliefs on 5×5 reference grid (off-support), act p_init=1.0 vs Bayes/planner p_init=0.5, η=1.0 is global resampling (proposal family changes) | 60/cell, disjoint / 510000–511199 | `runs/v4_queue2_1/pair_deltas.csv:delta` + `continuous_policy_results.csv` | fixed / zero-delay | verified |
| S5b | Memory-1 self-play (no beliefs, descriptive): WSLS 0.929→0.311/0.331/0.346 and SOFT_GRIM 0.583→0.156/0.121/0.133 collapse with delay d=1/2/4; TFT improves 0.309→0.345/0.428/0.528; GTFT/FORGIVING_TFT ≈0.88–0.92 — paper supplement only | as listed (full 9×4 table in source) | none (descriptive, untested) | fixed strategies self-play, no belief update | 60 seeds/cell / 511200–513359 | `runs/v4_queue2_2/self_play_results.csv` (aggregate only; no pair rows archived) | n/a (no beliefs) | filled-unverified |
| S5c | Adaptive memory-1: the one surviving small harm — Δ=−0.0032 (d=2), −0.0054 (d=4), Holm-significant, against sync MC≈0.945 ceiling; d=0/d=1 null. Do not generalise beyond ρ=7, 9-strategy library — paper §Results, blog §7 | −0.0009 / −0.0010 / −0.0032 / −0.0054 at d=0/1/2/4 | d=2 [−0.0050,−0.0012] p_Holm=0.0044; d=4 [−0.0093,−0.0018] p_Holm=0.0149; Holm m=4 | ρ=7, 9-strategy memory-1 library | 160/cell / 513360–513999 | `runs/v4_queue2_2/pair_deltas.csv:delta` + `adaptive_mem1_results.csv` | fixed / zero-delay | verified |
| S5d | Hazard/forgetting h: Δ>0 in all 18 symmetric cells incl. h=0 (d=2 +0.053) and canonical h=0.08 (+0.022/+0.030/+0.027 at d=0/1/2); MC levels peak h≈0.01–0.08, h=0.40 lowers levels while raising Δ — h is a belief knob, not a remedy — paper §Results, blog §7 | range +0.0107…+0.0682 | Holm family A m=18, 13/18 reject | ρ=20, R=1.6, fast engine p_init=1.0 grid (Part A) / patched clone (Part B) | 120/cell / 514000–516159 | `runs/v4_queue2_3/pair_deltas.csv:delta` (part=symmetric) + `hazard_sweep_results.csv` | fixed / zero-delay | verified |
| S5e | Asymmetric hazard: fast-paranoid (h_fast=0.25,h_slow=0.02) Δ=+0.025 ns/+0.041/+0.047 at d=0/1/2; slow-paranoid null (+0.009/+0.011/+0.004) — paper supplement | as listed | Holm family B m=6, 2/6 reject (combined m=24 sensitivity unchanged) | as S5d | 120/cell / 516160–516879 | `runs/v4_queue2_3/pair_deltas.csv:delta` (part=asymmetric) | fixed / zero-delay | verified |
| S5f | Planning noise σ_plan (perceived-cost noise only): Δ>0 in all 18 cells incl. σ_plan=0 (d=2 +0.011); σ_plan=0.25 raises Δ (+0.056 d=2) but lowers both arms' levels (sync 0.79–0.81 vs 0.90–0.94) — paper §Results, blog §7. **σ_plan ≠ σ_exec (S6d); never merge** | range +0.0015…+0.0558 | Holm m=18, 10/18 reject | diag simulator variant (flip-tremble Bayes; perceived-cost table is a step function, σ acts via threshold crossings), ρ=20, R=1.6 | 120/cell / 516880–519039 | `runs/v4_queue3_4/pair_deltas.csv:delta` + `noisy_planning_results.csv` | fixed / zero-delay | verified |

### B5. Disclosure, channel noise, asymmetry (T3; zero-delay planner)

Design: R=1.6, ρ=20, 5×5, T=240, c_switch=0.35, h=0.08, ε=0.02,
n=500/cell, seeds reused across cells within experiment, both belief
arms on same seeds (legacy arm is a replication/diagnostic arm).
CIs paired normal-approx. 95%, p paired-t, Holm families as noted.

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S3a | Oracle disclosure lowers absolute cooperation and widens the gap only by hurting sync more: async MC highest at p_reveal=0 (d=1 0.932, d=2 0.935), at p=0.25 async MC −0.028 (d=1) / −0.022 (d=2) vs p=0 while Δ rises +0.031→+0.075 (d=1); at p=1 async MC≈0.75. Δ>0 in all 21 cells — paper §Results, README §5, blog §6. Label: shared instantaneous oracle (common coin, both posteriors delta on opponent's *current* policy, bypasses delay, noiseless), not a disclosure channel | Δ range +0.0247…+0.0903; d=2 Δ p=0 +0.02911, p=0.25 +0.08067, p=1 +0.02468 | Holm F31a m=21 (all reject, max p_Holm=0.0039); contrasts F31b m=36; fixed−legacy F31c m=21 | as design; p_reveal∈{0,.05,.1,.25,.5,.75,1} × d∈{0,1,2} | 500/cell / 520000–520499 | `runs/v4_queue3_1/pair_deltas.csv:delta_fixed` + `results.csv` + `summary.json:contrasts_fixed` | fixed (legacy arm same rows) / zero-delay | verified |
| S3b | Channel noise: under delay Δ stays positive at every level and grows with action-flip noise (d=2 flips 0/5/10/15% → Δ +0.026/+0.064/+0.072/+0.079) because sync collapses faster; absolute async MC falls steeply (d=2 0.928→0.654 at 15% flips). Drops leave Δ≈unchanged at d≥1. Sole speed-harm cell: d=0 + 15% flips Δ=−0.024 — paper §Results, blog §7 | flip d=2 as listed; d=0 15% flips −0.02419 (sync 0.537/async 0.513); 50% drops d=0 −0.01124 ns | Holm F32a m=24 (flip=0 and drop=0 are the same condition duplicated, counted in m as declared); F32b m=36; d=0 flip harm p_Holm=0.020 | as design; belief updates assume clean observations (misspecification by design) | 500/cell / 521000–521499 | `runs/v4_queue3_2/pair_deltas.csv:delta_fixed` + `results.csv` | fixed (legacy arm same rows) / zero-delay | verified |
| S3c | Asymmetric delay does nothing: Δ=+0.022…+0.034 for all 8 (d_fast,d_slow) pairs, contrasts vs (2,2) all \|diff\|≤0.007 ns — paper §Results, blog §7 | (0,0)+0.02218, (0,2)+0.03416, (2,0)+0.02771, (2,2)+0.02905, (0,4)+0.03165, (4,0)+0.02879, (1,4)+0.02876, (4,1)+0.02953 | Holm F33a m=8, all p_Holm≤1.1×10⁻¹²; F33c m=13 secondary | as design, Part A | 500/cell / 522000–522499 | `runs/v4_queue3_3/pair_deltas.csv:delta_fixed` (part=A_delay) | fixed (legacy arm same rows) / zero-delay | verified |
| S3d | Asymmetric *perceived* stakes (label mandatory: CD_fast in fast agent's planner table only, realised rounds at pie=1.6): CD_fast=−2 makes speed harmful at d=0 (Δ=−0.131, bug-free) but beneficial at d=2 (Δ=+0.081); CD_fast=−1 Δ=+0.061 at d=2 — paper §Results, blog §7 | CD=−2: −0.13142 / −0.02025 ns / +0.08087 (d=0/1/2); CD=−1 d=2 +0.06137; CD=0 = S3c (0,0)/(2,2) cells duplicated | Holm F33b m=9 (CD=−2 d=0 p=7.7×10⁻¹⁴, d=2 p=7.7×10⁻⁵) | as design, Part B perceived-only | 500/cell / 522000–522499 | `runs/v4_queue3_3/pair_deltas.csv:delta_fixed` (part=B_stakes_perceived_only) | fixed (legacy arm same rows) / zero-delay | verified |

### B6. Networks, robustness, solidification, resource (T5; zero-delay planner)

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S6a | No cascade: pre-specified criterion (indirect-edge Δ(one_fast−all_sync) < −0.05, bootstrap CI excludes 0, d∈{1,2}, d=0 indirect Δ≥0) met in 0/6 cells fixed (legacy same-seed also 0/6); fixed indirect Δ small positive +0.0004…+0.0021 in every delayed cell — paper §Results, blog §7. Topology/degree/distance/eval-sum confound stated | triangle_3 d1 +0.0021, d2 +0.0014; ring_5 +0.0013/+0.0010; complete_5 +0.0007/+0.0004 | bootstrap CIs; Holm primary m=6, p=0.14–0.26; secondary network m=18 | ρ=20, topologies triangle_3/ring_5/complete_5, arms all_sync/one_fast/one_fast_burst | 120 seeds/cell / 540000–540119 | `runs/v4_queue5_1/episodes.csv:indirect_mc` + `pair_deltas.csv:delta` + `multiagent_cascade_results.csv` | fixed (legacy arm in episodes) / zero-delay | verified |
| S6b | Robustness job1: Δ>0 in all 6 cells — balanced R=1.6 +0.0088/+0.0254/+0.0316 (d=0/2/8), tight R=1.4 ≈+0.003–0.004 — paper supplement | R=1.6 d2 +0.025375, d8 +0.031625; R=1.4 +0.003021/+0.003000/+0.004250 | bootstrap CIs; Holm m=6, balanced p<0.01 | fresh episodes, R∈{1.4,1.6} × d∈{0,2,8} | 200/cell; seeds 541000–541024 (25 clusters × roles/inits) | `runs/v4_robustness/pair_deltas.csv:delta` (suite=job1_stat_audit, fixed only) + `stat_audit.csv` | fixed / zero-delay | verified (fixed); legacy arm aggregate-only, see §D |
| S6c | Sensitivity: sign flips 0/11 *distinct* configs fixed (both-positive 10/11; tremble=0.05 d0 −0.003 ns, d2 +0.006 ns), fixed d2 Δ>0 in all 11 (+0.006…+0.039) — paper §Results/supplement | 0/11 fixed vs 10/11 legacy same-seed (legacy aggregate-only) | Holm m=22 (11 distinct × d∈{0,2}) | 11 distinct configs (base + discount/hazard/lookahead/c_switch/tremble ×2); legacy "15/15" duplicated base 5× | 64/cell / 542000–542007 | `runs/v4_robustness/pair_deltas.csv:delta` (suite=job2_sensitivity) + `sensitivity_sweep.csv` | fixed / zero-delay | verified (fixed); legacy aggregate-only |
| S6d | Smooth executed-cost noise σ_exec=0.15 (≠σ_plan S5f): balanced regime Δ(d=2)=+0.027; **abundant regime R≥2.0 async harm survives**: Δ=−0.121 (d=0), −0.227 (d=2), fixed sync MC 0.536 at d=2 — paper §Results, blog §7 | balanced d2 +0.0271; R≥2.0 d0 −0.1208, d2 −0.2274; tight Δ≈0/+0.003 | d2 abundant [−0.326,−0.130]; Holm m=6 over 3 distinct payoff regimes (7 R rows = 3 regimes, copies labelled) | σ_exec = noise in *actual executed* costs | 80/cell / 543000–543009 | `runs/v4_robustness/pair_deltas.csv:delta` (suite=job3_smooth_sigma_exec) + `smooth_cost_check.csv` | fixed / zero-delay | verified (fixed); legacy aggregate-only |
| S6e | Solidification holdout (fresh seeds): Δ(d=0)=+0.024, Δ(d=2)=+0.034 — headline holdout harm dead (legacy same-seed d2 −0.072, aggregate-only) — paper §2/§Results, blog §4 | +0.023892 / +0.034175 | d2 [+0.02878,+0.03995]; Holm m=2 | balanced pie R=1.6, ρ=20, d∈{0,2} | 500/delay / 544000–544499 | `runs/v4_solidification/pair_deltas.csv:delta` (suite=holdout, fixed only) + `holdout_balanced_pie.csv` | fixed / zero-delay | verified (fixed); legacy aggregate-only |
| S6f | Mechanism diagnostic: fixed d=2 sync MC 0.899, async 0.935, Δ=+0.036; fast switch rate 0.042, belief accuracy ≈0.19–0.20 (legacy ≈0.149, switch 0.141, sync 0.623 — legacy aggregate-only) — paper §Mechanism | Δ d2 +0.035750; Δ d0 +0.014458 | d2 [+0.02313,+0.04900]; Holm m=2 | diag clone (likelihood aligned to canonical in fixed mode; d=0 fixed-vs-legacy isolates that alignment) | 100/delay / 545000–545099 | `runs/v4_solidification/pair_deltas.csv:delta` (suite=mechanism) + `mechanism_diagnostic.csv` | fixed / zero-delay | verified (fixed Δ); legacy/switch/accuracy aggregate-only |
| S6g | Grid49 (7×7): Δ=+0.018 (d=0, CI includes 0), +0.015 (d=2); jittered planning σ_plan=0.15: Δ=+0.030/+0.023 — paper supplement. Caveat: grid49 fixed-vs-legacy partly likelihood alignment (p_init=1.0) | grid49 +0.018438 / +0.0151; jitter +0.0299 / +0.0231 | grid49 d2 [+0.007,+0.025], jitter d2 [+0.013,+0.034]; Holm m=4 (2 checks × d) | 7×7 grid / σ_plan=0.15 diag clone | 80/delay each / 546000–546079, 547000–547079 | `runs/v4_solidification/pair_deltas.csv:delta` (suite=grid49/jitter_plan) | fixed / zero-delay | verified (fixed); legacy aggregate-only |
| S6h | Resource game: exhaustion trap survives — noop rate 0.88–0.99 every cell, ΔMC small negative 8/9 cells (−0.0008…−0.0030, scarce d8 exactly 0), Δjoint-payoff negative 8/9 (−0.006…−0.073) via Δnoop +0.001…+0.012; harm at all delays incl. d=0, not a delay effect — paper §Results, blog §7 | as listed, ratio=20, 3 regimes × d∈{0,2,8} | Holm m=9 (MC) and m=9 (payoff), payoff p<0.01 except scarce d8 | resource game, ratio=20 (other ratios not rerun) | 50 pairs/cell (25 seeds × 2 roles) / 548000–548024 | `runs/v4_resource/pair_deltas.csv:delta,delta_payoff` (fixed) + `episodes.csv` (both beliefs) + `contrasts.csv` | fixed (legacy in episodes) / zero-delay | verified |

### B7. Classical baseline, as analogy (T7)

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| S7a | Leakage-fixed classical model: strike rate 0.000 at d=8 and d=0 at reference prior (peace frac 0.900/0.909); legacy oracle model 0.994 at d=8, 0.000 at d=0 on same seeds — paper §Classical (labelled analogy, constructed payoffs), blog §2. Legacy labelled "illustrative oracle model" wherever cited | fixed 0/500 both delays; legacy 497/500 (d=8), 0/500 (d=0); paired diff −0.994 | Wilson 95%: fixed [0.000,0.0076], legacy d8 [0.9825,0.9980]; paired diff [−1.0008,−0.9872] | d=8 vs d=0, p_boom=0.02, p_hostile=0.25, k=(2,2), fixed-pie, both truly benevolent | 500/condition, paired across modes / 560000–569299 blocks | `runs/v4_classical/episodes.csv:any_strike,peace_frac` + `pair_diffs.csv` + `summary.csv` (baseline_fixed_pie, zero_delay) | n/a (mode=fixed/legacy) | verified |
| S7b | Core grid: fixed strike rate 0.000 in all 48 cells (d∈{0,2,8,20} × p_boom∈{0,0.02,0.10} × k∈{(0,0),(1,1),(2,2),(2,0)}), peace_frac 0.900–0.924; at p_hostile=0.50 fixed strikes 0.800 (prior threshold q≳0.53 vs derived q=0.25 at reference) — paper §Classical | 0/100 per core cell; high-hostile 400/500=0.800 | Wilson: core cell [0,0.037]; p_hostile=0.50 [0.7627,0.8327] | as S7a except grid/prior; payoff constants retained from legacy, labelled assumed | core 100/cell, ablations 500 / 560000–569299 | `runs/v4_classical/episodes.csv` + `summary.csv` | n/a | verified |

### B8. Counts

| ID | Claim | Value | CI / p | Conditions | n / seeds | Source | Beliefs | Status |
|---|---|---|---|---|---|---|---|---|
| S8 | Simulation-count accounting: per-experiment pairs/episodes/cells, units never summed across kinds, duplicates de-duplicated — paper §Reproducibility/supplement, README §6, blog §9 | see `v4_counts_accounting.md`: 130,330 archived v4 pair-rows (de-duplicated folders, excl. classical pair-diffs 9,300) + 72,024 archived episode-rows where `episodes.csv` exists; legacy archive counted separately | n/a | n/a | counted row-wise 2026-12-23 | `runs/v4_*/pair_deltas.csv`, `episodes.csv`, `config.json` per experiment | mixed, labelled | verified |

### B9. Classical chain-of-suspicion verification + book-faithful variant (2026-12-24)

| ID | Claim (intended locations) | Value | CI / p | Conditions | n / seeds | Source | Beliefs / planner | Status |
|---|---|---|---|---|---|---|---|---|
| C1 | Shipped fixed model has no chain: q∈{b_hostile,1.0} exactly; k=(1,1)=(2,2)=(3,3) identical thresholds/rates (max diff 0.054); q identical at 14.49M grid points; k=0 plateau ≈0.33–0.38 vs k≥1 ≈0.81–0.88 — paper §Classical, abstract | as listed | n/a (exact/grid) + sim noise | shipped fixed mode, equal tech, fixed pie | grid + 500/cell sim | `classical/CHAIN_OF_SUSPICION.md` (Tracks 1–2) | n/a | verified (audit report) |
| C2 | Shipped threshold: q*_min=0.484 at p_exp≈0.47; binding modelled-other ≈0.478 (own k=0: 0.634); strike 0.000 at prior ≤0.46, 0.596 at 0.48, 0.810 at 0.50; delay analytic 0.480/0.478/0.482 at d=0/8/20 — paper §Classical | as listed | Wilson per audit | delay 8, k=(2,2) | 500/cell | `classical/CHAIN_OF_SUSPICION.md` (Tracks 1–2) | n/a | verified (audit report) |
| C3 | Silence uninformative by fiat (one update 0.25→0.654 would fire chain); cheap talk (0.85/0.85) changes nothing: 0.000 strikes prior ≤0.45 all k, threshold bracket (0.47,0.48]; variants: no-comms p*≈0.20–0.25, ominous silence+no-comms strike 0.808 at prior 0.05 (LR 1.05), existential onset 0.15 floored q*=0.222, 0.000 at prior ≤0.10 all 9 variants — paper §Classical | as listed | Wilson per audit | labelled variants, not shipped model | per audit | `classical/CHAIN_OF_SUSPICION.md` (Tracks 3–5) | n/a | verified (audit report) |
| C4 | Book-faithful headline: strike 0.001 @prior 0.05, 0.254 @0.10, 0.815 @0.25; p*≈0.127; shipped null p*≈0.472 (0.000 ≤0.44, 0.632 @0.48, 0.848 @0.50) — paper §Classical, abstract, discussion | 0.001/0.254/0.815; p* 0.127 vs 0.472 | Wilson: 0.254 [0.228,0.282], 0.815 [0.790,0.838]; p* bootstrap [0.120,0.133] | book preset α=1; shipped null direct `run_shipped_null()` | 1000/cell; seeds 720000–780000 headline, 1600000+ null | `classical/runs/10_headline_phase_sensitivity/headline_cells.csv:strike_rate` + `shipped_null_cells.csv` + `summary.json` | n/a (classical) | verified (recomputed p* interpolation 2026-12-24) |
| C5 | Depth is margin: Δp*(k=0→2)=−0.044 at delay 8; strike @0.10 0.072→0.258 (~4×); k=0 strikes 0.756 @0.25; recursion ignites prior 0.08–0.12, q≈0.52–0.65, saturates k=2–3, 216/216 fixed points converge; mutual exposure strike 0.003–0.017 — paper §Classical | as listed | Wilson per track | book preset, phase grid (p* ~+0.01 vs headline grid; within-grid comparisons) | per track | `classical/runs/10_headline_phase_sensitivity/phase_cells.csv` + `REPORT.md`; `classical/runs/01_chain_dynamics/` | n/a | filled-unverified (track report) |
| C6 | Drivers (revised α=1, 400 LHS sets, Spearman): peace −0.445, τ +0.352, elim_loss +0.323, prior +0.323, resource gain +0.211, p_boom +0.185, strike cost −0.155, delay +0.136; silence +0.054, k −0.037, credibility +0.023 marginal-null. Pre-revision: τ +0.475, peace −0.438, elim_loss rank 6 — paper §Classical | as listed | p in source (delay p=0.006; silence/k/credibility ns) | LHS over sampled ranges, α=1 (α=0 paired in same file) | 400 sets | `classical/runs/10_headline_phase_sensitivity/sensitivity_rank.csv:rho_alpha1,rho_alpha0` | n/a | verified (read from CSV 2026-12-24) |
| C7 | Verification cliff: verify_c=0.489 @0.05, 0.711 @0.10, none ≤1 @0.25; contour verify·(peace−hide)≈1.0 @0.10; book premium 1.20 ≈15% above; margins verify −0.089, peace −0.22; anticipation ~half the p=0.10 margin — paper §Classical, discussion, limitations | as listed | per track | book preset, α=1 | per track | `classical/runs/13_verification_cliff/analysis.json:verify1d` + `REPORT.md` | n/a | verified (analysis.json read 2026-12-24) |
| C8 | Communication: observed costly signalling best 0.092 vs cheap 0.268 @0.10, backfires cost ≥10; unobserved cost backfires; credibility cannot rescue 0.25; strict-Bayesian silence mostly neutralises silence effect — paper §Classical | as listed | paired diffs per track | book preset variants | per track | `classical/runs/15_communication_v2/results_c_costly.csv` + `REPORT.md`; `classical/runs/02_communication/` | n/a | filled-unverified (track report) |
| C9 | Anticipated boom does not flip defusing at book constants: slope p_boom 0→0.3 @0.25/d8 −0.274→−0.184 (α0→α1), @0.10 −0.106→−0.054, survives α=2; flips only large lethality jump (−0.054→+0.196) and existential L=10000; boom_defence_lag=False reverses sign; trailer-before-catchup ≤0.02, leader preemption rises, trailer-first 0.53→0.39 — paper §Classical, abstract, discussion | as listed | +0.196 [+0.156,+0.236] | book preset, α paired | 500/cell main | `classical/runs/14_boom_mad_deception/contrasts.csv` + `analysis.txt` + `REPORT.md` | n/a | verified (analysis.txt/REPORT read 2026-12-24) |
| C10 | Delay non-monotone: safest plateau delay 1–2 p*≈0.17; delay 8 ≈0.133, 20 ≈0.085, 40 ≈0.020, ≥horizon ≤0.001; revised delay-0 p*=0.058 (strike @0.03: 0.877 pre-fix →0.006) — paper §Classical | as listed | interpolated p* | book preset α=1 (α=0 in same file) | per track | `classical/runs/11_delay0_prefix_diff/delay_pstar.csv:pstar_alpha1` | n/a | verified (CSV read 2026-12-24) |
| C11 | Population: broadcast any-strike 1.00 N≥5, ≈62% eliminated, zero malicious, prior 0.10; survives τ→0 (N=25 elim 0.615→0.608, τ share 1–22%); pairwise survivor 0.74 vs 0.39 @N=50, mostly τ noise (cliff τ 0.03–0.1), anticipation +0.022 elim; one hostile pairwise elim 0.74→2.08 @N=10, redundant broadcast — paper §Classical, abstract | as listed | Wilson per track | population model, prior 0.10 | n=200–300/config | `classical/runs/12_population_tau/summary.csv` + `REPORT.md`; `classical/runs/05_population/summary.csv` | n/a | filled-unverified (track report) |
| C12 | Stakes/MAD/deception/trembling: p* 0.137→0.021 as L grows; MAD strike <10% @0.25 only lethality ≤0.5 AND retaliation ≥0.5, lethality ≥0.99 retaliation-proof 0.77–0.83, book-lethality deterrence −0.206→−0.082 under α=1; deception cheap backfires (survival 0.49→0.25), credible works (0.55→0.64), cheap+observed-costly ≈ credible; tremble 1% ≈doubles strike @0.10 (+0.233/+0.236 α0/α1), 5% ≈0.85–0.95 — paper §Classical | as listed | Wilson per track | book preset variants | 500–1000/cell | `classical/runs/14_boom_mad_deception/cells.csv` + `deception_survival_corrected.csv`; `classical/runs/03_stakes/c_mad.csv`; `classical/runs/06_heterogeneity/summary.csv` | n/a | filled-unverified (track reports) |

Classical counts (separate unit, never summed with pair rows):
≈500k episodes across `classical/runs/01`–`15`, each folder with
`config.json` + seed blocks; headline cells n=1000/cell.

## C. Retracted / historical claims (never quote as findings)

| ID | Retracted claim (v2/v3 wording) | Why retracted | Corrected statement (row ref) | Where retraction is stated |
|---|---|---|---|---|
| R1 | Sign flip: faster thinking harms cooperation at d=2 (interaction < 0) | Wrong-context belief update under delay; fixed interaction −0.003 ns (delay-aware) / +0.007 ns (zero-delay), never negative-significant | H3, S1a | Paper §2; README correction; blog §1 |
| R2 | d=2 harm: Δ(d=2)≈−0.073 holdout / −0.086 async-vs-sync | Belief bug; fixed Δ(d=2)=+0.021 canonical, +0.034 holdout-style, +0.036 queue4 population | H2, S6e, S2a | Paper §2; README; blog |
| R3 | Critical delay d*=1, Δ=−0.119; danger zone d=1–6; rebound d=12 | Legacy beliefs; also ρ=16 heatmap spliced with ρ=20 holdout in README. Fixed: Δ>0 all 48 heatmap cells, d=1/ρ=16 Δ=+0.033 | S4a, S4b | Paper §2 |
| R4 | Burst compute "same total compute wins", 0.496→0.804, mechanism = search concentration | Not compute-matched as coded (240 vs 4800 evals); ~96% of legacy gain = commit freeze/cooldown; under fixed beliefs concentration adds +0.0008 ns and pacing hurts at d=2 | S2d, S2e | Paper §2; blog §6 |
| R5 | Mitigation ranking (burst #1, cooldown/hysteresis/entropy/reveal as delay remedies) | Ranking inverts under fixed beliefs: 14/15 arms worse than doing nothing at d=2; best arm is staggered commit / more symmetric search | S2b, S2c, S2f | Paper §2/§Results; README §5 |
| R6 | Disclosure rescue: "25% disclosure eliminates the lag penalty" | No penalty at 0% under fixed beliefs; oracle reveal lowers absolute MC, widens Δ only by hurting sync more; p_reveal is a shared instantaneous oracle, not a channel | S3a, S2g | Paper §2/§Results; blog §6 |
| R7 | Network cascade: one fast node degrades indirect edges (criterion met 1/6 archived) | Legacy sync-baseline collapse; fixed criterion 0/6, indirect Δ +0.0004…+0.0021; burst network advantage collapses to ≈one_fast | S6a | Paper §2/§Results |
| R8 | Classical switch: delay switches strike rate 97%→0% (blog 91.0%→0.2% variant conflated reveal ablation with baseline) | Ground-truth/oracle leakage + hand-inflated suspicion q≈0.65; leakage-fixed model strikes 0.000 at every delay at reference prior; wrong CI method in blog v1 | S7a, S7b | Paper §2/§Classical; blog banner + §2 |
| R9 | Coverage boundary: harm at ~80% coverage on 5×5, gone on finer grids; 7×7 "both signs eliminated" (v2) vs "bonus persists" (v3) | Coverage confound + legacy beliefs, unreconciled between versions; fixed Δ>0 all 16 matched-coverage cells, no boundary | S4d | Paper §Results |
| R10 | Threshold remedies: η≤0.30, h≥0.20, σ_plan≥0.10 "remove the lag penalty"; channel-noise attenuation; asymmetric-delay sign pattern; stakes+delay collapse | No lag penalty to remove under fixed beliefs in any of these; η/h/σ_plan Δ>0 (almost) everywhere, noise amplifies Δ while destroying levels, delay asymmetry null, perceived-stakes harm is at d=0 and reverses by d=2 | S5a, S5d, S5f, S3b, S3c, S3d | Paper §2/§Results |
| R11 | Robustness "15/15 sign flips"; R=1.5–1.8 harm region; smooth-cost 7-R sweep as 7 regimes | Duplicated conditions counted as independent: 11 distinct sensitivity configs (base ×5), R∈[1.5,2.0) is one condition (3,600/6,000 archived balanced rows copies), 7 R rows = 3 payoff regimes. Fixed: 0/11 sign flips | S6c, S4e, S6d | Paper §2/§Results |
| R12 | ">35,000 paired simulations" | Unit-mixed aggregate (encounters/episodes/pairs/cells summed; duplicates counted) | S8 / counts doc | Paper §2 |
| R14 | Classical delay-0 catastrophic (p*≈0.02) and pre-revision boom/costly-signalling claims as stated | Delay-0 arrivals delivered a round late (core bug); boom term absent from EU; costly cost unobserved by receiver | C8–C10 (revised delay-0 p*=0.058) | Paper §Classical; `classical/FINDINGS.md` Revision |
| R13 | All other v3 queue numbers not rerun above (any boundary/transparency/noise/asymmetry/network/memory-1/hazard number quoted from v2/v3 prose) | Cloned simulators carried the belief bug | S3–S6 where rerun; else historical only | Paper §2 |

Surviving genuine harms (not retracted, scoped): adaptive memory-1
d≥2 (S5c), abundant-pie R≥2.0 under σ_exec (S6d), perceived-stakes
CD_fast=−2 at d=0 (S3d), d=0 + 15% flip noise (S3b), resource-game
burn (S6h). None is a delay sign flip.

## D. Verification log

| Row ID | Recomputed by | Date | Method | Match? |
|---|---|---|---|---|
| H1–H3, H1b, S1a–S1e | Phase 2C script (pandas) | 2026-12-23 | Cell means of `pair_deltas.csv:diff` by arm×delay; per-seed interaction Δ(2)−Δ(0); headline rows exact subset of planner-ablation rows (3000/3000) | Yes; d=0 aware≡zero exact |
| S2a–S2g | Phase 2C script | 2026-12-23 | Arm MC means + candidate-eval means from `episodes.csv`; contrasts vs sync/async20 from `pair_deltas.csv:diff,diff_vs_async20`; queue4∩equal-compute 6 common arms identical rows, union 26 arms/39,000 episodes | Yes |
| S3a–S3d, S4a–S4e, S5a, S5c–S5f | Phase 2C script | 2026-12-23 | Cell means of `diff`/`delta`/`delta_fixed`/`delta_legacy` vs aggregate CSVs; row identity diff=async−sync exact in every v4 pair file; queue3 d=0 fixed≡legacy, p_reveal=1 fixed≡legacy, flip0≡drop0 duplicate, 3.3 A(0,0)≡B(CD=0,d=0) and A(2,2)≡B(CD=0,d=2) exact | Yes, within aggregate rounding ≤5×10⁻⁵ (queue1/queue2 aggregates store 4–5 dp) |
| S6a, S6h, S7a–S7b | Phase 2C script | 2026-12-23 | Network/indirect Δs and resource Δs recomputed from `episodes.csv` pivots; classical strike rates/peace/n from `episodes.csv` vs `summary.csv`, pair diffs vs episode pivot | Yes (classical peace ≤3.4×10⁻⁵, aggregate rounding) |
| S6b–S6g (fixed arms) | Phase 2C script | 2026-12-23 | Fixed cell means from `pair_deltas.csv:delta` vs aggregate CSVs | Yes |
| S4f, S5b; legacy arms of S6b–S6g | — | 2026-12-23 | No archived pair/episode rows found: balanced reveal check, memory-1 self-play (aggregate only), robustness/solidification legacy arms (summary/aggregate only; `pair_deltas.csv` in those folders is fixed-arm only and carries no belief column). Resource/queue5/classical/queue3 legacy arms *are* archived | **Not recomputable — `filled-unverified`; archive pair rows before quoting these numbers** |
| C4, C6, C7, C9, C10 | Paper-expansion pass | 2026-12-24 | Read headline/sensitivity/delay CSVs + cliff analysis.json + boom analysis.txt directly; p* interpolation recomputed (0.127 book, 0.472 shipped) | Yes |
| C1–C3, C5, C8, C11, C12 | — | 2026-12-24 | Taken from audit/track REPORT.md + FINDINGS.md, not recomputed from episode rows | filled-unverified as marked |
| S8 | Phase 2C script | 2026-12-23 | Row counts of every CSV in `runs/v4_*/` and legacy `runs/*/`; duplicate/overlap checks above | Yes; see counts doc |

Notes for prose writers: (1) p-values at Monte Carlo floors
(sign-flip B=5000 floor 0.0002 in T1; B=20000 floor 5×10⁻⁵ in T6)
are upper bounds on resolution — quote as p≤floor, never p=0.
Several archived p_raw/p_Holm values are extremely small but nonzero
(e.g. queue3); quote p_Holm<0.001 rather than copying long decimals.
(2) d=1 in T4 is exploratory by declaration. (3) Every Δ at ρ=20
confounds speed with ~20× fast-agent evaluations until S2b is cited
alongside it.
