"""Track 1/8 CHAIN DYNAMICS. Seeds: base 1_100_000, disjoint 1000-wide blocks/cell.
Blocks: phase benevolent idx*1000; type-draw 300_000+idx*1000;
shipped reuses phase seed numbers (matched, different RNG/model);
traces reuse phase seeds of their cell (trace flag only)."""
import csv, json, math, os, statistics, sys
from dataclasses import asdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
# Shipped model: repository root (parent of classical/) in the final tree;
# pre-publication sibling layouts as local-development fallbacks.
for _cand in (os.path.join(ROOT, ".."),
              os.path.join(ROOT, "..", "tdf-work2", "integrated"),
              os.path.join(ROOT, "..", "..", "tdf-work2", "integrated")):
    if os.path.exists(os.path.join(_cand, "classical_dark_forest.py")):
        sys.path.insert(0, os.path.normpath(_cand))
        break
import book_dark_forest as BDF
from book_dark_forest import (BookConfig, Ctx, book_preset, run_batch, strike_prob,
                              action_eus, analytic_threshold_q, posterior, choice_probs, clamp)

# --- exact-equivalent fast strike_prob (core files untouched) ---
# Under cheap talk (signal_lik_h==signal_lik_b) posterior() is identity, so the
# two recursive branches in core strike_prob are identical; memoising exact
# inputs collapses 2^depth identical calls to depth. Verified vs core in
# verify_fast() below (asserted before any sweep) and episode-identical.
_CACHE = {}
def fast_strike_prob(depth, beliefs, ctx, cfg):
    b = beliefs[0]
    if depth <= 0:
        return clamp(b)
    key = (depth, tuple(round(x,12) for x in beliefs),
           round(ctx.p_exp,12), ctx.my_tech, ctx.other_tech, ctx.verified_peace,
           round(ctx.payoff_base,12), cfg.tau, cfg.p_hostile, cfg.signal_lik_h,
           cfg.signal_lik_b, cfg.elim_loss, cfg.delay, cfg.leth_equal, cfg.leth_adv,
           cfg.leth_disadv, cfg.retaliation_certainty, cfg.resource_regime,
           cfg.resource_gain, cfg.unverified_peace_bonus, cfg.discount, cfg.horizon,
           cfg.hide_payoff, cfg.peace_payoff, cfg.strike_cost, cfg.signal_cost,
           cfg.p_detect_signal, cfg.verify_prob_benevolent, cfg.growth_rate,
           cfg.indestructible, cfg.strike_enabled)
    if key in _CACHE:
        return _CACHE[key]
    other_beliefs = list(beliefs[1:]) + [cfg.p_hostile]
    other_ctx = Ctx(p_exp=ctx.p_exp, knows_coords=True, my_tech=ctx.other_tech,
                    other_tech=ctx.my_tech, verified_peace=ctx.verified_peace,
                    payoff_base=ctx.payoff_base, rounds_left=ctx.rounds_left)
    q_fear = fast_strike_prob(depth-1, other_beliefs, other_ctx, cfg)
    ob2 = list(other_beliefs)
    ob2[1] = posterior(ob2[1], cfg.signal_lik_h, cfg.signal_lik_b)
    q_sig = q_fear if ob2 == other_beliefs else fast_strike_prob(depth-1, ob2, other_ctx, cfg)
    eus = action_eus(other_beliefs, q_fear, other_ctx, cfg, q_signal=q_sig)
    probs = choice_probs(eus, cfg.tau)
    val = clamp(b + (1-b) * probs.get("X", 0.0))
    if len(_CACHE) > 2_000_000:
        _CACHE.clear()
    _CACHE[key] = val
    return val

