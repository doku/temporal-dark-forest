"""Pooled contrasts/tables for REPORT.md from cells_summary.csv + episodes.csv.gz."""
import csv, gzip, math, statistics
from collections import defaultdict

def wilson(k, n, z=1.959964):
    if n == 0: return (float('nan'),)*3
    p=k/n; den=1+z*z/n; cen=(p+z*z/(2*n))/den
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return p, max(0,cen-half), min(1,cen+half)

def fmt(k,n):
    p,lo,hi=wilson(k,n); return f"{p:.3f} [{lo:.3f},{hi:.3f}] (k={k}/{n})"
def diff(k1,n1,k2,n2):
    """p1-p2, normal-approx 95% CI (labelled as such)."""
    p1,p2=k1/n1,k2/n2; d=p1-p2
    se=math.sqrt(p1*(1-p1)/n1+p2*(1-p2)/n2)
    return f"{d:+.3f} [{d-1.96*se:+.3f},{d+1.96*se:+.3f}]"

rows=list(csv.DictReader(open('cells_summary.csv')))
eps=list(csv.DictReader(gzip.open('episodes.csv.gz','rt')))
for r in rows:
    for k in list(r):
        try: r[k]=float(r[k])
        except (ValueError,TypeError): pass
print(f"cells={len(rows)} episodes={len(eps)}")
assert len(rows)==252 and len(eps)==252*300
assert all(r['n']==300 for r in rows)
seeds=[int(e['seed']) for e in eps]; assert len(set(seeds))==len(seeds), "seed overlap"
print(f"seeds unique {len(set(seeds))}, range {min(seeds)}-{max(seeds)}")

def cell(sec,**kw):
    m=[r for r in rows if r['section']==sec and all(r[k]==v for k,v in kw.items())]
    assert len(m)==1,(sec,kw,len(m)); return m[0]
def pool(sec,key='any_strike_k',**kw):
    m=[r for r in rows if r['section']==sec and all(r[k]==v for k,v in kw.items())]
    return int(sum(r[key] for r in m)), int(sum(r['n'] for r in m)), m

print("\n=== A strike rate: ph x delay, columns p_boom ===")
for ph in [0.05,0.1,0.25]:
 for delay in [0,8,20]:
  line=[]
  for pb in [0,0.005,0.02,0.05,0.1,0.2]:
    r=cell('a',p_hostile=ph,delay=delay,p_boom=pb)
    line.append(f"{r['any_strike']:.3f}")
  r0=cell('a',p_hostile=ph,delay=delay,p_boom=0); r2=cell('a',p_hostile=ph,delay=delay,p_boom=0.2)
  print(f"ph={ph} delay={delay}: "+" ".join(line)+f" | diff .2-0 {diff(int(r2['any_strike_k']),300,int(r0['any_strike_k']),300)} elim0={r0['eliminated_any']:.3f} elim.2={r2['eliminated_any']:.3f} peace0={r0['peace_frac']:.3f} peace.2={r2['peace_frac']:.3f}")
print("\nA fsr median cond / striker boomed / ahead / behind (ph,delay8):")
for ph in [0.05,0.1,0.25]:
 for pb in [0,0.005,0.02,0.05,0.1,0.2]:
  r=cell('a',p_hostile=ph,delay=8,p_boom=pb)
  print(f" ph={ph} pb={pb}: strike={r['any_strike']:.3f} fsr_med={r['fsr_median_cond']} boomed={r['striker_boomed_share_cond']} opp_boomed={r['opp_boomed_share_cond']} ahead={r['striker_ahead_share_cond']} behind={r['striker_behind_share_cond']} booms_before={r['booms_before_strike_mean_cond']}")
