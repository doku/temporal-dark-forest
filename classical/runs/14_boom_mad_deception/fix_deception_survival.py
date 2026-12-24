"""Correct deception survival in cost regimes.

payoff<-50 death inference fails when signal costs (observed 5/15,
unobserved 5 per signal) push alive payoffs below -50. Rerun cost-regime
cells with trace=True (same seeds/config; verify strike rates identical),
reconstruct costs paid from trace actions, and infer death from
payoff + costs_paid < -50 (alive: stream>=0; dead: stream-200<=-50).
Patches cells.csv mixed-survival fields; writes
deception_survival_corrected.csv for all deception cells.
"""
import csv, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import book_dark_forest as B
import run_study as R

OUT = os.path.dirname(os.path.abspath(__file__))
COST_REGIMES = ("cheap_obs_cost5_mult3", "credible_obs_cost5_mult3",
                "cheap_unobs_cost5")

def run(cell):
    cfg = B.book_preset(trace=True, **cell["overrides"])
    rows = B.run_batch(cfg, cell["n"], cell["seed0"])
    out = []
    for r in rows:
        alive = []
        for i, pay in enumerate((r["payoff_a"], r["payoff_b"])):
            mal = (r["mal_a"], r["mal_b"])[i]
            sig = sum(1 for x in r["trace"]
                      if x["act_a" if i == 0 else "act_b"] == "S")
            stk = sum(1 for x in r["trace"]
                      if x["act_a" if i == 0 else "act_b"] == "X")
            costs = sig * (cfg.signal_cost + cfg.observed_signal_cost *
                           (cfg.hostile_mimicry_cost_mult if mal else 1.0)) \
                + stk * cfg.strike_cost
            alive.append(pay + costs >= -50)
        out.append((r, alive))
    mixed = [(r, a) for r, a in out if r["mal_a"] != r["mal_b"]]
    def mal_alive(r, a): return a[0] if r["mal_a"] else a[1]
    def ben_alive(r, a): return a[1] if r["mal_a"] else a[0]
    viol = sum(1 for r, a in out
               if (r["mutual_survival"] and not all(a)) or
                  (not r["mutual_survival"] and all(a)))
    return cell["label"], dict(
        strike_rate=sum(r["any_strike"] for r, a in out) / len(out),
        mixed_n=len(mixed),
        mixed_mal_surv=sum(mal_alive(r, a) for r, a in mixed) / len(mixed),
        mixed_benev_surv=sum(ben_alive(r, a) for r, a in mixed) / len(mixed),
        death_inference_violations=viol)

if __name__ == "__main__":
    cells = [c for c in R.CELLS if c["section"] == "deception"
             and any(reg in c["label"] for reg in COST_REGIMES)]
    print(len(cells), "cost-regime deception cells")
    with Pool(4) as pool:
        fixed = dict(pool.map(run, cells))
    rows = list(csv.DictReader(open(os.path.join(OUT, "cells.csv"))))
    keys = list(rows[0].keys())
    corr = []
    for row in rows:
        if row["section"] != "deception":
            continue
        if row["label"] in fixed:
            f = fixed[row["label"]]
            assert abs(f["strike_rate"] - float(row["strike_rate"])) < 1e-12, \
                (row["label"], f, row["strike_rate"])
            assert f["mixed_n"] == int(float(row["mixed_n"]))
            for k in ("mixed_mal_surv", "mixed_benev_surv",
                      "death_inference_violations"):
                row[k] = f[k]
            method = "payoff+trace_costs>=-50 (rerun trace, strike verified identical)"
        else:
            method = "payoff>=-50 (0 violations)"
        corr.append(dict(label=row["label"], strike_rate=row["strike_rate"],
                         mixed_n=row["mixed_n"],
                         mixed_mal_surv=row["mixed_mal_surv"],
                         mixed_benev_surv=row["mixed_benev_surv"],
                         mixed_mal_first_share=row["mixed_mal_first_share"],
                         death_inference_violations=row["death_inference_violations"],
                         method=method))
        print(corr[-1])
    with open(os.path.join(OUT, "cells.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    with open(os.path.join(OUT, "deception_survival_corrected.csv"), "w",
              newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(corr[0].keys()))
        w.writeheader(); w.writerows(corr)
    print("patched cells.csv; wrote deception_survival_corrected.csv")
