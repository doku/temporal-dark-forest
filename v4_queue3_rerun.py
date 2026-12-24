"""V4 fixed-belief rerun of Queue 3 (3.1 transparency, 3.2 channel noise,
3.3 asymmetry), Track T3, 2026-12-23.

Design (declared before running):
- Game/config identical to archived queue3: balanced_pie pie R=1.6, rho=20
  (async budget 20 vs sync 1), 5x5 policy grid, horizon 240, c_switch=0.35,
  hazard=0.08, tremble=0.02, init pairs cycling the same 5 diagonal pairs,
  fast_role alternating by index. Outcome: mutual-cooperation rate;
  Delta = async - sync, paired by seed.
- n=500 pairs/cell (archived: 150). Fresh seeds, same 500 seeds reused
  across cells within an experiment (CRN) so level contrasts are paired:
  3.1 seeds 520000-520499, 3.2 seeds 521000-521499, 3.3 seeds 522000-522499.
- Both belief arms on the same seeds: belief_context='fixed' (headline)
  and 'legacy' (pre-fix wrong-context update; reproduces archived cells
  exactly -- see test_queue3_belief_context.py).
- Labels: p_reveal is a SHARED INSTANTANEOUS ORACLE (one common coin/round;
  both posteriors set to delta on opponent's current policy, bypassing
  delay, noiseless). 3.3B stakes are PERCEIVED-ONLY (fast agent's planner
  table only; realized rounds resolve at pie=1.6 for both).
- Declared Holm families (alpha=0.05, paired-t normal-approx p):
  F31a: 21 cell Deltas (fixed). F31b: 36 transparency contrasts
    {Delta(p)-Delta(0), async(p)-async(0)} p>0 x d in {0,1,2} (fixed).
  F32a: 24 cell Deltas (fixed). F32b: 36 noise contrasts vs value=0
    {Delta(v)-Delta(0), async(v)-async(0)} (fixed).
  F33a: 8 asym-delay cell Deltas (fixed). F33b: 9 asym-stakes cell Deltas
    (fixed). F33c: 13 secondary contrasts {Delta(pair)-Delta(2,2) (7),
    Delta(cd,d)-Delta(0,d) cd<0 (6)} (fixed).
  F31c/F32c/F33d: per-cell Delta_fixed - Delta_legacy (21/24/17 tests).
  Legacy-arm cell Deltas are reported with raw p only (replication arm).
- Outputs: runs/v4_queue3_1/, runs/v4_queue3_2/, runs/v4_queue3_3/ each
  with pair_deltas.csv + config.json + summary.json + results.csv.
  Archived runs/queue_3_* are not touched.
"""

from __future__ import annotations

import csv
import json
import math
import multiprocessing as mp
import time
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import archive_utils
import exp1_simulator as sim
import fast_markov_engine as fme
import queue3_3_asymmetry as q33
import stats_helper as sh

INIT_PAIRS = q33.INIT_PAIRS
N_PAIRS = 500
BELIEFS = ("fixed", "legacy")

TABLE = None
STAKE_TABLES: Dict[float, object] = {}


def _init_worker() -> None:
    global TABLE, STAKE_TABLES
    TABLE = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    STAKE_TABLES = {0.0: TABLE,
                    -1.0: q33.build_custom_payoff_table(-1.0),
                    -2.0: q33.build_custom_payoff_table(-2.0)}
    _init_fast()