def verify_fast():
    import random as _r
    rng = _r.Random(7); worst = 0.0
    for _ in range(300):
        prior = rng.uniform(0.001, 0.7); tau = rng.choice([0.01,0.05,0.1,0.25,0.5])
        cfg = book_preset(p_hostile=prior, tau=tau, delay=rng.choice([0,2,8,20]))
        ctx = Ctx(p_exp=rng.choice([0,0.1,0.5,1.0]), knows_coords=True, my_tech=1, other_tech=1)
        beliefs = [prior]*12
        for k in range(7):
            worst = max(worst, abs(strike_prob(k,beliefs,ctx,cfg)
                                   - fast_strike_prob(k,beliefs,ctx,cfg)))
    assert worst < 1e-12, worst
    # episode-identical on a small batch (same seeds, core vs patched)
    cfg = book_preset(p_hostile=0.15,k_a=3,k_b=2,delay=8,force_both_benevolent=True)
    core = run_batch(cfg, 12, BASE)
    BDF.strike_prob = fast_strike_prob
    fast = run_batch(cfg, 12, BASE)
    for a,b in zip(core,fast):
        for kk in ("any_strike","first_strike_round","mutual_survival","final_b_a","max_q_a"):
            assert a[kk] == b[kk], (kk,a[kk],b[kk])
    print(f"verify_fast OK worst_q_diff={worst:.2e} episodes identical", flush=True)
    return worst
from classical_dark_forest import CosmicConfig, run_cosmic_episode

BASE = 1_100_000
P_GRID = [0.01,0.03,0.05,0.08,0.1,0.15,0.2,0.25,0.35,0.5]
K_GRID = [(0,0),(1,1),(2,2),(3,3),(2,0)]
D_GRID = [0,2,8,20]
N = 300

def wilson(k, n, z=1.959964):
    if n == 0: return (0.0, 0.0, 0.0)
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return p, max(0.0,c-h), min(1.0,c+h)

def quantiles(xs):
    if not xs: return dict(n=0)
    xs = sorted(xs)
    def q(f): return xs[min(len(xs)-1, int(f*len(xs)))]
    return dict(n=len(xs), min=xs[0], q10=q(.1), q25=q(.25), median=statistics.median(xs),
                q75=q(.75), q90=q(.9), max=xs[-1], mean=sum(xs)/len(xs),
                frac_le2=sum(x<=2 for x in xs)/len(xs), frac_le5=sum(x<=5 for x in xs)/len(xs),
                frac_le10=sum(x<=10 for x in xs)/len(xs), frac_le20=sum(x<=20 for x in xs)/len(xs))

