"""Track 4/8: TECH EXPLOSION & RESOURCES (book-faithful Dark Forest).

Headline: book_preset(), force_both_benevolent=True, n=300/cell, Wilson 95% CIs.
Seeds: cell i uses block 1_400_000 + i*1000, seeds block..block+299 (disjoint).
Core (../../book_dark_forest.py) is imported, never modified. trace=True is used
only in sections a/b/e to extract decision-time tech / strike counts; it does
not consume RNG (self-checked below against trace=False on identical seeds).
"""
from __future__ import annotations
import csv, gzip, itertools, json, math, os, statistics, sys, time
from dataclasses import asdict, replace
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import book_dark_forest as B

# Exact memoization of B.strike_prob (core file unmodified). Output depends
# only on depth, beliefs[:depth+1], ctx.(p_exp,my_tech,other_tech,
# verified_peace,payoff_base) and the cfg fields in _cfgkey: ctx.knows_coords
# is overridden True for the modelled other and ctx.rounds_left is unused by
# action_eus (annuity uses cfg.horizon). Verified identical to the original
# on 300 random states and on full episode batches (same seeds -> same rows).
_orig_strike_prob = B.strike_prob
_sp_cache = {}
def _cfgkey(cfg):
    return (cfg.p_hostile, cfg.tau, cfg.signal_lik_h, cfg.signal_lik_b, cfg.elim_loss,
            cfg.hide_payoff, cfg.peace_payoff, cfg.strike_cost, cfg.resource_regime,
            cfg.resource_gain, cfg.growth_rate, cfg.leth_equal, cfg.leth_adv,
            cfg.leth_disadv, cfg.retaliation_certainty, cfg.delay, cfg.discount,
            cfg.horizon, cfg.verify_prob_benevolent, cfg.unverified_peace_bonus,
            cfg.signal_cost, cfg.indestructible, cfg.strike_enabled)
def _strike_prob_cached(depth, beliefs, ctx, cfg):
    key = (depth, tuple(beliefs[:depth + 1]), ctx.p_exp, ctx.my_tech, ctx.other_tech,
           ctx.verified_peace, ctx.payoff_base, _cfgkey(cfg))
    v = _sp_cache.get(key)
    if v is None:
        v = _orig_strike_prob(depth, beliefs, ctx, cfg)
        _sp_cache[key] = v
    return v
B.strike_prob = _strike_prob_cached

# Core crash workaround (core unmodified): run_episode's horizon drain does
# sorted(inbox) on (arrival, kind, sender, payload_dict) tuples; ties on the
# first three (e.g. a retaliation and a chosen strike from the same sender
# arriving the same round) raise TypeError comparing dicts. Stable sort by
# the first three fields is identical whenever core does not crash, and uses
# insertion order for the would-crash ties.
B.sorted = lambda it: sorted(it, key=lambda x: (x[0], x[1], x[2]))

OUT = os.path.dirname(os.path.abspath(__file__))
N = 300
SEED_BASE = 1_400_000
PH = [0.05, 0.1, 0.25]

def cells():
    cs = []
    def add(section, **kw):
        cs.append({"cell_id": f"{section}{len([c for c in cs if c['section']==section]):03d}",
                   "section": section, "kw": kw})
    # (a) boom x delay x p_hostile
    for ph, delay, pb in itertools.product(PH, [0, 8, 20], [0, 0.005, 0.02, 0.05, 0.1, 0.2]):
        add("a", p_hostile=ph, delay=delay, p_boom=pb)
    # (b) asymmetric initial tech x boom (delay=8 default)
    for ph, (ta, tb), pb in itertools.product(PH, [(1, 1), (2, 1), (1, 3)], [0, 0.02, 0.1]):
        add("b", p_hostile=ph, tech_a=ta, tech_b=tb, p_boom=pb)
    # (c) resource factorial; p_hostile=0.01 isolation + headline set
    for ph, regime, gain, gr in itertools.product(
            [0.01] + PH, ["fixed_pie", "abundant", "growth"], [0, 0.1, 0.5, 2], [0, 0.02, 0.1]):
        add("c", p_hostile=ph, resource_regime=regime, resource_gain=gain, growth_rate=gr)
    # (d) scarcity proxy: hide_payoff x regime
    for ph, hide, regime in itertools.product(PH, [0.2, 1.0], ["fixed_pie", "abundant", "growth"]):
        add("d", p_hostile=ph, hide_payoff=hide, resource_regime=regime)
    # (e) reusable weapons
    for ph, cd in itertools.product(PH, [10**9, 5, 20]):
        add("e", p_hostile=ph, strike_cooldown=cd)
    for i, c in enumerate(cs):
        c["index"] = i
        c["seed0"] = SEED_BASE + i * 1000
    return cs

