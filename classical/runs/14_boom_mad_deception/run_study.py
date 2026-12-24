"""Phase B track 5: tech-boom deep dive + MAD/lethality + deception/trembling.

Old (boom_anticipation alpha=0) vs revised (alpha=1), paired seeds within
each comparison group (same seed0 reused across the swept factor and alpha;
seed blocks disjoint across sections/groups, all >= 750000). n=500/cell,
n=1000 for deception/trembling. Core/FINDINGS/MODEL untouched.
"""
import csv, gzip, hashlib, itertools, json, math, os, sys
from dataclasses import asdict
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import book_dark_forest as B

OUT = os.path.dirname(os.path.abspath(__file__))
CELLS = []  # dicts: section,label,n,seed0,group,overrides,trace

def add(section, label, n, seed0, group, trace=False, **over):
    CELLS.append(dict(section=section, label=label, n=n, seed0=seed0,
                      group=group, trace=trace, overrides=over))

BEN = dict(force_both_benevolent=True)

# 1 boom_main: p_boom x prior x delay x alpha; paired within (prior,delay)
for gi, (prior, delay) in enumerate(itertools.product((0.10, 0.25), (2, 8, 20))):
    for pboom in (0.0, 0.005, 0.02, 0.05, 0.10, 0.20, 0.30):
        for alpha in (0.0, 1.0):
            add("boom_main", f"p{prior}_d{delay}_pb{pboom}_a{alpha}", 500,
                750000 + gi * 2000, f"prior{prior}_delay{delay}", trace=True,
                p_hostile=prior, delay=delay, p_boom=pboom,
                boom_anticipation=alpha, **BEN)

# 2 boom_horizon / defence_lag sensitivity (delay 8); alpha=1 sweep +
#   alpha=0 paired reference (horizon/defence inert at alpha=0)
for gi, prior in enumerate((0.10, 0.25)):
    seed0 = 770000 + gi * 2000
    for pboom in (0.02, 0.10, 0.20):
        add("boom_horizon", f"p{prior}_pb{pboom}_a0_ref", 500, seed0,
            f"prior{prior}", trace=True, p_hostile=prior, p_boom=pboom,
            boom_anticipation=0.0, **BEN)
        for H in (1, 2, 4, 8, 20, 60):
            add("boom_horizon", f"p{prior}_pb{pboom}_H{H}_lagT_a1", 500, seed0,
                f"prior{prior}", trace=True, p_hostile=prior, p_boom=pboom,
                boom_anticipation=1.0, boom_horizon=H,
                boom_defence_lag=True, **BEN)
        for H in (8, 20):
            add("boom_horizon", f"p{prior}_pb{pboom}_H{H}_lagF_a1", 500, seed0,
                f"prior{prior}", trace=True, p_hostile=prior, p_boom=pboom,
                boom_anticipation=1.0, boom_horizon=H,
                boom_defence_lag=False, **BEN)

# 3 asymmetric tech / trailer check (delay 8)
for gi, prior in enumerate((0.10, 0.25)):
    for tech in ((1, 1), (2, 1), (1, 3)):
        for pboom in (0.0, 0.02, 0.10, 0.20):
            for alpha in (0.0, 1.0):
                add("asym_tech", f"p{prior}_t{tech[0]}v{tech[1]}_pb{pboom}_a{alpha}",
                    500, 780000 + gi * 2000, f"prior{prior}", trace=True,
                    p_hostile=prior, tech_a=tech[0], tech_b=tech[1],
                    p_boom=pboom, boom_anticipation=alpha, **BEN)

