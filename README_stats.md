# Statistics helper — interface for Tracks A–C and integration

`stats_helper.py` is stdlib-only. It exists because the archived inference
treated clustered pair diffs as i.i.d. (n=200 = 25 seeds × 4 inits × 2 roles,
sync baseline duplicated across roles), used copy-pasted normal-z p-values,
declared Holm families of 2–6 cells against ~180 uncorrected queue cells, and
never tested the sign-flip interaction Δ(d=2) − Δ(d=0) itself
(audit `03-code-stats.md` §3/§6.4).

## Pair-level CSV schema (what A–C should save)

One row per **paired episode** (async episode + matched sync episode):

```
seed,init,role,delay,arm,mc_async,mc_sync,diff
0,TFT_TFT,A,0,belief_fix,0.9341,0.9175,0.0166
0,TFT_TFT,A,2,belief_fix,0.4887,0.5475,-0.0588
```

| column | meaning |
|---|---|
| `seed` | episode seed — **the clustering unit**. Rows sharing a seed share RNG streams/init draws (and in the old design a duplicated sync baseline), so they are not independent. Keep it verbatim; do not renumber per cell. |
| `init` | initial policy pair label, e.g. `TFT_TFT` |
| `role` | which agent is fast, `A` / `B` |
| `delay` | extra message lag d (0, 1, 2, 8, …) |
| `arm` | treatment/variant label (`baseline`, `belief_fix`, `equal_compute`, …). One arm per file, or several arms in one file filtered with `arm=` — but a unit (seed, init, role) must have exactly one row per (arm, delay). |
| `mc_async` | mutual-cooperation rate of the async episode, [0, 1] |
| `mc_sync` | mutual-cooperation rate of the matched sync episode, [0, 1] |
| `diff` | `mc_async − mc_sync` (validated on load, tolerance 1e-6) |

Extra columns are allowed and ignored. Save the full-precision diffs, not
rounded aggregates: aggregate-only archiving is what makes the archived
holdout/queue cells impossible to re-analyse (no covariance between delays,
no clustering, p-values rounded to `0.000000`).

Design notes for new runs:

- **Seeds are the effective sample size.** 25 seeds × 8 units is not n=200
  independent observations. Budget seeds first; adding inits/roles per seed
  helps only to the extent within-seed correlation is < 1.
- Use the **same seed set across delays/arms** if you want the interaction
  contrast per unit (paired g = diff(d=2) − diff(d=0)); that pairing is where
  the power comes from. Fresh seeds vs the exploratory sweep for any
  confirmatory claim, same init population as the claim is about.
- Vary the bootstrap `seed=` per cell in a sweep (the archived code reused
  one bootstrap seed everywhere, correlating Monte Carlo error across cells).

## API

```python
import stats_helper as sh

rows = sh.load_pair_csv("pairs.csv")            # validates schema + diff
cell = sh.filter_rows(rows, arm="belief_fix", delay=2)
summary = sh.paired_summary(cell)               # dict, JSON-serialisable
res = sh.interaction_test(rows, delay_low=0, delay_high=2, arm="belief_fix")
print(res)   # Delta(d=2) - Delta(d=0) = -0.0755 [-0.12, -0.03] (...), sign-flip p=...
```

| function | what it returns |
|---|---|
| `load_pair_csv(path)` | list of row dicts; raises on missing columns / inconsistent `diff` |
| `filter_rows(rows, arm=None, delay=None)` | filtered rows |
| `mean_ci_normal(diffs)` | mean ± z·sd/√n — i.i.d. interval, kept only for comparability with archived numbers |
| `bootstrap_ci(diffs, n_boot=10000, seed=…)` | percentile bootstrap CI, resampling diffs i.i.d. (seeded, reproducible) |
| `clustered_bootstrap_ci(rows, value="diff", cluster="seed", …)` | percentile bootstrap resampling **seeds** with replacement, keeping all rows per drawn seed; row-weighted mean (same estimand as the plain mean) |
| `cluster_robust_mean_ci(rows)` | cluster-mean t interval (mean of per-seed means ± t_{k−1}); sensitivity check next to the cluster bootstrap — often slightly wider when seed means are skewed |
| `paired_summary(rows)` | one cell: mean/median/sd, normal + i.i.d.-bootstrap + seed-clustered-bootstrap + cluster-mean-t CIs side by side, Wilcoxon p, cluster sign-flip p, n_pairs and n_seeds |
| `interaction_test(rows, delay_low=0, delay_high=2, arm=None)` | per-unit g = diff(d_high) − diff(d_low) over (seed, init, role) units; seed-clustered bootstrap CI for mean(g), cluster sign-flip permutation p, plus clustered CIs for each delay's Δ on the same units |
| `sign_flip_p(diffs, clusters=None)` | two-sided sign-flip p; with `clusters`, signs flip jointly within cluster. Exact enumeration when 2^k is small, else seeded Monte Carlo with (1+extreme)/(B+1) |
| `wilcoxon_signed_rank(diffs)` | exact (DP over tie-averaged ranks) for n_nonzero ≤ 60, else tie/continuity-corrected normal approx. Zeros dropped. Treats diffs as independent — sensitivity check only under clustering |
| `holm_adjust(pvalues)` | Holm step-down adjusted p-values; sequence in → list out (original order), dict name→p in → dict of `{p_raw, p_holm, reject}` out |

