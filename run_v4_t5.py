"""Track T5 v4 rerun: queue5 network + robustness + solidification + resource.

Fixed-belief rerun (belief_context="fixed") with same-seed legacy arms for
paired legacy-vs-fixed comparison. Fresh seeds 540000-549999 (blocks per
suite below). Original n per cell is the floor everywhere; resource
headline cells are raised from the pilot's n_pairs=4 to 50.

Outputs (legacy archives untouched):
  runs/v4_queue5_1/       runs/v4_robustness/
  runs/v4_solidification/ runs/v4_resource/
Each gets config.json + pair_deltas.csv + summary.json + aggregate CSVs.

Declared Holm families (fixed-belief arm; legacy p-values unadjusted):
  queue5 primary m=6: one_fast indirect-edge delta vs all_sync,
    {triangle_3,ring_5,complete_5} x d in {1,2} (cascade criterion).
  queue5 secondary m=18: network-MC delta vs all_sync, 3 topo x 3 d x
    {one_fast, one_fast_burst}.
  robustness job1 m=6: R in {1.4,1.6} x d in {0,2,8} delta.
  robustness sensitivity m=22: 11 distinct configs x d in {0,2} delta.
  robustness smooth m=6: 3 distinct payoff regimes x d in {0,2} delta
    (duplicated R rows inherit the distinct regime's adjusted p).
  solidification holdout m=2: d in {0,2}; grid+jitter m=4;
    mechanism MC delta m=2.
  resource headline m=9: 3 regimes x d in {0,2,8} delta MC at ratio=20;
    joint-payoff delta m=9 secondary.
"""

from __future__ import annotations

import csv
import json
import math
import multiprocessing as mp
import random
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import archive_utils
import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp
import queue5_1_multiagent_ring as q5
import resource_game_experiment as rge
import robustness_pipeline as rp
import solidification_suite as sol

ROOT = Path(__file__).resolve().parent
WORKERS = 4
CTXS = ("fixed", "legacy")


