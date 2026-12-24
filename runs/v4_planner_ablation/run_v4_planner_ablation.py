"""Track T6: delay-aware planner ablation + canonical v4 headline.

Cells (balanced_pie R=1.6, rho=20, horizon 240, fresh seeds 550000+i,
i=0..499, same pair i in every cell; init cycles through the population,
fast role alternates in blocks of len(inits), as in Track A):

  ablation : population {cooperative, symmetric} x delay {0,1,2}
             x planner {zerodelay, delayaware}, belief_context=fixed
  2x2 at d=2: additionally belief_context=legacy x planner
             {zerodelay, delayaware} for both populations, so the belief
             and planner contributions at d=2 separate on identical seeds.

Canonical v4 headline (declared here, before looking at results):
cooperative population, belief_context=fixed, planner=delayaware (the
correctly specified model on both dimensions), one sync baseline per
delay, Delta(d) = mean(async - sync mutual-cooperation rate), d in
{0,1,2}. Declared Holm family m=3: {Delta(0), Delta(2),
interaction Delta(2)-Delta(0)}; p-values are seed-clustered sign-flip
(stats_helper), CIs seed-clustered percentile bootstrap (B=10000).
All other cells/contrasts are ablation/robustness, reported with
unadjusted clustered CIs/p-values and labelled as such.

Planner optimization (exact, not an approximation): the stock
delay-aware evaluator calls sim.delayed_markov_expected_payoff once per
(candidate, opponent-policy) pair per evaluation -- 138k lru_cache calls
per async episode, ~1.3-1.6 s/episode warm at d=2 vs ~0.11 s zero-delay.
Here the payoff table is precomputed once, in the parent, by calling
that same function for every realizable (delay, my_tail, opp_last_obs,
candidate, opponent) combination (my_tail entries are -1 only as a
prefix, from sim.my_history_tail), and eval_pie_policy is replaced by a
table lookup that reproduces the original summation order exactly
(skip posterior mass < 1e-6, accumulate in opponent-index order,
subtract switching cost last). Equivalence is verified before the run
(eval-level over all realizable tails x opp_last x candidates with
several posteriors; episode-level exact dict equality, both beliefs,
both modes, d in {0,1,2}) and the check results are written to
equivalence_check.json. Any non-canonical evaluator parameter falls
back to the original eval_pie_policy.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import random
import statistics
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import archive_utils  # noqa: E402
import exp1_simulator as sim  # noqa: E402
import fixed_pie_stag_hunt as fp  # noqa: E402
import stats_helper as sh  # noqa: E402

OUT_ABL = Path(__file__).resolve().parent
OUT_HEAD = ROOT / "runs" / "v4_headline"
N_PAIRS = 500
SEED_BASE = 550000
DELAYS = (0, 1, 2)
POPULATIONS = {
    "cooperative": list(fp.INIT_PAIRS),
    "symmetric": [
        ("ALL_C", "ALL_C"),
        ("ALL_D", "ALL_D"),
        ("TFT", "TFT"),
        ("GENEROUS", "GENEROUS"),
        ("CAUTIOUS", "CAUTIOUS"),
    ],
}
# (belief, planner, delays)
CELL_GROUPS = (
    ("fixed", "zerodelay", DELAYS),
    ("fixed", "delayaware", DELAYS),
    ("legacy", "zerodelay", (2,)),
    ("legacy", "delayaware", (2,)),
)
CANONICAL = {"population": "cooperative", "belief_context": "fixed",
             "planner": "delayaware"}
BOOT_SEED = 20261223
N_BOOT = 10000

# Canonical conditions, verified against code (see REPORT.md for line refs).
CANONICAL_CONDITIONS = {
    "game": "balanced_pie Stag Hunt (fixed_pie_stag_hunt.run_pie_episode)",
    "pie_R": 1.6,
    "action_costs": {"C": 0.5, "D": 1.0},
    "base_payoffs": {"CC": [4, 4], "CD": [0, 3], "DC": [3, 0], "DD": [2, 2]},
    "rho": 20,
    "budgets": "sync: 1 candidate eval/agent/round; async: fast agent 20, "
               "slow agent 1 (scheduled_budget, capped at policy-space size)",
    "policy_grid": "5x5, (p_C, p_D) in {0,0.25,0.5,0.75,1}^2, 25 policies",
    "p_init": 0.5,
    "prior": "uniform over 25 policies",
    "hazard_h": 0.08,
    "tremble_epsilon": 0.02,
    "switching_cost_c_switch": 0.35,
    "horizon_T": 240,
    "planner_lookahead": 12,
    "planner_discount": 0.95,
    "delivery": "action at round t delivered at start of round t+1+d",
    "belief_context": "fixed: likelihood context hist_self[send_round-1-d]",
    "planner_canonical": "delayaware: lagged-reaction rollout "
                         "(sim.delayed_markov_expected_payoff)",
    "planner_ablation": "zerodelay: original zero-delay Markov rollout",
    "populations": {k: [list(p) for p in v] for k, v in POPULATIONS.items()},
    "pairing": "pair i: seed=550000+i, init=inits[i%len], fast role "
               "alternates in blocks of len(inits); same i in every cell; "
               "async and sync share seed/init/role",
    "n_pairs_per_cell": N_PAIRS,
    "seed_range": [SEED_BASE, SEED_BASE + N_PAIRS - 1],
}

# --------------------------------------------------------------------------
# Exact payoff table + fast evaluator
# --------------------------------------------------------------------------

_ORIG_EVAL = fp.eval_pie_policy
_TABLE: dict = {}  # (delay, my_tail, opp_last) -> tuple[cand][opp] floats
_TABLE_ZERO: dict = {}  # (my_last, opp_last) -> tuple[cand][opp] floats


def realizable_tails(delay: int):
    """All my_history_tail values: -1 prefix (rounds before 0), then 0/1."""
    length = 2 * delay + 1
    tails = []
    for n_missing in range(length + 1):
        for bits in itertools.product((0, 1), repeat=length - n_missing):
            tails.append((-1,) * n_missing + bits)
    return tails


def _build_block(task):
    delay, tail, opp_last = task
    pay = fp.expected_pie_payoffs(fp.PIE_REGIMES["balanced_pie"])
    n_pol = len(sim.POLICIES)
    return (delay, tail, opp_last), tuple(
        tuple(sim.delayed_markov_expected_payoff(
                  cand, opp, pay, delay, tail, opp_last, 12, 0.95, 0.02)
              for opp in range(n_pol))
        for cand in range(n_pol))


def build_table() -> dict:
    n_pol = len(sim.POLICIES)
    tasks = [(delay, tail, opp_last) for delay in DELAYS
             for tail in realizable_tails(delay) for opp_last in (-1, 0, 1)]
    with Pool(4) as pool:
        for key, block in pool.imap_unordered(_build_block, tasks):
            _TABLE[key] = block
    pie = fp.PIE_REGIMES["balanced_pie"]
    for my_last in (None, 0, 1):
        for opp_last in (None, 0, 1):
            _TABLE_ZERO[(my_last, opp_last)] = tuple(
                tuple(fp.markov_pie_payoff(cand, opp, my_last, opp_last,
                                           pie, 12, 0.95, 0.02)
                      for opp in range(n_pol))
                for cand in range(n_pol))
    return {f"d={delay}": {"tails": len(realizable_tails(delay)),
                           "entries": len(realizable_tails(delay)) * 3
                           * n_pol * n_pol}
            for delay in DELAYS}


def fast_eval_pie_policy(cand_idx, cur_idx, post, my_last, opp_last, pie,
                         lookahead=12, discount=0.95, tremble=0.02,
                         switching_cost=0.35, planner_delay_aware=False,
                         delay=0, my_tail=None):
    if (pie == fp.PIE_REGIMES["balanced_pie"]
            and lookahead == 12 and discount == 0.95 and tremble == 0.02):
        if planner_delay_aware and my_tail is not None:
            row = _TABLE.get((delay, my_tail,
                              -1 if opp_last is None else opp_last))
        elif not planner_delay_aware:
            row = _TABLE_ZERO.get((my_last, opp_last))
        else:
            row = None
        if row is not None:
            vals = row[cand_idx]
            val = 0.0
            for oi, prob in enumerate(post):
                if prob < 1e-6:
                    continue
                val += prob * vals[oi]
            if cand_idx != cur_idx:
                val -= switching_cost
            return val
    return _ORIG_EVAL(cand_idx, cur_idx, post, my_last, opp_last, pie,
                      lookahead=lookahead, discount=discount, tremble=tremble,
                      switching_cost=switching_cost,
                      planner_delay_aware=planner_delay_aware,
                      delay=delay, my_tail=my_tail)


def verify_equivalence() -> dict:
    """Eval-level (exhaustive tails) + episode-level exact equality."""
    rng = random.Random(550999)
    n_pol = len(sim.POLICIES)
    posteriors = []
    for _ in range(2):
        w = [rng.random() ** 3 for _ in range(n_pol)]
        s = sum(w)
        posteriors.append([x / s for x in w])
    posteriors.append([1.0 / n_pol] * n_pol)
    # one posterior with sub-1e-6 entries to exercise the skip branch
    sparse = [0.0] * n_pol
    sparse[3], sparse[17], sparse[24] = 0.7, 0.2999995, 5e-7
    posteriors.append(sparse)

    pie = fp.PIE_REGIMES["balanced_pie"]
    max_abs = 0.0
    n_eval = 0

    def cmp_eval(cand, cur, post, my_last, opp_last, **kw):
        nonlocal max_abs, n_eval
        a = _ORIG_EVAL(cand, cur, post, my_last, opp_last, pie, **kw)
        b = fast_eval_pie_policy(cand, cur, post, my_last, opp_last, pie, **kw)
        max_abs = max(max_abs, abs(a - b))
        n_eval += 1

    # delay-aware: every realizable tail x opp_last x candidate, one
    # posterior; remaining posteriors (incl. sparse/skip branch) on a
    # subset of tails. Table entries are direct calls to the original
    # payoff function, so tail coverage checks the indexing, posterior
    # coverage checks summation/skip/switching.
    for delay in DELAYS:
        tails = realizable_tails(delay)
        for tail in tails:
            for opp_last in (None, 0, 1):
                for cand in range(n_pol):
                    cmp_eval(cand, (cand + 7) % n_pol, posteriors[0],
                             tail[-1] if tail[-1] >= 0 else None, opp_last,
                             planner_delay_aware=True, delay=delay,
                             my_tail=tail)
        for tail in (tails[0], tails[len(tails) // 2], tails[-1]):
            for opp_last in (None, 0, 1):
                for post in posteriors[1:]:
                    for cand in range(n_pol):
                        cmp_eval(cand, cand, post,
                                 tail[-1] if tail[-1] >= 0 else None, opp_last,
                                 planner_delay_aware=True, delay=delay,
                                 my_tail=tail)
    # zero-delay: every (my_last, opp_last) x candidate x posterior
    for my_last in (None, 0, 1):
        for opp_last in (None, 0, 1):
            for post in posteriors:
                for cand in range(n_pol):
                    cmp_eval(cand, (cand + 7) % n_pol, post, my_last, opp_last,
                             planner_delay_aware=False)
    assert max_abs == 0.0, f"eval-level mismatch: max|diff|={max_abs}"

    # Episode-level: original vs table evaluator, exact dict equality;
    # plus d=0 delay-aware vs zero-delay planner.
    ep_cases = []
    for delay in DELAYS:
        for mode in ("sync", "async"):
            for belief in ("fixed", "legacy"):
                for aware in (True, False):
                    ep_cases.append((delay, mode, belief, aware,
                                     550000, "TFT", "TFT", "A"))
    ep_cases += [(2, "async", "fixed", True, 550001, "ALL_C", "TFT", "B"),
                 (2, "async", "legacy", True, 550123, "CAUTIOUS",
                  "CAUTIOUS", "A"),
                 (1, "async", "fixed", True, 550499, "GENEROUS", "TFT", "B")]
    for delay, mode, belief, aware, seed, ia, ib, role in ep_cases:
        kw = dict(belief_context=belief, planner_delay_aware=aware)
        fp.eval_pie_policy = _ORIG_EVAL
        r_orig = fp.run_pie_episode("balanced_pie", mode, 20, delay, role,
                                    ia, ib, seed, **kw)
        fp.eval_pie_policy = fast_eval_pie_policy
        r_fast = fp.run_pie_episode("balanced_pie", mode, 20, delay, role,
                                    ia, ib, seed, **kw)
        assert r_orig == r_fast, (delay, mode, belief, seed, r_orig, r_fast)
    d0_max = 0.0
    for mode in ("sync", "async"):
        for seed in (550000, 550001, 550123, 550499):
            r_aw = fp.run_pie_episode("balanced_pie", mode, 20, 0, "A",
                                      "TFT", "TFT", seed, belief_context="fixed",
                                      planner_delay_aware=True)
            r_zd = fp.run_pie_episode("balanced_pie", mode, 20, 0, "A",
                                      "TFT", "TFT", seed, belief_context="fixed",
                                      planner_delay_aware=False)
            d0_max = max(d0_max, abs(r_aw["mutual_coop_rate"]
                                     - r_zd["mutual_coop_rate"]))
    fp.eval_pie_policy = fast_eval_pie_policy
    return {
        "eval_level": {"n_comparisons": n_eval, "max_abs_diff": max_abs,
                       "scope": "delay-aware: all realizable tails x opp_last x 25 "
                                "candidates (1 posterior) + posterior subset; "
                                "zero-delay: all last-action pairs x 25 x 4 posteriors"},
        "episode_level": {"n_episodes_each": len(ep_cases),
                          "exact_dict_equality": True,
                          "scope": "d{0,1,2} x mode{sync,async} x "
                                   "belief{fixed,legacy} x planner{aware,zero} "
                                   "+ 3 extra delay-aware async cases"},
        "d0_delayaware_vs_zerodelay_max_mc_diff": d0_max,
    }


# --------------------------------------------------------------------------
# Run
# --------------------------------------------------------------------------

def run_pair(task):
    pop, delay, belief, planner, i = task
    inits = POPULATIONS[pop]
    init_a, init_b = inits[i % len(inits)]
    role = "A" if (i // len(inits)) % 2 == 0 else "B"
    seed = SEED_BASE + i
    kw = dict(belief_context=belief,
              planner_delay_aware=(planner == "delayaware"))
    ep_sync = fp.run_pie_episode("balanced_pie", "sync", 20, delay, role,
                                 init_a, init_b, seed, **kw)
    ep_async = fp.run_pie_episode("balanced_pie", "async", 20, delay, role,
                                  init_a, init_b, seed, **kw)
    mc_sync = float(ep_sync["mutual_coop_rate"])
    mc_async = float(ep_async["mutual_coop_rate"])
    return {
        "seed": seed, "init": f"{init_a}_{init_b}", "role": role,
        "delay": delay, "arm": f"{belief}_{planner}_{pop}",
        "population": pop, "belief_context": belief, "planner": planner,
        "mc_async": mc_async, "mc_sync": mc_sync,
        "diff": mc_async - mc_sync, "_i": i,
    }


FIELDS = ["seed", "init", "role", "delay", "arm", "population",
          "belief_context", "planner", "mc_async", "mc_sync", "diff"]


def write_csv(path: Path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: (repr(r[k]) if isinstance(r[k], float) else r[k])
                        for k in FIELDS})


def cell_rows(rows, pop, delay, belief, planner):
    return [r for r in rows if r["population"] == pop and r["delay"] == delay
            and r["belief_context"] == belief and r["planner"] == planner]


def contrast(rows_a, rows_b, label):
    """Paired per-i contrast diff_a - diff_b, clustered by seed."""
    a = {r["_i"]: r for r in rows_a}
    b = {r["_i"]: r for r in rows_b}
    assert set(a) == set(b)
    crows = [{"seed": a[i]["seed"], "diff": a[i]["diff"] - b[i]["diff"]}
             for i in sorted(a)]
    est = sh.clustered_bootstrap_ci(crows, n_boot=N_BOOT, seed=BOOT_SEED)
    p, method = sh.sign_flip_p([r["diff"] for r in crows],
                               clusters=[r["seed"] for r in crows],
                               seed=BOOT_SEED)
    return {"label": label, "n": len(crows),
            "clustered_bootstrap": est.as_dict(),
            "sign_flip_clustered": {"p": p, "method": method},
            "sd_contrast": statistics.stdev([r["diff"] for r in crows]),
            "frac_pairs_identical": statistics.fmean(
                1.0 if r["diff"] == 0.0 else 0.0 for r in crows)}


def _cell_summary_task(task):
    key, sub = task
    diffs = [r["diff"] for r in sub]
    p, method = sh.sign_flip_p(diffs, clusters=[r["seed"] for r in sub],
                               seed=BOOT_SEED)
    return key, {
        "n_pairs": len(sub), "n_seeds": len({r["seed"] for r in sub}),
        "mean_diff": statistics.fmean(diffs),
        "median_diff": statistics.median(diffs),
        "sd_diff": statistics.stdev(diffs),
        "mean_mc_async": statistics.fmean(r["mc_async"] for r in sub),
        "mean_mc_sync": statistics.fmean(r["mc_sync"] for r in sub),
        "normal_iid": sh.mean_ci_normal(diffs).as_dict(),
        "bootstrap_clustered_by_seed": sh.clustered_bootstrap_ci(
            sub, n_boot=N_BOOT, seed=BOOT_SEED).as_dict(),
        "wilcoxon": sh.wilcoxon_signed_rank(diffs),
        "sign_flip_clustered": {"p": p, "method": method},
    }


def _contrast_task(task):
    key, rows_a, rows_b, label = task
    return key, contrast(rows_a, rows_b, label)


def _interaction_task(task):
    key, rows, arm = task
    res = sh.interaction_test(rows, delay_low=0, delay_high=2, arm=arm,
                              n_boot=N_BOOT, seed=BOOT_SEED)
    return key, res.as_dict()


def main(check_only: bool = False):
    t_start = time.time()
    t0 = time.time()
    table_stats = build_table()
    table_sec = time.time() - t0
    print(f"table built in {table_sec:.1f}s: {table_stats}", flush=True)
    t0 = time.time()
    equiv = verify_equivalence()
    equiv["table"] = table_stats
    equiv["table_build_seconds"] = table_sec
    equiv["verify_seconds"] = time.time() - t0
    print(f"equivalence OK in {equiv['verify_seconds']:.1f}s: "
          f"eval n={equiv['eval_level']['n_comparisons']} "
          f"max|diff|={equiv['eval_level']['max_abs_diff']}, "
          f"episodes exact, d0 aware-vs-zero max MC diff="
          f"{equiv['d0_delayaware_vs_zerodelay_max_mc_diff']}", flush=True)
    if check_only:
        # timing probe with table evaluator
        for delay in DELAYS:
            for mode in ("sync", "async"):
                t0 = time.time()
                for s in range(550000, 550010):
                    fp.run_pie_episode("balanced_pie", mode, 20, delay, "A",
                                       "TFT", "TFT", s, belief_context="fixed",
                                       planner_delay_aware=True)
                print(f"probe d={delay} {mode} delayaware: "
                      f"{(time.time()-t0)/10:.3f}s/ep")
        return

    (OUT_ABL / "equivalence_check.json").write_text(
        json.dumps(equiv, indent=2) + "\n")

    tasks = []
    for i in range(N_PAIRS):  # interleave cells for load balance
        for pop in POPULATIONS:
            for belief, planner, delays in CELL_GROUPS:
                for delay in delays:
                    tasks.append((pop, delay, belief, planner, i))
    print(f"{len(tasks)} pairs ({2*len(tasks)} episodes)", flush=True)
    t0 = time.time()
    rows = []
    with Pool(4) as pool:
        for k, row in enumerate(pool.imap_unordered(run_pair, tasks,
                                                    chunksize=5), 1):
            rows.append(row)
            if k % 1000 == 0:
                print(f"  {k}/{len(tasks)} pairs, {time.time()-t0:.0f}s",
                      flush=True)
    run_sec = time.time() - t0
    rows.sort(key=lambda r: (r["population"], r["belief_context"],
                             r["planner"], r["delay"], r["_i"]))
    print(f"run done: {len(rows)} pairs in {run_sec:.1f}s", flush=True)

    OUT_HEAD.mkdir(parents=True, exist_ok=True)
    write_csv(OUT_ABL / "pair_deltas.csv", rows)
    head_rows = [r for r in rows if r["population"] == "cooperative"
                 and r["belief_context"] == "fixed"]
    write_csv(OUT_HEAD / "pair_deltas.csv", head_rows)

    # ---- per-cell summaries (stats_helper) ----
    cell_tasks = []
    for pop in POPULATIONS:
        for belief, planner, delays in CELL_GROUPS:
            for delay in delays:
                sub = cell_rows(rows, pop, delay, belief, planner)
                assert len(sub) == N_PAIRS
                cell_tasks.append((f"{pop}|d={delay}|{belief}|{planner}", sub))
    with Pool(4) as pool:
        cells = dict(pool.imap_unordered(_cell_summary_task, cell_tasks))

    # ---- paired contrasts ----
    contrast_tasks = []
    for pop in POPULATIONS:
        for delay in DELAYS:  # planner effect under fixed beliefs
            contrast_tasks.append((
                f"planner_aware_minus_zero|{pop}|d={delay}|fixed",
                cell_rows(rows, pop, delay, "fixed", "delayaware"),
                cell_rows(rows, pop, delay, "fixed", "zerodelay"),
                "Delta(delayaware) - Delta(zerodelay), fixed beliefs"))
        # d=2 2x2 separation
        contrast_tasks.append((
            f"planner_aware_minus_zero|{pop}|d=2|legacy",
            cell_rows(rows, pop, 2, "legacy", "delayaware"),
            cell_rows(rows, pop, 2, "legacy", "zerodelay"),
            "Delta(delayaware) - Delta(zerodelay), legacy beliefs, d=2"))
        for planner in ("zerodelay", "delayaware"):
            contrast_tasks.append((
                f"belief_fixed_minus_legacy|{pop}|d=2|{planner}",
                cell_rows(rows, pop, 2, "fixed", planner),
                cell_rows(rows, pop, 2, "legacy", planner),
                "Delta(fixed) - Delta(legacy) beliefs, d=2"))
        # planner x belief interaction at d=2 (difference of planner effects)
        fa = {r["_i"]: r for r in cell_rows(rows, pop, 2, "fixed", "delayaware")}
        fz = {r["_i"]: r for r in cell_rows(rows, pop, 2, "fixed", "zerodelay")}
        la = {r["_i"]: r for r in cell_rows(rows, pop, 2, "legacy", "delayaware")}
        lz = {r["_i"]: r for r in cell_rows(rows, pop, 2, "legacy", "zerodelay")}
        contrast_tasks.append((
            f"planner_x_belief_interaction|{pop}|d=2",
            [{"_i": i, "seed": fa[i]["seed"],
              "diff": (fa[i]["diff"] - fz[i]["diff"])}
             for i in sorted(fa)],
            [{"_i": i, "seed": fa[i]["seed"],
              "diff": (la[i]["diff"] - lz[i]["diff"])}
             for i in sorted(fa)],
            "(aware-zero|fixed) - (aware-zero|legacy), d=2"))

    with Pool(4) as pool:
        contrasts = dict(pool.imap_unordered(_contrast_task, contrast_tasks))

    # ---- interactions Delta(2)-Delta(0), fixed beliefs ----
    interaction_tasks = [
        (f"{pop}|fixed|{planner}",
         [r for r in rows if r["arm"] == f"fixed_{planner}_{pop}"],
         f"fixed_{planner}_{pop}")
        for pop in POPULATIONS for planner in ("zerodelay", "delayaware")]
    with Pool(4) as pool:
        interactions = dict(pool.imap_unordered(_interaction_task,
                                                interaction_tasks))

    # ---- canonical headline + declared Holm family m=3 ----
    canon_arm = "fixed_delayaware_cooperative"
    p_family = {
        "Delta(0)": cells["cooperative|d=0|fixed|delayaware"]
                    ["sign_flip_clustered"]["p"],
        "Delta(2)": cells["cooperative|d=2|fixed|delayaware"]
                    ["sign_flip_clustered"]["p"],
        "interaction_Delta(2)-Delta(0)":
            interactions["cooperative|fixed|delayaware"]["p_sign_flip"],
    }
    holm = sh.holm_adjust(p_family, alpha=0.05)
    headline = {
        "canonical": CANONICAL,
        "canonical_conditions": CANONICAL_CONDITIONS,
        "arm": canon_arm,
        "delta_by_delay": {
            f"d={d}": cells[f"cooperative|d={d}|fixed|delayaware"]
            for d in DELAYS},
        "interaction_d2_minus_d0":
            interactions["cooperative|fixed|delayaware"],
        "declared_holm_family": {
            "m": 3,
            "members": list(p_family),
            "p_value_source": "seed-clustered sign-flip (stats_helper); "
                              "Delta(1) is reported descriptively, outside "
                              "the declared family",
            "results": holm,
        },
        "comparator_zerodelay_cooperative": {
            f"d={d}": cells[f"cooperative|d={d}|fixed|zerodelay"]
            for d in DELAYS},
        "comparator_zerodelay_interaction":
            interactions["cooperative|fixed|zerodelay"],
        "robustness_symmetric_delayaware": {
            f"d={d}": cells[f"symmetric|d={d}|fixed|delayaware"]
            for d in DELAYS},
        "robustness_symmetric_interaction":
            interactions["symmetric|fixed|delayaware"],
        "note": "One sync baseline per (population, belief, planner, delay) "
                "cell, paired on seed/init/role; no splicing across "
                "experiments. Cluster = seed (500 clusters, 1 pair per "
                "seed per cell; same seed reused across cells, which the "
                "paired contrasts and interaction exploit).",
    }
    (OUT_HEAD / "summary.json").write_text(json.dumps(headline, indent=2) + "\n")

    summary = {
        "config": CANONICAL_CONDITIONS,
        "canonical_headline": CANONICAL,
        "declared_holm_family_m": 3,
        "equivalence_check": equiv,
        "elapsed_seconds": {"table_build": table_sec, "run": run_sec,
                            "total": time.time() - t_start},
        "cells": cells,
        "paired_contrasts": contrasts,
        "interactions_fixed_beliefs": interactions,
        "headline_holm": holm,
    }
    (OUT_ABL / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    archive_utils.write_config(
        OUT_ABL, script="runs/v4_planner_ablation/run_v4_planner_ablation.py",
        params={"canonical_conditions": CANONICAL_CONDITIONS,
                "cell_groups": [[b, p, list(ds)] for b, p, ds in CELL_GROUPS],
                "canonical_headline": CANONICAL,
                "declared_holm_family": list(p_family),
                "bootstrap": {"B": N_BOOT, "seed": BOOT_SEED,
                              "cluster": "seed"}},
        seed_ranges={"pairs": [SEED_BASE, SEED_BASE + N_PAIRS - 1]},
        outputs=["pair_deltas.csv", "summary.json", "equivalence_check.json",
                 "../v4_headline/pair_deltas.csv",
                 "../v4_headline/config.json", "../v4_headline/summary.json",
                 "../v4_headline/headline_table.md"])
    archive_utils.write_config(
        OUT_HEAD, script="runs/v4_planner_ablation/run_v4_planner_ablation.py",
        params={"canonical_conditions": CANONICAL_CONDITIONS,
                "canonical_headline": CANONICAL,
                "pair_deltas_scope": "cooperative population, fixed beliefs, "
                                     "both planners, d in {0,1,2} (canonical "
                                     "arm fixed_delayaware_cooperative; "
                                     "zerodelay rows are the ablation "
                                     "comparator)",
                "declared_holm_family": list(p_family),
                "bootstrap": {"B": N_BOOT, "seed": BOOT_SEED,
                              "cluster": "seed"}},
        seed_ranges={"pairs": [SEED_BASE, SEED_BASE + N_PAIRS - 1]},
        outputs=["pair_deltas.csv", "summary.json", "headline_table.md"])

    # ---- headline table (markdown) ----
    def fmt_cell(key):
        c = cells[key]
        e = c["bootstrap_clustered_by_seed"]
        return (f"{e['estimate']:+.4f} [{e['lo']:+.4f}, {e['hi']:+.4f}]",
                f"{c['mean_mc_sync']:.3f}", f"{c['mean_mc_async']:.3f}",
                c["sign_flip_clustered"]["p"])

    lines = [
        "# Canonical v4 headline — Temporal Dark Forest (Track T6)",
        "",
        "Canonical arm: cooperative inits, fixed belief context, "
        "**delay-aware planner**; one paired sync baseline per delay; "
        f"n={N_PAIRS} pairs/cell, seeds {SEED_BASE}–{SEED_BASE+N_PAIRS-1}. "
        "CIs: seed-clustered percentile bootstrap (B=10000). "
        "Declared Holm family m=3 {Delta(0), Delta(2), interaction}; "
        "Delta(1) descriptive, outside the family.",
        "",
        "| d | Delta(d) async−sync MC [clustered 95% CI] | sync MC | "
        "async MC | sign-flip p (clustered) | p_Holm (m=3) |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    holm_by_d = {0: holm["Delta(0)"]["p_holm"], 2: holm["Delta(2)"]["p_holm"]}
    for d in DELAYS:
        delta, sync, async_, p = fmt_cell(f"cooperative|d={d}|fixed|delayaware")
        lines.append(f"| {d} | {delta} | {sync} | {async_} | {p:.3g} | "
                     f"{holm_by_d[d]:.3g} |" if d in holm_by_d else
                     f"| {d} | {delta} | {sync} | {async_} | {p:.3g} | — |")
    inter = interactions["cooperative|fixed|delayaware"]["interaction"]
    lines += [
        "",
        f"Interaction Delta(2)−Delta(0) = {inter['estimate']:+.4f} "
        f"[{inter['lo']:+.4f}, {inter['hi']:+.4f}] (clustered bootstrap, "
        f"{inter['n_clusters']} seed clusters); sign-flip "
        f"p={p_family['interaction_Delta(2)-Delta(0)']:.3g}, "
        f"p_Holm={holm['interaction_Delta(2)-Delta(0)']['p_holm']:.3g}.",
        "",
        "Comparator (same seeds, zero-delay planner, cooperative, fixed "
        "beliefs) and symmetric-population robustness are in summary.json; "
        "full ablation in ../v4_planner_ablation/.",
        "",
        "## Canonical conditions (verified against code)",
        "",
    ]
    for k, v in CANONICAL_CONDITIONS.items():
        lines.append(f"- **{k}**: {v}")
    (OUT_HEAD / "headline_table.md").write_text("\n".join(lines) + "\n")

    # ---- console summary ----
    print("\n== cells: Delta [clustered CI] sync->async ==")
    for key, c in cells.items():
        e = c["bootstrap_clustered_by_seed"]
        print(f"{key:42s} {e['estimate']:+.4f} [{e['lo']:+.4f},{e['hi']:+.4f}] "
              f"sync={c['mean_mc_sync']:.3f} async={c['mean_mc_async']:.3f} "
              f"p_flip={c['sign_flip_clustered']['p']:.3g}")
    print("\n== paired contrasts ==")
    for key, c in contrasts.items():
        e = c["clustered_bootstrap"]
        print(f"{key:58s} {e['estimate']:+.4f} [{e['lo']:+.4f},{e['hi']:+.4f}] "
              f"p={c['sign_flip_clustered']['p']:.3g}")
    print("\n== interactions Delta(2)-Delta(0), fixed ==")
    for key, v in interactions.items():
        e = v["interaction"]
        print(f"{key:32s} {e['estimate']:+.4f} [{e['lo']:+.4f},{e['hi']:+.4f}] "
              f"p_flip={v['p_sign_flip']:.3g}")
    print("\n== Holm m=3 (canonical) ==")
    for k, v in holm.items():
        print(f"{k:32s} p={v['p_raw']:.3g} p_holm={v['p_holm']:.3g} "
              f"reject={v['reject']}")
    if not math.isfinite(run_sec):
        raise RuntimeError("unreachable")


if __name__ == "__main__":
    main(check_only="--check-only" in sys.argv)