# 4 corner search: does boom flip to ignition anywhere?
CORNERS = {
    "delay20": dict(delay=20),
    "delay40": dict(delay=40),
    "elim1000": dict(elim_loss=1000.0),
    "elim10000": dict(elim_loss=10000.0),
    "peace1.5": dict(peace_payoff=1.5),
    "peace1.0": dict(peace_payoff=1.0),
    "delay20_elim1000": dict(delay=20, elim_loss=1000.0),
    "delay20_peace1.5": dict(delay=20, peace_payoff=1.5),
    "elim1000_peace1.5": dict(elim_loss=1000.0, peace_payoff=1.5),
    "delay20_elim1000_peace1.5": dict(delay=20, elim_loss=1000.0, peace_payoff=1.5),
    "leth_disadv0.1": dict(leth_disadv=0.1),
    "boom_jump": dict(leth_equal=0.5, leth_adv=0.99, leth_disadv=0.1),
}
for gi, (cname, cover) in enumerate(CORNERS.items()):
    for pi, prior in enumerate((0.10, 0.25)):
        seed0 = 790000 + (gi * 2 + pi) * 2000
        for pboom in (0.0, 0.05, 0.20, 0.30):
            for alpha in (0.0, 1.0):
                add("corners", f"{cname}_p{prior}_pb{pboom}_a{alpha}", 500,
                    seed0, f"{cname}_prior{prior}", trace=True,
                    p_hostile=prior, p_boom=pboom, boom_anticipation=alpha,
                    **cover, **BEN)

# 5 MAD / lethality boundary at p=0.25 (original design: leth_equal x ret)
for leth in (0.35, 0.50, 0.80, 0.95, 0.99, 1.00):
    for ret in (0.0, 0.1, 0.5, 1.0):
        for alpha in (0.0, 1.0):
            add("mad", f"leth{leth}_ret{ret}_a{alpha}", 500, 850000, "mad",
                p_hostile=0.25, leth_equal=leth, retaliation_certainty=ret,
                boom_anticipation=alpha, **BEN)

# 6 deception: type draw = prior; signal regimes x malicious_signal_prob
REGIMES = {
    "cheap": dict(),
    "credible": dict(signal_lik_h=0.15, signal_lik_b=0.85),
    "cheap_obs_cost5_mult3": dict(observed_signal_cost=5.0,
                                  hostile_mimicry_cost_mult=3.0),
    "credible_obs_cost5_mult3": dict(signal_lik_h=0.15, signal_lik_b=0.85,
                                     observed_signal_cost=5.0,
                                     hostile_mimicry_cost_mult=3.0),
    "cheap_unobs_cost5": dict(signal_cost=5.0),
}
for gi, prior in enumerate((0.10, 0.25)):
    for rname, rover in REGIMES.items():
        for msp in (0.0, 0.5, 1.0):
            for alpha in (0.0, 1.0):
                add("deception", f"p{prior}_{rname}_msp{msp}_a{alpha}", 1000,
                    860000 + gi * 2000, f"prior{prior}",
                    p_hostile=prior, malicious_signal_prob=msp,
                    boom_anticipation=alpha, **rover)

# 7 trembling, benevolent-forced
for gi, prior in enumerate((0.10, 0.25)):
    for trem in (0.0, 0.01, 0.05):
        for alpha in (0.0, 1.0):
            add("tremble", f"p{prior}_trem{trem}_a{alpha}", 1000,
                870000 + gi * 2000, f"prior{prior}",
                p_hostile=prior, tremble=trem, boom_anticipation=alpha, **BEN)


