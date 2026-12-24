"""Phase B track 4: verification-value cliff mapping (revised core, alpha=1 book).
Seeds: cell i seed0=740000+i*1000, n=400/cell, disjoint blocks.
Both benevolent forced; p_hostile is belief prior only.
"""
import csv, hashlib, json, math, os, statistics, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from book_dark_forest import book_preset, run_batch  # noqa: E402

N = 400
PRIORS = [0.05, 0.10, 0.25]
BOOK = dict(verify=0.8, peace=2.5, pds=1.0, haz=0.06, alpha=1.0)

cells = {}  # key -> dict(tags=set, cfg params)
def add(tag, prior, verify=0.8, peace=2.5, pds=1.0, haz=0.06, alpha=1.0, trace=False):
    key = (prior, verify, peace, pds, haz, alpha, trace)
    c = cells.setdefault(key, dict(prior=prior, verify=verify, peace=peace, pds=pds,
                                   haz=haz, alpha=alpha, trace=trace, tags=set()))
    c["tags"].add(tag)

V_FINE = [0, .1, .2, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95, 1.0]
V2 = [.4, .55, .7, .8, .9]  # trimmed for shared-CPU budget; verify1d stays fine
for p in PRIORS:
    for v in V_FINE: add("verify1d", p, verify=v)
    for v in [.4, .5, .6, .65, .7, .75, .8, .9]:
        add("verify1d_alpha0", p, verify=v, alpha=0.0)
    for v in V2:
        for peace in [1.0, 1.5, 2.0, 2.5, 3.0, 4.0]: add("verify_x_peace", p, verify=v, peace=peace)
        for pds in [0.0, .5, 1.0]: add("verify_x_pds", p, verify=v, pds=pds)
        for haz in [0.0, .03, .06, .12, .25]: add("verify_x_haz", p, verify=v, haz=haz)
    for haz in [.5, 1.0]: add("haz_extreme", p, haz=haz)
    for peace in [.5, 1.75, 2.25, 5.0]: add("peace1d", p, peace=peace)

# p* sweeps: extra priors (0.05/0.10/0.25 already in grids above)
P_EXTRA = [.08, .12, .16]
conds = ([("pstar_verify", dict(verify=v)) for v in [.5, .65, .75, .8, .9]] +
         [("pstar_peace", dict(peace=x)) for x in [1.5, 2.0, 2.5, 3.0]] +
         [("pstar_pds", dict(pds=x)) for x in [.25, .5, 1.0]] +
         [("pstar_haz", dict(haz=x)) for x in [.01, .03, .06, .12]] +
         [("pstar_alpha0", dict(verify=v, alpha=0.0)) for v in [.65, .8]])
for tag, kw in conds:
    for p in P_EXTRA: add(tag, p, **kw)
    # ensure the 3 main priors exist for every pstar condition too
    for p in PRIORS: add(tag, p, **kw)

for v in [.2, .5, .65, .8]:
    for p in [.05, .10]: add("trace", p, verify=v, trace=True)

CELL_LIST = [cells[k] for k in sorted(cells.keys(), key=lambda k: (k[6], k[5], k[1], k[2], k[3], k[4], k[0]))]
for i, c in enumerate(CELL_LIST):
    c["cell_id"] = i
    c["seed0"] = 740000 + i * 1000
    c["tags"] = sorted(c["tags"])

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    ph = k / n; d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))

