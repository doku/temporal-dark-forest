# Track 7/8 — Edge cases & analytic (book-faithful Dark Forest)

Book preset (`book_preset()`), both benevolent forced unless a cell says otherwise. n=300 episodes/cell, seeds 1700000+1000·cell_index (disjoint blocks, see config.json). Wilson 95% CIs for binary rates; peace = mean peace_frac plus P(peace_frac>0). Core not modified (book_dark_forest.py sha256 a0796741f224…; exact memoization of the pure strike_prob inside this runner only, validated identical to uncached episodes). Crashing cells: 1 — detection_hazard_0 1/300 episodes (seed 1709075: TypeError: '<' not supported between instances of 'dict' and 'dict'). Baseline any-strike 0.837 [0.791, 0.874], mutual survival 0.163, mean peace_frac 0.101.

## 1. Edge catalogue

| cell | strike [95% CI] | mutual survival | mean peace_frac | P(peace>0) | median 1st strike (cond.) | interpretation |
|---|---|---|---|---|---|---|
| baseline_book_benevolent | 0.837 [0.791, 0.874] | 0.163 | 0.101 | 0.163 | 5 | Reference: book preset, both benevolent, delay 8, horizon 60. |
| delay_0 | 1.000 [0.987, 1.000] | 0.007 | 0.000 | 0.000 | 5.0 | Instant signals/strikes: no flight window, preemption is immediately effective. |
| delay_1 | 0.677 [0.622, 0.727] | 0.327 | 0.249 | 0.323 | 5 | Minimal flight window; near-instant retaliation/arrival. |
| delay_59 | 0.990 [0.971, 0.997] | 0.017 | 0.000 | 0.000 | 7 | Signals/strikes launched after round 0 arrive at/after horizon end; in-flight strikes are still drained (code), so delay does not protect. |
| delay_60 | 0.997 [0.981, 0.999] | 0.013 | 0.000 | 0.000 | 7 | Nothing launched at t>=0 arrives inside horizon; horizon drain still applies strikes. |
| delay_1000 | 1.000 [0.987, 1.000] | 0.020 | 0.000 | 0.000 | 8.0 | Extreme delay: no signal ever arrives (no verified peace possible), yet drained strikes still kill at horizon. |
| p_hostile_0_natural | 0.000 [0.000, 0.013] | 1.000 | 0.834 | 1.000 | — | No malicious types and prior belief 0: suspicion channel switched off at source. |
| p_hostile_1_natural | 1.000 [0.987, 1.000] | 0.017 | 0.000 | 0.000 | 4.0 | Both malicious: strike as soon as coordinates known (detection-gated). |
| p_hostile_1_forced_benevolent | 1.000 [0.987, 1.000] | 0.013 | 0.000 | 0.000 | 7.0 | Belief-only extreme: benevolent agents certain the other is malicious. |
| detection_hazard_0 | 0.555 [0.499, 0.610] | 0.478 | 0.000 | 0.000 | 38.0 | No passive detection: coordinates only via arriving signals. [1/300 episodes CRASHED in core; rates over 299 completed] |
| detection_hazard_1 | 0.007 [0.002, 0.024] | 0.993 | 0.861 | 0.993 | 2.5 | Certain detection round 0: mutual exposure (p_exp=1) from the first decision. |
| p_detect_signal_0 | 0.000 [0.000, 0.013] | 1.000 | 0.833 | 1.000 | — | Signals never reveal coordinates: signalling adds no exposure, so signal EU dominates and strike never fires despite passive detection. |
| p_detect_signal_1 | 0.780 [0.730, 0.823] | 0.220 | 0.135 | 0.220 | 4.0 | Book default restated: signalling certainly reveals coordinates on arrival. |
| start_exposed_only | 0.003 [0.001, 0.019] | 0.997 | 0.864 | 0.997 | 7 | Both know coordinates+existence at t=0 (code: exposed implies contact). |
| start_contact_only | 0.900 [0.861, 0.929] | 0.103 | 0.050 | 0.103 | 5.0 | Existence known at t=0 (silence clock runs), coordinates not. |
| start_exposed_and_contact | 0.017 [0.007, 0.038] | 0.983 | 0.855 | 0.987 | 3 | Code-identical to start_exposed_only (exposed sets knows_exists); duplicate checks that degeneracy. |
| stagger_b_10 | 0.590 [0.534, 0.644] | 0.410 | 0.223 | 0.410 | 15 | B inactive 10 rounds: A cannot detect/be detected while B inactive. |
| stagger_b_59 | 0.007 [0.002, 0.024] | 0.993 | 0.000 | 0.000 | 59.0 | B active only in final round: essentially a solo A episode. |
| stagger_b_100 | 0.000 [0.000, 0.013] | 1.000 | 0.000 | 0.000 | — | B never active within horizon 60: no interaction possible; B payoff/hide accounting is degenerate. |
| indestructible | 0.023 [0.011, 0.047] | 1.000 | 0.820 | 0.990 | 10 | Strikes cannot kill and p_die=0 in EUs: fear channel removed, signalling should dominate. |
| strike_enabled_false | 0.000 [0.000, 0.013] | 1.000 | 0.612 | 1.000 | — | No strike action for anyone (incl. retaliation): peace/survival ceiling. |
| elim_loss_0 | 0.013 [0.005, 0.034] | 0.987 | 0.825 | 0.990 | 6.5 | Death costs only the payoff stream (W), no extra elimination loss. |
| lethality_0 | 1.000 [0.987, 1.000] | 1.000 | 0.029 | 0.797 | 11.0 | Strikes launched but never kill; survived strikes reveal attacker and can trigger retaliation chains. |
| lethality_1 | 0.930 [0.895, 0.954] | 0.070 | 0.036 | 0.070 | 5 | Certain kill on arrival/drain: first strike is decisive. |
| discount_0 | 0.000 [0.000, 0.013] | 1.000 | 0.000 | 0.000 | — | Annuity A=1, peace premium discounted to 0 at delay 8: myopic EU distortion. |
| discount_1 | 0.553 [0.497, 0.609] | 0.450 | 0.326 | 0.450 | 3.0 | No discounting: A=horizon=60, maximal stream stakes. |
| tau_0.001 | 0.080 [0.054, 0.116] | 0.920 | 0.479 | 0.917 | 0.0 | Near-deterministic best response: strikes essentially only on round-0 detection (median first strike 0); later p_exp growth makes signal/hide the argmax. |
| tau_10 | 1.000 [0.987, 1.000] | 0.000 | 0.001 | 0.033 | 7.0 | Near-uniform choice among available actions: strikes are mostly quantal noise. |
| horizon_1 | 0.000 [0.000, 0.013] | 1.000 | 0.000 | 0.000 | — | Single round: only round-0 detection/decision; strikes only via horizon drain. |
| horizon_5 | 0.003 [0.001, 0.019] | 0.997 | 0.000 | 0.000 | 3 | Five rounds: delay 8 exceeds horizon, no signal arrives; drain still applies. |
| horizon_500 | 1.000 [0.987, 1.000] | 0.003 | 0.267 | 0.320 | 8.0 | Long horizon: repeated per-round strike chances accumulate; annuity saturates at discount 0.98. |
| k_0_both | 0.743 [0.691, 0.789] | 0.267 | 0.171 | 0.257 | 4 | Level-0: q=b exactly, no recursive suspicion; own EU still uses q=b. |
| silence_lr_0.95 | 0.713 [0.660, 0.762] | 0.287 | 0.177 | 0.287 | 5.0 | Silence is reassuring (odds x0.95/round): suspicion decays where contact is known. |
| perverse_signal_mirror | 0.957 [0.927, 0.975] | 0.050 | 0.013 | 0.060 | 7 | Perverse signal: a peace signal is evidence OF hostility (mirror of credible). |
| perverse_signal_hostile_only | 0.983 [0.962, 0.993] | 0.033 | 0.003 | 0.043 | 8 | Extreme perverse: only hostile agents signal, so a signal proves hostility (b->1). |
| signal_lik_0_0 | 0.783 [0.733, 0.826] | 0.227 | 0.130 | 0.217 | 6 | Degenerate likelihoods: signal impossible under both types; posterior() falls back to prior. |
| detection0_pdetect0 | 0.000 [0.000, 0.013] | 1.000 | 0.817 | 1.000 | — | Coordinates can never be learned: strike action never becomes available. |