def wilson(k, n):
    if n == 0:
        return (float("nan"), float("nan"))
    p, z = k / n, 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def run_cell(cell):
    over = dict(cell["overrides"])
    cfg = B.book_preset(trace=cell["trace"], **over)
    rows = B.run_batch(cfg, cell["n"], cell["seed0"])
    tech0 = (cfg.tech_a, cfg.tech_b)
    eps = []
    for i, r in enumerate(rows):
        ep = dict(section=cell["section"], label=cell["label"],
                  seed=cell["seed0"] + i,
                  any_strike=r["any_strike"],
                  eliminated_any=r["eliminated_any"],
                  mutual_survival=r["mutual_survival"],
                  first_strike_round=r["first_strike_round"],
                  striker=r["striker"], mal_a=r["mal_a"], mal_b=r["mal_b"],
                  payoff_a=round(r["payoff_a"], 3),
                  payoff_b=round(r["payoff_b"], 3),
                  peace_frac=round(r["peace_frac"], 4),
                  signal_frac=round(r["signal_frac"], 4),
                  rounds_played=r["rounds_played"],
                  tech_a=r["tech_a"], tech_b=r["tech_b"],
                  striker_rel="", trailer_first="", trailer_before_catchup="",
                  leader_first_before_catchup="", catchup_ever="",
                  overtake_ever="")
        if cell["trace"] and r.get("trace") is not None:
            tr = r["trace"]
            # decision-time tech at round t = initial (t=0) else trace[t-1]
            def dtech(t):
                return tech0 if t == 0 else (tr[t - 1]["tech_a"], tr[t - 1]["tech_b"])
            if tech0[0] != tech0[1]:
                trailer = 0 if tech0[0] < tech0[1] else 1
                ep["catchup_ever"] = int(any(
                    (x["tech_a"] - x["tech_b"]) * (1 if trailer == 0 else -1) >= 0
                    for x in tr)) if tr else 0
                ep["overtake_ever"] = int(any(
                    (x["tech_a"] - x["tech_b"]) * (1 if trailer == 0 else -1) > 0
                    for x in tr)) if tr else 0
            if r["any_strike"] and r["striker"] in ("A", "B"):
                si = 0 if r["striker"] == "A" else 1
                ta, tb = dtech(r["first_strike_round"])
                mine, theirs = (ta, tb) if si == 0 else (tb, ta)
                ep["striker_rel"] = (mine > theirs) - (mine < theirs)
                if tech0[0] != tech0[1]:
                    trailer = 0 if tech0[0] < tech0[1] else 1
                    t_tech = ta if trailer == 0 else tb
                    l_tech = tb if trailer == 0 else ta
                    ep["trailer_first"] = int(si == trailer)
                    ep["trailer_before_catchup"] = int(
                        si == trailer and t_tech < l_tech)
                    ep["leader_first_before_catchup"] = int(
                        si != trailer and t_tech < l_tech)
        eps.append(ep)
    return cell, eps