def run_cell(c):
    cfg = book_preset(p_hostile=c["prior"], force_both_benevolent=True,
                      verify_prob_benevolent=c["verify"], peace_payoff=c["peace"],
                      p_detect_signal=c["pds"], detection_hazard=c["haz"],
                      boom_anticipation=c["alpha"], trace=c["trace"])
    eps = run_batch(cfg, N, c["seed0"])
    k = sum(e["any_strike"] for e in eps)
    lo, hi = wilson(k, N)
    fs = [e["first_strike_round"] for e in eps if e["any_strike"]]
    row = dict(cell_id=c["cell_id"], tags=";".join(c["tags"]), prior=c["prior"],
               verify=c["verify"], peace=c["peace"], p_detect_signal=c["pds"],
               detection_hazard=c["haz"], alpha=c["alpha"], trace=int(c["trace"]),
               n=N, seed0=c["seed0"], strikes=k, strike_rate=k / N, ci_lo=lo, ci_hi=hi,
               signal_frac=statistics.mean(e["signal_frac"] for e in eps),
               hide_frac=statistics.mean(e["hide_frac"] for e in eps),
               peace_frac=statistics.mean(e["peace_frac"] for e in eps),
               elim_rate=statistics.mean(e["eliminated_any"] for e in eps),
               payoff_mean=statistics.mean((e["payoff_a"] + e["payoff_b"]) / 2 for e in eps),
               max_q_mean=statistics.mean(max(e["max_q_a"], e["max_q_b"]) for e in eps),
               final_b_mean=statistics.mean((e["final_b_a"] + e["final_b_b"]) / 2 for e in eps),
               first_strike_median=statistics.median(fs) if fs else "",
               first_strike_mean=statistics.mean(fs) if fs else "",
               first_strike_q25=(sorted(fs)[len(fs)//4] if fs else ""),
               first_strike_q75=(sorted(fs)[3*len(fs)//4] if fs else ""))
    trace_rows, round_rows = [], []
    if c["trace"]:
        for j, e in enumerate(eps):
            tr = e["trace"]; fsr = e["first_strike_round"]
            sig = [(r["round"], who) for r in tr for who in "ab" if r[f"act_{who}"] == "S"]
            first_sig = min([r for r, _ in sig], default=-1)
            striker = e["striker"].lower() if e["striker"] else ""
            other = "b" if striker == "a" else "a"
            arrived = any(who == other and r + 8 <= fsr for r, who in sig) if fsr >= 0 else False
            sent_by_striker = any(who == striker and r < fsr for r, who in sig) if fsr >= 0 else False
            pre = [r for r in tr if fsr < 0 or r["round"] < fsr]
            hide_pre = (sum((r["act_a"] == "H") + (r["act_b"] == "H") for r in pre) /
                        max(1, 2 * len(pre)))
            bmove = next((r["round"] for r in tr
                          if abs(r["b_a"] - c["prior"]) > 1e-9 or abs(r["b_b"] - c["prior"]) > 1e-9), -1)
            at = next((r for r in tr if r["round"] == fsr), None)
            trace_rows.append(dict(verify=c["verify"], prior=c["prior"], seed=c["seed0"] + j,
                any_strike=e["any_strike"], first_strike_round=fsr, striker=striker,
                first_signal_round=first_sig, n_signals_pre_strike=sum(1 for r, _ in sig if fsr < 0 or r < fsr),
                signal_arrived_to_striker=int(arrived), striker_signalled_pre=int(sent_by_striker),
                coords_passive_only=int(bool(fsr >= 0 and not arrived)),
                hide_frac_pre_strike=hide_pre, first_belief_move_round=bmove,
                belief_striker_at_strike=(at[f"b_{striker}"] if at else ""),
                q_striker_at_strike=(at[f"q_{striker}"] if at else ""),
                p_exp_striker_at_strike=(at[f"p_exp_{striker}"] if at else ""),
                peace_frac=e["peace_frac"], signal_frac=e["signal_frac"]))
        for t in range(31):
            rs = [e["trace"][t] for e in eps if len(e["trace"]) > t]
            if not rs: continue
            round_rows.append(dict(verify=c["verify"], prior=c["prior"], round=t, n_alive=len(rs),
                b_mean=statistics.mean((r["b_a"] + r["b_b"]) / 2 for r in rs),
                q_mean=statistics.mean((r["q_a"] + r["q_b"]) / 2 for r in rs),
                p_exp_mean=statistics.mean((r["p_exp_a"] + r["p_exp_b"]) / 2 for r in rs),
                hide_frac=statistics.mean(((r["act_a"] == "H") + (r["act_b"] == "H")) / 2 for r in rs),
                signal_frac=statistics.mean(((r["act_a"] == "S") + (r["act_b"] == "S")) / 2 for r in rs),
                strike_frac=statistics.mean(((r["act_a"] == "X") + (r["act_b"] == "X")) / 2 for r in rs)))
    return row, trace_rows, round_rows

def main():
    print(f"cells={len(CELL_LIST)} episodes={len(CELL_LIST)*N}", flush=True)
    with open(os.path.join(ROOT, "book_dark_forest.py"), "rb") as f:
        core_sha = hashlib.sha256(f.read()).hexdigest()
    cfg = book_preset(force_both_benevolent=True)
    config = dict(track="13_verification_cliff", phase="B track 4", core_sha256=core_sha,
                  base_preset="book_preset(force_both_benevolent=True)  # revised core, alpha=1",
                  base_config={k: getattr(cfg, k) for k in cfg.__dataclass_fields__},
                  n_per_cell=N, n_cells=len(CELL_LIST), total_episodes=len(CELL_LIST) * N,
                  seed_rule="cell i (sorted key order in run_cliff.py) seed0=740000+i*1000, n=400<1000 disjoint",
                  priors_main=PRIORS, book_point=BOOK,
                  grids=dict(verify_fine=V_FINE, verify_2d=V2,
                             peace_2d=[1.0, 1.5, 2.0, 2.5, 3.0, 4.0],
                             pds_2d=[0.0, .5, 1.0],
                             haz_2d=[0.0, .03, .06, .12, .25],
                             pstar_extra_priors=P_EXTRA),
                  notes=["verify_prob acts only in EU premium (actual verification mechanical: mutual signals+verify_rounds)",
                         "coords_passive_only: strike with no signal from other arrived (sent round+8<=strike round) => coords via passive detection",
                         "alpha=boom_anticipation; book alpha=1, ablation alpha=0"])
    with open(os.path.join(HERE, "config.json"), "w") as f: json.dump(config, f, indent=2, default=str)
    rows, traces, rounds = [], [], []
    with Pool(4) as pool:
        for i, (row, tr, rr) in enumerate(pool.imap_unordered(run_cell, CELL_LIST, chunksize=2)):
            rows.append(row); traces += tr; rounds += rr
            if (i + 1) % 50 == 0: print(f"{i+1}/{len(CELL_LIST)}", flush=True)
    rows.sort(key=lambda r: r["cell_id"])
    for name, data in [("cells.csv", rows), ("trace_episodes.csv", traces), ("trace_rounds.csv", rounds)]:
        if not data: continue
        with open(os.path.join(HERE, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys())); w.writeheader(); w.writerows(data)
    print("done", len(rows), len(traces), len(rounds))

if __name__ == "__main__":
    main()
