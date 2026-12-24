"""Track 5/8 sweep: population N>2.  n=200/cell, seeds 1500000+cell*1000+i
(disjoint blocks).  Writes episodes.csv, summary.csv, config.json here.
REPORT.md is written from summary.csv (not overwritten by this script)."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import csv
import json
import math
import statistics
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
from population import PopConfig, run_episode_pop, validate_replica, wilson

N_EP = 200
SEED0 = 1500000
HERE = os.path.dirname(os.path.abspath(__file__))


def build_cells():
    cells = []
    # A: benevolent-majority headline, exact 0/1 malicious, prior 0.10
    for N in (2, 3, 5, 10, 25, 50):
        for mal in (0, 1):
            for spacing, delay_name in ((1.0, "near"), (4.0, "far")):
                for mode in ("broadcast", "pairwise"):
                    cells.append(dict(
                        sweep="A_headline", n_agents=N, mal_count=mal,
                        mal_frac=-1.0, prior=0.10, spacing=spacing,
                        delay_scale=delay_name, signal_mode=mode,
                        obs_lr=3.0, strike_cooldown=10**9, resource_gain=0.1))
    # B: malicious fraction (iid Bernoulli, agents calibrated prior=frac),
    # broadcast only
    for N in (2, 3, 5, 10, 25, 50):
        for frac in (0.0, 0.05, 0.1, 0.25):
            for spacing, delay_name in ((1.0, "near"), (4.0, "far")):
                cells.append(dict(
                    sweep="B_fraction", n_agents=N, mal_count=-1,
                    mal_frac=frac, prior=frac, spacing=spacing,
                    delay_scale=delay_name, signal_mode="broadcast",
                    obs_lr=3.0, strike_cooldown=10**9, resource_gain=0.1))
    # Sensitivity subsets (broadcast, prior 0.10 unless stated)
    for N in (2, 10, 50):  # S1 book-preset prior 0.25
        for mal in (0, 1):
            cells.append(dict(sweep="S1_prior025", n_agents=N, mal_count=mal,
                              mal_frac=-1.0, prior=0.25, spacing=1.0,
                              delay_scale="near", signal_mode="broadcast",
                              obs_lr=3.0, strike_cooldown=10**9,
                              resource_gain=0.1))
    for N in (10, 25, 50):  # S2 reusable weapon, cooldown 5, 1 malicious
        for spacing, delay_name in ((1.0, "near"), (4.0, "far")):
            cells.append(dict(sweep="S2_cooldown5", n_agents=N, mal_count=1,
                              mal_frac=-1.0, prior=0.10, spacing=spacing,
                              delay_scale=delay_name, signal_mode="broadcast",
                              obs_lr=3.0, strike_cooldown=5,
                              resource_gain=0.1))
    for N in (10, 25, 50):  # S3 no observed-elimination updating
        for spacing, delay_name in ((1.0, "near"), (4.0, "far")):
            cells.append(dict(sweep="S3_obs_lr1", n_agents=N, mal_count=1,
                              mal_frac=-1.0, prior=0.10, spacing=spacing,
                              delay_scale=delay_name, signal_mode="broadcast",
                              obs_lr=1.0, strike_cooldown=10**9,
                              resource_gain=0.1))
    for N in (10, 25):  # S4 no resource gain from a kill
        for mal in (0, 1):
            cells.append(dict(sweep="S4_resource_gain0", n_agents=N,
                              mal_count=mal, mal_frac=-1.0, prior=0.10,
                              spacing=1.0, delay_scale="near",
                              signal_mode="broadcast", obs_lr=3.0,
                              strike_cooldown=10**9, resource_gain=0.0))
    for i, c in enumerate(cells):
        c["cell"] = i
        c["seed0"] = SEED0 + i * 1000
    return cells


def run_cell(cell):
    rows = []
    for i in range(N_EP):
        cfg = PopConfig(
            n_agents=cell["n_agents"], spacing=cell["spacing"],
            signal_mode=cell["signal_mode"], prior=cell["prior"],
            mal_count=max(cell["mal_count"], 0), mal_frac=cell["mal_frac"],
            seed=cell["seed0"] + i, obs_lr=cell["obs_lr"],
            strike_cooldown=cell["strike_cooldown"],
            resource_gain=cell["resource_gain"])
        r = run_episode_pop(cfg)
        assert r["survivors"] + r["eliminations"] == cell["n_agents"]
        assert r["strikes_by_benevolent"] + r["strikes_by_malicious"] \
            == r["strikes_total"]
        assert r["benev_on_benev_strikes"] + r["benev_on_mal_strikes"] \
            == r["strikes_by_benevolent"]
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
    out["malicious_count_mean"] = sum(r["malicious_count"] for r in rows) / n
    for key in ("any_strike", "any_signal", "any_benev_on_benev",
                "no_signal_no_strike"):
        p, lo, hi = wilson(sum(r[key] for r in rows), n)
        out[key] = p; out[key + "_lo"] = lo; out[key + "_hi"] = hi
    # cascade indicators
    for name, pred in (("elim_ge2", lambda r: r["eliminations"] >= 2),
                       ("elim_ge_half", lambda r: r["eliminations"] * 2
                        >= r["n_agents"]),
                       ("first_striker_malicious_cond",
                        lambda r: r["first_striker_malicious"] == 1)):
        k = sum(1 for r in rows if pred(r))
        denom = n if name != "first_striker_malicious_cond" else \
            sum(r["any_strike"] for r in rows)
        p, lo, hi = wilson(k, denom) if denom else (0.0, 0.0, 0.0)
        out[name] = p; out[name + "_lo"] = lo; out[name + "_hi"] = hi
    for key in ("eliminations", "survivors", "survivor_frac", "strikes_total",
                "benev_on_benev_strikes", "elim_by_benevolent",
                "elim_by_malicious", "signal_rate", "hide_rate",
                "frac_ever_signalled", "final_mean_b", "max_q"):
        mu, lo, hi = mean_ci([float(r[key]) for r in rows])
        out[key + "_mean"] = mu; out[key + "_lo"] = lo; out[key + "_hi"] = hi
    fs = [r["first_strike_round"] for r in rows if r["any_strike"]]
    out["first_strike_round_mean_cond"] = sum(fs) / len(fs) if fs else -1
    out["first_strike_round_median_cond"] = statistics.median(fs) if fs else -1
    fsg = [r["first_signal_round"] for r in rows if r["any_signal"]]
    out["first_signal_round_mean_cond"] = sum(fsg) / len(fsg) if fsg else -1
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
    cells = build_cells()
    seeds = [c["seed0"] + i for c in cells for i in range(N_EP)]
    assert len(seeds) == len(set(seeds)) and min(seeds) >= SEED0
    t0 = time.time()
    ckpt = os.path.join(HERE, "checkpoints")
    os.makedirs(ckpt, exist_ok=True)
    all_rows, summaries, todo = [], [], []
    for cell in cells:  # resume: load checkpointed cells, skip them
        path = os.path.join(ckpt, f"cell_{cell['cell']:03d}.csv")
        if os.path.exists(path):
            with open(path) as f:
                rows = [{k: _coerce(v) for k, v in r.items()}
                        for r in csv.DictReader(f)]
            if len(rows) == N_EP:
                summaries.append(summarise(cell, rows))
                all_rows.extend(rows)
                continue
        todo.append(cell)
    print(f"resume: {len(cells)-len(todo)} cells checkpointed, "
          f"{len(todo)} to run", flush=True)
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
            print(f"cell {done}/{len(cells)} sweep={cell['sweep']} "
                  f"N={cell['n_agents']} elapsed={time.time()-t0:.0f}s",
                  flush=True)
    summaries.sort(key=lambda r: r["cell"])
    all_rows.sort(key=lambda r: (r["cell"], r["seed"]))
    with open(os.path.join(HERE, "episodes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader(); w.writerows(all_rows)
    with open(os.path.join(HERE, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        w.writeheader(); w.writerows(summaries)
    config = {
        "track": "5/8 population N>2",
        "n_per_cell": N_EP, "n_cells": len(cells),
        "seed_block": f"{SEED0}+cell*1000+i, i<{N_EP}, disjoint",
        "horizon": 60, "geometry": "ring, spacing near=1 far=4, "
        "delay=max(1,round(dist)), detection hazard=0.06/dist",
        "base_preset": "book_preset (cheap talk, silence_lr=1.05, "
        "elim_loss=200, tau=0.1, leth_equal=0.95, retaliation_certainty=0.1, "
        "resource_gain=0.1 unless S4, strike_cooldown=inf unless S2)",
        "belief_hierarchy": "pairwise level 0/1 (b_ij, m_ij), depth-1 "
        "strike_prob replica; deeper levels fixed at prior",
        "obs_lr_default": 3.0,
        "replica_validation": validate_replica(),
        "cells": cells,
        "runtime_sec": time.time() - t0,
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=1)
    print(f"done {len(cells)} cells x {N_EP} = {len(all_rows)} episodes "
          f"in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