def wilson(k, n, z=1.959964):
    if n == 0: return (float("nan"),) * 3
    p = k / n; den = 1 + z * z / n
    cen = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, cen - half), min(1.0, cen + half)

def trace_extract(r, cfg):
    """Decision-time tech at first strike etc. Trace row t is recorded AFTER
    round t's boom phase, so decision-time tech at round t is trace[t-1]
    (initial tech if t=0)."""
    tr = r["trace"]; fsr = r["first_strike_round"]; striker = r["striker"]
    out = {"n_strike_actions": sum((row["act_a"] == "X") + (row["act_b"] == "X") for row in tr),
           "second_strike_action": 0, "tech_a_at_strike": "", "tech_b_at_strike": "",
           "striker_boomed": "", "opp_boomed": "", "striker_tech_minus_opp": "",
           "booms_before_strike": "", "catchup_round": "", "overtake_round": "",
           "trailer_struck_first": "", "leader_struck_first": ""}
    # repeat strike = same agent strikes >=2 times (not A and B once each)
    out["second_strike_action"] = int(
        sum(row["act_a"] == "X" for row in tr) >= 2 or
        sum(row["act_b"] == "X" for row in tr) >= 2)
    # catch-up / overtake for asymmetric starts (decision-time approx: trace rows)
    if cfg.tech_a != cfg.tech_b:
        lead, trail = (0, 1) if cfg.tech_a > cfg.tech_b else (1, 0)
        keys = ["tech_a", "tech_b"]
        for row in tr:
            if out["catchup_round"] == "" and row[keys[trail]] >= row[keys[lead]]:
                out["catchup_round"] = row["round"]
            if out["overtake_round"] == "" and row[keys[trail]] > row[keys[lead]]:
                out["overtake_round"] = row["round"]
        if striker:
            si = 0 if striker == "A" else 1
            out["trailer_struck_first"] = int(si == trail)
            out["leader_struck_first"] = int(si == lead)
    if fsr >= 0 and striker:
        if fsr == 0:
            ta, tb = cfg.tech_a, cfg.tech_b
        else:
            prev = [row for row in tr if row["round"] == fsr - 1]
            ta, tb = (prev[0]["tech_a"], prev[0]["tech_b"]) if prev else (cfg.tech_a, cfg.tech_b)
        out["tech_a_at_strike"], out["tech_b_at_strike"] = ta, tb
        s_tech, o_tech = (ta, tb) if striker == "A" else (tb, ta)
        s_init, o_init = (cfg.tech_a, cfg.tech_b) if striker == "A" else (cfg.tech_b, cfg.tech_a)
        out["striker_boomed"] = int(s_tech > s_init)
        out["opp_boomed"] = int(o_tech > o_init)
        out["striker_tech_minus_opp"] = s_tech - o_tech
        out["booms_before_strike"] = (ta - cfg.tech_a) + (tb - cfg.tech_b)
    return out

EP_FIELDS = ["cell_id", "section", "seed", "p_hostile", "delay", "p_boom", "tech_a_init",
             "tech_b_init", "resource_regime", "resource_gain", "growth_rate", "hide_payoff",
             "strike_cooldown", "any_strike", "first_strike_round", "striker",
             "mutual_survival", "eliminated_any", "peace_frac", "hide_frac", "signal_frac",
             "max_q_a", "max_q_b", "final_b_a", "final_b_b", "payoff_a", "payoff_b",
             "tech_a_final", "tech_b_final", "n_strike_actions", "second_strike_action",
             "tech_a_at_strike", "tech_b_at_strike", "striker_boomed", "opp_boomed",
             "striker_tech_minus_opp", "booms_before_strike", "catchup_round",
             "overtake_round", "trailer_struck_first", "leader_struck_first"]