def write_csv(name, rows):
    if not rows: return
    with open(os.path.join(HERE,name),'w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# ---------- (a) q recursion ----------
def part_a():
    rows = []
    priors = [0.01,0.03,0.05,0.08,0.1,0.12,0.15,0.2,0.25,0.35,0.5,0.6]
    for prior in priors:
        for tau in [0.01,0.05,0.1,0.25,0.5]:
            for p_exp in [0.0,0.1,0.5,1.0]:
                cfg = book_preset(p_hostile=prior, tau=tau)  # delay=8 default
                ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
                qs = [strike_prob(k,[prior]*12,ctx,cfg) for k in range(7)]
                inc = [qs[i+1]-qs[i] for i in range(6)]
                signs = [1 if x>1e-9 else (-1 if x<-1e-9 else 0) for x in inc]
                nz = [s for s in signs if s]
                flips = sum(1 for a,b in zip(nz,nz[1:]) if a!=b)
                sat = next((k for k in range(7) if abs(qs[k]-qs[6])<0.01), 6)
                rows.append(dict(prior=prior,tau=tau,p_exp=p_exp,
                    **{f"q{k}":round(qs[k],6) for k in range(7)},
                    gain_q6_minus_prior=round(qs[6]-prior,6),
                    max_increment=round(max(inc),6), min_increment=round(min(inc),6),
                    overshoot_max_minus_q6=round(max(qs)-qs[6],6),
                    sign_flips=flips, saturate_k_eps01=sat,
                    monotone_nondecr=int(all(x>=-1e-9 for x in inc))))
    write_csv("a_q_recursion.csv", rows)
    # analytic threshold + EU gap curve (delay matters: surv_flight)
    trows = []
    for delay in [0,2,8,20]:
        for p_exp in [0.0,0.1,0.5,1.0]:
            cfg = book_preset(delay=delay)
            thr = analytic_threshold_q(cfg, p_exp=p_exp)
            ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
            gaps = {}
            for q in [0.0,0.1,0.25,0.5,0.75,1.0]:
                e = action_eus([q,q],q,ctx,cfg); gaps[f"gap_q{q}"] = round(e["X"]-e["H"],4)
            trows.append(dict(delay=delay,p_exp=p_exp,
                analytic_threshold_q=("inf" if math.isinf(thr) else round(thr,4)), **gaps))
    write_csv("a_analytic_threshold.csv", trows)
    return rows, trows

# ---------- (b) phase + type-draw + (d) shipped ----------
def book_cell(args):
    idx,p,k,delay,typedraw = args
    seed0 = BASE + (300_000 if typedraw else 0) + idx*1000
    cfg = book_preset(p_hostile=p,k_a=k[0],k_b=k[1],delay=delay,
                      force_both_benevolent=not typedraw)
    rows = run_batch(cfg,N,seed0)
    ks = sum(r["any_strike"] for r in rows); rate,lo,hi = wilson(ks,N)
    tts = quantiles([r["first_strike_round"] for r in rows if r["any_strike"]])
    out = dict(model="book_typedraw" if typedraw else "book_benevolent",
        p_hostile=p,k_a=k[0],k_b=k[1],delay=delay,n=N,seed0=seed0,strikes=ks,
        strike_rate=round(rate,4),wilson_lo=round(lo,4),wilson_hi=round(hi,4),
        mutual_survival=round(sum(r["mutual_survival"] for r in rows)/N,4),
        eliminated=round(sum(r["eliminated_any"] for r in rows)/N,4),
        peace_frac=round(sum(r["peace_frac"] for r in rows)/N,4),
        hide_frac=round(sum(r["hide_frac"] for r in rows)/N,4),
        signal_frac=round(sum(r["signal_frac"] for r in rows)/N,4),
        mean_max_q=round(sum(max(r["max_q_a"],r["max_q_b"]) for r in rows)/N,4),
        mean_final_b=round(sum((r["final_b_a"]+r["final_b_b"])/2 for r in rows)/N,4))
    for kk in ["median","q10","q25","q75","q90","mean","frac_le2","frac_le5","frac_le10","frac_le20"]:
        out[f"tts_{kk}"] = round(tts[kk],3) if kk in tts else ""
    if typedraw:
        out["frac_both_benevolent"] = round(sum(1 for r in rows if not r["mal_a"] and not r["mal_b"])/N,4)
        sub = [r for r in rows if not r["mal_a"] and not r["mal_b"]]
        out["strike_rate_given_both_benevolent"] = round(sum(r["any_strike"] for r in sub)/len(sub),4) if sub else ""
    return out

def shipped_cell(args):
    idx,p,k,delay = args
    seed0 = BASE + idx*1000
    rows = [run_cosmic_episode(CosmicConfig(mode="fixed",p_hostile=p,delay=delay,
            k_a=k[0],k_b=k[1],seed=seed0+i,force_both_benevolent=True)) for i in range(N)]
    ks = sum(r["any_strike"] for r in rows); rate,lo,hi = wilson(ks,N)
    tts = quantiles([r["first_strike_round"] for r in rows if r["any_strike"]])
    out = dict(model="shipped_fixed_benevolent",p_hostile=p,k_a=k[0],k_b=k[1],delay=delay,
        n=N,seed0=seed0,strikes=ks,strike_rate=round(rate,4),
        wilson_lo=round(lo,4),wilson_hi=round(hi,4),
        mutual_survival=round(sum(r["mutual_survival_eventual"] for r in rows)/N,4),
        eliminated=round(sum(r["eliminated_any"] for r in rows)/N,4),
        peace_frac=round(sum(r["peace_frac"] for r in rows)/N,4),
        hide_frac=round(sum(r["hide_frac"] for r in rows)/N,4))
    for kk in ["median","q10","q25","q75","q90","mean","frac_le2","frac_le5","frac_le10","frac_le20"]:
        out[f"tts_{kk}"] = round(tts[kk],3) if kk in tts else ""
    return out

def threshold(rows, level=0.5):
    """First crossing of level by linear interp in p; None markers as strings."""
    rows = sorted(rows, key=lambda r: r["p_hostile"])
    if rows[0]["strike_rate"] >= level: return f"<={rows[0]['p_hostile']}"
    for a,b in zip(rows,rows[1:]):
        if a["strike_rate"] < level <= b["strike_rate"]:
            f = (level-a["strike_rate"])/(b["strike_rate"]-a["strike_rate"])
            return round(a["p_hostile"]+f*(b["p_hostile"]-a["p_hostile"]),4)
    return f">{rows[-1]['p_hostile']}"

def thresholds(rows):
    out=[]
    for k in K_GRID:
        for d in D_GRID:
            sub=[r for r in rows if (r["k_a"],r["k_b"])==k and r["delay"]==d]
            if sub: out.append(dict(k_a=k[0],k_b=k[1],delay=d,
                p_star_50=threshold(sub,.5),p10=threshold(sub,.1),p90=threshold(sub,.9),
                rate_p01=[r["strike_rate"] for r in sub if r["p_hostile"]==0.01][0],
                rate_p10_=[r["strike_rate"] for r in sub if r["p_hostile"]==0.1][0],
                rate_p25=[r["strike_rate"] for r in sub if r["p_hostile"]==0.25][0],
                rate_p50=[r["strike_rate"] for r in sub if r["p_hostile"]==0.5][0]))
    return out

# ---------- (c) traces ----------
def trace_cell(args):
    label,p,k,delay,idx = args
    cfg = book_preset(p_hostile=p,k_a=k[0],k_b=k[1],delay=delay,
                      force_both_benevolent=True,trace=True)
    rows = run_batch(cfg,N,BASE+idx*1000)
    out=[]
    for group,sub in [("all",rows),("igniting",[r for r in rows if r["any_strike"]]),
                      ("fizzling",[r for r in rows if not r["any_strike"]])]:
        for t in range(60):
            bs=[];qs=[];ms=[];pes=[];acts={"H":0,"S":0,"X":0}
            for r in sub:
                tr=[x for x in r["trace"] if x["round"]==t]
                if tr:
                    x=tr[0]; bs+= [x["b_a"],x["b_b"]]; qs+=[x["q_a"],x["q_b"]]
                    ms+=[x["m_a"],x["m_b"]]; pes+=[x["p_exp_a"],x["p_exp_b"]]
                    for a in (x["act_a"],x["act_b"]): acts[a]+=1
            if bs:
                na=len(bs)
                out.append(dict(cell=label,p_hostile=p,k_a=k[0],k_b=k[1],delay=delay,group=group,
                    round=t,n_episodes=len(sub),n_agents_traced=na,
                    median_b=round(statistics.median(bs),4),median_m=round(statistics.median(ms),4),
                    median_q=round(statistics.median(qs),4),
                    q75_q=round(sorted(qs)[int(.75*len(qs))],4),
                    median_p_exp=round(statistics.median(pes),4),
                    frac_hide=round(acts["H"]/na,3),frac_signal=round(acts["S"]/na,3),
                    frac_strike_act=round(acts["X"]/na,3)))
    tts = quantiles([r["first_strike_round"] for r in rows if r["any_strike"]])
    return out, dict(cell=label,p_hostile=p,k=k,delay=delay,
                     strike_rate=sum(r["any_strike"] for r in rows)/N,tts=tts)

def run_checkpointed(name, fn, args_list, keyfn):
    """Pool-map with incremental CSV checkpoint; resume skips finished keys."""
    path = os.path.join(HERE, name)
    done = {}
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                done[keyfn(r)] = r
    todo = [a for a in args_list if keyfn(a) not in done]
    print(f"{name}: {len(done)} done, {len(todo)} todo", flush=True)
    results = list(done.values())
    if todo:
        with Pool(3) as pool:
            for i, r in enumerate(pool.imap_unordered(fn, todo, chunksize=1)):
                results.append(r)
                if (i+1) % 10 == 0 or i+1 == len(todo):
                    write_csv(name, [{k: v for k, v in x.items()} for x in results])
                    print(f"{name}: {len(results)}/{len(args_list)}", flush=True)
    # normalise types from resumed CSV rows
    for r in results:
        for kk in ("p_hostile","strike_rate","wilson_lo","wilson_hi"):
            if kk in r: r[kk] = float(r[kk])
        for kk in ("k_a","k_b","delay","n","strikes","seed0"):
            if kk in r and r[kk] != "": r[kk] = int(float(r[kk]))
    write_csv(name, results)
    return results

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    verify_fast()
    if stage in ("all","a"):
        a_rows, thr_rows = part_a()
        print("a done", flush=True)
        if stage == "a": sys.exit(0)
    cells=[]; idx=0; cell_idx={}
    for k in K_GRID:
        for d in D_GRID:
            for p in P_GRID:
                cells.append((idx,p,k,d,False)); cell_idx[(p,k,d)]=idx; idx+=1
    td_cells=[]; j=0
    for k in [(0,0),(2,2)]:
        for d in [0,8]:
            for p in P_GRID:
                td_cells.append((j,p,k,d,True)); j+=1
    def bkey(x):
        if isinstance(x, dict):
            return (float(x["p_hostile"]), int(float(x["k_a"])), int(float(x["k_b"])), int(float(x["delay"])))
        return (x[1], x[2][0], x[2][1], x[3])
    phase = run_checkpointed("b_phase_benevolent.csv", book_cell, cells, bkey) \
        if stage in ("all","phase","finish") else []
    if stage == "phase": sys.exit(0)
    typedraw = run_checkpointed("b_phase_typedraw_subset.csv", book_cell, td_cells, bkey) \
        if stage in ("all","typedraw","finish") else []
    if stage == "typedraw": sys.exit(0)
    shipped = run_checkpointed("d_shipped_fixed_matched.csv", shipped_cell,
        [(c[0],c[1],c[2],c[3]) for c in cells], bkey) \
        if stage in ("all","shipped","finish") else []
    if stage == "shipped": sys.exit(0)
    # finish: reload all (checkpointed calls above already returned full sets)
    trace_specs=[("fizzle_p03_k22_d8",0.03,(2,2),8),
                 ("borderline_p08_k22_d8",0.08,(2,2),8),
                 ("ignite_p15_k22_d8",0.15,(2,2),8),
                 ("ignite_p15_k22_d0",0.15,(2,2),0),
                 ("ignite_p15_k22_d20",0.15,(2,2),20),
                 ("ignite_p25_k00_d8",0.25,(0,0),8)]
    with Pool(3) as pool:
        traces = pool.map(trace_cell,
            [(lab,p,k,d,cell_idx[(p,k,d)]) for lab,p,k,d in trace_specs])
    print("traces done", flush=True)
    write_csv("b_thresholds_book.csv", thresholds(phase))
    write_csv("d_thresholds_shipped.csv", thresholds(shipped))
    write_csv("b_thresholds_typedraw_subset.csv",
              [r for r in thresholds(typedraw) if (r["k_a"],r["k_b"]) in [(0,0),(2,2)] and r["delay"] in (0,8)])
    trows=[]; tsum=[]
    for out,s in traces: trows+=out; tsum.append(s)
    write_csv("c_trace_medians.csv", trows)
    cfg = book_preset()
    json.dump(dict(seed_base=BASE,n_per_cell=N,p_grid=P_GRID,k_grid=K_GRID,delay_grid=D_GRID,
        seed_scheme="phase/shipped/trace: BASE+cell_idx*1000+[0,300); typedraw: BASE+300000+idx*1000+[0,300); cell order k x delay x p",
        book_preset=asdict(cfg), trace_summary=tsum),
        open(os.path.join(HERE,"config.json"),"w"), indent=1, default=str)
    print(json.dumps(tsum,default=str))
    print("ALL DONE")