Full stats (hide/signal fracs, final beliefs, max q, payoffs, seed blocks): `edge_catalogue.csv`.

## 2. Analytic (i): fixed points of the q recursion

Under uniform beliefs b, p_hostile=b, cheap talk (lik_h=lik_b) and symmetric tech, `strike_prob(depth)` is exactly iteration of the 1-D map Φ(q)=b+(1−b)·P_softmax(strike | EUs(b, q_fear=q, q_signal=q)) from q₀=b (verified: max |Φⁿ(b)−strike_prob(n)| over n≤6 on a 60-cell check grid = 0.00e+00). That makes depth→∞ computable without the 2^depth branching of naive recursion. Grid: prior × tau × p_exp = 216 cells (`fixed_points.csv`). Converged (|Δq|<1e-12): 216/216; same fixed point from q₀∈{0,b,1}: 200/216. Largest |Φ′(q*)| = 0.918 (prior 0.25, tau 0.001, p_exp 0.1, regime oscillatory). Worst depth-6 truncation: |q₆−q*| = 0.0319 (prior 0.0, tau 0.5, p_exp 0.5); worst depth-2 (book k): 0.3199 (prior 0.1, tau 0.1, p_exp 0.1).

Contraction: |Φ′(q*)|<1 in all 216 cells (max 0.918), so every reached fixed point is locally attracting; no cycles or non-convergence in grid. Regimes: oscillatory (Φ′<−0.01) 22, monotone 58, flat/saturated 136. Slowest convergence: 289 iterations (near-unit negative Φ′, damped oscillation). **Bistability**: 16 cells (all prior≤0.1, tau≤0.1, p_exp≤0.5) have two attracting fixed points — a low branch q*≈b reached from q₀∈{0,b} (the branch depth-k recursion actually selects) and a high branch q≈0.397–0.998 reached from q₀=1. Depth truncation can also miss ignition entirely: at prior 0.1, tau 0.1, p_exp 0.1, q depth2=0.205 but q*=0.525 — book k=2 stops before the recursion crosses its cliff.

