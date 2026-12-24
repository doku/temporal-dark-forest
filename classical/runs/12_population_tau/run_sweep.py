"""Phase B track 3: tau tail-multiplicity in population cascades.

Design (paired seeds / common random numbers): a *config* is
(N, signal_mode, spacing, mal_count, prior); each config gets seed block
730000 + config_idx*1000.  Alpha/tau variants of the same config reuse
the same episode seeds (same detection/malicious draws; choice uniforms
aligned), so old-vs-revised and tau-ablation contrasts are paired.
Marginal CIs are still per-cell Wilson/normal.

Cells:
- headline_revised: alpha=1, tau=0.1, N=2,3,5,10,25,50 x broadcast/
  pairwise(directed) x near/far x mal 0/1 x prior 0.10/0.25.
- headline_old: alpha=0, tau=0.1, prior 0.10 only (side-by-side).
- tau_ablation: alpha=1, prior 0.10, mal 0, N=5,10,25 x mode x spacing,
  tau in {0, 0.001, 0.01, 0.03, 0.3} (tau=0.1 is headline_revised).
- variants (same configs): tau_scaled_sqrtN (tau=0.1/sqrt(N) both roles),
  split_choice_low (tau_q=0.1, tau_choice=0.001),
  split_q_low (tau_q=0.001, tau_choice=0.1).
n=300 for tau configs/variants, n=200 otherwise.  Checkpointed per cell.
"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import csv
import hashlib
import json
import math
import statistics
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from population_tau import PopConfig, run_episode_pop, validate_replica, wilson

SEED0 = 730000
HERE = os.path.dirname(os.path.abspath(__file__))
TAU_NS = (5, 10, 25)


def build_cells():
    configs = []
    for N in (2, 3, 5, 10, 25, 50):
        for mode in ("broadcast", "pairwise"):
            for spacing, delay_name in ((1.0, "near"), (4.0, "far")):
                for mal in (0, 1):
                    for prior in (0.10, 0.25):
                        configs.append(dict(
                            n_agents=N, signal_mode=mode, spacing=spacing,
                            delay_scale=delay_name, mal_count=mal,
                            prior=prior))
    for i, c in enumerate(configs):
        c["config_idx"] = i
        c["seed0"] = SEED0 + i * 1000
    cells = []

    def add(cfg, sweep, alpha, tau, tau_q, tau_choice, variant, n_ep):
        cells.append({**cfg, "sweep": sweep, "alpha": alpha, "tau": tau,
                      "tau_q": tau_q, "tau_choice": tau_choice,
                      "variant": variant, "n_ep": n_ep})

    for cfg in configs:
        is_tau_cfg = (cfg["n_agents"] in TAU_NS and cfg["mal_count"] == 0
                      and cfg["prior"] == 0.10)
        add(cfg, "headline_revised", 1.0, 0.1, 0.1, 0.1, "book",
            300 if is_tau_cfg else 200)
        if cfg["prior"] == 0.10:
            add(cfg, "headline_old", 0.0, 0.1, 0.1, 0.1, "old_alpha0", 200)
        if is_tau_cfg:
            for tau in (0.0, 0.001, 0.01, 0.03, 0.3):
                add(cfg, "tau_ablation", 1.0, tau, tau, tau,
                    f"tau_{tau}", 300)
            add(cfg, "variant", 1.0, 0.1 / math.sqrt(cfg["n_agents"]),
                0.1 / math.sqrt(cfg["n_agents"]),
                0.1 / math.sqrt(cfg["n_agents"]), "tau_scaled_sqrtN", 300)
            add(cfg, "variant", 1.0, 0.1, 0.1, 0.001,
                "split_choice_low", 300)
            add(cfg, "variant", 1.0, 0.1, 0.001, 0.1,
                "split_q_low", 300)
    # run order: tau broadcast first (headline question), then revised
    # prior-0.10, old, tau pairwise/variants, prior-0.25 last
    def order(c):
        if c["sweep"] in ("tau_ablation", "variant") \
                and c["signal_mode"] == "broadcast":
            return 0
        if c["sweep"] == "headline_revised" and c["prior"] == 0.10:
            return 1
        if c["sweep"] == "headline_old":
            return 2
        if c["sweep"] in ("tau_ablation", "variant"):
            return 3
        return 4
    cells.sort(key=lambda c: (order(c), c["config_idx"], c["variant"]))
    for i, c in enumerate(cells):
        c["cell"] = i
    return configs, cells


def run_cell(cell):
    rows = []
    for i in range(cell["n_ep"]):
        cfg = PopConfig(
            n_agents=cell["n_agents"], spacing=cell["spacing"],
            signal_mode=cell["signal_mode"], prior=cell["prior"],
            mal_count=cell["mal_count"], seed=cell["seed0"] + i,
            tau=cell["tau"], tau_q=cell["tau_q"],
            tau_choice=cell["tau_choice"],
            boom_anticipation=cell["alpha"], p_boom=0.02)
        r = run_episode_pop(cfg)
        assert r["survivors"] + r["eliminations"] == cell["n_agents"]
        r["elim_frac"] = r["eliminations"] / cell["n_agents"]
        rows.append({**cell, **r})
    return rows


def mean_ci(vals):
    n = len(vals)
    mu = sum(vals) / n
    if n < 2:
        return mu, mu, mu
    se = statistics.stdev(vals) / math.sqrt(n)
    return mu, mu - 1.959964 * se, mu + 1.959964 * se


def summarise(cell, rows):
    n = len(rows)
    out = dict(cell)
    out["n"] = n
    for key in ("any_strike", "any_signal", "any_benev_on_benev",
                "no_signal_no_strike"):
        p, lo, hi = wilson(sum(r[key] for r in rows), n)
        out[key] = p; out[key + "_lo"] = lo; out[key + "_hi"] = hi
    for name, pred in (("elim_ge2", lambda r: r["eliminations"] >= 2),
                       ("elim_ge_half",
                        lambda r: r["eliminations"] * 2 >= r["n_agents"])):
        p, lo, hi = wilson(sum(1 for r in rows if pred(r)), n)
        out[name] = p; out[name + "_lo"] = lo; out[name + "_hi"] = hi
    for key in ("eliminations", "elim_frac", "survivors", "survivor_frac",
                "strikes_total", "benev_on_benev_strikes",
                "elim_by_benevolent", "elim_by_malicious", "signal_rate",
                "hide_rate", "frac_ever_signalled", "final_mean_b",
                "max_q"):
        mu, lo, hi = mean_ci([float(r[key]) for r in rows])
        out[key + "_mean"] = mu; out[key + "_lo"] = lo; out[key + "_hi"] = hi
    fs = [r["first_strike_round"] for r in rows if r["any_strike"]]
    out["first_strike_round_median_cond"] = statistics.median(fs) if fs else -1
    return out


def _coerce(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return v


def main():
    configs, cells = build_cells()
    total_eps = sum(c["n_ep"] for c in cells)
    print(f"{len(cells)} cells, {total_eps} episodes", flush=True)
    t0 = time.time()
    ckpt = os.path.join(HERE, "checkpoints")
    os.makedirs(ckpt, exist_ok=True)
    all_rows, summaries, todo = [], [], []
    for cell in cells:
        path = os.path.join(ckpt, f"cell_{cell['cell']:03d}.csv")
        if os.path.exists(path):
            with open(path) as f:
                rows = [{k: _coerce(v) for k, v in r.items()}
                        for r in csv.DictReader(f)]
            if len(rows) == cell["n_ep"]:
                summaries.append(summarise(cell, rows))
                all_rows.extend(rows)
                continue
        todo.append(cell)
    print(f"resume: {len(cells)-len(todo)} checkpointed, {len(todo)} to run",
          flush=True)
    done = len(cells) - len(todo)
    with Pool(4) as pool:
        for rows in pool.imap_unordered(run_cell, todo):
            done += 1
            cell = {k: rows[0][k] for k in cells[0]}
            path = os.path.join(ckpt, f"cell_{cell['cell']:03d}.csv")
            with open(path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader(); w.writerows(rows)
            summaries.append(summarise(cell, rows))
            all_rows.extend(rows)
            print(f"cell {done}/{len(cells)} {cell['sweep']} "
                  f"N={cell['n_agents']} {cell['signal_mode']} "
                  f"{cell['delay_scale']} mal={cell['mal_count']} "
                  f"prior={cell['prior']} var={cell['variant']} "
                  f"elapsed={time.time()-t0:.0f}s", flush=True)
    summaries.sort(key=lambda r: r["cell"])
    all_rows.sort(key=lambda r: (r["cell"], r["seed"]))
    with open(os.path.join(HERE, "episodes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader(); w.writerows(all_rows)
    with open(os.path.join(HERE, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        w.writeheader(); w.writerows(summaries)
    core = os.path.join(HERE, "..", "..", "book_dark_forest.py")
    with open(core, "rb") as f:
        core_hash = hashlib.sha256(f.read()).hexdigest()
    config = {
        "track": "Phase B track 3: tau tail-multiplicity, population",
        "seed_design": "paired/common random numbers: config "
        "(N,mode,spacing,mal,prior) seed0=730000+config_idx*1000, "
        "alpha/tau variants reuse episode seeds",
        "n_cells": len(cells), "total_episodes": total_eps,
        "horizon": 60,
        "geometry": "ring, spacing near=1 far=4, delay=max(1,round(dist)), "
        "detection hazard=0.06/dist (Track 5)",
        "core": "revised book_dark_forest.py sha256=" + core_hash,
        "alpha": "boom_anticipation: 1=revised book_preset, 0=pre-revision; "
        "p_boom=0.02 in EU anticipation only, realised tech fixed equal "
        "(Track-5 simplification retained; alpha effect is exactly 0 at "
        "p_boom=0)",
        "tau": "tau_q=modelled-other recursion, tau_choice=actual draws; "
        "equal except split variants; tau=0 deterministic best response",
        "replica_validation": {
            f"alpha{a}_tau{t}": validate_replica(alpha=a, tau=t)
            for a in (0.0, 1.0) for t in (0.0, 0.001, 0.01, 0.03, 0.1, 0.3)},
        "alpha0_regression": "episode-for-episode identical to Track-5 "
        "population.py on tested configs (see REPORT.md)",
        "cells": cells,
        "runtime_sec": time.time() - t0,
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=1)
    print(f"done {len(cells)} cells, {len(all_rows)} episodes "
          f"in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
