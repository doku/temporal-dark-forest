# Balanced-Pie Phase-Boundary Sweep (v4, fixed beliefs)

- **Belief context:** `fixed` | **Ratio:** `20` | **Horizon:** `240` rounds
- **Distinct conditions computed:** R=1.4 and R=1.6 (representative of [1.5, 2.0)); R=1.5/1.7/1.8 rows below are labelled duplicates of the R=1.6 condition, not independent evidence.
- **Pairs per distinct (R, delay) cell:** 512 (4 init pairs x 2 roles x 64 seed clusters, seeds 503000-503063) | **Main episodes:** 6144
- **Costs:** `C = 0.5`, `D = 1.0` (CC = 1.0 always fits, CD = 1.5 contends iff R < 1.5, DD = 2.0 contends iff R < 2.0).
- **Inference:** seed-clustered bootstrap CIs (B=4000), seed-cluster sign-flip p; Holm family: m=7: 6 distinct-condition cell deltas (R=1.4 and R=1.6 representing [1.5,2.0), d in {0,2,8}) + interaction Delta(d=2)-Delta(d=0) at R=1.6 rho=20; two-sided seed-cluster sign-flip p; duplicate R rows are not additional tests.

## Paired `Async - Sync` Contrasts (n = 512 pairs / 64 seed clusters per distinct cell)

| Pie `R` | Condition | Delay | Sync Coop | Async Coop | Δ Mutual Coop [95% CI] | p (Coop) | p Holm | Δ Joint Payoff [95% CI] | Δ Squeeze |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.4 | R<1.5 | 0 | 0.967 | 0.970 | +0.004 [+0.002, +0.005] | 0.0002 | 0.0014 | +0.023 [+0.013, +0.034] | -0.004 |
| 1.4 | R<1.5 | 2 | 0.959 | 0.962 | +0.003 [+0.002, +0.004] | 0.0002 | 0.0014 | +0.019 [+0.010, +0.028] | -0.003 |
| 1.4 | R<1.5 | 8 | 0.935 | 0.939 | +0.004 [+0.002, +0.005] | 0.0002 | 0.0014 | +0.023 [+0.012, +0.036] | -0.004 |
| 1.5 (= R=1.6 condition) | R in [1.5,2.0) | 0 | 0.917 | 0.936 | +0.018 [+0.010, +0.028] | 0.0002 | 0.0014 | +0.098 [+0.049, +0.146] | -0.006 |
| 1.5 (= R=1.6 condition) | R in [1.5,2.0) | 2 | 0.903 | 0.932 | +0.029 [+0.020, +0.038] | 0.0002 | 0.0014 | +0.152 [+0.106, +0.200] | -0.008 |
| 1.5 (= R=1.6 condition) | R in [1.5,2.0) | 8 | 0.864 | 0.900 | +0.037 [+0.027, +0.047] | 0.0002 | 0.0014 | +0.189 [+0.139, +0.246] | -0.005 |
| 1.6 | R in [1.5,2.0) | 0 | 0.917 | 0.936 | +0.018 [+0.010, +0.028] | 0.0002 | 0.0014 | +0.098 [+0.049, +0.146] | -0.006 |
| 1.6 | R in [1.5,2.0) | 2 | 0.903 | 0.932 | +0.029 [+0.020, +0.038] | 0.0002 | 0.0014 | +0.152 [+0.106, +0.200] | -0.008 |
| 1.6 | R in [1.5,2.0) | 8 | 0.864 | 0.900 | +0.037 [+0.027, +0.047] | 0.0002 | 0.0014 | +0.189 [+0.139, +0.246] | -0.005 |
| 1.7 (= R=1.6 condition) | R in [1.5,2.0) | 0 | 0.917 | 0.936 | +0.018 [+0.010, +0.028] | 0.0002 | 0.0014 | +0.098 [+0.049, +0.146] | -0.006 |
| 1.7 (= R=1.6 condition) | R in [1.5,2.0) | 2 | 0.903 | 0.932 | +0.029 [+0.020, +0.038] | 0.0002 | 0.0014 | +0.152 [+0.106, +0.200] | -0.008 |
| 1.7 (= R=1.6 condition) | R in [1.5,2.0) | 8 | 0.864 | 0.900 | +0.037 [+0.027, +0.047] | 0.0002 | 0.0014 | +0.189 [+0.139, +0.246] | -0.005 |
| 1.8 (= R=1.6 condition) | R in [1.5,2.0) | 0 | 0.917 | 0.936 | +0.018 [+0.010, +0.028] | 0.0002 | 0.0014 | +0.098 [+0.049, +0.146] | -0.006 |
| 1.8 (= R=1.6 condition) | R in [1.5,2.0) | 2 | 0.903 | 0.932 | +0.029 [+0.020, +0.038] | 0.0002 | 0.0014 | +0.152 [+0.106, +0.200] | -0.008 |
| 1.8 (= R=1.6 condition) | R in [1.5,2.0) | 8 | 0.864 | 0.900 | +0.037 [+0.027, +0.047] | 0.0002 | 0.0014 | +0.189 [+0.139, +0.246] | -0.005 |

Interaction Δ(d=2)-Δ(d=0) at R=1.6, ρ=20: +0.0103 [-0.0007, +0.0216] (seed-clustered bootstrap), sign-flip p=0.0756, p Holm=0.0756.

## `reveal_policy` Sanity Check (`async`, `ratio = 20`, `delay = 2`, n = 40/distinct R, descriptive)

| Pie `R` | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff |
|---:|---:|---:|---:|---:|
| 1.4 | 0.956 | 0.002 | 0.044 | 7.723 |
| 1.5 (= R=1.6 condition) | 0.861 | 0.097 | 0.097 | 7.206 |
| 1.6 | 0.861 | 0.097 | 0.097 | 7.206 |
| 1.7 (= R=1.6 condition) | 0.861 | 0.097 | 0.097 | 7.206 |
| 1.8 (= R=1.6 condition) | 0.861 | 0.097 | 0.097 | 7.206 |