# ---------------------------------------------------------------- stats
def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def boot_ci(xs: Sequence[float], n_boot: int = 4000, seed: int = 20261223) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(xs)
    means = sorted(mean([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return means[int(0.025 * (n_boot - 1))], means[int(0.975 * (n_boot - 1))]


def paired_p(xs: Sequence[float]) -> float:
    n = len(xs)
    m = mean(xs)
    var = sum((x - m) ** 2 for x in xs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if m == 0.0 else 0.0
    return math.erfc(abs(m / se) / math.sqrt(2.0))


def holm(p_vals: Sequence[float]) -> List[float]:
    m = len(p_vals)
    order = sorted(range(m), key=lambda i: p_vals[i])
    adj = [0.0] * m
    run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p_vals[idx]))
        adj[idx] = run
    return adj


def summ(xs: Sequence[float]) -> Dict[str, float]:
    lo, hi = boot_ci(xs)
    return {"n": len(xs), "mean": mean(xs), "boot_lo": lo, "boot_hi": hi,
            "p_raw": paired_p(xs)}


def write_csv(path: Path, rows: List[Dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def r6(x: float) -> float:
    return round(float(x), 6)


# ---------------------------------------------------------------- workers
_TABLE = None


def _init_worker() -> None:
    global _TABLE
    _TABLE = fme.FastMarkovTable(sim.POLICIES, pie=1.6)


def task_q5(a):
    topo, arm, d, seed, ctx = a
    r = q5.run_network_episode(_TABLE, topo, arm, d, seed, belief_context=ctx)
    return {"topology": topo, "arm": arm, "delay": d, "seed": seed,
            "belief_context": ctx, **r}


def task_robust(a):
    kind, cell, mode, d, role, ia, ib, seed, ctx, kw = a
    r = rp.run_pie_param_episode(cell, mode, 20, d, role, ia, ib, seed,
                                 belief_context=ctx, **kw)
    return {"kind": kind, "cell": cell, "mode": mode, "delay": d,
            "fast_role": role, "init_a": ia, "init_b": ib, "seed": seed,
            "belief_context": ctx, "kw": kw, **r}


def task_solid(a):
    kind, mode, d, role, ia, ib, seed, ctx = a
    if kind == "holdout":
        r = fp.run_pie_episode("balanced_pie", mode, 20, d, role, ia, ib,
                               seed, belief_context=ctx)
        out = {"mutual_coop_rate": float(r["mutual_coop_rate"]),
               "joint_payoff_mean": float(r["joint_payoff_mean"])}
    elif kind == "mechanism":
        out = sol.run_pie_episode_diag(1.6, mode, 20, d, role, ia, ib, seed,
                                       belief_context=ctx)
    elif kind == "grid49":
        grid = sol.build_grid_policies([k / 6.0 for k in range(7)])
        out = sol.run_pie_episode_diag(1.6, mode, 20, d, role, ia, ib, seed,
                                       policies=grid, belief_context=ctx)
    elif kind == "jitter_plan":
        out = sol.run_pie_episode_diag(1.6, mode, 20, d, role, ia, ib, seed,
                                       plan_cost_sigma=0.15, belief_context=ctx)
    else:
        raise ValueError(kind)
    return {"kind": kind, "mode": mode, "delay": d, "fast_role": role,
            "init_a": ia, "init_b": ib, "seed": seed,
            "belief_context": ctx, **out}


def task_resource(a):
    regime, mode, d, role, seed, ctx = a
    r = rge.run_episode(rge.EpisodeConfig(
        regime=regime, mode=mode, ratio=20, delay=d, fast_role=role,
        seed=seed, belief_context=ctx))
    keep = ("mutual_coop_rate", "joint_payoff_mean", "noop_any_rate",
            "policy_divergence_mean", "curr_belief_acc_a", "curr_belief_acc_b",
            "pool_mean", "low_resource_frac")
    return {"regime": regime, "mode": mode, "delay": d, "fast_role": role,
            "seed": seed, "belief_context": ctx,
            **{k: float(r[k]) for k in keep}}


def run_pool(pool, fn, tasks, label):
    t0 = time.time()
    out = []
    for i, r in enumerate(pool.imap_unordered(fn, tasks, chunksize=8), 1):
        out.append(r)
        if i % 1000 == 0 or i == len(tasks):
            print(f"  {label}: {i}/{len(tasks)} ({time.time()-t0:.0f}s)", flush=True)
    print(f"  {label} done {len(tasks)} eps in {time.time()-t0:.0f}s", flush=True)
    return out


# ---------------------------------------------------------------- queue5
def suite_queue5(pool) -> Dict[str, object]:
    out_dir = ROOT / "runs" / "v4_queue5_1"
    seeds = list(range(540000, 540120))  # original n=120/cell
    topos = ("triangle_3", "ring_5", "complete_5")
    arms = ("all_sync", "one_fast", "one_fast_burst")
    tasks = [(t, a, d, s, c) for c in CTXS for t in topos for d in (0, 1, 2)
             for a in arms for s in seeds]
    eps = run_pool(pool, task_q5, tasks, "queue5")
    write_csv(out_dir / "episodes.csv", sorted(
        eps, key=lambda r: (r["belief_context"], r["topology"], r["delay"],
                            r["arm"], r["seed"])))
    idx = {(r["belief_context"], r["topology"], r["delay"], r["arm"], r["seed"]): r
           for r in eps}
    pair_rows, agg = [], []
    # primary family: one_fast indirect, d in {1,2}, fixed
    primary_keys = [(t, d) for t in topos for d in (1, 2)]
    primary_p = {}
    for t, d in primary_keys:
        diffs = [idx[("fixed", t, d, "one_fast", s)]["indirect_mc"]
                 - idx[("fixed", t, d, "all_sync", s)]["indirect_mc"] for s in seeds]
        primary_p[(t, d)] = paired_p(diffs)
    primary_adj = dict(zip(primary_keys, holm([primary_p[k] for k in primary_keys])))
    # secondary family: network delta, both arms, all delays, fixed
    sec_keys = [(t, d, a) for t in topos for d in (0, 1, 2)
                for a in ("one_fast", "one_fast_burst")]
    sec_p = {}
    for t, d, a in sec_keys:
        diffs = [idx[("fixed", t, d, a, s)]["network_mc"]
                 - idx[("fixed", t, d, "all_sync", s)]["network_mc"] for s in seeds]
        sec_p[(t, d, a)] = paired_p(diffs)
    sec_adj = dict(zip(sec_keys, holm([sec_p[k] for k in sec_keys])))

    for ctx in CTXS:
        for t in topos:
            n_nodes, edges = q5.make_edges(t)
            deg = 2 * len(edges) / n_nodes
            for d in (0, 1, 2):
                for a in ("one_fast", "one_fast_burst"):
                    for metric in ("network_mc", "direct_mc", "indirect_mc"):
                        diffs = [idx[(ctx, t, d, a, s)][metric]
                                 - idx[(ctx, t, d, "all_sync", s)][metric]
                                 for s in seeds]
                        s_ = summ(diffs)
                        pair_rows.append({
                            "belief_context": ctx, "topology": t, "delay": d,
                            "arm": a, "metric": metric, "n_pairs": len(seeds),
                            "delta_mean": r6(s_["mean"]),
                            "boot_lo": r6(s_["boot_lo"]), "boot_hi": r6(s_["boot_hi"]),
                            "p_raw": r6(s_["p_raw"])})
                    # per-seed pair deltas for the cascade metric
                    for s in seeds:
                        pair_rows.append({
                            "belief_context": ctx, "topology": t, "delay": d,
                            "arm": a, "metric": "indirect_mc_per_seed",
                            "seed": s,
                            "mc_sync": idx[(ctx, t, d, "all_sync", s)]["indirect_mc"],
                            "mc_arm": idx[(ctx, t, d, a, s)]["indirect_mc"],
                            "delta": idx[(ctx, t, d, a, s)]["indirect_mc"]
                                     - idx[(ctx, t, d, "all_sync", s)]["indirect_mc"]})
                for a in arms:
                    rs = [idx[(ctx, t, d, a, s)] for s in seeds]
                    row = {"belief_context": ctx, "topology": t, "n_nodes": n_nodes,
                           "n_edges": len(edges), "mean_degree": deg, "delay": d,
                           "arm": a, "n_seeds": len(seeds),
                           "network_mc": r6(mean([r["network_mc"] for r in rs])),
                           "direct_mc": r6(mean([r["direct_mc"] for r in rs])),
                           "indirect_mc": r6(mean([r["indirect_mc"] for r in rs])),
                           "avg_edge_payoff": r6(mean([r["avg_edge_payoff"] for r in rs])),
                           "sw_fast": r6(mean([r["sw_fast"] for r in rs]))}
                    if a != "all_sync":
                        for metric in ("network_mc", "indirect_mc"):
                            diffs = [idx[(ctx, t, d, a, s)][metric]
                                     - idx[(ctx, t, d, "all_sync", s)][metric]
                                     for s in seeds]
                            s_ = summ(diffs)
                            short = "net" if metric == "network_mc" else "ind"
                            row[f"delta_{short}_vs_sync"] = r6(s_["mean"])
                            row[f"delta_{short}_boot_lo"] = r6(s_["boot_lo"])
                            row[f"delta_{short}_boot_hi"] = r6(s_["boot_hi"])
                            row[f"p_{short}_raw"] = r6(s_["p_raw"])
                        if ctx == "fixed":
                            row["p_net_holm_secondary_m18"] = r6(sec_adj[(t, d, a)])
                            if a == "one_fast" and d in (1, 2):
                                row["p_ind_holm_primary_m6"] = r6(primary_adj[(t, d)])
                                row["cascade_criterion_met"] = int(
                                    row["delta_ind_vs_sync"] < -0.05
                                    and row["delta_ind_boot_hi"] < 0.0)
                    agg.append(row)
    # uniform columns
    fields = []
    for row in agg:
        for k in row:
            if k not in fields:
                fields.append(k)
    write_csv(out_dir / "multiagent_cascade_results.csv",
              [{k: row.get(k, "") for k in fields} for row in agg])
    # pair_deltas.csv: per-seed rows only (aggregate deltas in summary)
    per_seed = [r for r in pair_rows if r["metric"] == "indirect_mc_per_seed"]
    archive_utils.write_pair_deltas(out_dir, per_seed)
    agg_deltas = [r for r in pair_rows if r["metric"] != "indirect_mc_per_seed"]
    write_csv(out_dir / "aggregate_deltas.csv", agg_deltas)
    archive_utils.write_config(
        out_dir, script="run_v4_t5.py (queue5_1_multiagent_ring.py)",
        params={"belief_contexts": list(CTXS), "topologies": list(topos),
                "arms": list(arms), "delays": [0, 1, 2], "ratio": 20,
                "n_seeds_per_cell": 120,
                "cascade_criterion": "indirect delta(one_fast-all_sync) < -0.05 "
                                     "and bootstrap 95% CI excludes 0, d in {1,2}, "
                                     "with d=0 indirect delta >= 0 (Q5 plan)",
                "holm_families": {"primary_m6": "one_fast indirect d1/d2 x 3 topo",
                                  "secondary_m18": "network delta 3 topo x 3 d x 2 arms"}},
        seed_ranges={"queue5": [540000, 540119]},
        outputs=["episodes.csv", "multiagent_cascade_results.csv",
                 "aggregate_deltas.csv", "pair_deltas.csv", "summary.json",
                 "config.json"])
    summary = {"rows": agg, "aggregate_deltas": agg_deltas}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


# ---------------------------------------------------------------- robustness
SENS_BASE = dict(lookahead=12, discount=0.95, switching_cost=0.35,
                 hazard=0.08, tremble=0.02)
SENS_GRID = [("lookahead", [4, 12, 24]), ("discount", [0.80, 0.95, 0.99]),
             ("switching_cost", [0.00, 0.35, 0.70]),
             ("hazard", [0.02, 0.08, 0.20]), ("tremble", [0.005, 0.02, 0.05])]


def suite_robustness(pool) -> Dict[str, object]:
    out_dir = ROOT / "runs" / "v4_robustness"
    pair_rows: List[Dict[str, object]] = []

    # Job 1 fresh: R x d, 4 init pairs x 2 roles x 25 seeds = 200 pairs/cell
    tasks = []
    for ctx in CTXS:
        for r_val in (1.4, 1.6):
            for d in (0, 2, 8):
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(25):
                            for mode in ("sync", "async"):
                                tasks.append(("job1", r_val, mode, d, role, ia, ib,
                                              541000 + s, ctx, {}))
    eps1 = run_pool(pool, task_robust, tasks, "robust job1")
    idx = {(r["belief_context"], r["cell"], r["delay"], r["init_a"], r["init_b"],
            r["fast_role"], r["seed"], r["mode"]): r for r in eps1}
    audit, job1_ps = [], {}
    for ctx in CTXS:
        for r_val in (1.4, 1.6):
            for d in (0, 2, 8):
                diffs, da, db = [], [], []
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(25):
                            seed = 541000 + s
                            ea = idx[(ctx, r_val, d, ia, ib, role, seed, "async")]
                            es = idx[(ctx, r_val, d, ia, ib, role, seed, "sync")]
                            diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                            diffs.append(diff)
                            (da if role == "A" else db).append(diff)
                            if ctx == "fixed":
                                pair_rows.append({
                                    "suite": "job1_stat_audit", "pie_R": r_val,
                                    "delay": d, "init_pair": f"{ia}_{ib}",
                                    "fast_role": role, "seed": seed,
                                    "mc_sync": es["mutual_coop_rate"],
                                    "mc_async": ea["mutual_coop_rate"],
                                    "delta": diff})
                s_ = summ(diffs)
                if ctx == "fixed":
                    job1_ps[(r_val, d)] = s_["p_raw"]
                audit.append({"belief_context": ctx,
                              "zone": "tight (R=1.4)" if r_val == 1.4 else "balanced (R=1.6)",
                              "pie_R": r_val, "delay": d, "n_pairs": len(diffs),
                              "mean": r6(s_["mean"]), "boot_lo": r6(s_["boot_lo"]),
                              "boot_hi": r6(s_["boot_hi"]), "p_raw": r6(s_["p_raw"]),
                              "role_A_mean": r6(mean(da)), "role_B_mean": r6(mean(db)),
                              "sync_mc": r6(mean([idx[(ctx, r_val, d, ia, ib, role, 541000 + s, "sync")]["mutual_coop_rate"]
                                                  for ia, ib in fp.INIT_PAIRS for role in ("A", "B") for s in range(25)])),
                              "async_mc": r6(mean([idx[(ctx, r_val, d, ia, ib, role, 541000 + s, "async")]["mutual_coop_rate"]
                                                   for ia, ib in fp.INIT_PAIRS for role in ("A", "B") for s in range(25)]))})
    keys = [(r, d) for r in (1.4, 1.6) for d in (0, 2, 8)]
    adj = dict(zip(keys, holm([job1_ps[k] for k in keys])))
    for row in audit:
        if row["belief_context"] == "fixed":
            row["p_holm_m6"] = r6(adj[(row["pie_R"], row["delay"])])
    write_csv(out_dir / "stat_audit.csv",
              [{**r, "p_holm_m6": r.get("p_holm_m6", "")} for r in audit])

    # Job 2 sensitivity: distinct configs only (base counted once).
    distinct: List[Tuple[str, float, Dict[str, object]]] = [("base", 0, dict(SENS_BASE))]
    for param, vals in SENS_GRID:
        for v in vals:
            if v == SENS_BASE[param]:
                continue
            kw = dict(SENS_BASE); kw[param] = v
            distinct.append((param, v, kw))
    assert len(distinct) == 11
    tasks = []
    for ctx in CTXS:
        for param, v, kw in distinct:
            for d in (0, 2):
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(8):  # 64 pairs/cell, original
                            for mode in ("sync", "async"):
                                tasks.append((f"sens:{param}={v}", 1.6, mode, d, role,
                                              ia, ib, 542000 + s, ctx, kw))
    eps2 = run_pool(pool, task_robust, tasks, "robust sensitivity")
    idx2 = {(r["belief_context"], r["kind"], r["delay"], r["init_a"], r["init_b"],
             r["fast_role"], r["seed"], r["mode"]): r for r in eps2}
    sens, sens_ps = [], {}
    for ctx in CTXS:
        for param, v, kw in distinct:
            kind = f"sens:{param}={v}"
            rec: Dict[str, object] = {"belief_context": ctx, "param": param,
                                      "value": v, "distinct_regime": 1}
            for d in (0, 2):
                diffs = []
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(8):
                            seed = 542000 + s
                            ea = idx2[(ctx, kind, d, ia, ib, role, seed, "async")]
                            es = idx2[(ctx, kind, d, ia, ib, role, seed, "sync")]
                            diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                            diffs.append(diff)
                            if ctx == "fixed":
                                pair_rows.append({
                                    "suite": "job2_sensitivity", "param": param,
                                    "value": v, "delay": d,
                                    "init_pair": f"{ia}_{ib}", "fast_role": role,
                                    "seed": seed, "mc_sync": es["mutual_coop_rate"],
                                    "mc_async": ea["mutual_coop_rate"], "delta": diff})
                s_ = summ(diffs)
                rec[f"d{d}_delta"] = r6(s_["mean"])
                rec[f"d{d}_boot_lo"] = r6(s_["boot_lo"])
                rec[f"d{d}_boot_hi"] = r6(s_["boot_hi"])
                rec[f"d{d}_p_raw"] = r6(s_["p_raw"])
                if ctx == "fixed":
                    sens_ps[(param, v, d)] = s_["p_raw"]
            rec["sign_flip"] = int(float(rec["d0_delta"]) > 0 and float(rec["d2_delta"]) < 0)
            rec["both_positive"] = int(float(rec["d0_delta"]) > 0 and float(rec["d2_delta"]) > 0)
            sens.append(rec)
    skeys = [(p, v, d) for p, v, _ in distinct for d in (0, 2)]
    sadj = dict(zip(skeys, holm([sens_ps[k] for k in skeys])))
    for rec in sens:
        for d in (0, 2):
            rec[f"d{d}_p_holm_m22"] = (r6(sadj[(rec["param"], rec["value"], d)])
                                       if rec["belief_context"] == "fixed" else "")
    write_csv(out_dir / "sensitivity_sweep.csv", sens)

    # Job 3 smooth execution-cost jitter sigma_exec: 3 distinct payoff
    # regimes among R grid; run distinct, expand duplicated rows labelled.
    regime_of = {1.2: "R<1.5", 1.4: "R<1.5", 1.5: "1.5<=R<2.0", 1.6: "1.5<=R<2.0",
                 1.8: "1.5<=R<2.0", 2.0: "R>=2.0", 2.2: "R>=2.0"}
    distinct_R = [1.4, 1.6, 2.2]  # representatives; planner payoff regime only
    tasks = []
    for ctx in CTXS:
        for r_val in distinct_R:
            for d in (0, 2):
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(10):  # 80 pairs/cell, original
                            for mode in ("sync", "async"):
                                tasks.append(("smooth_exec", r_val, mode, d, role,
                                              ia, ib, 543000 + s, ctx,
                                              {"sigma_exec": 0.15}))
    eps3 = run_pool(pool, task_robust, tasks, "robust smooth sigma_exec")
    idx3 = {(r["belief_context"], r["cell"], r["delay"], r["init_a"], r["init_b"],
             r["fast_role"], r["seed"], r["mode"]): r for r in eps3}
    smooth_distinct, smooth_ps = {}, {}
    for ctx in CTXS:
        for r_val in distinct_R:
            for d in (0, 2):
                diffs, sync_c, async_c = [], [], []
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(10):
                            seed = 543000 + s
                            ea = idx3[(ctx, r_val, d, ia, ib, role, seed, "async")]
                            es = idx3[(ctx, r_val, d, ia, ib, role, seed, "sync")]
                            diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                            diffs.append(diff)
                            sync_c.append(es["mutual_coop_rate"])
                            async_c.append(ea["mutual_coop_rate"])
                            if ctx == "fixed":
                                pair_rows.append({
                                    "suite": "job3_smooth_sigma_exec", "pie_R": r_val,
                                    "payoff_regime": regime_of[r_val],
                                    "sigma_exec": 0.15, "delay": d,
                                    "init_pair": f"{ia}_{ib}", "fast_role": role,
                                    "seed": seed, "mc_sync": es["mutual_coop_rate"],
                                    "mc_async": ea["mutual_coop_rate"], "delta": diff})
                s_ = summ(diffs)
                if ctx == "fixed":
                    smooth_ps[(r_val, d)] = s_["p_raw"]
                smooth_distinct[(ctx, r_val, d)] = {
                    "belief_context": ctx, "pie_R_run": r_val,
                    "payoff_regime": regime_of[r_val], "sigma_exec": 0.15,
                    "delay": d, "n_pairs": len(diffs),
                    "sync_coop": r6(mean(sync_c)), "async_coop": r6(mean(async_c)),
                    "delta_coop": r6(s_["mean"]), "boot_lo": r6(s_["boot_lo"]),
                    "boot_hi": r6(s_["boot_hi"]), "p_raw": r6(s_["p_raw"])}
    mkeys = [(r, d) for r in distinct_R for d in (0, 2)]
    madj = dict(zip(mkeys, holm([smooth_ps[k] for k in mkeys])))
    smooth_rows = []
    rep_of = {"R<1.5": 1.4, "1.5<=R<2.0": 1.6, "R>=2.0": 2.2}
    for ctx in CTXS:
        for r_val in (1.2, 1.4, 1.5, 1.6, 1.8, 2.0, 2.2):
            for d in (0, 2):
                base = dict(smooth_distinct[(ctx, rep_of[regime_of[r_val]], d)])
                base["pie_R"] = r_val
                base["distinct_regime"] = int(r_val == rep_of[regime_of[r_val]])
                base["copied_from_R"] = ("" if base["distinct_regime"]
                                         else rep_of[regime_of[r_val]])
                base["p_holm_m6_distinct"] = (
                    r6(madj[(rep_of[regime_of[r_val]], d)]) if ctx == "fixed" else "")
                smooth_rows.append(base)
    fields = []
    for row in smooth_rows:
        for k in row:
            if k not in fields:
                fields.append(k)
    write_csv(out_dir / "smooth_cost_check.csv",
              [{k: row.get(k, "") for k in fields} for row in smooth_rows])

    # pair_deltas: fixed arm per-pair (legacy aggregates in CSVs/summary)
    fields = []
    for row in pair_rows:
        for k in row:
            if k not in fields:
                fields.append(k)
    archive_utils.write_pair_deltas(
        out_dir, [{k: row.get(k, "") for k in fields} for row in pair_rows],
        fieldnames=fields)
    archive_utils.write_config(
        out_dir, script="run_v4_t5.py (robustness_pipeline.py)",
        params={"belief_contexts": list(CTXS),
                "job1": "fresh episodes R{1.4,1.6} x d{0,2,8}, 200 pairs/cell",
                "job2_distinct_configs": 11,
                "job2_note": "legacy 15 rows duplicated the base config 5x; "
                             "sign-flip count is over 11 distinct configs",
                "job3_sigma_exec": 0.15,
                "job3_note": "execution-cost jitter; NOT sigma_plan. "
                             "7 R values = 3 distinct payoff regimes",
                "holm_families": {"job1_m6": "R x d", "sensitivity_m22": "11 cfg x d",
                                  "smooth_m6": "3 regimes x d"}},
        seed_ranges={"job1": [541000, 541024], "job2": [542000, 542007],
                     "job3": [543000, 543009]},
        outputs=["stat_audit.csv", "sensitivity_sweep.csv",
                 "smooth_cost_check.csv", "pair_deltas.csv", "summary.json",
                 "config.json"])
    summary = {"stat_audit": audit, "sensitivity": sens, "smooth": smooth_rows,
               "sign_flips_fixed_distinct": sum(r["sign_flip"] for r in sens
                                                if r["belief_context"] == "fixed"),
               "sign_flips_legacy_distinct": sum(r["sign_flip"] for r in sens
                                                 if r["belief_context"] == "legacy"),
               "distinct_sensitivity_configs": 11,
               "distinct_smooth_regimes": 3}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


# ---------------------------------------------------------------- solidification
def suite_solidification(pool) -> Dict[str, object]:
    out_dir = ROOT / "runs" / "v4_solidification"
    tasks = []
    # holdout-style fresh seeds, original n=500 pairs/delay
    for ctx in CTXS:
        for d in (0, 2):
            for i in range(500):
                role = "A" if i % 2 == 0 else "B"
                ia, ib = sol.INIT_PAIRS[i % len(sol.INIT_PAIRS)]
                for mode in ("sync", "async"):
                    tasks.append(("holdout", mode, d, role, ia, ib, 544000 + i, ctx))
    # mechanism n=100, grid n=80, jitter sigma_plan n=80 (original n)
    for kind, n, base in (("mechanism", 100, 545000), ("grid49", 80, 546000),
                          ("jitter_plan", 80, 547000)):
        for ctx in CTXS:
            for d in (0, 2):
                for i in range(n):
                    role = "A" if i % 2 == 0 else "B"
                    ia, ib = sol.INIT_PAIRS[i % len(sol.INIT_PAIRS)]
                    for mode in ("sync", "async"):
                        tasks.append((kind, mode, d, role, ia, ib, base + i, ctx))
    eps = run_pool(pool, task_solid, tasks, "solidification")
    idx = {(r["kind"], r["belief_context"], r["delay"], r["seed"], r["mode"]): r
           for r in eps}
    pair_rows = []
    results: Dict[str, List[Dict[str, object]]] = {}
    bases = {"holdout": (500, 544000), "mechanism": (100, 545000),
             "grid49": (80, 546000), "jitter_plan": (80, 547000)}
    for kind, (n, base) in bases.items():
        rows = []
        for ctx in CTXS:
            for d in (0, 2):
                diffs = []
                for i in range(n):
                    seed = base + i
                    ea = idx[(kind, ctx, d, seed, "async")]
                    es = idx[(kind, ctx, d, seed, "sync")]
                    diff = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
                    diffs.append(diff)
                    if ctx == "fixed":
                        pair_rows.append({
                            "suite": kind, "delay": d, "pair_idx": i, "seed": seed,
                            "fast_role": ea["fast_role"], "init_a": ea["init_a"],
                            "init_b": ea["init_b"],
                            "mc_sync": es["mutual_coop_rate"],
                            "mc_async": ea["mutual_coop_rate"], "delta": diff})
                s_ = summ(diffs)
                row = {"check": kind, "belief_context": ctx, "delay": d,
                       "n_pairs": n, "mean_delta": r6(s_["mean"]),
                       "boot_lo": r6(s_["boot_lo"]), "boot_hi": r6(s_["boot_hi"]),
                       "p_raw": r6(s_["p_raw"]),
                       "mc_sync": r6(mean([idx[(kind, ctx, d, base + i, "sync")]["mutual_coop_rate"] for i in range(n)])),
                       "mc_async": r6(mean([idx[(kind, ctx, d, base + i, "async")]["mutual_coop_rate"] for i in range(n)]))}
                if kind == "jitter_plan":
                    row["sigma_plan"] = 0.15
                if kind == "grid49":
                    row["grid_size"] = 49
                rows.append(row)
        results[kind] = rows
    # Holm: holdout m=2; grid+jitter m=4; mechanism m=2 (fixed only)
    def apply_holm(kind_rows_list, label):
        fixed = [r for rows in kind_rows_list for r in rows
                 if r["belief_context"] == "fixed"]
        adj = holm([float(r["p_raw"]) for r in fixed])
        for r, a in zip(fixed, adj):
            r[label] = r6(a)
        for rows in kind_rows_list:
            for r in rows:
                r.setdefault(label, "")
    apply_holm([results["holdout"]], "p_holm_m2")
    apply_holm([results["grid49"], results["jitter_plan"]], "p_holm_m4")
    apply_holm([results["mechanism"]], "p_holm_m2")
    write_csv(out_dir / "holdout_balanced_pie.csv", results["holdout"])
    write_csv(out_dir / "grid_resolution_check.csv", results["grid49"])
    write_csv(out_dir / "jittered_planning_check.csv", results["jitter_plan"])

    # mechanism diagnostic levels
    mech_rows = []
    metrics = ["mutual_coop_rate", "mutual_defect_rate", "joint_payoff_mean",
               "bacc_fast", "bacc_slow", "ent_fast", "ent_slow",
               "switches_fast", "switches_slow"]
    for ctx in CTXS:
        for d in (0, 2):
            for mode in ("sync", "async"):
                rs = [idx[("mechanism", ctx, d, 545000 + i, mode)] for i in range(100)]
                row = {"belief_context": ctx, "delay": d, "mode": mode, "n": 100}
                for k in metrics:
                    row[k] = r6(mean([float(r[k]) for r in rs]))
                mech_rows.append(row)
    write_csv(out_dir / "mechanism_diagnostic.csv", mech_rows)
    archive_utils.write_pair_deltas(out_dir, pair_rows)
    archive_utils.write_config(
        out_dir, script="run_v4_t5.py (solidification_suite.py)",
        params={"belief_contexts": list(CTXS),
                "holdout": "balanced_pie R=1.6 ratio=20 d{0,2} n=500 pairs/delay",
                "mechanism": "diag clone n=100/delay/mode",
                "grid49": "7x7 grid n=80 pairs/delay",
                "jitter_plan_sigma_plan": 0.15,
                "note": "sigma_plan = planning-cost noise, not sigma_exec. "
                        "Classical Wilson job not rerun (classical layer, "
                        "reads archived ablations; unchanged).",
                "holm_families": {"holdout_m2": "d0,d2",
                                  "grid_jitter_m4": "2 checks x d0,d2",
                                  "mechanism_m2": "MC delta d0,d2"}},
        seed_ranges={"holdout": [544000, 544499], "mechanism": [545000, 545099],
                     "grid49": [546000, 546079], "jitter_plan": [547000, 547079]},
        outputs=["holdout_balanced_pie.csv", "mechanism_diagnostic.csv",
                 "grid_resolution_check.csv", "jittered_planning_check.csv",
                 "pair_deltas.csv", "summary.json", "config.json"])
    summary = {**results, "mechanism_levels": mech_rows}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


# ---------------------------------------------------------------- resource
def suite_resource(pool) -> Dict[str, object]:
    out_dir = ROOT / "runs" / "v4_resource"
    regimes = ("abundant", "balanced", "scarce")
    seeds = list(range(548000, 548025))  # 25 seeds x 2 roles = 50 pairs/cell
    tasks = [(reg, mode, d, role, s, ctx)
             for ctx in CTXS for reg in regimes for d in (0, 2, 8)
             for role in ("A", "B") for s in seeds for mode in ("sync", "async")]
    eps = run_pool(pool, task_resource, tasks, "resource headline")
    write_csv(out_dir / "episodes.csv", sorted(
        eps, key=lambda r: (r["belief_context"], r["regime"], r["delay"],
                            r["mode"], r["fast_role"], r["seed"])))
    idx = {(r["belief_context"], r["regime"], r["delay"], r["fast_role"],
            r["seed"], r["mode"]): r for r in eps}
    rows, pair_rows = [], []
    mc_ps, pay_ps = {}, {}
    for ctx in CTXS:
        for reg in regimes:
            for d in (0, 2, 8):
                rec: Dict[str, object] = {"belief_context": ctx, "regime": reg,
                                          "ratio": 20, "delay": d, "n_pairs": 50}
                for metric, short in (("mutual_coop_rate", "mc"),
                                      ("joint_payoff_mean", "payoff"),
                                      ("noop_any_rate", "noop"),
                                      ("policy_divergence_mean", "div")):
                    diffs = []
                    for role in ("A", "B"):
                        for s in seeds:
                            ea = idx[(ctx, reg, d, role, s, "async")]
                            es = idx[(ctx, reg, d, role, s, "sync")]
                            diffs.append(ea[metric] - es[metric])
                            if ctx == "fixed" and metric == "mutual_coop_rate":
                                pair_rows.append({
                                    "regime": reg, "ratio": 20, "delay": d,
                                    "fast_role": role, "seed": s,
                                    "mc_sync": es["mutual_coop_rate"],
                                    "mc_async": ea["mutual_coop_rate"],
                                    "delta": ea["mutual_coop_rate"] - es["mutual_coop_rate"],
                                    "payoff_sync": es["joint_payoff_mean"],
                                    "payoff_async": ea["joint_payoff_mean"],
                                    "delta_payoff": ea["joint_payoff_mean"] - es["joint_payoff_mean"]})
                    s_ = summ(diffs)
                    rec[f"delta_{short}"] = r6(s_["mean"])
                    rec[f"delta_{short}_boot_lo"] = r6(s_["boot_lo"])
                    rec[f"delta_{short}_boot_hi"] = r6(s_["boot_hi"])
                    rec[f"p_{short}_raw"] = r6(s_["p_raw"])
                    if ctx == "fixed" and short == "mc":
                        mc_ps[(reg, d)] = s_["p_raw"]
                    if ctx == "fixed" and short == "payoff":
                        pay_ps[(reg, d)] = s_["p_raw"]
                for mode in ("sync", "async"):
                    rs = [idx[(ctx, reg, d, role, s, mode)]
                          for role in ("A", "B") for s in seeds]
                    rec[f"mc_{mode}"] = r6(mean([r["mutual_coop_rate"] for r in rs]))
                    rec[f"noop_{mode}"] = r6(mean([r["noop_any_rate"] for r in rs]))
                    rec[f"belief_acc_{mode}"] = r6(mean(
                        [(r["curr_belief_acc_a"] + r["curr_belief_acc_b"]) / 2
                         for r in rs]))
                rows.append(rec)
    keys = [(reg, d) for reg in regimes for d in (0, 2, 8)]
    mc_adj = dict(zip(keys, holm([mc_ps[k] for k in keys])))
    pay_adj = dict(zip(keys, holm([pay_ps[k] for k in keys])))
    for rec in rows:
        if rec["belief_context"] == "fixed":
            rec["p_mc_holm_m9"] = r6(mc_adj[(rec["regime"], rec["delay"])])
            rec["p_payoff_holm_m9"] = r6(pay_adj[(rec["regime"], rec["delay"])])
        else:
            rec["p_mc_holm_m9"] = ""
            rec["p_payoff_holm_m9"] = ""
    write_csv(out_dir / "contrasts.csv", rows)
    archive_utils.write_pair_deltas(out_dir, pair_rows)
    archive_utils.write_config(
        out_dir, script="run_v4_t5.py (resource_game_experiment.py)",
        params={"belief_contexts": list(CTXS), "headline_cells":
                "ratio=20, regimes x d{0,2,8}, 25 seeds x 2 roles = 50 pairs/cell "
                "(pilot original was 2 seeds = 4 pairs/cell)",
                "holm_families": {"mc_m9": "3 regimes x 3 delays",
                                  "payoff_m9": "3 regimes x 3 delays"}},
        seed_ranges={"resource": [548000, 548024]},
        outputs=["episodes.csv", "contrasts.csv", "pair_deltas.csv",
                 "summary.json", "config.json"])
    summary = {"contrasts": rows}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    import sys
    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    suites = {"queue5": suite_queue5, "robustness": suite_robustness,
              "solidification": suite_solidification, "resource": suite_resource}
    with mp.Pool(WORKERS, initializer=_init_worker) as pool:
        for name, fn in suites.items():
            if only not in ("all", name):
                continue
            print(f"=== {name} ===", flush=True)
            t0 = time.time()
            fn(pool)
            print(f"=== {name} done in {time.time()-t0:.0f}s ===", flush=True)


if __name__ == "__main__":
    main()
