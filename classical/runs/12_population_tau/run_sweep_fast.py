"""Run the Phase B track-3 sweep with the validated C port (pop_fast.c).

Same cells/seeds/design as run_sweep.py (Python reference harness in
population_tau.py).  C port validation (see REPORT.md): q/gain grid vs
Python replica max diff ~1e-16; episode means vs 22 Python checkpoint
cells and 3 extra Python configs within Monte Carlo noise.  RNG stream
differs from Python (own splitmix64, seeded per episode), so paired
contrasts are within-C common random numbers.
"""
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_sweep import build_cells, summarise, _coerce
from population_tau import validate_replica

HERE = os.path.dirname(os.path.abspath(__file__))


def run_cell(cell):
    out = subprocess.check_output(
        [os.path.join(HERE, "pop_fast"), str(cell["n_agents"]),
         "1" if cell["signal_mode"] == "pairwise" else "0",
         str(cell["spacing"]), str(cell["mal_count"]), str(cell["prior"]),
         str(cell["alpha"]), str(cell["tau_q"]), str(cell["tau_choice"]),
         str(cell["n_ep"]), str(cell["seed0"])], text=True)
    rows = []
    for r in csv.DictReader(io.StringIO(out)):
        r = {k: _coerce(v) for k, v in r.items()}
        assert r["survivors"] + r["eliminations"] == cell["n_agents"]
        rows.append({**cell, **r})
    assert len(rows) == cell["n_ep"]
    return rows


def main():
    configs, cells = build_cells()
    total_eps = sum(c["n_ep"] for c in cells)
    print(f"{len(cells)} cells, {total_eps} episodes (C port)", flush=True)
    t0 = time.time()
    ckpt = os.path.join(HERE, "checkpoints_fast")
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
            if done % 20 == 0 or done == len(cells):
                print(f"cell {done}/{len(cells)} elapsed={time.time()-t0:.0f}s",
                      flush=True)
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
        "alpha/tau variants reuse episode seeds (C splitmix64 stream)",
        "n_cells": len(cells), "total_episodes": total_eps,
        "horizon": 60,
        "geometry": "ring, spacing near=1 far=4, delay=max(1,round(dist)), "
        "detection hazard=0.06/dist (Track 5)",
        "core": "revised book_dark_forest.py sha256=" + core_hash,
        "alpha": "boom_anticipation: 1=revised book_preset, 0=pre-revision; "
        "p_boom=0.02 in EU anticipation only, realised tech fixed equal "
        "(Track-5 simplification retained; alpha effect exactly 0 at "
        "p_boom=0)",
        "tau": "tau_q=modelled-other recursion, tau_choice=actual draws; "
        "equal except split variants; tau=0 deterministic best response",
        "engine": "pop_fast.c (gcc -O2) port of population_tau.py; Python "
        "harness retained as reference. Validation: q/gain grid vs Python "
        "replica max diff ~1e-16 (alpha 0/1, tau 0/0.001/0.1/0.3); "
        "episode means vs 22 Python checkpoint cells (n=300) and 3 extra "
        "Python configs within MC noise (REPORT.md).",
        "replica_validation_python": {
            f"alpha{a}_tau{t}": validate_replica(alpha=a, tau=t)
            for a in (0.0, 1.0) for t in (0.0, 0.001, 0.01, 0.03, 0.1, 0.3)},
        "alpha0_regression_python": "population_tau.py alpha=0 episode-for-"
        "episode identical to Track-5 population.py on tested configs",
        "cells": cells,
        "runtime_sec": time.time() - t0,
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=1)
    print(f"done {len(cells)} cells, {len(all_rows)} episodes "
          f"in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
