#!/usr/bin/env python3
"""Phase B track 6: communication rerun, revised core (alpha=1).

Book preset, force_both_benevolent=True throughout (p_hostile = belief prior
only). n=500/cell. Paired seeds: within a section+prior all conditions share
seed0 (paired comparisons); seed0 blocks are disjoint across section+prior,
starting 762000 (760000+ block; offset avoids Phase A smoke seeds
760000-761299). Old numbers: runs/02_communication/REPORT.md (alpha=0, n=300).
"""
import csv, hashlib, json, math, os, sys
from dataclasses import asdict
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from book_dark_forest import book_preset, run_batch, signal_posterior  # noqa: E402
import book_dark_forest as B  # noqa: E402

# Exact memoization (core untouched): within one cell cfg is fixed except seed
# (seed enters none of these functions), so caching strike_prob/action_eus/
# _boom_terms/signal_posterior/choice_probs/lethality on their non-cfg args,
# cleared per cell, returns bit-identical results. Validated identical vs
# uncached run_batch on 4 configs x 60 episodes (cheap/costly/credible+disarm/
# silence-strict) before use; ~1.5-3x faster under shared-CPU contention.
_CACHES = {k: {} for k in ('sp','eu','boom','sig','choice','leth')}
_ORIG = {}
def _install_cache():
    if _ORIG: return
    for k,n in [('sp','strike_prob'),('eu','action_eus'),('boom','_boom_terms'),
                ('sig','signal_posterior'),('choice','choice_probs'),('leth','lethality')]:
        _ORIG[k]=getattr(B,n)
    def ctxkey(c): return (c.p_exp,c.knows_coords,c.my_tech,c.other_tech,
                            c.verified_peace,c.payoff_base,c.rounds_left)
    def sp(depth,beliefs,ctx,cfg):
        if depth<=0: return B.clamp(beliefs[0])
        k=(depth,tuple(beliefs),ctxkey(ctx)); v=_CACHES['sp'].get(k)
        if v is None: v=_ORIG['sp'](depth,beliefs,ctx,cfg); _CACHES['sp'][k]=v
        return v
    def eu(beliefs,q,ctx,cfg,q_signal=None):
        k=(tuple(beliefs),q,ctxkey(ctx),q_signal); v=_CACHES['eu'].get(k)
        if v is None: v=_ORIG['eu'](beliefs,q,ctx,cfg,q_signal=q_signal); _CACHES['eu'][k]=v
        return dict(v)
    def boom(ctx,cfg):
        k=(ctx.my_tech,ctx.other_tech); v=_CACHES['boom'].get(k)
        if v is None: v=_ORIG['boom'](ctx,cfg); _CACHES['boom'][k]=v
        return v
    def sig(prior,cfg,decay=1.0):
        k=(prior,decay); v=_CACHES['sig'].get(k)
        if v is None: v=_ORIG['sig'](prior,cfg,decay); _CACHES['sig'][k]=v
        return v
    def choice(eus,tau):
        k=(tuple(eus.items()),tau); v=_CACHES['choice'].get(k)
        if v is None: v=_ORIG['choice'](eus,tau); _CACHES['choice'][k]=v
        return dict(v)
    def leth(a,d,cfg):
        k=(a,d); v=_CACHES['leth'].get(k)
        if v is None: v=_ORIG['leth'](a,d,cfg); _CACHES['leth'][k]=v
        return v
    B.strike_prob,B.action_eus,B._boom_terms,B.signal_posterior,B.choice_probs,B.lethality = sp,eu,boom,sig,choice,leth
def _clear_cache():
    _install_cache()
    for v in _CACHES.values(): v.clear()

N = 500
P_MAIN = [0.05, 0.10, 0.25]
P_GRID = [0.0, 0.01, 0.02, 0.035, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50]
# section seed offsets (prior index within section * 1000 added; n=500 < 1000)
SEC_OFF = {"a_credibility": 0, "b_silence": 20000, "c_costly": 40000,
           "d_disarm": 50000}
SEED_BASE = 762000

