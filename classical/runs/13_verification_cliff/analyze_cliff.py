"""Contours, steepness, distance-to-cliff, p* shifts, trace mechanism from cells.csv."""
import csv, json, math, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "cells.csv"))))
for r in rows:
    for k in ["prior","verify","peace","p_detect_signal","detection_hazard","alpha","strike_rate","ci_lo","ci_hi","signal_frac","hide_frac","peace_frac"]:
        r[k] = float(r[k])
    r["trace"] = int(r["trace"])
R = [r for r in rows if not r["trace"]]

def sel(**kw):
    return [r for r in R if all(abs(r[k]-v) < 1e-9 for k, v in kw.items())]
def one(**kw):
    s = sel(**kw); assert len(s) == 1, (kw, len(s)); return s[0]

def crossing(xs, ys, target=0.5):
    """First x where y crosses target (either direction), linear interp; None if no cross.
    Returns (x, direction) direction=+1 y rising through target."""
    for (x0,y0),(x1,y1) in zip(zip(xs,ys), list(zip(xs,ys))[1:]):
        if (y0-target)*(y1-target) <= 0 and y0 != y1:
            return x0 + (target-y0)*(x1-x0)/(y1-y0), (1 if y1 > y0 else -1)
    return None, 0

def curve(dim, fixed, xs):
    ys = []
    for x in xs:
        kw = dict(fixed); kw[dim] = x; ys.append(one(**kw)["strike_rate"])
    return ys

out = {}
# --- verify 1d + steepness (logistic fit on logit, weights=n) ---
V = sorted({r["verify"] for r in sel(prior=.05, peace=2.5, p_detect_signal=1, detection_hazard=.06, alpha=1)})
out["verify1d"] = {}
for p in [.05,.10,.25]:
    ys = curve("verify", dict(prior=p, peace=2.5, p_detect_signal=1, detection_hazard=.06, alpha=1), V)
    c50,_ = crossing(V, ys, .5); c10,_ = crossing(V, ys, .1); c90,_ = crossing(V, ys, .9)
    c25,_ = crossing(V, ys, .25); c75,_ = crossing(V, ys, .75)
    # local slope around c50 from bracketing points
    slope = None
    if c50 is not None:
        for (x0,y0),(x1,y1) in zip(zip(V,ys), list(zip(V,ys))[1:]):
            if x0 <= c50 <= x1: slope = (y1-y0)/(x1-x0)
    out["verify1d"][str(p)] = dict(verify=V, strike=ys, v_at_50=c50, v_at_10=c10, v_at_90=c90,
        v_at_25=c25, v_at_75=c75, width_10_90=(c10-c90 if c10 is not None and c90 is not None else None),
        width_25_75=(c25-c75 if c25 is not None and c75 is not None else None), slope_at_50=slope)

# alpha0 verify cliff
out["verify1d_alpha0"] = {}
for p in [.05,.10,.25]:
    sub = sel(prior=p, peace=2.5, p_detect_signal=1, detection_hazard=.06, alpha=0)
    xs = sorted(r["verify"] for r in sub); ys = curve("verify", dict(prior=p, peace=2.5, p_detect_signal=1, detection_hazard=.06, alpha=0), xs)
    c50,_ = crossing(xs, ys, .5)
    out["verify1d_alpha0"][str(p)] = dict(verify=xs, strike=ys, v_at_50=c50)

# --- contours: verify_c (strike=.5) as function of peace / pds / haz, per prior ---
V2 = [.4,.55,.7,.8,.9]
def contour(dim, vals):
    res = {}
    for p in [.05,.10,.25]:
        res[str(p)] = {}
        for val in vals:
            fixed = dict(prior=p, peace=2.5, p_detect_signal=1.0, detection_hazard=.06, alpha=1.0)
            fixed[dim] = val
            ys = curve("verify", fixed, V2)
            c,_ = crossing(V2, ys, .5)
            res[str(p)][str(val)] = dict(verify_c=c, strike_by_verify=dict(zip(map(str,V2), ys)))
    return res
out["contour_peace"] = contour("peace", [1.0,1.5,2.0,2.5,3.0,4.0])
out["contour_pds"] = contour("p_detect_signal", [0.0,.5,1.0])
out["contour_haz"] = contour("detection_hazard", [0.0,.03,.06,.12,.25])

# --- 1d curves in each dimension at book others ---
dims = dict(peace=sorted({r["peace"] for r in sel(prior=.10, verify=.8, p_detect_signal=1, detection_hazard=.06, alpha=1)}),
            p_detect_signal=[0.0,.25,.5,1.0],
            detection_hazard=[0.0,.01,.03,.06,.12,.25,.5,1.0])
out["curves1d"] = {}
for dim, xs in dims.items():
    out["curves1d"][dim] = {}
    for p in [.05,.10,.25]:
        fixed = dict(prior=p, verify=.8, peace=2.5, p_detect_signal=1.0, detection_hazard=.06, alpha=1.0)
        ys = []
        for x in xs:
            kw = dict(fixed); kw[dim] = x; ys.append(one(**kw)["strike_rate"])
        c,_ = crossing(xs, ys, .5)
        out["curves1d"][dim][str(p)] = dict(x=xs, strike=ys, x_at_50=c)

# --- p* per condition ---
PRI = [.05,.08,.10,.12,.16,.25]
def pstar(fixed):
    ys = curve("prior", fixed, PRI)
    c,_ = crossing(PRI, ys, .5)
    return c, ys