def _pair_original(task: Tuple[str, dict, int, int]) -> dict:
    """One (cell, seed) row: sync/async MC under fixed and legacy beliefs."""
    exp, cell, idx, seed = task
    fr = "A" if idx % 2 == 0 else "B"
    ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
    row: Dict[str, object] = dict(cell)
    row.update(seed=seed, idx=idx, fast_role=fr, init_a=ia, init_b=ib)
    for belief in BELIEFS:
        if exp == "3_3" and cell["part"] == "B_stakes_perceived_only":
            tf = STAKE_TABLES[float(cell["cd_fast"])]
            ms = q33.run_asym_stakes_ep(tf, TABLE, "sync", int(cell["delay"]),
                                        fr, ia, ib, seed, belief_context=belief)
            ma = q33.run_asym_stakes_ep(tf, TABLE, "async", int(cell["delay"]),
                                        fr, ia, ib, seed, belief_context=belief)
        else:
            kw = dict(ratio=20, fast_role=fr, init_a=ia, init_b=ib, seed=seed,
                      belief_context=belief)
            if exp == "3_1":
                kw.update(delay_a=cell["delay"], delay_b=cell["delay"],
                          p_reveal=cell["p_reveal"])
            elif exp == "3_2":
                kw.update(delay_a=cell["delay"], delay_b=cell["delay"],
                          **{cell["type"]: cell["value"]})
            else:  # 3_3 part A
                df, ds = cell["d_fast"], cell["d_slow"]
                kw.update(delay_a=df if fr == "A" else ds,
                          delay_b=ds if fr == "A" else df)
            ms = fme.run_fast_episode(TABLE, fme.FastEpisodeParams(mode="sync", **kw))["mutual_coop_rate"]
            ma = fme.run_fast_episode(TABLE, fme.FastEpisodeParams(mode="async", **kw))["mutual_coop_rate"]
        row[f"mc_sync_{belief}"] = ms
        row[f"mc_async_{belief}"] = ma
        row[f"delta_{belief}"] = ma - ms
    return row


def _pair(task: Tuple[str, dict, int, int]) -> dict:
    """Same row as _pair_original via the validated fast_mc replica."""
    exp, cell, idx, seed = task
    fr = "A" if idx % 2 == 0 else "B"
    ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
    row: Dict[str, object] = dict(cell)
    row.update(seed=seed, idx=idx, fast_role=fr, init_a=ia, init_b=ib)
    for belief in BELIEFS:
        if exp == "3_3" and cell["part"] == "B_stakes_perceived_only":
            tf = STAKE_TABLES[float(cell["cd_fast"])]
            ta, tb = (tf, TABLE) if fr == "A" else (TABLE, tf)
            kw = dict(delay_a=int(cell["delay"]), delay_b=int(cell["delay"]))
        else:
            ta = tb = TABLE
            if exp == "3_1":
                kw = dict(delay_a=cell["delay"], delay_b=cell["delay"],
                          p_reveal=cell["p_reveal"])
            elif exp == "3_2":
                kw = dict(delay_a=cell["delay"], delay_b=cell["delay"],
                          **{cell["type"]: cell["value"]})
            else:
                df, ds = cell["d_fast"], cell["d_slow"]
                kw = dict(delay_a=df if fr == "A" else ds,
                          delay_b=ds if fr == "A" else df)
        ms = fast_mc(ta, tb, mode="sync", fast_role=fr, init_a=ia, init_b=ib,
                     seed=seed, belief_context=belief, **kw)
        ma = fast_mc(ta, tb, mode="async", fast_role=fr, init_a=ia, init_b=ib,
                     seed=seed, belief_context=belief, **kw)
        row[f"mc_sync_{belief}"] = ms
        row[f"mc_async_{belief}"] = ma
        row[f"delta_{belief}"] = ma - ms
    return row