CRED = {
    "cheap_0.85_0.85":    dict(signal_lik_h=0.85, signal_lik_b=0.85),
    "cheap_0.5_0.5":      dict(signal_lik_h=0.50, signal_lik_b=0.50),
    "weak_0.4_0.6":       dict(signal_lik_h=0.40, signal_lik_b=0.60),
    "shipped_0.15_0.85":  dict(signal_lik_h=0.15, signal_lik_b=0.85),
    "strong_0.05_0.95":   dict(signal_lik_h=0.05, signal_lik_b=0.95),
    "perverse_0.85_0.15": dict(signal_lik_h=0.85, signal_lik_b=0.15),
}
CHEAP, CREDIBLE = CRED["cheap_0.85_0.85"], CRED["shipped_0.15_0.85"]
COSTS = [1, 2, 5, 10, 20]
MULTS = [1, 2, 3, 5, 10]


def cells():
    """(section, condition, overrides, p_hostile)"""
    out = []
    # (a) credibility spectrum: p* grid for 5 distinct-LR levels + cheap0.5 main sanity
    for lab, kw in CRED.items():
        priors = P_MAIN if lab == "cheap_0.5_0.5" else P_GRID
        for p in priors:
            out.append(("a_credibility", lab, dict(kw), p))
    # (b) silence: main grid all lr x after; p* grid for 4 key conditions
    sil_grid = {(1.0, False), (1.05, False), (1.2, False), (1.2, True)}
    for lr in [1.0, 1.01, 1.02, 1.05, 1.1, 1.2]:
        for after in [False, True]:
            priors = P_GRID if (lr, after) in sil_grid else P_MAIN
            for p in priors:
                out.append(("b_silence", f"lr{lr}_after{int(after)}",
                            dict(silence_lr=lr, silence_after_delay_only=after), p))
    # (c) costly signalling proper (cheap-talk base): observed cost x mult,
    #     priors 0.10/0.25; cost0 collapsed (mult-invariant); unobserved control
    for p in [0.10, 0.25]:
        out.append(("c_costly", "obs_cost0", dict(CHEAP), p))
        for c in COSTS:
            for m in MULTS:
                out.append(("c_costly", f"obs_cost{c}_mult{m}",
                            dict(CHEAP, observed_signal_cost=float(c),
                                 hostile_mimicry_cost_mult=float(m)), p))
            out.append(("c_costly", f"unobs_cost{c}",
                        dict(CHEAP, signal_cost=float(c)), p))
    # (d) disarmament cheap vs credible: main for 0/5/20, p* grid for 60
    for clab, ckw in [("cheap", CHEAP), ("credible", CREDIBLE)]:
        for dis in [0, 5, 20, 60]:
            priors = P_GRID if dis == 60 else P_MAIN
            for p in priors:
                out.append(("d_disarm", f"{clab}_disarm{dis}",
                            dict(ckw, disarm_rounds=dis), p))
    return out


def seed0_for(section, p, all_priors):
    # prior slot: index in sorted union of priors used in that section
    return SEED_BASE + SEC_OFF[section] + all_priors[section].index(p) * 1000


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 0.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def run_cell(args):
    idx, section, cond, kw, p, seed0 = args
    cfg = book_preset(p_hostile=p, force_both_benevolent=True, **kw)
    assert cfg.boom_anticipation == 1.0
    _clear_cache()
    rows = run_batch(cfg, N, seed0)
    k = sum(r["any_strike"] for r in rows)
    lo, hi = wilson(k, N)
    fsr = [r["first_strike_round"] for r in rows if r["first_strike_round"] >= 0]
    res = dict(cell_idx=idx, section=section, condition=cond, p_hostile=p, n=N,
               seed0=seed0, overrides=json.dumps(kw, sort_keys=True),
               any_strike=k / N, strike_lo=lo, strike_hi=hi,
               mutual_survival=sum(r["mutual_survival"] for r in rows) / N,
               peace_frac=sum(r["peace_frac"] for r in rows) / N,
               hide_frac=sum(r["hide_frac"] for r in rows) / N,
               signal_frac=sum(r["signal_frac"] for r in rows) / N,
               mean_max_q=sum((r["max_q_a"] + r["max_q_b"]) / 2 for r in rows) / N,
               mean_final_b=sum((r["final_b_a"] + r["final_b_b"]) / 2 for r in rows) / N,
               mean_payoff=sum((r["payoff_a"] + r["payoff_b"]) / 2 for r in rows) / N,
               mean_first_strike_round=(sum(fsr) / len(fsr) if fsr else -1),
               frac_strike_by_round16=sum(1 for r in rows
                   if 0 <= r["first_strike_round"] <= 16) / N,
               mean_rounds=sum(r["rounds_played"] for r in rows) / N)
    return res, [int(r["any_strike"]) for r in rows]