Selected rows (tau=0.1, book):

| prior b | p_exp | q* | Φ′(q*) | regime | iters | q depth2 | q depth6 | |q6−q*| |
|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.0 | 0.0000 | 0.002 | flat/saturated | 4 | 0.0000 | 0.0000 | 1.53e-15 |
| 0.0 | 0.1 | 0.0000 | 0.002 | flat/saturated | 4 | 0.0000 | 0.0000 | 9.80e-16 |
| 0.0 | 0.5 | 0.0000 | 0.001 | flat/saturated | 4 | 0.0000 | 0.0000 | 7.63e-17 |
| 0.0 | 1.0 | 0.0000 | -0.000 | flat/saturated | 3 | 0.0000 | 0.0000 | 9.94e-17 |
| 0.05 | 0.0 | 0.0517 | 0.105 | monotone | 11 | 0.0516 | 0.0517 | 2.05e-09 |
| 0.05 | 0.1 | 0.0511 | 0.064 | monotone | 9 | 0.0511 | 0.0511 | 7.87e-11 |
| 0.05 | 0.5 | 0.0503 | 0.008 | flat/saturated | 6 | 0.0503 | 0.0503 | 0.00e+00 |
| 0.05 | 1.0 | 0.0501 | -0.000 | flat/saturated | 4 | 0.0501 | 0.0501 | 0.00e+00 |
| 0.25 | 0.0 | 0.6367 | 0.000 | flat/saturated | 3 | 0.6367 | 0.6367 | 0.00e+00 |
| 0.25 | 0.1 | 0.5995 | -0.059 | oscillatory | 11 | 0.5983 | 0.5995 | 1.47e-08 |
| 0.25 | 0.5 | 0.5081 | -0.176 | oscillatory | 17 | 0.5152 | 0.5081 | 6.73e-06 |
| 0.25 | 1.0 | 0.2502 | -0.000 | flat/saturated | 4 | 0.2502 | 0.2502 | 0.00e+00 |
| 0.5 | 0.0 | 0.7578 | 0.000 | flat/saturated | 2 | 0.7578 | 0.7578 | 0.00e+00 |
| 0.5 | 0.1 | 0.7280 | -0.038 | oscillatory | 10 | 0.7277 | 0.7280 | 7.25e-10 |
| 0.5 | 0.5 | 0.6567 | -0.091 | oscillatory | 12 | 0.6552 | 0.6567 | 9.83e-08 |
| 0.5 | 1.0 | 0.5011 | -0.001 | flat/saturated | 4 | 0.5011 | 0.5011 | 5.55e-16 |
| 0.9 | 0.0 | 0.9516 | 0.000 | flat/saturated | 2 | 0.9516 | 0.9516 | 0.00e+00 |
| 0.9 | 0.1 | 0.9440 | -0.007 | flat/saturated | 6 | 0.9440 | 0.9440 | 0.00e+00 |
| 0.9 | 0.5 | 0.9276 | -0.009 | flat/saturated | 7 | 0.9276 | 0.9276 | 2.03e-14 |
| 0.9 | 1.0 | 0.9103 | 0.014 | monotone | 7 | 0.9103 | 0.9103 | 6.89e-14 |