# pooled striker tech relation, delay 8+20, pb>=0.02
for pbmin in [0.02,0.1]:
  sel=[e for e in eps if e['section']=='a' and e['any_strike']=='1' and float(e['delay'])>0 and float(e['p_boom'])>=pbmin]
  n=len(sel)
  ahead=sum(int(e['striker_tech_minus_opp'])>0 for e in sel); behind=sum(int(e['striker_tech_minus_opp'])<0 for e in sel)
  sb=sum(int(e['striker_boomed']) for e in sel); ob=sum(int(e['opp_boomed']) for e in sel)
  print(f"A pooled delay>0 pb>={pbmin} strikes n={n}: ahead {fmt(ahead,n)} behind {fmt(behind,n)} equal {fmt(n-ahead-behind,n)} striker_boomed {fmt(sb,n)} opp_boomed {fmt(ob,n)}")
  # by ph
  for ph in ['0.05','0.1','0.25']:
    s2=[e for e in sel if e['p_hostile']==ph]; n2=len(s2)
    if n2: print(f"  ph={ph} n={n2} ahead={sum(int(e['striker_tech_minus_opp'])>0 for e in s2)/n2:.3f} behind={sum(int(e['striker_tech_minus_opp'])<0 for e in s2)/n2:.3f} sb={sum(int(e['striker_boomed']) for e in s2)/n2:.3f} ob={sum(int(e['opp_boomed']) for e in s2)/n2:.3f} fsr_med={statistics.median(int(e['first_strike_round']) for e in s2)}")
# fsr vs booms correlation pooled
sel=[e for e in eps if e['section']=='a' and e['any_strike']=='1' and float(e['delay'])>0]
xs=[int(e['booms_before_strike']) for e in sel]; ys=[int(e['first_strike_round']) for e in sel]
mx,my=statistics.mean(xs),statistics.mean(ys)
corr=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/math.sqrt(sum((x-mx)**2 for x in xs)*sum((y-my)**2 for y in ys))
print(f"A corr(booms_before_strike, fsr) delay>0 strikes n={len(sel)}: r={corr:.3f} (mechanical: later strike => more time to boom)")

print("\n=== B asymmetric tech (delay8) ===")
for ph in [0.05,0.1,0.25]:
 for ta,tb in [(1,1),(2,1),(1,3)]:
  for pb in [0,0.02,0.1]:
    r=cell('b',p_hostile=ph,tech_a_init=ta,tech_b_init=tb,p_boom=pb)
    print(f"ph={ph} tech=({ta},{tb}) pb={pb}: strike={fmt(int(r['any_strike_k']),300)} elim={r['eliminated_any']:.3f} fsr_med={r['fsr_median_cond']} trailer_first={r['trailer_struck_first_share_cond']} leader_first={r['leader_struck_first_share_cond']} catchup={r['catchup_rate']} overtake={r['overtake_rate']} strikerA={r['striker_A_share_cond']}")
# trailer strike before catchup
for ta,tb in [(2,1),(1,3)]:
  sel=[e for e in eps if e['section']=='b' and int(e['tech_a_init'])==ta and e['any_strike']=='1' and e['trailer_struck_first']=='1']
  before=sum(1 for e in sel if e['catchup_round']=='' or int(e['first_strike_round'])<int(e['catchup_round']))
  print(f"B tech=({ta},{tb}) trailer-first strikes n={len(sel)}: struck before catch-up {fmt(before,len(sel)) if sel else 'n/a'}")
  selL=[e for e in eps if e['section']=='b' and int(e['tech_a_init'])==ta and e['any_strike']=='1' and e['leader_struck_first']=='1']
  print(f"   leader-first strikes n={len(selL)} fsr_med={statistics.median([int(e['first_strike_round']) for e in selL]) if selL else ''} trailer fsr_med={statistics.median([int(e['first_strike_round']) for e in sel]) if sel else ''}")

print("\n=== C resources: pooled over mechanically-inert dimensions ===")
print("fixed_pie: pool growth_rate (inert), n=900/gain/ph. abundant: pool gain+growth (both inert) n=3600/ph. growth: pool gain (inert) n=1200/gr/ph")
for ph in [0.01,0.05,0.1,0.25]:
  for gain in [0,0.1,0.5,2]:
    k,n,_=pool('c',p_hostile=ph,resource_regime='fixed_pie',resource_gain=gain)
    print(f"ph={ph} fixed_pie gain={gain}: strike={fmt(k,n)}")
  k,n,_=pool('c',p_hostile=ph,resource_regime='abundant')
  print(f"ph={ph} abundant (any gain/gr): strike={fmt(k,n)}")
  for gr in [0,0.02,0.1]:
    k,n,_=pool('c',p_hostile=ph,resource_regime='growth',growth_rate=gr)
    print(f"ph={ph} growth gr={gr}: strike={fmt(k,n)}")