def paired(a, b):
    """diff a-b on paired seeds: mean, normal-approx 95% CI."""
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mu = sum(d) / n
    var = sum((x - mu) ** 2 for x in d) / (n - 1)
    se = math.sqrt(var / n)
    return mu, mu - 1.959964 * se, mu + 1.959964 * se


TRACE_CONDS = {
    "obs_cost0": dict(CHEAP),
    "obs_cost5_mult1": dict(CHEAP, observed_signal_cost=5.0, hostile_mimicry_cost_mult=1.0),
    "obs_cost5_mult3": dict(CHEAP, observed_signal_cost=5.0, hostile_mimicry_cost_mult=3.0),
    "obs_cost5_mult10": dict(CHEAP, observed_signal_cost=5.0, hostile_mimicry_cost_mult=10.0),
    "obs_cost20_mult3": dict(CHEAP, observed_signal_cost=20.0, hostile_mimicry_cost_mult=3.0),
    "obs_cost20_mult10": dict(CHEAP, observed_signal_cost=20.0, hostile_mimicry_cost_mult=10.0),
    "unobs_cost5": dict(CHEAP, signal_cost=5.0),
    "unobs_cost20": dict(CHEAP, signal_cost=20.0),
}
TRACE_ROUNDS = [0, 2, 4, 6, 8, 10, 12, 16, 20, 30, 40, 59]


def run_trace(args):
    cond, kw, p, seed0 = args
    cfg = book_preset(p_hostile=p, force_both_benevolent=True, trace=True, **kw)
    _clear_cache()
    rows = run_batch(cfg, N, seed0)
    out = []
    for t in TRACE_ROUNDS:
        bs, qs, sig, alive = [], [], [], 0
        struck_by = 0
        for r in rows:
            tr = r["trace"]
            if any(x["act_a"] == "X" or x["act_b"] == "X" for x in tr if x["round"] <= t):
                struck_by += 1
            row = next((x for x in tr if x["round"] == t), None)
            if row is None:
                continue
            alive += 1
            bs += [row["b_a"], row["b_b"]]
            qs += [row["q_a"], row["q_b"]]
            sig += [row["act_a"] == "S", row["act_b"] == "S"]
        out.append(dict(condition=cond, p_hostile=p, round=t, n=N, seed0=seed0,
                        frac_both_alive_at_round=alive / N,
                        frac_struck_by_round=struck_by / N,
                        mean_b=(sum(bs) / len(bs) if bs else None),
                        mean_q=(sum(qs) / len(qs) if qs else None),
                        signal_share=(sum(sig) / len(sig) if sig else None)))
    return out