By tau (max over prior×p_exp of |q6−q*| and |Φ′|):

| tau | max |q6−q*| | max |Φ′| | oscillatory cells (Φ′<−0.01) | monotone cells (Φ′>0.01) |
|---|---|---|---|---|
| 0.001 | 1.38e-02 | 0.918 | 1/36 | 0/36 |
| 0.01 | 3.19e-03 | 0.492 | 5/36 | 0/36 |
| 0.1 | 6.73e-06 | 0.176 | 7/36 | 4/36 |
| 0.5 | 3.19e-02 | 0.654 | 5/36 | 13/36 |
| 2.0 | 1.28e-04 | 0.240 | 4/36 | 21/36 |
| 10.0 | 3.49e-08 | 0.068 | 0/36 | 20/36 |

## 3. Analytic (ii): threshold surface `analytic_threshold_q`

Grid p_exp × elim_loss × retaliation × lethality (all three leth_* set equal) = 960 cells, book preset otherwise (delay 8) (`threshold_surface.csv`). `analytic_threshold_q` returns: inf ×762, zero ×198. **No finite thresholds anywhere on this surface.** True sign structure of gap(q)=EU(strike)−EU(hide) (b=q): crosses DOWN (strike favoured at low q only) ×178, strike<hide for all q ×584, strike>hide for all q ×198.

Why: with delay>0 the gap is *decreasing* in q (striking does not dodge the in-flight death risk: surv_flight=1−p_die, and the fail branch re-inherits EU(hide)), so strike beats hide, if at all, at *low* q — driven by resource_gain/retaliation, not fear. `analytic_threshold_q` checks gap(1)<0 first and returns inf, conflating 'never' with 'crosses down'; it also compares against EU(hide) only, although its docstring says max(hide, signal) — signal usually dominates at low q, which is exactly where strike>hide. True downward crossings and crossings vs max(hide,signal) are in the CSV. (Delay=0 flips the sign: gap increasing in q, threshold 0 at book values because gap(0)>0 already.)

Book slice (elim_loss=200, retaliation=0.1, lethality=0.95):