base = dict(verify=.8, peace=2.5, p_detect_signal=1.0, detection_hazard=.06, alpha=1.0)
out["pstar"] = {}
for dim, vals in [("verify",[.5,.65,.75,.8,.9]),
                  ("peace",[1.5,2.0,2.5,3.0]),
                  ("p_detect_signal",[.25,.5,1.0]),
                  ("detection_hazard",[.01,.03,.06,.12])]:
    out["pstar"][dim] = {}
    for v in vals:
        f = dict(base); f[dim] = v
        c, ys = pstar(f); out["pstar"][dim][str(v)] = dict(pstar=c, strike_by_prior=dict(zip(map(str,PRI),ys)))
out["pstar_alpha0"] = {}
for v in [.65,.8]:
    f = dict(base); f.update(verify=v, alpha=0.0)
    c, ys = pstar(f); out["pstar_alpha0"][str(v)] = dict(pstar=c, strike_by_prior=dict(zip(map(str,PRI),ys)))
out["book"] = {str(p): one(prior=p, **base)["strike_rate"] for p in [.05,.10,.25]}
out["book_pstar"] = out["pstar"]["verify"]["0.8"]["pstar"]

# expected verification value: verify_prob*(peace-hide) premium index
out["premium_index"] = {}
for p in [.05,.10,.25]:
    pts = []
    for r in sel(prior=p, p_detect_signal=1, detection_hazard=.06, alpha=1):
        pts.append((r["verify"]*(r["peace"]-1.0), r["strike_rate"], r["verify"], r["peace"]))
    pts.sort()
    out["premium_index"][str(p)] = [dict(premium=a, strike=b, verify=c, peace=d) for a,b,c,d in pts]

json.dump(out, open(os.path.join(HERE,"analysis.json"),"w"), indent=2)

# contour CSVs (wide)
for name, dim in [("contour_peace","peace"),("contour_pds","p_detect_signal"),("contour_haz","detection_hazard")]:
    with open(os.path.join(HERE, name+".csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow([dim,"prior","verify_c_strike50"]+[f"strike_v{v}" for v in V2])
        for p, d in out[name].items():
            for val, e in d.items():
                w.writerow([val,p,e["verify_c"]]+[e["strike_by_verify"][str(v)] for v in V2])
with open(os.path.join(HERE,"pstar.csv"),"w",newline="") as f:
    w = csv.writer(f); w.writerow(["dimension","value","pstar"])
    for dim, d in out["pstar"].items():
        for v, e in d.items(): w.writerow([dim,v,e["pstar"]])
    for v, e in out["pstar_alpha0"].items(): w.writerow(["verify_alpha0",v,e["pstar"]])

# --- trace mechanism summary ---
tr = list(csv.DictReader(open(os.path.join(HERE,"trace_episodes.csv"))))
summ = []
for v in [.2,.5,.65,.8]:
    for p in [.05,.10]:
        s = [r for r in tr if float(r["verify"])==v and float(r["prior"])==p]
        st = [r for r in s if int(r["any_strike"])]
        def med(key, data):
            vals = [float(r[key]) for r in data if r[key] not in ("",None)]
            return statistics.median(vals) if vals else None
        summ.append(dict(verify=v, prior=p, n=len(s), strike_rate=len(st)/len(s),
            frac_never_signalled=sum(1 for r in s if int(r["first_signal_round"])<0)/len(s),
            median_first_signal=med("first_signal_round",[r for r in s if int(r["first_signal_round"])>=0]),
            median_first_strike=med("first_strike_round",st),
            frac_strikes_passive_only=(sum(int(r["coords_passive_only"]) for r in st)/len(st) if st else None),
            frac_striker_signalled_pre=(sum(int(r["striker_signalled_pre"]) for r in st)/len(st) if st else None),
            median_hide_frac_pre_strike=med("hide_frac_pre_strike",st),
            median_first_belief_move=med("first_belief_move_round",[r for r in s if int(r["first_belief_move_round"])>=0]),
            median_belief_at_strike=med("belief_striker_at_strike",st),
            median_q_at_strike=med("q_striker_at_strike",st),
            median_p_exp_at_strike=med("p_exp_striker_at_strike",st),
            median_signals_pre_strike=med("n_signals_pre_strike",st)))
with open(os.path.join(HERE,"trace_summary.csv"),"w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summ[0].keys())); w.writeheader(); w.writerows(summ)
out["trace_summary"] = summ
json.dump(out, open(os.path.join(HERE,"analysis.json"),"w"), indent=2)
print(json.dumps({k: out[k] for k in ["book","book_pstar"]}, indent=2))
for p in [.05,.10,.25]:
    e = out["verify1d"][str(p)]; print("verify cliff p",p,"v50",e["v_at_50"],"width10-90",e["width_10_90"],"slope",e["slope_at_50"])
    print(" alpha0 v50", out["verify1d_alpha0"][str(p)]["v_at_50"])
for dim in dims:
    print(dim, "x_at_50 p=.10", out["curves1d"][dim]["0.1"]["x_at_50"], out["curves1d"][dim]["0.1"])
print("pstar verify", {k:v["pstar"] for k,v in out["pstar"]["verify"].items()})
print("pstar peace", {k:v["pstar"] for k,v in out["pstar"]["peace"].items()})
print("pstar pds", {k:v["pstar"] for k,v in out["pstar"]["p_detect_signal"].items()})
print("pstar haz", {k:v["pstar"] for k,v in out["pstar"]["detection_hazard"].items()})
print("pstar alpha0", {k:v["pstar"] for k,v in out["pstar_alpha0"].items()})
for s in summ: print(s)
