"""Track 3/8 STAKES & WEAPONS — book-faithful Dark Forest.

Book preset, force_both_benevolent=True (p_hostile is then the belief prior /
recursion tail, not realised type), n>=300/cell, disjoint seed blocks
1300000 + cell_index*1000. Does not modify core model.
Outputs CSVs + config.json + tables.md in this directory.
"""
from __future__ import annotations
import argparse, csv, json, math, os, statistics, sys
from dataclasses import asdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import book_dark_forest as B  # noqa: E402
from book_dark_forest import (  # noqa: E402
    BookConfig, Ctx, action_eus, analytic_threshold_q, book_preset,
    run_batch, summarize)

# Exact memoization of the pure strike_prob (core file untouched).
# Cheap-talk signals make q_signal == q, so >half the recursion tree is
# duplicate calls; beliefs/p_exp paths also repeat across episodes in a cell.
# Key = (cell, depth, beliefs, p_exp, techs, verified, payoff_base,
# rounds_left); ctx.knows_coords is never read by strike_prob (modelled
# other always knows_coords=True), all cfg variation is captured by cell.
# Verified bit-identical episode rows vs uncached on a 30-episode check.
_orig_strike_prob = B.strike_prob
_sp_cache: dict = {}
_cell_key = [-1]


def _cached_strike_prob(depth, beliefs, ctx, cfg):
    key = (_cell_key[0], depth, tuple(beliefs), ctx.p_exp, ctx.my_tech,
           ctx.other_tech, ctx.verified_peace, ctx.payoff_base,
           ctx.rounds_left)
    v = _sp_cache.get(key)
    if v is not None:
        return v
    v = _orig_strike_prob(depth, beliefs, ctx, cfg)
    _sp_cache[key] = v
    return v


B.strike_prob = _cached_strike_prob

P3 = [0.05, 0.10, 0.25]
SEED_BASE = 1_300_000
SEED_STRIDE = 1000