All interval functions return an `Estimate` (`estimate, lo, hi, method, n,
n_clusters, alpha, se`; `.width`, `.excludes_zero`, `.as_dict()`), so the
method and cluster count travel with the number.

CLI (same code path, JSON out):

```
python3 stats_helper.py pairs.csv --arm belief_fix --delays 0,2
python3 stats_helper.py --self-test
python3 -m unittest test_stats_helper -v
```

## How to read the outputs / caveats

- **Headline interval = seed-clustered bootstrap.** The normal and i.i.d.
  bootstrap intervals are printed next to it so the cost of the i.i.d.
  assumption is visible; do not headline them.
- **The sign flip is the interaction, not two separate significances.**
  "Δ(0) significant, Δ(2) significant with opposite sign" does not by itself
  test Δ(2) − Δ(0); `interaction_test` does.
- **Sign-flip p tests symmetry about 0**, which is stronger than mean = 0 for
  skewed/bimodal diffs (the d=2 diff distribution is bimodal). Read it with
  the bootstrap CI, not instead of it. Flipping is at seed level, so with
  k seeds the smallest attainable exact two-sided p is 2/2^k (k=25 → ~6e-8;
  k=3 → 0.25 — pilot files with 3 seeds cannot reach significance this way,
  which is the honest answer).
- **Few clusters ⇒ approximate.** Cluster bootstrap with < ~20 seeds is
  rough; `n_clusters` is always reported. More seeds beats more bootstrap
  replicates.
- Bootstrap CIs are percentile intervals (no BCa). With B=10000 the Monte
  Carlo error on a 95% endpoint is small but nonzero; the seed is explicit
  and recorded in the method string.

## Declared Holm family (proposal)

Declare families **per claim**, before running the confirmatory cells:

1. **Headline sign-flip family (confirmatory, m=3)** at the canonical config
   (balanced pie R=1.6, ρ=20, declared init population, fresh seeds):
   Δ(d=0), Δ(d=2), and the interaction Δ(d=2) − Δ(d=0). Two-sided.
   If the paper also claims the effect in a second simulator/population as
   confirmatory (not robustness), those cells join this family (m grows) —
   or the claim is demoted to robustness language.
2. **Boundary/robustness sweeps** (R, grid, jitter, hazard, …): Holm within
   each declared sweep, reported as exploratory/robustness. A sweep cell
   that becomes a headline claim (e.g. d\*=1 from a heatmap) must be
   re-run on fresh seeds and enters family 1-style confirmatory testing;
   the heatmap cell itself stays exploratory.
3. **Mitigation ranking**: all arms vs the common baseline at the declared
   delay(s) form one family (paired diffs vs baseline, clustered CIs);
   ranking without intervals is winner's-curse exposure.
4. Everything else (queue screens, pilots) is exploratory: report raw p with
   the sweep size next to it, no "significant" language, or Holm/BH within
   the sweep if a claim is made.

What this changes vs the archived practice (families of 2 and 6 chosen after
the fact, ~180 queue cells uncorrected) is quantified in `REPORT.md`:
the archived d=2 headline (raw p=0.0245) already fails Holm inside the
6-cell robustness family (adjusted 0.098) and fails harder in any wider
family, while the interaction contrast and the d=0 benefit are the parts
that survive. A single mega-family over every cell ever run is *not*
recommended — it punishes exploration and mixes confirmatory with screen
cells — but it is computed in the report as a bound on how much of the
archive's "significance" is selection.