def run_cell(cell):
    _sp_cache.clear()
    cfg = B.book_preset(force_both_benevolent=True, **cell["kw"])
    eps = []
    if cell["section"] in ("a", "b", "e"):
        rows = []
        for i in range(N):
            r = B.run_episode(replace(cfg, seed=cell["seed0"] + i, trace=True))
            ex = trace_extract(r, cfg); r.pop("trace", None)
            rows.append(r); eps.append((cell["seed0"] + i, r, ex))
    else:
        rows = B.run_batch(cfg, N, cell["seed0"])
        eps = [(cell["seed0"] + i, r, {}) for i, r in enumerate(rows)]
    ep_rows = []
    for seed, r, ex in eps:
        d = {"cell_id": cell["cell_id"], "section": cell["section"], "seed": seed,
             "p_hostile": cfg.p_hostile, "delay": cfg.delay, "p_boom": cfg.p_boom,
             "tech_a_init": cfg.tech_a, "tech_b_init": cfg.tech_b,
             "resource_regime": cfg.resource_regime, "resource_gain": cfg.resource_gain,
             "growth_rate": cfg.growth_rate, "hide_payoff": cfg.hide_payoff,
             "strike_cooldown": cfg.strike_cooldown, "any_strike": r["any_strike"],
             "first_strike_round": r["first_strike_round"], "striker": r["striker"],
             "mutual_survival": r["mutual_survival"], "eliminated_any": r["eliminated_any"],
             "peace_frac": r["peace_frac"], "hide_frac": r["hide_frac"],
             "signal_frac": r["signal_frac"], "max_q_a": r["max_q_a"], "max_q_b": r["max_q_b"],
             "final_b_a": r["final_b_a"], "final_b_b": r["final_b_b"],
             "payoff_a": r["payoff_a"], "payoff_b": r["payoff_b"],
             "tech_a_final": r["tech_a"], "tech_b_final": r["tech_b"]}
        d.update({k: ex.get(k, "") for k in EP_FIELDS if k not in d})
        ep_rows.append(d)
    return cell, summarize_cell(cell, cfg, rows, ep_rows), ep_rows

def mean(xs): xs = list(xs); return sum(xs) / len(xs) if xs else float("nan")
def cond_mean(ep_rows, key, cond):
    xs = [float(r[key]) for r in ep_rows if cond(r) and r[key] != ""]
    return mean(xs) if xs else ""