def wilson(k: int, n: int, z: float = 1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cells():
    """(study, label, overrides) ; p_hostile inside overrides."""
    out = []
    def add(study, label, **kw):
        out.append({"study": study, "label": label, "overrides": kw})
    # (a) existential limit
    for L in [12, 50, 200, 1000, 10000]:
        for p in P3:
            add("a_elim", f"L={L:g},p={p:g}", elim_loss=float(L), p_hostile=p)
    # (b) strike cost
    for c in [0, 0.1, 2, 10, 50]:
        for p in P3:
            add("b_strike_cost", f"cost={c:g},p={p:g}", strike_cost=float(c), p_hostile=p)
    # (c) MAD map, literal: only leth_equal varies (adv/disadv stay book .99/.5)
    for leth in [0.35, 0.5, 0.8, 0.95, 0.99, 1.0]:
        for ret in [0, 0.1, 0.5, 1.0]:
            for p in P3:
                add("c_mad", f"leth={leth:g},ret={ret:g},p={p:g}",
                    leth_equal=leth, retaliation_certainty=float(ret), p_hostile=p)
    # (c-pure) supplementary: all lethality slots equal (boom-proof MAD), p=.1
    for leth in [0.35, 0.5, 0.8, 0.95, 0.99, 1.0]:
        for ret in [0, 0.1, 0.5, 1.0]:
            add("c_mad_pure", f"leth_all={leth:g},ret={ret:g},p=0.1",
                leth_equal=leth, leth_adv=leth, leth_disadv=leth,
                retaliation_certainty=float(ret), p_hostile=0.10)
    # (d1) tech asymmetry
    for ta, tb in [(1, 1), (2, 1), (3, 1), (1, 2)]:
        for p in P3:
            add("d_tech", f"tech={ta}v{tb},p={p:g}", tech_a=ta, tech_b=tb, p_hostile=p)
    # (d2) first-strike vs retaliation lethality, A advantaged 2v1:
    # leth_adv = A's first-strike kill prob; leth_disadv = B's retaliation kill prob
    for adv in [0.8, 0.95, 0.99, 1.0]:
        for dis in [0.1, 0.35, 0.5, 0.8]:
            for p in P3:
                add("d_leth_asym", f"adv={adv:g},disadv={dis:g},p={p:g}",
                    tech_a=2, tech_b=1, leth_adv=adv, leth_disadv=dis, p_hostile=p)
    # (e1) discount x horizon (book L=200)
    for disc in [0.9, 0.98, 0.999, 1.0]:
        for hor in [20, 60, 200]:
            for p in P3:
                add("e_disc_hor", f"disc={disc:g},hor={hor},p={p:g}",
                    discount=disc, horizon=hor, p_hostile=p)
    # (e2) discount x stakes (horizon 60)
    for disc in [0.9, 0.98, 0.999, 1.0]:
        for L in [12, 200, 10000]:
            for p in P3:
                add("e_disc_stakes", f"disc={disc:g},L={L:g},p={p:g}",
                    discount=disc, elim_loss=float(L), p_hostile=p)
    # (e3) horizon x stakes (discount .98), p in {.05,.25}
    for hor in [20, 60, 200]:
        for L in [12, 200, 10000]:
            for p in [0.05, 0.25]:
                add("e_hor_stakes", f"hor={hor},L={L:g},p={p:g}",
                    horizon=hor, elim_loss=float(L), p_hostile=p)
    # (f) peace x hide payoffs
    for peace in [1.0, 1.5, 2.5, 5.0]:
        for hide in [0.5, 1.0, 2.0]:
            for p in P3:
                add("f_payoffs", f"peace={peace:g},hide={hide:g},p={p:g}",
                    peace_payoff=peace, hide_payoff=hide, p_hostile=p)
    # threshold p* scans for main levers
    thr_configs = [
        ("book", {}),
        ("L=12", {"elim_loss": 12.0}),
        ("L=1000", {"elim_loss": 1000.0}),
        ("L=10000", {"elim_loss": 10000.0}),
        ("cost=0", {"strike_cost": 0.0}),
        ("cost=50", {"strike_cost": 50.0}),
        ("leth=.35,ret=.1", {"leth_equal": 0.35}),
        ("leth=.5,ret=1 (MAD)", {"leth_equal": 0.5, "retaliation_certainty": 1.0}),
        ("leth=.95,ret=1", {"retaliation_certainty": 1.0}),
        ("leth=1,ret=1", {"leth_equal": 1.0, "retaliation_certainty": 1.0}),
        ("tech=2v1", {"tech_a": 2, "tech_b": 1}),
        ("peace=5,hide=.5", {"peace_payoff": 5.0, "hide_payoff": 0.5}),
        ("peace=1,hide=2", {"peace_payoff": 1.0, "hide_payoff": 2.0}),
        ("disc=.9", {"discount": 0.9}),
    ]
    for name, kw in thr_configs:
        for p in [0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.25, 0.40]:
            add("threshold", f"{name},p={p:g}", p_hostile=p, **kw)
    for i, c in enumerate(out):
        c["cell"] = i
        c["seed0"] = SEED_BASE + i * SEED_STRIDE
    return out


def run_cell(args):
    cell, n = args
    _sp_cache.clear()
    _cell_key[0] = cell["cell"]
    cfg = book_preset(force_both_benevolent=True, **cell["overrides"])
    rows = run_batch(cfg, n, cell["seed0"])
    s = summarize(rows)
    k_strike = sum(r["any_strike"] for r in rows)
    k_elim = sum(r["eliminated_any"] for r in rows)
    slo, shi = wilson(k_strike, n)
    elo, ehi = wilson(k_elim, n)
    fsr = [r["first_strike_round"] for r in rows if r["any_strike"]]
    row = {
        "cell": cell["cell"], "study": cell["study"], "label": cell["label"],
        "seed0": cell["seed0"], "n": n,
        "p_hostile": cfg.p_hostile, "elim_loss": cfg.elim_loss,
        "strike_cost": cfg.strike_cost, "leth_equal": cfg.leth_equal,
        "leth_adv": cfg.leth_adv, "leth_disadv": cfg.leth_disadv,
        "retaliation_certainty": cfg.retaliation_certainty,
        "tech_a": cfg.tech_a, "tech_b": cfg.tech_b,
        "discount": cfg.discount, "horizon": cfg.horizon,
        "annuity": round(cfg.annuity(), 4),
        "peace_payoff": cfg.peace_payoff, "hide_payoff": cfg.hide_payoff,
        "peace_hide_ratio": cfg.peace_payoff / cfg.hide_payoff,
        "strike": s["any_strike"], "strike_lo": slo, "strike_hi": shi,
        "elim": s["eliminated_any"], "elim_lo": elo, "elim_hi": ehi,
        "mutual_survival": s["mutual_survival"],
        "peace_frac": s["peace_frac"], "hide_frac": s["hide_frac"],
        "signal_frac": s["signal_frac"],
        "max_q_mean": (s["max_q_a"] + s["max_q_b"]) / 2,
        "first_strike_round_median": statistics.median(fsr) if fsr else "",
        "striker_A_share": (sum(1 for r in rows if r["striker"] == "A") / k_strike
                            if k_strike else ""),
        "payoff_mean": sum(r["payoff_a"] + r["payoff_b"] for r in rows) / (2 * n),
        "analytic_q_p_exp_0.5": analytic_threshold_q(cfg, p_exp=0.5,
                                                     my_tech=cfg.tech_a,
                                                     other_tech=cfg.tech_b),
    }
    return row


def gap_root(cfg, p_exp=0.5, my=1, other=1):
    """Root(s) of EU(X)-EU(H) in q (b=q), scan+bisect; gap may DECREASE in q."""
    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=my, other_tech=other,
              rounds_left=cfg.horizon)
    def gap(q):
        e = action_eus([q, q], q, ctx, cfg)
        return e["X"] - e["H"]
    roots, prev_q, prev_g = [], 0.0, gap(0.0)
    for i in range(1, 201):
        q, g = i / 200, gap(i / 200)
        if prev_g == 0 or (prev_g > 0) != (g > 0):
            lo, hi = prev_q, q
            for _ in range(60):
                mid = (lo + hi) / 2
                if (gap(mid) > 0) == (prev_g > 0):
                    lo = mid
                else:
                    hi = mid
            roots.append(round((lo + hi) / 2, 4))
        prev_q, prev_g = q, g
    return roots, gap