print("\nC decomposition contrasts (diff, normal approx):")
for ph in [0.01,0.05,0.1,0.25]:
  k0,n0,_=pool('c',p_hostile=ph,resource_regime='fixed_pie',resource_gain=0)
  for gain in [0.1,0.5,2]:
    k,n,_=pool('c',p_hostile=ph,resource_regime='fixed_pie',resource_gain=gain)
    print(f" resource effect ph={ph} gain {gain}-0: {diff(k,n,k0,n0)}")
for regime,kw in [('abundant',{}),('fixed_pie gain0',{'resource_gain':0}),('fixed_pie gain2',{'resource_gain':2}),('growth gr0.02',{'growth_rate':0.02})]:
  reg=regime.split()[0]
  kb,nb,_=pool('c',p_hostile=0.01,resource_regime=reg,**kw)
  for ph in [0.05,0.1,0.25]:
    k,n,_=pool('c',p_hostile=ph,resource_regime=reg,**kw)
    print(f" suspicion effect {regime} ph {ph}-0.01: {diff(k,n,kb,nb)}")
# inertness check: range of cell rates within inert groups at ph .01
for regime in ['abundant','growth','fixed_pie']:
  m=[r for r in rows if r['section']=='c' and r['p_hostile']==0.01 and r['resource_regime']==regime]
  print(f" inert check ph.01 {regime}: cell strike range {min(r['any_strike'] for r in m):.3f}-{max(r['any_strike'] for r in m):.3f} over {len(m)} cells")
# peace/signal in c ph.01
for regime in ['fixed_pie','abundant','growth']:
  for gain in [0,2]:
    m=[r for r in rows if r['section']=='c' and r['p_hostile']==0.01 and r['resource_regime']==regime and r['resource_gain']==gain]
    print(f" ph.01 {regime} gain{gain}: peace={statistics.mean(r['peace_frac'] for r in m):.3f} signal={statistics.mean(r['signal_frac'] for r in m):.3f} maxq={statistics.mean(r['max_q_mean'] for r in m):.3f} fsr_med_cells={[r['fsr_median_cond'] for r in m]}")

print("\n=== D hide proxy ===")
for ph in [0.05,0.1,0.25]:
 for regime in ['fixed_pie','abundant','growth']:
  r2=cell('d',p_hostile=ph,hide_payoff=0.2,resource_regime=regime)
  r1=cell('d',p_hostile=ph,hide_payoff=1.0,resource_regime=regime)
  print(f"ph={ph} {regime}: hide0.2 strike={fmt(int(r2['any_strike_k']),300)} peace={r2['peace_frac']:.3f} sig={r2['signal_frac']:.3f} | hide1 strike={fmt(int(r1['any_strike_k']),300)} peace={r1['peace_frac']:.3f} sig={r1['signal_frac']:.3f} | diff {diff(int(r2['any_strike_k']),300,int(r1['any_strike_k']),300)}")

print("\n=== E cooldown ===")
for ph in [0.05,0.1,0.25]:
 for cd in [1000000000,5,20]:
  r=cell('e',p_hostile=ph,strike_cooldown=cd)
  print(f"ph={ph} cd={'inf' if cd>1e8 else cd}: strike={fmt(int(r['any_strike_k']),300)} elim={fmt(int(r['eliminated_any_k']),300)} mutual={r['mutual_survival']:.3f} repeat_action_rate={r['second_strike_action_rate']:.3f} fsr_med={r['fsr_median_cond']}")

print("\n=== Analytic EU (p_exp=0.5) highlights ===")
ana=list(csv.DictReader(open('analytic_eu.csv')))
for a in ana:
  if a['kind']=='tech' and a['p_hostile'] in ('0.01','0.1','0.25'):
    print(f"tech ph={a['p_hostile']} {a['label']}: q={float(a['q']):.4f} H={float(a['eu_hide']):.3f} S={float(a['eu_signal']):.3f} X={float(a['eu_strike']):.3f}")
  if a['kind']=='resource' and a['p_hostile']=='0.01':
    print(f"res ph=.01 {a['label']}: q={float(a['q']):.4f} H={float(a['eu_hide']):.3f} S={float(a['eu_signal']):.3f} X={float(a['eu_strike']):.3f}")