def summarize(cell, eps):
    n = len(eps)
    k = sum(e["any_strike"] for e in eps)
    lo, hi = wilson(k, n)
    fsr = sorted(e["first_strike_round"] for e in eps if e["any_strike"])
    s = dict(section=cell["section"], label=cell["label"], n=n,
             seed0=cell["seed0"], group=cell["group"],
             strike_rate=k / n, strike_lo=lo, strike_hi=hi,
             elim_rate=sum(e["eliminated_any"] for e in eps) / n,
             mutual_survival=sum(e["mutual_survival"] for e in eps) / n,
             peace_frac=sum(e["peace_frac"] for e in eps) / n,
             signal_frac=sum(e["signal_frac"] for e in eps) / n,
             payoff_mean=sum(e["payoff_a"] + e["payoff_b"] for e in eps) / (2 * n),
             fsr_median=(fsr[len(fsr) // 2] if fsr else ""),
             striker_a_share=(sum(e["striker"] == "A" for e in eps) / k if k else ""))
    # striker tech relation (trace sections)
    rel = [e["striker_rel"] for e in eps if e["striker_rel"] != ""]
    if rel:
        s["striker_ahead_share"] = sum(x == 1 for x in rel) / len(rel)
        s["striker_equal_share"] = sum(x == 0 for x in rel) / len(rel)
        s["striker_behind_share"] = sum(x == -1 for x in rel) / len(rel)
    tf = [e for e in eps if e["trailer_first"] != ""]
    if tf:
        s["trailer_first_share"] = sum(e["trailer_first"] for e in tf) / len(tf)
        s["trailer_before_catchup_share"] = (
            sum(e["trailer_before_catchup"] for e in tf) / len(tf))
        s["leader_before_catchup_share"] = (
            sum(e["leader_first_before_catchup"] for e in tf) / len(tf))
    cu = [e["catchup_ever"] for e in eps if e["catchup_ever"] != ""]
    if cu:
        s["catchup_ever"] = sum(cu) / len(cu)
        s["overtake_ever"] = sum(e["overtake_ever"] for e in eps
                                  if e["overtake_ever"] != "") / len(cu)
    # deception: survival by type; dead iff payoff < -50 (validated below)
    if cell["section"] == "deception":
        def alive(pay): return pay >= -50
        mixed = [e for e in eps if e["mal_a"] != e["mal_b"]]
        s["mixed_n"] = len(mixed)
        s["mixed_strike"] = (sum(e["any_strike"] for e in mixed) / len(mixed)
                             if mixed else "")
        def mal_alive(e): return alive(e["payoff_a"] if e["mal_a"] else e["payoff_b"])
        def ben_alive(e): return alive(e["payoff_b"] if e["mal_a"] else e["payoff_a"])
        s["mixed_mal_surv"] = (sum(mal_alive(e) for e in mixed) / len(mixed)
                               if mixed else "")
        s["mixed_benev_surv"] = (sum(ben_alive(e) for e in mixed) / len(mixed)
                                 if mixed else "")
        mf = [e for e in mixed if e["any_strike"]]
        s["mixed_mal_first_share"] = (
            sum((e["striker"] == "A") == bool(e["mal_a"]) for e in mf) / len(mf)
            if mf else "")
        # validation of payoff<-50 death inference vs mutual_survival
        viol = 0
        for e in eps:
            dead = (not alive(e["payoff_a"])) + (not alive(e["payoff_b"]))
            if e["mutual_survival"] and dead:
                viol += 1
            if not e["mutual_survival"] and dead == 0:
                viol += 1
        s["death_inference_violations"] = viol
    for kk, vv in cell["overrides"].items():
        s[kk] = vv
    return s


def main():
    print(f"{len(CELLS)} cells, {sum(c['n'] for c in CELLS)} episodes")
    with Pool(4) as pool:
        results = pool.map(run_cell, CELLS)
    summaries, all_eps = [], []
    for cell, eps in results:
        summaries.append(summarize(cell, eps))
        all_eps.extend(eps)
    # cells.csv (union of keys)
    keys = []
    for s in summaries:
        for kk in s:
            if kk not in keys:
                keys.append(kk)
    with open(os.path.join(OUT, "cells.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for s in summaries:
            w.writerow({kk: s.get(kk, "") for kk in keys})
    ekeys = list(all_eps[0].keys())
    with gzip.open(os.path.join(OUT, "episodes.csv.gz"), "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ekeys); w.writeheader()
        w.writerows(all_eps)
    core = os.path.join(OUT, "..", "..", "book_dark_forest.py")
    cfg = dict(
        date="2026-12-24", phase="B track 5 boom/MAD/deception/trembling",
        n_cells=len(CELLS), n_episodes=sum(c["n"] for c in CELLS),
        book_preset=asdict(B.book_preset()),
        book_dark_forest_sha256=hashlib.sha256(open(core, "rb").read()).hexdigest(),
        seed_design=("paired: same seed0 reused across swept factor + alpha "
                     "within group; blocks disjoint across sections/groups; "
                     "boom_main 750000+2000/group(prior,delay), horizon "
                     "770000+2000/prior, asym 780000+2000/prior, corners "
                     "790000+2000/(corner,prior), mad 850000, deception "
                     "860000+2000/prior, tremble 870000+2000/prior"),
        cells=[{k: c[k] for k in ("section", "label", "n", "seed0", "group",
                                  "trace", "overrides")} for c in CELLS],
        notes=("alpha=boom_anticipation 0 old vs 1 revised; benevolent-forced "
               "except deception (type draw prob=prior); striker tech = "
               "decision-time (trace[t-1]); death inferred payoff<-50 in "
               "deception, violations counted per cell"))
    with open(os.path.join(OUT, "config.json"), "w") as f:
        json.dump(cfg, f, indent=1, default=str)
    print("wrote cells.csv episodes.csv.gz config.json")
    for sec in sorted(set(c["section"] for c in CELLS)):
        ss = [s for s in summaries if s["section"] == sec]
        print(sec, len(ss), "cells")


if __name__ == "__main__":
    main()