def analytic_rows():
    rows = []
    def emit(kind, label, cfg, my=1, other=1):
        for p_exp in [0.2, 0.5, 1.0]:
            roots, gap = gap_root(cfg, p_exp, my, other)
            ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=my,
                      other_tech=other, rounds_left=cfg.horizon)
            e01 = action_eus([0.1, 0.1], 0.1, ctx, cfg)
            rows.append({
                "kind": kind, "label": label, "p_exp": p_exp,
                "annuity": round(cfg.annuity(), 3),
                "analytic_threshold_q": analytic_threshold_q(
                    cfg, p_exp=p_exp, my_tech=my, other_tech=other),
                "gap_XH_roots_q": ";".join(str(r) for r in roots),
                "gap_XH_q0": round(gap(0.0), 4), "gap_XH_q0.1": round(gap(0.1), 4),
                "gap_XH_q0.25": round(gap(0.25), 4), "gap_XH_q1": round(gap(1.0), 4),
                "EU_H_q0.1": round(e01["H"], 4), "EU_S_q0.1": round(e01["S"], 4),
                "EU_X_q0.1": round(e01["X"], 4),
            })
    for L in [0, 12, 50, 200, 1000, 10000, 1000000]:
        emit("elim", f"L={L:g}", book_preset(elim_loss=float(L)))
    for c in [0, 0.1, 2, 10, 50]:
        emit("strike_cost", f"cost={c:g}", book_preset(strike_cost=float(c)))
    for leth in [0.35, 0.5, 0.8, 0.95, 0.99, 1.0]:
        for ret in [0, 0.1, 0.5, 1.0]:
            emit("mad", f"leth={leth:g},ret={ret:g}",
                 book_preset(leth_equal=leth, retaliation_certainty=float(ret)))
    emit("tech", "tech=2v1 (A view)", book_preset(tech_a=2, tech_b=1), my=2, other=1)
    emit("tech", "tech=1v2 (A view)", book_preset(tech_a=1, tech_b=2), my=1, other=2)
    emit("tech", "tech=3v1 (A view)", book_preset(tech_a=3, tech_b=1), my=3, other=1)
    for disc in [0.9, 0.98, 0.999, 1.0]:
        for hor in [20, 60, 200]:
            emit("disc_hor", f"disc={disc:g},hor={hor}",
                 book_preset(discount=disc, horizon=hor))
    for peace in [1.0, 1.5, 2.5, 5.0]:
        for hide in [0.5, 1.0, 2.0]:
            emit("payoffs", f"peace={peace:g},hide={hide:g}",
                 book_preset(peace_payoff=peace, hide_payoff=hide))
    emit("delay0_check", "book but delay=0", book_preset(delay=0))
    return rows


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def fmt(v):
    return f"{100*v:.1f}" if isinstance(v, float) else str(v)