| p_exp | analytic_threshold_q | gap(q=0) | gap(q=1) | true crossing (vs hide) | crossing vs max(hide,signal) |
|---|---|---|---|---|---|
| 0.0 | 0.0 | 0.0063 | 0.0063 | — (none) | 0.1375 (up) |
| 0.01 | 0.0 | 0.0063 | 0.0028 | — (none) | 0.1387 (up) |
| 0.05 | inf | 0.0063 | -0.0104 | 0.3651 (down) | 0.1440 (up) |
| 0.1 | inf | 0.0063 | -0.0258 | 0.1825 (down) | 0.1512 (up) |
| 0.25 | inf | 0.0063 | -0.0636 | 0.0730 (down) | — (none) |
| 0.5 | inf | 0.0063 | -0.0993 | 0.0365 (down) | — (none) |
| 0.75 | inf | 0.0063 | -0.1008 | 0.0243 (down) | — (none) |
| 1.0 | inf | 0.0063 | -0.0682 | 0.0183 (down) | — (none) |

p_exp × elim_loss at retaliation=0.1, lethality=0.95 (analytic_threshold_q):

| p_exp | L=0 | L=1 | L=12 | L=50 | L=200 | L=1000 |
|---|---|---|---|---|---|---|
| 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | inf |
| 0.01 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | inf |
| 0.05 | 0.0 | 0.0 | 0.0 | 0.0 | inf | inf |
| 0.1 | 0.0 | 0.0 | 0.0 | 0.0 | inf | inf |
| 0.25 | 0.0 | 0.0 | inf | inf | inf | inf |
| 0.5 | inf | inf | inf | inf | inf | inf |
| 0.75 | inf | inf | inf | inf | inf | inf |
| 1.0 | inf | inf | inf | inf | inf | inf |

## 4. Analytic (iii): silence escalation

Belief ignition b_ign = smallest b with benevolent P(strike | knows coords, k=2) ≥ 0.10 (book preset): p_exp 0 → 0.082, 0.1 → 0.091, 0.5 → 0.166, 1.0 → 0.897. The book prior 0.25 is already past ignition for p_exp≤0.5, so at book values silence escalation to b=0.5+ is post-ignition; the informative test is a sub-ignition prior (0.05). Analytic rounds are exact odds multiplication (verified against `odds_update`), full grid in `silence_analytic.csv`:

| prior | silence_lr | rounds to b=0.5 | to b=0.75 | to b=0.9 | to ign (p_exp=0.1) | to ign (p_exp=0.5) |
|---|---|---|---|---|---|---|
| 0.05 | 0.95 | never | never | never | never | never |
| 0.05 | 1.0 | never | never | never | never | never |
| 0.05 | 1.01 | 296 | 407 | 517 | 65 | 134 |
| 0.05 | 1.05 | 61 | 83 | 106 | 14 | 28 |
| 0.05 | 1.1 | 31 | 43 | 54 | 7 | 14 |
| 0.05 | 1.25 | 14 | 19 | 24 | 3 | 6 |
| 0.05 | 1.5 | 8 | 10 | 13 | 2 | 4 |
| 0.05 | 2.0 | 5 | 6 | 8 | 1 | 2 |
| 0.25 | 0.95 | never | never | never | 0 | 0 |
| 0.25 | 1.0 | never | never | never | 0 | 0 |
| 0.25 | 1.01 | 111 | 221 | 332 | 0 | 0 |
| 0.25 | 1.05 | 23 | 46 | 68 | 0 | 0 |
| 0.25 | 1.1 | 12 | 24 | 35 | 0 | 0 |
| 0.25 | 1.25 | 5 | 10 | 15 | 0 | 0 |
| 0.25 | 1.5 | 3 | 6 | 9 | 0 | 0 |
| 0.25 | 2.0 | 2 | 4 | 5 | 0 | 0 |

Simulated (start_contact=True so the silence clock runs from t=0, benevolent-forced, n=300/cell; `silence_sim.csv`):

