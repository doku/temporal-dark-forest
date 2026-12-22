# Resource-Constrained Asynchronous Strategy Evolution — Pilot Report

- **Episodes:** 288 (3 regimes × 2 modes × 4 ratios × 3 delays × 2 roles × 2 seeds)
- **Horizon:** 240 rounds per episode
- **Policy space:** 25 stochastic reactive policies `(p_after_C, p_after_D)`
- **Costs:** Cooperation = 0.5, Defection = 1.2, Reserve floor = 1.0

## Regime-Level Summary (Async ratio = 20 vs Sync, across delays)

| Regime | Mode | Mutual Coop | Mutual Defect | No-op Any | Joint Payoff | Policy Div | Pool Mean | Low-Pool Frac |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| abundant | sync | 0.019 | 0.034 | 0.894 | 0.444 | 0.040 | 3.19 | 0.932 |
| abundant | async | 0.020 | 0.037 | 0.894 | 0.439 | 0.039 | 3.16 | 0.935 |
| balanced | sync | 0.020 | 0.008 | 0.957 | 0.210 | 0.200 | 2.00 | 0.965 |
| balanced | async | 0.019 | 0.009 | 0.961 | 0.186 | 0.201 | 2.00 | 0.964 |
| scarce | sync | 0.011 | 0.001 | 0.983 | 0.092 | 0.288 | 1.48 | 0.990 |
| scarce | async | 0.011 | 0.001 | 0.984 | 0.087 | 0.191 | 1.48 | 0.990 |

## Key Async − Sync Contrasts (ratio = 20, delay = 2 & 8)

| Regime | Delay | Δ Mutual Coop [95% CI] | Δ Joint Payoff [95% CI] | Δ Policy Div [95% CI] |
|---|---:|---:|---:|---:|
| abundant | 2 | -0.001 [-0.003, +0.001] | +0.033 [-0.056, +0.123] | -0.001 [-0.009, +0.006] |
| abundant | 8 | +0.002 [-0.003, +0.007] | +0.004 [-0.052, +0.061] | +0.008 [-0.012, +0.028] |
| balanced | 2 | +0.001 [-0.005, +0.007] | -0.018 [-0.040, +0.004] | +0.048 [+0.012, +0.083] |
| balanced | 8 | +0.001 [-0.007, +0.009] | -0.001 [-0.045, +0.043] | +0.015 [-0.011, +0.042] |
| scarce | 2 | +0.001 [-0.001, +0.003] | +0.001 [-0.017, +0.019] | -0.050 [-0.250, +0.150] |
| scarce | 8 | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.015 [-0.125, +0.154] |
