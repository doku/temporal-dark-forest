# Stag Hunt + Fixed-Pie (Zero-Sum Per-Round) Resource Report

- **Episodes:** 2160 (`3` pie regimes × `2` modes × `3` ratios × `3` delays × `4` init pairs × `2` roles × `5` seeds)
- **Costs:** `C = 0.5`, `D = 1.0` | **Pies:** `abundant_pie = 2.2`, `balanced_pie = 1.6`, `tight_pie = 1.2`
- **Key property:** `CC` (`1.0`) ALWAYS fits in every regime; only `D` triggers zero-sum contention.

## Regime × Delay Summary (ratio = 20, Async vs Sync)

| Regime | Delay | Mode | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff | Policy Div |
|---|---:|---|---:|---:|---:|---:|---:|
| abundant_pie | 0 | sync | 0.209 | 0.738 | 0.000 | 4.782 | 0.100 |
| abundant_pie | 0 | async | 0.210 | 0.741 | 0.000 | 4.792 | 0.156 |
| abundant_pie | 2 | sync | 0.004 | 0.937 | 0.000 | 3.956 | 0.148 |
| abundant_pie | 2 | async | 0.001 | 0.956 | 0.000 | 3.963 | 0.168 |
| abundant_pie | 8 | sync | 0.014 | 0.879 | 0.000 | 3.946 | 0.185 |
| abundant_pie | 8 | async | 0.009 | 0.921 | 0.000 | 3.967 | 0.100 |
| balanced_pie | 0 | sync | 0.899 | 0.031 | 0.031 | 7.466 | 0.154 |
| balanced_pie | 0 | async | 0.944 | 0.003 | 0.003 | 7.715 | 0.134 |
| balanced_pie | 2 | sync | 0.475 | 0.257 | 0.257 | 5.118 | 0.277 |
| balanced_pie | 2 | async | 0.337 | 0.334 | 0.334 | 4.351 | 0.340 |
| balanced_pie | 8 | sync | 0.382 | 0.253 | 0.253 | 4.657 | 0.305 |
| balanced_pie | 8 | async | 0.376 | 0.258 | 0.258 | 4.620 | 0.338 |
| tight_pie | 0 | sync | 0.956 | 0.001 | 0.044 | 7.711 | 0.085 |
| tight_pie | 0 | async | 0.965 | 0.000 | 0.035 | 7.769 | 0.073 |
| tight_pie | 2 | sync | 0.927 | 0.010 | 0.073 | 7.530 | 0.103 |
| tight_pie | 2 | async | 0.891 | 0.029 | 0.109 | 7.317 | 0.076 |
| tight_pie | 8 | sync | 0.904 | 0.015 | 0.096 | 7.371 | 0.133 |
| tight_pie | 8 | async | 0.915 | 0.015 | 0.085 | 7.449 | 0.060 |

## Async − Sync Interaction Contrasts (ratio = 20)

| Regime | Delay | Δ Mutual Coop [95% CI] | Δ Mutual Defect [95% CI] | Δ Joint Payoff [95% CI] |
|---|---:|---:|---:|---:|
| abundant_pie | 0 | +0.001 [-0.035, +0.038] | +0.003 [-0.037, +0.043] | +0.010 [-0.131, +0.152] |
| abundant_pie | 2 | -0.002 [-0.003, -0.001] | +0.018 [+0.012, +0.025] | +0.007 [+0.004, +0.010] |
| abundant_pie | 8 | -0.004 [-0.006, -0.003] | +0.043 [+0.028, +0.058] | +0.021 [+0.013, +0.028] |
| balanced_pie | 0 | +0.044 [+0.019, +0.069] | -0.028 [-0.043, -0.013] | +0.249 [+0.111, +0.388] |
| balanced_pie | 2 | -0.138 [-0.247, -0.029] | +0.077 [+0.016, +0.138] | -0.767 [-1.370, -0.163] |
| balanced_pie | 8 | -0.006 [-0.122, +0.110] | +0.005 [-0.050, +0.060] | -0.037 [-0.670, +0.595] |
| tight_pie | 0 | +0.009 [+0.005, +0.012] | -0.001 [-0.002, -0.001] | +0.058 [+0.035, +0.080] |
| tight_pie | 2 | -0.037 [-0.088, +0.015] | +0.018 [-0.003, +0.040] | -0.213 [-0.530, +0.104] |
| tight_pie | 8 | +0.011 [+0.006, +0.016] | -0.000 [-0.002, +0.001] | +0.078 [+0.047, +0.109] |

## Sanity Check: `reveal_policy` (async, ratio = 20, delay = 2)

| Regime | Mutual Coop | Mutual Defect | Squeeze Rate | Joint Payoff |
|---|---:|---:|---:|---:|
| abundant_pie | 0.910 | 0.053 | 0.000 | 7.602 |
| balanced_pie | 0.910 | 0.052 | 0.052 | 7.499 |
| tight_pie | 0.957 | 0.004 | 0.043 | 7.729 |
