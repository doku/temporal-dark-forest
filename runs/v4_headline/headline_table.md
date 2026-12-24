# Canonical v4 headline — Temporal Dark Forest (Track T6)

Canonical arm: cooperative inits, fixed belief context, **delay-aware planner**; one paired sync baseline per delay; n=500 pairs/cell, seeds 550000–550499. CIs: seed-clustered percentile bootstrap (B=10000). Declared Holm family m=3 {Delta(0), Delta(2), interaction}; Delta(1) descriptive, outside the family.

| d | Delta(d) async−sync MC [clustered 95% CI] | sync MC | async MC | sign-flip p (clustered) | p_Holm (m=3) |
|---:|---|---:|---:|---:|---:|
| 0 | +0.0247 [+0.0179, +0.0315] | 0.911 | 0.936 | 5e-05 | 0.00015 |
| 1 | +0.0213 [+0.0164, +0.0265] | 0.915 | 0.937 | 5e-05 | — |
| 2 | +0.0214 [+0.0169, +0.0261] | 0.908 | 0.929 | 5e-05 | 0.00015 |

Interaction Delta(2)−Delta(0) = -0.0033 [-0.0112, +0.0047] (clustered bootstrap, 500 seed clusters); sign-flip p=0.414, p_Holm=0.414.

Comparator (same seeds, zero-delay planner, cooperative, fixed beliefs) and symmetric-population robustness are in summary.json; full ablation in ../v4_planner_ablation/.

## Canonical conditions (verified against code)

- **game**: balanced_pie Stag Hunt (fixed_pie_stag_hunt.run_pie_episode)
- **pie_R**: 1.6
- **action_costs**: {'C': 0.5, 'D': 1.0}
- **base_payoffs**: {'CC': [4, 4], 'CD': [0, 3], 'DC': [3, 0], 'DD': [2, 2]}
- **rho**: 20
- **budgets**: sync: 1 candidate eval/agent/round; async: fast agent 20, slow agent 1 (scheduled_budget, capped at policy-space size)
- **policy_grid**: 5x5, (p_C, p_D) in {0,0.25,0.5,0.75,1}^2, 25 policies
- **p_init**: 0.5
- **prior**: uniform over 25 policies
- **hazard_h**: 0.08
- **tremble_epsilon**: 0.02
- **switching_cost_c_switch**: 0.35
- **horizon_T**: 240
- **planner_lookahead**: 12
- **planner_discount**: 0.95
- **delivery**: action at round t delivered at start of round t+1+d
- **belief_context**: fixed: likelihood context hist_self[send_round-1-d]
- **planner_canonical**: delayaware: lagged-reaction rollout (sim.delayed_markov_expected_payoff)
- **planner_ablation**: zerodelay: original zero-delay Markov rollout
- **populations**: {'cooperative': [['TFT', 'TFT'], ['ALL_C', 'TFT'], ['GENEROUS', 'TFT'], ['CAUTIOUS', 'CAUTIOUS']], 'symmetric': [['ALL_C', 'ALL_C'], ['ALL_D', 'ALL_D'], ['TFT', 'TFT'], ['GENEROUS', 'GENEROUS'], ['CAUTIOUS', 'CAUTIOUS']]}
- **pairing**: pair i: seed=550000+i, init=inits[i%len], fast role alternates in blocks of len(inits); same i in every cell; async and sync share seed/init/role
- **n_pairs_per_cell**: 500
- **seed_range**: [550000, 550499]