def summarize_cell(cell, cfg, rows, ep_rows):
    n = len(rows)
    s = {"cell_id": cell["cell_id"], "section": cell["section"], "index": cell["index"],
         "seed0": cell["seed0"], "n": n, "p_hostile": cfg.p_hostile, "delay": cfg.delay,
         "p_boom": cfg.p_boom, "tech_a_init": cfg.tech_a, "tech_b_init": cfg.tech_b,
         "resource_regime": cfg.resource_regime, "resource_gain": cfg.resource_gain,
         "growth_rate": cfg.growth_rate, "hide_payoff": cfg.hide_payoff,
         "strike_cooldown": cfg.strike_cooldown}
    for key in ["any_strike", "eliminated_any", "mutual_survival"]:
        k = sum(r[key] for r in rows); p, lo, hi = wilson(k, n)
        s[key] = p; s[key + "_lo"] = lo; s[key + "_hi"] = hi; s[key + "_k"] = k
    s["peace_frac"] = mean(r["peace_frac"] for r in rows)
    s["hide_frac"] = mean(r["hide_frac"] for r in rows)
    s["signal_frac"] = mean(r["signal_frac"] for r in rows)
    s["max_q_mean"] = mean((r["max_q_a"] + r["max_q_b"]) / 2 for r in rows)
    s["payoff_mean"] = mean((r["payoff_a"] + r["payoff_b"]) / 2 for r in rows)
    s["tech_final_mean"] = mean((r["tech_a"] + r["tech_b"]) / 2 for r in rows)
    fsr = [r["first_strike_round"] for r in rows if r["any_strike"]]
    s["fsr_median_cond"] = statistics.median(fsr) if fsr else ""
    s["fsr_mean_cond"] = mean(fsr) if fsr else ""
    s["fsr_q25_cond"] = statistics.quantiles(fsr, n=4)[0] if len(fsr) >= 4 else ""
    s["fsr_q75_cond"] = statistics.quantiles(fsr, n=4)[2] if len(fsr) >= 4 else ""
    s["striker_A_share_cond"] = mean(r["striker"] == "A" for r in rows if r["any_strike"]) if fsr else ""
    struck = lambda r: r["any_strike"] == 1
    s["striker_boomed_share_cond"] = cond_mean(ep_rows, "striker_boomed", struck)
    s["opp_boomed_share_cond"] = cond_mean(ep_rows, "opp_boomed", struck)
    s["striker_ahead_share_cond"] = cond_mean(
        [{**r, "_v": int(r["striker_tech_minus_opp"] > 0) if r["striker_tech_minus_opp"] != "" else ""}
         for r in ep_rows], "_v", struck)
    s["striker_behind_share_cond"] = cond_mean(
        [{**r, "_v": int(r["striker_tech_minus_opp"] < 0) if r["striker_tech_minus_opp"] != "" else ""}
         for r in ep_rows], "_v", struck)
    s["booms_before_strike_mean_cond"] = cond_mean(ep_rows, "booms_before_strike", struck)
    s["second_strike_action_rate"] = cond_mean(ep_rows, "second_strike_action", lambda r: True)
    s["catchup_rate"] = cond_mean(
        [{**r, "_v": int(r["catchup_round"] != "") if cfg.tech_a != cfg.tech_b else ""} for r in ep_rows],
        "_v", lambda r: True)
    s["overtake_rate"] = cond_mean(
        [{**r, "_v": int(r["overtake_round"] != "") if cfg.tech_a != cfg.tech_b else ""} for r in ep_rows],
        "_v", lambda r: True)
    s["trailer_struck_first_share_cond"] = cond_mean(ep_rows, "trailer_struck_first", struck)
    s["leader_struck_first_share_cond"] = cond_mean(ep_rows, "leader_struck_first", struck)
    return s

def analytic():
    """EU/q at a representative decision point (p_exp=0.5, knows coords).
    Mechanism check only; not episodes. Note p_boom appears nowhere in
    action_eus/strike_prob: boom fear cannot enter EU directly."""
    out = []
    def row(kind, cfg, my, oth, label):
        ctx = B.Ctx(p_exp=0.5, knows_coords=True, my_tech=my, other_tech=oth)
        bel = [cfg.p_hostile] * 8
        q = B.strike_prob(2, bel, ctx, cfg); eus = B.action_eus(bel, q, ctx, cfg)
        out.append({"kind": kind, "label": label, "p_hostile": cfg.p_hostile,
                    "my_tech": my, "other_tech": oth, "resource_regime": cfg.resource_regime,
                    "resource_gain": cfg.resource_gain, "growth_rate": cfg.growth_rate,
                    "hide_payoff": cfg.hide_payoff, "q": q, "eu_hide": eus["H"],
                    "eu_signal": eus["S"], "eu_strike": eus["X"]})
    for ph in [0.01] + PH:
        for my, oth in [(1, 1), (2, 1), (1, 2), (1, 3), (3, 1)]:
            row("tech", B.book_preset(p_hostile=ph), my, oth, f"{my}v{oth}")
        for regime in ["fixed_pie", "abundant", "growth"]:
            for gain in [0, 0.1, 0.5, 2]:
                row("resource", B.book_preset(p_hostile=ph, resource_regime=regime,
                    resource_gain=gain, growth_rate=0.1), 1, 1, f"{regime}/gain{gain}")
            for hide in [0.2, 1.0]:
                row("hide_proxy", B.book_preset(p_hostile=ph, resource_regime=regime,
                    hide_payoff=hide), 1, 1, f"{regime}/hide{hide}")
    return out