def pivot(rows, study, rowkey, colkey, metric="strike", extra=None):
    sel = [r for r in rows if r["study"] == study]
    rvals = sorted({r[rowkey] for r in sel}, key=lambda x: (str(type(x)), x))
    cvals = sorted({r[colkey] for r in sel}, key=lambda x: (str(type(x)), x))
    lines = [f"### {study}: {metric}% by {rowkey} (rows) x {colkey} (cols)"
             + (f" [{extra}]" if extra else ""),
             "| " + rowkey + " | " + " | ".join(str(c) for c in cvals) + " |",
             "|---|" + "---|" * len(cvals)]
    for rv in rvals:
        cells_md = []
        for cv in cvals:
            m = [r for r in sel if r[rowkey] == rv and r[colkey] == cv]
            cells_md.append(fmt(m[0][metric]) if m else "—")
        lines.append(f"| {rv} | " + " | ".join(cells_md) + " |")
    return "\n".join(lines)


def make_tables(rows):
    out = ["# Auto-generated pivot tables (strike % unless stated)", ""]
    out.append(pivot(rows, "a_elim", "elim_loss", "p_hostile"))
    out.append(pivot(rows, "a_elim", "elim_loss", "p_hostile", "elim"))
    out.append(pivot(rows, "a_elim", "elim_loss", "p_hostile", "signal_frac"))
    out.append(pivot(rows, "b_strike_cost", "strike_cost", "p_hostile"))
    out.append(pivot(rows, "b_strike_cost", "strike_cost", "p_hostile", "elim"))
    for p in P3:
        sub = [dict(r, _p=p) for r in rows
               if r["study"] == "c_mad" and r["p_hostile"] == p]
        # pivot() filters by study; temporarily relabel
        for r in sub:
            r["study"] = "c_mad_sub"
        out.append(pivot(sub, "c_mad_sub", "leth_equal",
                         "retaliation_certainty", extra=f"p={p}"))
        out.append(pivot(sub, "c_mad_sub", "leth_equal",
                         "retaliation_certainty", "elim", extra=f"p={p} elim"))
    out.append(pivot(rows, "c_mad_pure", "leth_equal", "retaliation_certainty",
                     extra="p=0.1, all leth slots equal"))
    out.append(pivot(rows, "c_mad_pure", "leth_equal", "retaliation_certainty",
                     "elim", extra="p=0.1 elim"))
    # d_tech: label as row
    out.append(pivot(rows, "d_tech", "label", "p_hostile"))
    for p in P3:
        sub = [dict(r) for r in rows
               if r["study"] == "d_leth_asym" and r["p_hostile"] == p]
        for r in sub:
            r["study"] = "d_sub"
        out.append(pivot(sub, "d_sub", "leth_adv", "leth_disadv",
                         extra=f"p={p}, tech2v1"))
        out.append(pivot(sub, "d_sub", "leth_adv", "leth_disadv",
                         "striker_A_share", extra=f"p={p} strikerA%"))
    for p in P3:
        sub = [dict(r) for r in rows
               if r["study"] == "e_disc_hor" and r["p_hostile"] == p]
        for r in sub:
            r["study"] = "e_sub"
        out.append(pivot(sub, "e_sub", "discount", "horizon", extra=f"p={p}"))
    for p in P3:
        sub = [dict(r) for r in rows
               if r["study"] == "e_disc_stakes" and r["p_hostile"] == p]
        for r in sub:
            r["study"] = "e2_sub"
        out.append(pivot(sub, "e2_sub", "discount", "elim_loss", extra=f"p={p}"))
    for p in [0.05, 0.25]:
        sub = [dict(r) for r in rows
               if r["study"] == "e_hor_stakes" and r["p_hostile"] == p]
        for r in sub:
            r["study"] = "e3_sub"
        out.append(pivot(sub, "e3_sub", "horizon", "elim_loss", extra=f"p={p}"))
    for p in P3:
        sub = [dict(r) for r in rows
               if r["study"] == "f_payoffs" and r["p_hostile"] == p]
        for r in sub:
            r["study"] = "f_sub"
        out.append(pivot(sub, "f_sub", "peace_payoff", "hide_payoff", extra=f"p={p}"))
        out.append(pivot(sub, "f_sub", "peace_payoff", "hide_payoff",
                         "signal_frac", extra=f"p={p} signal%"))
        out.append(pivot(sub, "f_sub", "peace_payoff", "hide_payoff",
                         "peace_frac", extra=f"p={p} peace%"))
    # threshold p*
    out.append("### threshold p* (any_strike crosses 0.50; linear interp in p)")
    out.append("| config | p* | bracket | strike% at p grid .005,.01,.02,.03,.05,.075,.1,.15,.25,.4 |")
    out.append("|---|---|---|---|")
    thr = [r for r in rows if r["study"] == "threshold"]
    names = []
    for r in thr:
        nm = r["label"].rsplit(",p=", 1)[0]
        if nm not in names:
            names.append(nm)
    for nm in names:
        sel = sorted([r for r in thr if r["label"].rsplit(",p=", 1)[0] == nm],
                     key=lambda r: r["p_hostile"])
        pstar, bracket = ">0.40", "never crosses"
        if sel[0]["strike"] >= 0.5:
            pstar, bracket = "<0.005", "already >=.5 at .005"
        else:
            for a, b in zip(sel, sel[1:]):
                if a["strike"] < 0.5 <= b["strike"]:
                    t = (0.5 - a["strike"]) / (b["strike"] - a["strike"])
                    pstar = f"{a['p_hostile'] + t*(b['p_hostile']-a['p_hostile']):.3f}"
                    bracket = f"{a['p_hostile']:g}–{b['p_hostile']:g}"
                    break
        grid = ",".join(f"{100*r['strike']:.0f}" for r in sel)
        out.append(f"| {nm} | {pstar} | {bracket} | {grid} |")
    return "\n\n".join(out) + "\n"


