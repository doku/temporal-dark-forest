#!/usr/bin/env python3
"""Print markdown tables from results for REPORT.md (not archived data itself)."""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
def load(f):
    with open(os.path.join(HERE, f)) as fh: return list(csv.DictReader(fh))
rows = load("results_all.csv"); comps = load("comparisons_paired.csv")
ps = load("pstar.csv"); tr = load("trace_summary.csv")
def get(sec, cond, p):
    return next(r for r in rows if r["section"]==sec and r["condition"]==cond
                and abs(float(r["p_hostile"])-p)<1e-9)
def s(r): return f"{float(r['any_strike']):.3f} [{float(r['strike_lo']):.3f},{float(r['strike_hi']):.3f}]"
print("== pstar ==")
for r in ps: print(r["section"], r["condition"],
    "p*50", None if r["pstar_50"]=="" else round(float(r["pstar_50"]),3),
    "p*10", None if r["pstar_10"]=="" else round(float(r["pstar_10"]),3),
    "s.05/.10/.25/.50", [r[k] for k in ("strike_at_p0_05","strike_at_p0_10","strike_at_p0_25","strike_at_p0_50")])
print("\n== credibility main ==")
for cond in ["cheap_0.85_0.85","cheap_0.5_0.5","weak_0.4_0.6","shipped_0.15_0.85","strong_0.05_0.95","perverse_0.85_0.15"]:
    print(cond, [s(get("a_credibility",cond,p)) for p in (.05,.10,.25)],
          "sig", [round(float(get("a_credibility",cond,p)["signal_frac"]),2) for p in (.10,.25)],
          "peace", [round(float(get("a_credibility",cond,p)["peace_frac"]),2) for p in (.10,.25)],
          "fsr", [round(float(get("a_credibility",cond,p)["mean_first_strike_round"]),1) for p in (.10,.25)])
print("\n== silence main ==")
for lr in [1.0,1.01,1.02,1.05,1.1,1.2]:
  for after in [0,1]:
    cond=f"lr{lr}_after{after}"
    print(cond, [s(get("b_silence",cond,p)) for p in (.05,.10,.25)],
          "sig", [round(float(get("b_silence",cond,p)["signal_frac"]),2) for p in (.10,.25)],
          "maxq", [round(float(get("b_silence",cond,p)["mean_max_q"]),2) for p in (.10,.25)],
          "finalb", [round(float(get("b_silence",cond,p)["mean_final_b"]),2) for p in (.10,.25)])
print("\n== costly strike (rows cost, cols mult) ==")
for p in (.10,.25):
    print("prior",p,"cost0",s(get("c_costly","obs_cost0",p)),
          "sig",round(float(get("c_costly","obs_cost0",p)["signal_frac"]),3),
          "finalb",round(float(get("c_costly","obs_cost0",p)["mean_final_b"]),3),
          "maxq",round(float(get("c_costly","obs_cost0",p)["mean_max_q"]),3),
          "peace",round(float(get("c_costly","obs_cost0",p)["peace_frac"]),3),
          "payoff",round(float(get("c_costly","obs_cost0",p)["mean_payoff"]),1))
    for c in [1,2,5,10,20]:
        cells=[]
        for m in [1,2,3,5,10]:
            r=get("c_costly",f"obs_cost{c}_mult{m}",p); cells.append(f"{float(r['any_strike']):.3f}")
        u=get("c_costly",f"unobs_cost{c}",p)
        r1=get("c_costly",f"obs_cost{c}_mult1",p); r3=get("c_costly",f"obs_cost{c}_mult3",p); r10=get("c_costly",f"obs_cost{c}_mult10",p)
        print(f" cost{c}: mult1/2/3/5/10 {'/'.join(cells)} unobs {float(u['any_strike']):.3f} "
              f"sig m1/m3/m10 {float(r1['signal_frac']):.3f}/{float(r3['signal_frac']):.3f}/{float(r10['signal_frac']):.3f} "
              f"finalb {float(r1['mean_final_b']):.3f}/{float(r3['mean_final_b']):.3f}/{float(r10['mean_final_b']):.3f} "
              f"maxq {float(r1['mean_max_q']):.3f}/{float(r3['mean_max_q']):.3f}/{float(r10['mean_max_q']):.3f} "
              f"peace m3 {float(r3['peace_frac']):.3f} payoff m3 {float(r3['mean_payoff']):.1f} fsr m1/m3 {float(r1['mean_first_strike_round']):.1f}/{float(r3['mean_first_strike_round']):.1f}")
print("\n== costly paired key ==")
for r in comps:
    if r["section"]=="c_costly" and float(r["p_hostile"]) in (.10,.25):
        print(r["comparison"], r["condition"], "vs", r["reference"], "p", r["p_hostile"],
              f"diff {float(r['paired_diff']):+.3f} [{float(r['diff_lo']):+.3f},{float(r['diff_hi']):+.3f}]")
print("\n== disarm main ==")
for clab in ["cheap","credible"]:
  for dis in [0,5,20,60]:
    cond=f"{clab}_disarm{dis}"
    print(cond, [s(get("d_disarm",cond,p)) for p in (.05,.10,.25)],
          "sig", [round(float(get("d_disarm",cond,p)["signal_frac"]),2) for p in (.10,.25)],
          "peace", [round(float(get("d_disarm",cond,p)["peace_frac"]),2) for p in (.10,.25)])
print("\n== disarm/cred/silence paired main ==")
for r in comps:
    if r["section"] in ("d_disarm",) and float(r["p_hostile"]) in (.05,.10,.25):
        print(r["comparison"], r["condition"], "vs", r["reference"], "p", r["p_hostile"],
              f"diff {float(r['paired_diff']):+.3f} [{float(r['diff_lo']):+.3f},{float(r['diff_hi']):+.3f}]")
print("\n== trace ==")
for p in (.10,.25):
  for cond in ["obs_cost0","obs_cost5_mult1","obs_cost5_mult3","obs_cost5_mult10","obs_cost20_mult3","obs_cost20_mult10","unobs_cost5","unobs_cost20"]:
    sel=[r for r in tr if r["condition"]==cond and abs(float(r["p_hostile"])-p)<1e-9]
    print("p",p,cond, " ".join(
        f"r{r['round']}:b{float(r['mean_b']):.3f}/q{float(r['mean_q']):.3f}/sig{float(r['signal_share']):.2f}/struck{float(r['frac_struck_by_round']):.3f}"
        if r["mean_b"] else f"r{r['round']}:struck{float(r['frac_struck_by_round']):.3f}" for r in sel))