def main():
    # self-check: trace does not change outcomes/RNG
    cfg = B.book_preset(p_hostile=0.1, force_both_benevolent=True)
    r1 = B.run_batch(cfg, 5, SEED_BASE - 100)
    r2 = [B.run_episode(replace(cfg, seed=SEED_BASE - 100 + i, trace=True)) for i in range(5)]
    for x in r2: x.pop("trace")
    assert r1 == r2, "trace changed outcomes"
    cs = cells()
    assert len({c["seed0"] for c in cs}) == len(cs)
    print(f"{len(cs)} cells x {N} = {len(cs)*N} episodes; seed blocks "
          f"{cs[0]['seed0']}..{cs[-1]['seed0']+N-1} (1000-wide, disjoint)", flush=True)
    with open(os.path.join(OUT, "config.json"), "w") as f:
        json.dump({"track": "04_tech_resources", "n_per_cell": N, "seed_base": SEED_BASE,
                   "seed_block_width": 1000, "force_both_benevolent": True,
                   "preset": "book_preset()", "base_config": asdict(B.book_preset(
                       force_both_benevolent=True)),
                   "cells": cs, "wilson_z": 1.959964,
                   "notes": ["p_boom absent from action_eus/strike_prob (no anticipated-boom term)",
                             "resource_gain enters EU only under fixed_pie; growth_rate only under growth",
                             "delay=0: signals/strikes scheduled at t+0 are never delivered in-loop (strikes drain at horizon); peace impossible",
                             "trace=True extraction in a/b/e; verified outcome-identical on 5 seeds",
                             "exact memoization wrapper around strike_prob (core unmodified); verified identical on random states + episode batches",
                             "sorted(inbox) tie crash in core horizon drain worked around with stable key sort in this script only; identical where core does not crash"]},
                  f, indent=1, default=str)
    ana = analytic()
    with open(os.path.join(OUT, "analytic_eu.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ana[0])); w.writeheader(); w.writerows(ana)

    partial = os.path.join(OUT, "cells_summary_partial.csv")
    ep_path = os.path.join(OUT, "episodes.csv")
    done, summaries = set(), []
    if os.path.exists(partial):
        with open(partial) as f:
            summaries = list(csv.DictReader(f)); done = {s["cell_id"] for s in summaries}
        print(f"resuming: {len(done)} cells already done", flush=True)
    todo = [c for c in cs if c["cell_id"] not in done]
    mode = "a" if done and os.path.exists(ep_path) else "w"
    t0 = time.time(); completed = len(done)
    with open(ep_path, mode, newline="") as ef, open(partial, mode, newline="") as pf:
        ew = csv.DictWriter(ef, fieldnames=EP_FIELDS)
        if mode == "w": ew.writeheader()
        pw = None
        if summaries:
            pw = csv.DictWriter(pf, fieldnames=list(summaries[0]))
        with Pool(4) as pool:
            for cell, summ, ep_rows in pool.imap_unordered(run_cell, todo, chunksize=1):
                if pw is None:
                    pw = csv.DictWriter(pf, fieldnames=list(summ)); pw.writeheader()
                pw.writerow(summ); pf.flush(); summaries.append(summ)
                ew.writerows(ep_rows); ef.flush()
                completed += 1
                print(f"[{completed}/{len(cs)}] {cell['cell_id']} {cell['kw']} "
                      f"strike={summ['any_strike']:.3f} elapsed={time.time()-t0:.0f}s", flush=True)
    # final sorted outputs
    summaries.sort(key=lambda s: int(s["index"]))
    with open(os.path.join(OUT, "cells_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summaries[0])); w.writeheader(); w.writerows(summaries)
    for sec in "abcde":
        rows = [s for s in summaries if s["section"] == sec]
        with open(os.path.join(OUT, f"section_{sec}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(ep_path, "rb") as fi, gzip.open(ep_path + ".gz", "wb") as fo:
        fo.write(fi.read())
    os.remove(ep_path); os.remove(partial)
    print(f"DONE {len(summaries)} cells in {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