def main():
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    assert args.n >= 300 and args.n <= SEED_STRIDE
    cs = cells()
    print(f"{len(cs)} cells x n={args.n} = {len(cs)*args.n} episodes, "
          f"seeds {SEED_BASE}..{SEED_BASE+(len(cs)-1)*SEED_STRIDE+args.n-1}",
          flush=True)
    # Checkpoint per cell (VM restart killed a previous all-or-nothing run);
    # resume skips cells already in partial_cells.csv at same n.
    partial = os.path.join(HERE, "partial_cells.csv")
    done = {}
    if os.path.exists(partial):
        with open(partial) as f:
            for r in csv.DictReader(f):
                if int(float(r["n"])) == args.n:
                    done[int(float(r["cell"]))] = r
    print(f"resume: {len(done)} cells already done", flush=True)
    todo = [c for c in cs if c["cell"] not in done]
    # spread execution order across studies (partial coverage if killed)
    todo.sort(key=lambda c: (c["cell"] * 197) % len(cs))
    t0 = time.time()
    if todo:
        mode = "a" if done else "w"
        with open(partial, mode, newline="") as f:
            w = None
            with Pool(args.workers) as pool:
                for i, row in enumerate(pool.imap_unordered(
                        run_cell, [(c, args.n) for c in todo], chunksize=1)):
                    if w is None:
                        w = csv.DictWriter(f, fieldnames=list(row.keys()))
                        if mode == "w":
                            w.writeheader()
                    w.writerow(row)
                    f.flush()
                    if (i + 1) % 25 == 0 or i + 1 == len(todo):
                        print(f"{len(done)+i+1}/{len(cs)} cells "
                              f"({time.time()-t0:.0f}s)", flush=True)
    # reload all rows with numeric coercion
    rows = []
    with open(partial) as f:
        for r in csv.DictReader(f):
            if int(float(r["n"])) != args.n:
                continue
            for k, v in list(r.items()):
                if k in ("study", "label"):
                    continue
                try:
                    r[k] = int(v)
                except (ValueError, TypeError):
                    try:
                        r[k] = float(v)
                    except (ValueError, TypeError):
                        pass
            rows.append(r)
    # dedupe by cell (keep last), sort
    rows = list({r["cell"]: r for r in rows}.values())
    rows.sort(key=lambda r: r["cell"])
    assert len(rows) == len(cs), f"{len(rows)} != {len(cs)}"
    write_csv(os.path.join(HERE, "all_cells.csv"), rows)
    for study in sorted({r["study"] for r in rows}):
        write_csv(os.path.join(HERE, f"{study}.csv"),
                  [r for r in rows if r["study"] == study])
    arows = analytic_rows()
    write_csv(os.path.join(HERE, "analytic.csv"), arows)
    with open(os.path.join(HERE, "tables.md"), "w") as f:
        f.write(make_tables(rows))
    cfg0 = book_preset(force_both_benevolent=True)
    meta = {
        "track": "3/8 STAKES & WEAPONS",
        "base": "book_preset(), force_both_benevolent=True",
        "base_config": asdict(cfg0),
        "n_per_cell": args.n, "cells": len(cs),
        "episodes": len(cs) * args.n,
        "seed_base": SEED_BASE, "seed_stride": SEED_STRIDE,
        "seed_rule": "seed0 = 1300000 + cell_index*1000, seeds seed0..seed0+n-1 (disjoint)",
        "p_hostile_main": P3,
        "ci": "Wilson 95% for strike/elim in CSVs (strike_lo/hi, elim_lo/hi)",
        "studies": sorted({r["study"] for r in rows}),
        "cell_overrides": cs,
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("done", flush=True)
    for r in rows:
        if r["study"] in ("a_elim", "b_strike_cost") and r["p_hostile"] == 0.10:
            print(r["study"], r["label"], f"strike={r['strike']:.3f}",
                  f"elim={r['elim']:.3f}", f"sig={r['signal_frac']:.3f}")


if __name__ == "__main__":
    main()