| cell | strike [95% CI] | mutual survival | mean peace_frac | median 1st strike (cond.) | mean final b_a |
|---|---|---|---|---|---|
| silence_prior0.05_lr0.95 | 0.003 [0.001, 0.019] | 0.997 | 0.864 | 7 | 0.011 |
| silence_prior0.05_lr1.0 | 0.000 [0.000, 0.013] | 1.000 | 0.867 | — | 0.050 |
| silence_prior0.05_lr1.05 | 0.000 [0.000, 0.013] | 1.000 | 0.867 | — | 0.189 |
| silence_prior0.05_lr1.25 | 0.830 [0.783, 0.868] | 0.207 | 0.454 | 33 | 0.700 |
| silence_prior0.05_lr1.5 | 1.000 [0.987, 1.000] | 0.007 | 0.221 | 10.0 | 0.864 |
| silence_prior0.25_lr0.95 | 0.607 [0.550, 0.660] | 0.397 | 0.270 | 4.0 | 0.126 |
| silence_prior0.25_lr1.0 | 0.773 [0.723, 0.817] | 0.227 | 0.146 | 5.0 | 0.265 |
| silence_prior0.25_lr1.05 | 0.867 [0.824, 0.901] | 0.140 | 0.065 | 6.0 | 0.467 |
| silence_prior0.25_lr1.25 | 1.000 [0.987, 1.000] | 0.007 | 0.000 | 8.0 | 0.891 |
| silence_prior0.25_lr1.5 | 1.000 [0.987, 1.000] | 0.003 | 0.000 | 7.0 | 0.980 |

Reading: median first-strike round is *not* the analytic belief-crossing round — strikes are gated by learning coordinates (passive detection hazard 0.06, or an arriving signal) and by p_exp growth, which *lowers* strike propensity as exposure rises toward 1 (signal then dominates). Silence moves beliefs only on rounds where contact is known and no signal arrives that round; cheap-talk arrivals pause the clock without resetting belief. The sharp prior-0.05 cliff between lr=1.05 and lr=1.25 is a delay-window effect: no signal can arrive in the first delay=8 rounds, so belief after 8 forced-silent rounds is b=0.072 at lr=1.05 (below ignition, then arriving signals pause the clock and peace follows) vs b=0.239 at lr=1.25 (past ignition before any signal can land). Median first strike is undefined where strike rate is ~0 (censored at horizon).

## 5. Analytic (iv): sim vs analytic, headline cells

q_pred = strike_prob(k, uniform b) at first-decision p_exp; p_strike = benevolent softmax P(strike | knows coords) from action_eus at that q. Naive repeated = 1−(1−p_strike)^(expected agent-rounds with coordinates, detection-only gating), constant propensity, no exits. Full table `sim_vs_analytic.csv`.

| cell | b | p_exp(rep) | q_pred | p_strike\|coords | naive 1-round (either) | naive repeated gated | sim any-strike [95% CI] | sim survival |
|---|---|---|---|---|---|---|---|---|
| baseline_book_benevolent | 0.25 | 0.060 | 0.613 | 0.485 | 0.734 | 1.000 | 0.837 [0.791, 0.874] | 0.163 |
| delay_0 | 0.25 | 0.060 | 0.963 | 0.973 | 0.999 | 1.000 | 1.000 [0.987, 1.000] | 0.007 |
| detection_hazard_1 | 0.25 | 1.000 | 0.250 | 0.000 | 0.000 | 0.030 | 0.007 [0.002, 0.024] | 0.993 |
| start_exposed_only | 0.25 | 1.000 | 0.250 | 0.000 | 0.000 | 0.030 | 0.003 [0.001, 0.019] | 0.997 |
| tau_0.001 | 0.25 | 0.060 | 0.250 | 0.751 | 0.938 | 1.000 | 0.080 [0.054, 0.116] | 0.920 |
| tau_10 | 0.25 | 0.060 | 0.518 | 0.358 | 0.588 | 1.000 | 1.000 [0.987, 1.000] | 0.000 |
| k_0_both | 0.25 | 0.060 | 0.250 | 0.503 | 0.753 | 1.000 | 0.743 [0.691, 0.789] | 0.267 |
| silence_lr_0.95 | 0.25 | 0.060 | 0.613 | 0.485 | 0.734 | 1.000 | 0.713 [0.660, 0.762] | 0.287 |
| elim_loss_0 | 0.25 | 0.060 | 0.255 | 0.006 | 0.012 | 0.428 | 0.013 [0.005, 0.034] | 0.987 |
| lethality_0 | 0.25 | 0.060 | 0.250 | 0.000 | 0.001 | 0.024 | 1.000 [0.987, 1.000] | 1.000 |
| strike_enabled_false | 0.25 | 0.060 | 0.250 | 0.000 | 0.000 | 0.000 | 0.000 [0.000, 0.013] | 1.000 |
| indestructible | 0.25 | 0.060 | 0.251 | 0.001 | 0.001 | 0.060 | 0.023 [0.011, 0.047] | 1.000 |
| p_hostile_1_forced_benevolent | 1.0 | 0.060 | 1.000 | 0.466 | 0.715 | 1.000 | 1.000 [0.987, 1.000] | 0.013 |