def paired_t_p(diffs: Sequence[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


def stat(diffs: Sequence[float]) -> dict:
    est = sh.mean_ci_normal(list(diffs))
    return {"n": len(diffs), "mean": est.estimate, "se": est.se,
            "ci_lo": est.lo, "ci_hi": est.hi,
            "p_raw": paired_t_p(diffs)}


def apply_holm(items: List[dict], family: str) -> None:
    adj = sh.holm_adjust([it["p_raw"] for it in items])
    for it, a in zip(items, adj):
        it["holm_family"] = family
        it["p_holm"] = a
        it["reject_holm_05"] = a < 0.05


def cell_key(exp: str, cell: dict) -> Tuple:
    if exp == "3_1":
        return (cell["delay"], cell["p_reveal"])
    if exp == "3_2":
        return (cell["type"], cell["value"], cell["delay"])
    if cell["part"] == "A_delay":
        return ("A", cell["d_fast"], cell["d_slow"])
    return ("B", cell["cd_fast"], cell["delay"])


def run_experiment(exp: str, cells: List[dict], seed_base: int,
                   pool: mp.Pool) -> Tuple[List[dict], Dict[Tuple, List[dict]]]:
    tasks = [(exp, cell, idx, seed_base + idx)
             for cell in cells for idx in range(N_PAIRS)]
    rows = pool.map(_pair, tasks, chunksize=20)
    by_cell: Dict[Tuple, List[dict]] = {}
    for r in rows:
        by_cell.setdefault(cell_key(exp, r), []).append(r)
    for v in by_cell.values():
        v.sort(key=lambda r: r["idx"])
    return rows, by_cell


def cell_summaries(exp: str, cells: List[dict],
                   by_cell: Dict[Tuple, List[dict]]) -> List[dict]:
    out = []
    for cell in cells:
        rs = by_cell[cell_key(exp, cell)]
        s: Dict[str, object] = dict(cell)
        s["n_pairs"] = len(rs)
        for belief in BELIEFS:
            s[f"mc_sync_{belief}"] = sum(r[f"mc_sync_{belief}"] for r in rs) / len(rs)
            s[f"mc_async_{belief}"] = sum(r[f"mc_async_{belief}"] for r in rs) / len(rs)
            s[f"delta_{belief}"] = stat([r[f"delta_{belief}"] for r in rs])
        s["delta_fixed_minus_legacy"] = stat(
            [r["delta_fixed"] - r["delta_legacy"] for r in rs])
        out.append(s)
    return out


def contrast(by_cell, key_hi, key_lo, field_hi: str, label: str) -> dict:
    hi = by_cell[key_hi]
    lo = {r["idx"]: r for r in by_cell[key_lo]}
    diffs = [r[field_hi] - lo[r["idx"]][field_hi] for r in hi]
    d = stat(diffs)
    d["contrast"] = label
    return d


def write_outputs(exp: str, out_dir: Path, rows: List[dict],
                  summaries: List[dict], contrasts: List[dict],
                  seed_base: int, families: dict, labels: dict,
                  elapsed: float) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_utils.write_pair_deltas(out_dir, rows)
    flat = []
    for s in summaries:
        f = {k: v for k, v in s.items() if not isinstance(v, dict)}
        for belief in BELIEFS:
            d = s[f"delta_{belief}"]
            f[f"delta_{belief}_mean"] = d["mean"]
            f[f"delta_{belief}_ci_lo"] = d["ci_lo"]
            f[f"delta_{belief}_ci_hi"] = d["ci_hi"]
            f[f"delta_{belief}_p_raw"] = d["p_raw"]
            if "p_holm" in d:
                f[f"delta_{belief}_p_holm"] = d["p_holm"]
        d = s["delta_fixed_minus_legacy"]
        f["delta_fixed_minus_legacy_mean"] = d["mean"]
        f["delta_fixed_minus_legacy_ci_lo"] = d["ci_lo"]
        f["delta_fixed_minus_legacy_ci_hi"] = d["ci_hi"]
        f["delta_fixed_minus_legacy_p_holm"] = d.get("p_holm")
        flat.append(f)
    with (out_dir / "results.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0].keys()))
        w.writeheader()
        w.writerows(flat)
    (out_dir / "summary.json").write_text(json.dumps(
        {"experiment": exp, "elapsed_sec": round(elapsed, 2),
         "holm_families_declared": families, "labels": labels,
         "cells": summaries, "contrasts_fixed": contrasts}, indent=2))
    archive_utils.write_config(
        out_dir, script="v4_queue3_rerun.py",
        params={"experiment": exp, "n_pairs_per_cell": N_PAIRS,
                "game": "balanced_pie pie R=1.6, rho=20, 5x5 grid, horizon 240, "
                        "c_switch=0.35, hazard=0.08, tremble=0.02",
                "belief_arms": list(BELIEFS), "engine": "fast_mc exact MC-only replica of "
                        "fast_markov_engine/queue3_3 clone (validated exact on 480 eps; "
                        "see test_queue3_belief_context.TestFastReplica)",
                "holm_families_declared": families, "labels": labels},
        seed_ranges={f"queue{exp}": [seed_base, seed_base + N_PAIRS - 1]},
        outputs=["pair_deltas.csv", "config.json", "summary.json", "results.csv"])


def main() -> None:
    t_all = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(4, initializer=_init_worker) as pool:
        # ---- 3.1 partial transparency (shared instantaneous oracle) ----
        t0 = time.time()
        cells31 = [{"delay": d, "p_reveal": p}
                   for d in (0, 1, 2)
                   for p in (0.0, 0.05, 0.10, 0.25, 0.50, 0.75, 1.0)]
        rows, by = run_experiment("3_1", cells31, 520000, pool)
        sums = cell_summaries("3_1", cells31, by)
        apply_holm([s["delta_fixed"] for s in sums], "F31a m=21 cell Deltas fixed")
        apply_holm([s["delta_fixed_minus_legacy"] for s in sums],
                   "F31c m=21 Delta_fixed-Delta_legacy")
        cons = []
        for d in (0, 1, 2):
            for p in (0.05, 0.10, 0.25, 0.50, 0.75, 1.0):
                cons.append(contrast(by, (d, p), (d, 0.0), "delta_fixed",
                                     f"Delta(p={p})-Delta(p=0) d={d}"))
                cons.append(contrast(by, (d, p), (d, 0.0), "mc_async_fixed",
                                     f"asyncMC(p={p})-asyncMC(p=0) d={d}"))
        apply_holm(cons, "F31b m=36 transparency contrasts fixed")
        write_outputs("3_1", Path("runs/v4_queue3_1"), rows, sums, cons, 520000,
                      {"F31a": "21 cell Deltas (fixed)", "F31b": "36 transparency contrasts (fixed)",
                       "F31c": "21 Delta_fixed-Delta_legacy"},
                      {"p_reveal": "shared instantaneous oracle: common coin/round, "
                                   "both posteriors delta on opponent current policy, "
                                   "bypasses delay, noiseless"},
                      time.time() - t0)
        print(f"3.1 done {time.time()-t0:.0f}s", flush=True)

        # ---- 3.2 channel noise ----
        t0 = time.time()
        cells32 = ([{"type": "obs_flip_prob", "value": v, "delay": d}
                    for v in (0.0, 0.05, 0.10, 0.15) for d in (0, 1, 2)] +
                   [{"type": "msg_drop_prob", "value": v, "delay": d}
                    for v in (0.0, 0.10, 0.25, 0.50) for d in (0, 1, 2)])
        rows, by = run_experiment("3_2", cells32, 521000, pool)
        sums = cell_summaries("3_2", cells32, by)
        apply_holm([s["delta_fixed"] for s in sums], "F32a m=24 cell Deltas fixed")
        apply_holm([s["delta_fixed_minus_legacy"] for s in sums],
                   "F32c m=24 Delta_fixed-Delta_legacy")
        cons = []
        for typ, vals in (("obs_flip_prob", (0.05, 0.10, 0.15)),
                          ("msg_drop_prob", (0.10, 0.25, 0.50))):
            for v in vals:
                for d in (0, 1, 2):
                    cons.append(contrast(by, (typ, v, d), (typ, 0.0, d),
                                         "delta_fixed", f"Delta({typ}={v})-Delta(0) d={d}"))
                    cons.append(contrast(by, (typ, v, d), (typ, 0.0, d),
                                         "mc_async_fixed", f"asyncMC({typ}={v})-asyncMC(0) d={d}"))
        apply_holm(cons, "F32b m=36 noise contrasts fixed")
        write_outputs("3_2", Path("runs/v4_queue3_2"), rows, sums, cons, 521000,
                      {"F32a": "24 cell Deltas (fixed)", "F32b": "36 noise contrasts (fixed)",
                       "F32c": "24 Delta_fixed-Delta_legacy"},
                      {"belief_misspecification": "updates assume clean observations; "
                                                  "flip/drop channel not modelled by agents"},
                      time.time() - t0)
        print(f"3.2 done {time.time()-t0:.0f}s", flush=True)

        # ---- 3.3 asymmetry ----
        t0 = time.time()
        delay_pairs = [(0, 0), (0, 2), (2, 0), (2, 2), (0, 4), (4, 0), (1, 4), (4, 1)]
        cells33 = ([{"part": "A_delay", "d_fast": df, "d_slow": ds,
                     "cd_fast": "", "delay": ""} for df, ds in delay_pairs] +
                   [{"part": "B_stakes_perceived_only", "d_fast": "", "d_slow": "",
                     "cd_fast": cd, "delay": d}
                    for cd in (0.0, -1.0, -2.0) for d in (0, 1, 2)])
        rows, by = run_experiment("3_3", cells33, 522000, pool)
        sums = cell_summaries("3_3", cells33, by)
        apply_holm([s["delta_fixed"] for s in sums if s["part"] == "A_delay"],
                   "F33a m=8 asym-delay Deltas fixed")
        apply_holm([s["delta_fixed"] for s in sums if s["part"] != "A_delay"],
                   "F33b m=9 asym-stakes Deltas fixed")
        apply_holm([s["delta_fixed_minus_legacy"] for s in sums],
                   "F33d m=17 Delta_fixed-Delta_legacy")
        cons = []
        for df, ds in delay_pairs:
            if (df, ds) != (2, 2):
                cons.append(contrast(by, ("A", df, ds), ("A", 2, 2), "delta_fixed",
                                     f"Delta(d_fast={df},d_slow={ds})-Delta(2,2)"))
        for cd in (-1.0, -2.0):
            for d in (0, 1, 2):
                cons.append(contrast(by, ("B", cd, d), ("B", 0.0, d), "delta_fixed",
                                     f"Delta(cd_fast={cd},d={d})-Delta(cd=0,d={d})"))
        apply_holm(cons, "F33c m=13 secondary contrasts fixed")
        write_outputs("3_3", Path("runs/v4_queue3_3"), rows, sums, cons, 522000,
                      {"F33a": "8 asym-delay Deltas (fixed)",
                       "F33b": "9 asym-stakes Deltas (fixed)",
                       "F33c": "13 secondary contrasts (fixed)",
                       "F33d": "17 Delta_fixed-Delta_legacy"},
                      {"stakes": "perceived-only: cd_fast in fast agent planner table only; "
                                 "realized rounds resolve at pie=1.6 for both"},
                      time.time() - t0)
        print(f"3.3 done {time.time()-t0:.0f}s", flush=True)
    print(f"ALL done {time.time()-t_all:.0f}s")




# ---------------------------------------------------------------------------
# Exact MC-only fast replica of fme.run_fast_episode / q33.run_asym_stakes_ep
# ---------------------------------------------------------------------------
# Skips bookkeeping that cannot affect actions (payoffs/squeeze via the
# separate order_rng, belief accuracy, entropy, switch counts). Every RNG
# stream that affects actions (act/search/chan) is drawn in the same order
# and count as the original; candidate sampling uses the identical
# search_rng.sample(range(25), bud) call. Posterior/eval arithmetic is
# numpy-vectorised, so floating-point summation order differs at ~1e-16;
# validated to reproduce the original MC rate exactly on a condition grid
# (test_queue3_belief_context.py::TestFastReplica). The original code path
# remains available via _pair_original for spot checks.
import random as _random

import numpy as _np

_NP_TABLES: Dict[int, object] = {}
_LIK = None       # _LIK[ctx][action] -> np array over policies; ctx 0=C,1=D,2=None
_ACTP = None      # _ACTP[ctx] -> list over policies of P(coop)
_INIT_IDX: Dict[str, int] = {}


def _init_fast() -> None:
    global _LIK, _ACTP
    pols = sim.POLICIES
    _LIK = {}
    for ctx, name in ((0, 0), (1, 1), (2, None)):
        coop = _np.array([p.coop_prob(name, 0.02) for p in pols])
        _LIK[ctx] = (coop, 1.0 - coop)  # action 0=COOP, 1=DEFECT
    _ACTP = {ctx: [float(x) for x in _LIK[ctx][0]] for ctx in (0, 1, 2)}
    for nm in ("ALL_C", "ALL_D", "TFT", "GENEROUS", "CAUTIOUS"):
        _INIT_IDX[nm] = fme.nearest_policy_index(pols, nm)


def _np_table(table) -> object:
    key = id(table)
    if key not in _NP_TABLES:
        _NP_TABLES[key] = _np.array(table.tables)  # [9][cand][opp]
    return _NP_TABLES[key]


def fast_mc(table_a, table_b, *, mode, delay_a, delay_b, fast_role,
            init_a, init_b, seed, belief_context="fixed",
            p_reveal=0.0, obs_flip_prob=0.0, msg_drop_prob=0.0) -> float:
    """MC rate only; replica of run_fast_episode (table_a=table_b) and of
    run_asym_stakes_ep (per-agent tables, p_reveal/noise = 0)."""
    tabs_a = _np_table(table_a)
    tabs_b = _np_table(table_b)
    act_rng_a = _random.Random(seed * 1009 + 11)
    act_rng_b = _random.Random(seed * 1009 + 23)
    search_rng_a = _random.Random(seed * 1009 + 37)
    search_rng_b = _random.Random(seed * 1009 + 59)
    chan_rng = _random.Random(seed * 1009 + 131)
    pol_a = _INIT_IDX[init_a]
    pol_b = _INIT_IDX[init_b]
    post_a = _np.full(25, 1.0 / 25)
    post_b = _np.full(25, 1.0 / 25)
    hist_a: List[int] = []
    hist_b: List[int] = []
    tx_a: List[int] = []  # transmitted A action per round, -1 = dropped
    tx_b: List[int] = []
    lo_b = None  # last observed B action for A (ctx code 0/1 or None)
    lo_a = None
    bud_a = 20 if (mode == "async" and fast_role == "A") else 1
    bud_b = 20 if (mode == "async" and fast_role == "B") else 1
    fixed = belief_context == "fixed"
    mc = 0
    for t in range(240):
        if p_reveal < 1.0:
            post_a = 0.92 * post_a + 0.08 / 25
            post_a = post_a / post_a.sum()
            post_b = 0.92 * post_b + 0.08 / 25
            post_b = post_b / post_b.sum()
        sr = t - 1 - delay_a
        if sr >= 0 and tx_b[sr] >= 0:
            ob = tx_b[sr]
            if p_reveal < 1.0:
                cr = sr - 1 - delay_b if fixed else sr - 1
                ctx = hist_a[cr] if cr >= 0 else 2
                post_a = post_a * _LIK[ctx][ob]
                s = post_a.sum()
                post_a = post_a / s if s > 0 else _np.full(25, 1.0 / 25)
            lo_b = ob
        sr = t - 1 - delay_b
        if sr >= 0 and tx_a[sr] >= 0:
            oa = tx_a[sr]
            if p_reveal < 1.0:
                cr = sr - 1 - delay_a if fixed else sr - 1
                ctx = hist_b[cr] if cr >= 0 else 2
                post_b = post_b * _LIK[ctx][oa]
                s = post_b.sum()
                post_b = post_b / s if s > 0 else _np.full(25, 1.0 / 25)
            lo_a = oa
        if p_reveal >= 1.0 or (p_reveal > 0.0 and chan_rng.random() < p_reveal):
            post_a = _np.zeros(25); post_a[pol_b] = 1.0
            post_b = _np.zeros(25); post_b[pol_a] = 1.0
        # pick A
        ctx_a = (hist_a[-1] if hist_a else 2) * 3 + (lo_b if lo_b is not None else 2)
        vals = tabs_a[ctx_a] @ post_a
        bi = pol_a
        bv = vals[pol_a]
        for ci in search_rng_a.sample(range(25), bud_a):
            v = vals[ci] - (0.35 if ci != pol_a else 0.0)
            if v > bv + 1e-6:
                bv, bi = v, ci
        pol_a = bi
        ctx_b = (hist_b[-1] if hist_b else 2) * 3 + (lo_a if lo_a is not None else 2)
        vals = tabs_b[ctx_b] @ post_b
        bi = pol_b
        bv = vals[pol_b]
        for ci in search_rng_b.sample(range(25), bud_b):
            v = vals[ci] - (0.35 if ci != pol_b else 0.0)
            if v > bv + 1e-6:
                bv, bi = v, ci
        pol_b = bi
        aa = 0 if act_rng_a.random() < _ACTP[lo_b if lo_b is not None else 2][pol_a] else 1
        ab = 0 if act_rng_b.random() < _ACTP[lo_a if lo_a is not None else 2][pol_b] else 1
        hist_a.append(aa)
        hist_b.append(ab)
        if aa == 0 and ab == 0:
            mc += 1
        if msg_drop_prob <= 0.0 or chan_rng.random() >= msg_drop_prob:
            tx_a.append((1 - aa) if (obs_flip_prob > 0.0 and chan_rng.random() < obs_flip_prob) else aa)
        else:
            tx_a.append(-1)
        if msg_drop_prob <= 0.0 or chan_rng.random() >= msg_drop_prob:
            tx_b.append((1 - ab) if (obs_flip_prob > 0.0 and chan_rng.random() < obs_flip_prob) else ab)
        else:
            tx_b.append(-1)
    return mc / 240.0


if __name__ == "__main__":
    main()