def pstar(points, target):
    pts = sorted(points)
    if pts[0][1] >= target:
        return 0.0, "at_or_below_grid_min"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y0 < target <= y1:
            return x0 + (target - y0) * (x1 - x0) / (y1 - y0), "interpolated"
    return None, "never_crosses"


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    cs = cells()
    all_priors = {}
    for sec, _, _, p in cs:
        all_priors.setdefault(sec, set()).add(p)
    all_priors = {s: sorted(v) for s, v in all_priors.items()}
    jobs = [(i, sec, cond, kw, p, seed0_for(sec, p, all_priors))
            for i, (sec, cond, kw, p) in enumerate(cs)]
    print(f"{len(jobs)} cells x n={N} = {len(jobs)*N} episodes", flush=True)
    results, strikes = {}, {}
    ckpt = os.path.join(HERE, "checkpoint_cells.jsonl")
    if os.path.exists(ckpt):
        for line in open(ckpt):
            if line.strip():
                res, st = json.loads(line)
                results[res["cell_idx"]] = res
                strikes[(res["section"], res["condition"], res["p_hostile"])] = st
        print(f"resumed {len(results)} checkpointed cells", flush=True)
    todo = [j for j in jobs if j[0] not in results]
    with ProcessPoolExecutor(max_workers=4) as ex, open(ckpt, "a") as ck:
        futs = {ex.submit(run_cell, j): j for j in todo}
        done = 0
        for fut in as_completed(futs):
            res, st = fut.result()
            results[res["cell_idx"]] = res
            strikes[(res["section"], res["condition"], res["p_hostile"])] = st
            ck.write(json.dumps([res, st]) + "\n"); ck.flush()
            done += 1
            if done % 20 == 0:
                print(f"  {done}/{len(todo)} new ({len(results)}/{len(jobs)} total)", flush=True)
    rows = [results[i] for i in sorted(results)]
    write_csv(os.path.join(HERE, "results_all.csv"), rows)
    for sec in SEC_OFF:
        write_csv(os.path.join(HERE, f"results_{sec}.csv"),
                  [r for r in rows if r["section"] == sec])

    # paired comparisons
    comps = []
    def add_comp(sec, cond, ref, p, label):
        a = strikes.get((sec, cond, p)); b = strikes.get((sec, ref, p))
        if a is None or b is None:
            return
        mu, lo, hi = paired(a, b)
        comps.append(dict(section=sec, comparison=label, condition=cond,
                          reference=ref, p_hostile=p, n=N,
                          strike_condition=sum(a) / N, strike_reference=sum(b) / N,
                          paired_diff=mu, diff_lo=lo, diff_hi=hi))
    for cond in CRED:
        for p in P_GRID:
            if cond != "cheap_0.85_0.85":
                add_comp("a_credibility", cond, "cheap_0.85_0.85", p, "vs_cheap")
    for lr in [1.0, 1.01, 1.02, 1.05, 1.1, 1.2]:
        for after in [0, 1]:
            for p in P_GRID:
                if not (lr == 1.0 and after == 0):
                    add_comp("b_silence", f"lr{lr}_after{after}", "lr1.0_after0", p,
                             "vs_lr1.0_immediate")
    for p in [0.10, 0.25]:
        for c in COSTS:
            # suppression: mult1 (observed, uninformative) vs cost0
            add_comp("c_costly", f"obs_cost{c}_mult1", "obs_cost0", p, "suppression_mult1_vs_cost0")
            add_comp("c_costly", f"unobs_cost{c}", "obs_cost0", p, "unobserved_vs_cost0")
            for m in MULTS:
                if m > 1:
                    # belief effect holding sender cost fixed
                    add_comp("c_costly", f"obs_cost{c}_mult{m}", f"obs_cost{c}_mult1", p,
                             "belief_mult_vs_mult1_same_cost")
                    add_comp("c_costly", f"obs_cost{c}_mult{m}", "obs_cost0", p,
                             "total_vs_cost0")
    for clab in ["cheap", "credible"]:
        for dis in [5, 20, 60]:
            for p in P_GRID:
                add_comp("d_disarm", f"{clab}_disarm{dis}", f"{clab}_disarm0", p,
                         "vs_disarm0_same_credibility")
    for dis in [0, 5, 20, 60]:
        for p in P_MAIN:
            add_comp("d_disarm", f"credible_disarm{dis}", f"cheap_disarm{dis}", p,
                     "credible_vs_cheap_same_disarm")
    write_csv(os.path.join(HERE, "comparisons_paired.csv"), comps)

    # p* table
    ps = []
    by = {}
    for r in rows:
        by.setdefault((r["section"], r["condition"]), []).append(
            (r["p_hostile"], r["any_strike"]))
    for (sec, cond), pts in sorted(by.items()):
        if len(pts) < 8:
            continue
        p50, n50 = pstar(pts, 0.5)
        p10, n10 = pstar(pts, 0.1)
        d = dict(pts)
        ps.append(dict(section=sec, condition=cond, pstar_50=p50, pstar_50_note=n50,
                       pstar_10=p10, pstar_10_note=n10,
                       strike_at_p0_05=d.get(0.05), strike_at_p0_10=d.get(0.10),
                       strike_at_p0_25=d.get(0.25), strike_at_p0_50=d.get(0.50)))
    write_csv(os.path.join(HERE, "pstar.csv"), ps)

    # posterior after one signal (analytic)
    post = []
    for c in [0] + COSTS:
        for m in MULTS:
            cfg = book_preset(observed_signal_cost=float(c),
                              hostile_mimicry_cost_mult=float(m))
            post.append(dict(observed_cost=c, mimicry_mult=m,
                             signal_cost_temperature=cfg.signal_cost_temperature,
                             odds_factor=math.exp(-(m - 1) * c / cfg.signal_cost_temperature),
                             posterior_from_0_10=signal_posterior(0.10, cfg),
                             posterior_from_0_25=signal_posterior(0.25, cfg)))
    for lab, kw in CRED.items():
        cfg = book_preset(**kw)
        post.append(dict(observed_cost=0, mimicry_mult=1,
                         signal_cost_temperature=cfg.signal_cost_temperature,
                         odds_factor=None,
                         posterior_from_0_10=signal_posterior(0.10, cfg),
                         posterior_from_0_25=signal_posterior(0.25, cfg),
                         credibility=lab))
    # normalise keys
    for r in post:
        r.setdefault("credibility", "cheap_0.85_0.85")
    write_csv(os.path.join(HERE, "posterior_table.csv"), post)

    # traces (same paired seeds as section c for that prior)
    tjobs = [(cond, kw, p, seed0_for("c_costly", p, all_priors))
             for cond, kw in TRACE_CONDS.items() for p in [0.10, 0.25]]
    trows = []
    tckpt = os.path.join(HERE, "checkpoint_trace.jsonl")
    done_t = set()
    if os.path.exists(tckpt):
        for line in open(tckpt):
            if line.strip():
                out = json.loads(line); trows += out
                done_t.add((out[0]["condition"], out[0]["p_hostile"]))
    ttodo = [j for j in tjobs if (j[0], j[2]) not in done_t]
    print(f"trace: {len(ttodo)}/{len(tjobs)} jobs to run", flush=True)
    with ProcessPoolExecutor(max_workers=4) as ex, open(tckpt, "a") as ck:
        for out in ex.map(run_trace, ttodo):
            trows += out
            ck.write(json.dumps(out) + "\n"); ck.flush()
    write_csv(os.path.join(HERE, "trace_summary.csv"), trows)

    core = open(os.path.join(ROOT, "book_dark_forest.py"), "rb").read()
    cfg = {
        "date": "2026-12-24", "phase": "B track 6 communication rerun (revised core)",
        "n_per_cell": N, "n_cells": len(jobs), "n_episodes_main": len(jobs) * N,
        "n_trace_episodes": len(tjobs) * N,
        "seed_base": SEED_BASE,
        "seed_scheme": "paired within section+prior (all conditions share seed0); "
                       "disjoint 1000-blocks across section+prior; offsets "
                       + json.dumps(SEC_OFF) + "; 762000 start avoids Phase A "
                       "smoke seeds 760000-761299, within assigned 760000+ block",
        "book_preset": asdict(book_preset()),
        "force_both_benevolent": True, "boom_anticipation_alpha": 1.0,
        "signal_cost_temperature": 5.0,
        "p_grid": P_GRID, "p_main": P_MAIN,
        "costly_costs": COSTS, "costly_mults": MULTS,
        "old_comparison": "runs/02_communication/REPORT.md (alpha=0, n=300/cell, "
                          "disjoint seeds 1200000+)",
        "book_dark_forest_sha256": hashlib.sha256(core).hexdigest(),
        "notes": "Wilson 95% CIs; paired diffs normal-approx 95% CI on per-episode "
                 "differences; p* linear interpolation first crossing on old grid",
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(cfg, f, indent=2)
    print("done", len(rows), "cells,", len(comps), "comparisons,", len(trows), "trace rows")


if __name__ == "__main__":
    main()