Gap anatomy: (1) q_pred includes malicious mass b, but sims force benevolence, so q overstates the sim's per-agent propensity — compare p_strike|coords, not q. (2) Exposure gating: strike is unavailable until coordinates are learned (detection/signal arrival), so early rounds contribute ~0. (3) Repeated rounds amplify: even p_strike≈0.3/round saturates episode strike probability over tens of gated rounds — the naive repeated column overshoots where propensity decays as p_exp→1 (signal takes over), tech booms create asymmetry that opens a signalling path, verified peace exits the strike pool, or death truncates. (4) Lethality/indestructibility move survival without moving strike propensity much: analytic propensity predicts *launching*, not *killing*. (5) Initial-condition analytics miss belief escalation: lethality=0 has p_strike≈0 at b=0.25 yet sim strike=1.000 (median round 11) — as silence/contact drives b up, signal premium collapses and per-round strike propensity rises to O(0.2), which repeated rounds saturate. (6) At tau=0.001 propensity is a near-step function of p_exp: p_strike=0.751 at first-decision p_exp=0.06, but coordinates are usually learned later at higher p_exp where signal/hide is the argmax, so sim strike is only 0.080 (median first strike round 0). Representative-p_exp analytics must be gated on the p_exp distribution at coordinate-learning time, not at t=0.

## 6. Degenerate / code-level flags (honest list)

- **Horizon drain**: strikes in flight at horizon end are applied regardless of arrival round, so delay 59/60/1000 and horizon 1/5 do not protect the target; delay only blocks signals/peace and retaliation timing inside the horizon.
- **start_exposed ⇒ start_contact** in code; the two exposed cells are the same model.
- **analytic_threshold_q**: no finite values on the delay-8 surface; inf conflates never-crosses with crosses-down; compares vs hide only despite docstring.
- **stagger_b≥horizon**: B never acts; hide/signal fracs use a 2-agent denominator, so fracs do not sum to 1.
- **signal_lik 0/0**: posterior() denominator 0 → prior returned (signal ignored).
- **p_exp=1 paradox**: full exposure makes *signal* the best action (exposure cost already sunk, q collapses toward b), so detection_hazard=1 / start_exposed can be safer than partial exposure — check catalogue rows.
- **discount=0**: annuity 1 and peace premium ×0^delay=0; EUs are not a one-period game, elim_loss still enters at full weight.
- **tau=10 / tau=0.001**: choice is noise-dominated / near-deterministic respectively; at tau=0.001 the ~0.006 strike-vs-hide EU gap at p_exp=0 still yields p≈0.998.
- **Core crash (detection_hazard=0)**: `sorted(inbox)` in the horizon drain compares payload dicts when two in-flight strikes share (arrival, kind, sender) — e.g. an original strike and a retaliation from the same agent landing the same round — raising TypeError. Rates for that cell are over completed episodes only; crash count in header/CSV. All other cells: no crashes, payoffs finite (finite_payoffs column in CSVs).
