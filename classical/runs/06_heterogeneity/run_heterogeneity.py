"""Track 6/8 HETEROGENEITY & DECEPTION, book-faithful Dark Forest.

Book preset throughout except the swept parameter(s) named per cell.
Seeds: disjoint block 1600000+, cell i uses 1600000 + i*10000 + attempt.
n=800 completed episodes/cell. Core bug note: run_episode can raise
TypeError in sorted(inbox) when two in-flight items tie on
(arrival, kind, sender) and payload dicts are compared. Core is not
modified; crashed seeds are logged, counted per cell, and replaced by
the next seed in the cell's block (disclosed in summary.csv / REPORT.md).

Individual survival is not a row field; it is derived from payoff:
elimination subtracts elim_loss=200 while lifetime alive payoff is
>=~-2 and <=150, so payoff < -50 <=> dead (validated against
mutual_survival / eliminated_any in this script).
"""
import csv, json, math, os, statistics, sys
from dataclasses import asdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from book_dark_forest import book_preset, run_batch  # noqa: E402

N = 800
SEED0 = 1600000
BLOCK = 10000


def cells():
    out = []
    # (a) mixed reasoning, benevolent-forced, p_hostile = prior
    for p in (0.1, 0.25):
        for ka, kb in [(0, 0), (0, 2), (2, 0), (1, 3), (0, 4)]:
            out.append(("a_kpairs", f"p{p}_k{ka}v{kb}",
                        dict(force_both_benevolent=True, p_hostile=p, k_a=ka, k_b=kb)))
    # (b) type draw, prior fixed at book 0.25, malicious_fraction swept
    for f in (0.0, 0.05, 0.1, 0.25, 0.5):
        out.append(("b_malfrac", f"frac{f}",
                    dict(p_hostile=0.25, malicious_fraction=f)))
    # (c) deception x signal credibility, type draw p=0.25
    for cred, (lh, lb) in [("cheap", (0.85, 0.85)), ("credible", (0.15, 0.85))]:
        for msp in (0.0, 0.5, 1.0):
            out.append(("c_deception", f"{cred}_msp{msp}",
                        dict(p_hostile=0.25, malicious_fraction=0.25,
                             malicious_signal_prob=msp,
                             signal_lik_h=lh, signal_lik_b=lb)))
    # (d) tremble, benevolent-forced (pure error-driven escalation);
    #     p=0.1 has headroom, p=0.25 is near saturation
    for p in (0.1, 0.25):
        for tr in (0.0, 0.01, 0.05, 0.1):
            out.append(("d_tremble", f"p{p}_tr{tr}",
                        dict(force_both_benevolent=True, p_hostile=p, tremble=tr)))
    # (e) prior mismatch: p_hostile=prior, malicious_fraction=true rate.
    #     Last two are matched references; (.25,.25) is cell b frac0.25.
    for prior, frac in [(0.05, 0.25), (0.25, 0.05), (0.5, 0.05), (0.05, 0.5),
                        (0.05, 0.05), (0.5, 0.5)]:
        tag = "refmatched" if prior == frac else "mismatch"
        out.append(("e_prior", f"{tag}_prior{prior}_frac{frac}",
                    dict(p_hostile=prior, malicious_fraction=frac)))
    # (f) global tau (core has a single tau; asymmetry not expressible),
    #     benevolent-forced
    for p in (0.1, 0.25):
        for tau in (0.01, 0.1, 0.3):
            out.append(("f_tau", f"p{p}_tau{tau}",
                        dict(force_both_benevolent=True, p_hostile=p, tau=tau)))
    return out


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return ph, max(0.0, cen - half), min(1.0, cen + half)


def run_cell(args):
    idx, section, label, kw = args
    cfg = book_preset(**kw)
    base = SEED0 + idx * BLOCK
    rows, crash_seeds, attempt = [], [], 0
    while len(rows) < N and attempt < BLOCK:
        seed = base + attempt
        attempt += 1
        try:
            r = run_batch(cfg, 1, seed)[0]
        except Exception as e:  # core sorted(inbox) dict-compare bug
            crash_seeds.append({"seed": seed, "error": f"{type(e).__name__}: {e}"})
            continue
        r = dict(r)
        r.update(section=section, cell=label, seed=seed)
        rows.append(r)
    return idx, section, label, kw, rows, crash_seeds


def summarize_cell(section, label, kw, rows, crashes):
    n = len(rows)
    dead = lambda pay: pay < -50  # noqa: E731
    # validation of payoff-derived survival
    agree = sum(1 for r in rows
                if (not dead(r["payoff_a"]) and not dead(r["payoff_b"]))
                == bool(r["mutual_survival"]))
    s = {"section": section, "cell": label, "n": n,
         "crashes": len(crashes), "attempts": n + len(crashes),
         "survival_derivation_agree": agree / n}
    for k, v in kw.items():
        s[f"cfg_{k}"] = v

    def prop(name, k, den=n):
        ph, lo, hi = wilson(k, den)
        s[name], s[name + "_lo"], s[name + "_hi"] = ph, lo, hi
        s[name + "_k"], s[name + "_den"] = k, den

    prop("strike_rate", sum(r["any_strike"] for r in rows))
    prop("elim_rate", sum(r["eliminated_any"] for r in rows))
    prop("mutual_surv", sum(r["mutual_survival"] for r in rows))
    prop("striker_a", sum(r["striker"] == "A" for r in rows))
    prop("striker_b", sum(r["striker"] == "B" for r in rows))
    nstrike = sum(r["any_strike"] for r in rows)
    prop("a_share_of_strikes", sum(r["striker"] == "A" for r in rows), nstrike)
    prop("surv_a", sum(not dead(r["payoff_a"]) for r in rows))
    prop("surv_b", sum(not dead(r["payoff_b"]) for r in rows))
    # striker by type (first striker only; retaliation not in `striker`)
    def striker_mal(r):
        return (r["striker"] == "A" and r["mal_a"]) or (r["striker"] == "B" and r["mal_b"])
    def striker_benev(r):
        return (r["striker"] == "A" and not r["mal_a"]) or (r["striker"] == "B" and not r["mal_b"])
    prop("striker_mal", sum(bool(striker_mal(r)) for r in rows))
    prop("striker_benev", sum(bool(striker_benev(r)) for r in rows))
    prop("mal_share_of_strikes", sum(bool(striker_mal(r)) for r in rows), nstrike)
    # pooled agents by type (nominal Wilson; within-episode correlation noted)
    agents = [(r["mal_a"], r["payoff_a"]) for r in rows] + \
             [(r["mal_b"], r["payoff_b"]) for r in rows]
    for tname, tval in [("mal", 1), ("benev", 0)]:
        sub = [pay for mal, pay in agents if mal == tval]
        prop(f"surv_{tname}_agents", sum(not dead(p) for p in sub), len(sub))
        s[f"payoff_{tname}_agents"] = statistics.fmean(sub) if sub else float("nan")
    s["mal_prevalence"] = statistics.fmean([r["mal_a"] + r["mal_b"] for r in rows]) / 2
    # composition-conditional: mixed pairs (exactly one malicious)
    mixed = [r for r in rows if r["mal_a"] + r["mal_b"] == 1]
    s["mixed_n"] = len(mixed)
    prop("mixed_frac", len(mixed))
    if mixed:
        prop("strike_rate_mixed", sum(r["any_strike"] for r in mixed), len(mixed))
        mpay = [r["payoff_a"] if r["mal_a"] else r["payoff_b"] for r in mixed]
        bpay = [r["payoff_b"] if r["mal_a"] else r["payoff_a"] for r in mixed]
        prop("surv_mal_mixed", sum(not dead(p) for p in mpay), len(mixed))
        prop("surv_benev_mixed", sum(not dead(p) for p in bpay), len(mixed))
        ms = sum(bool(striker_mal(r)) for r in mixed)
        prop("mal_share_strikes_mixed", ms, sum(r["any_strike"] for r in mixed))
        s["payoff_mal_mixed"] = statistics.fmean(mpay)
        s["payoff_benev_mixed"] = statistics.fmean(bpay)
    for key in ["payoff_a", "payoff_b", "peace_frac", "signal_frac", "hide_frac",
                "max_q_a", "max_q_b", "rounds_played", "final_b_a", "final_b_b"]:
        s["mean_" + key] = statistics.fmean([float(r[key]) for r in rows])
    s["mean_payoff_diff_a_minus_b"] = s["mean_payoff_a"] - s["mean_payoff_b"]
    fsr = [r["first_strike_round"] for r in rows if r["first_strike_round"] >= 0]
    s["first_strike_round_mean"] = statistics.fmean(fsr) if fsr else float("nan")
    s["first_strike_round_median"] = statistics.median(fsr) if fsr else float("nan")
    return s


def main():
    cs = cells()
    jobs = [(i, sec, lab, kw) for i, (sec, lab, kw) in enumerate(cs)]
    with Pool(4) as pool:
        results = pool.map(run_cell, jobs)
    results.sort(key=lambda x: x[0])

    summaries, all_rows, crash_log = [], [], {}
    for idx, section, label, kw, rows, crashes in results:
        summaries.append(summarize_cell(section, label, kw, rows, crashes))
        all_rows.extend(rows)
        if crashes:
            crash_log[f"{section}/{label}"] = crashes
        sm = summaries[-1]
        print(f"{section:14s} {label:32s} n={sm['n']} crashes={sm['crashes']} "
              f"strike={sm['strike_rate']:.3f} mutual_surv={sm['mutual_surv']:.3f}",
              flush=True)

    # episodes.csv
    ep_fields = ["section", "cell", "seed", "any_strike", "first_strike_round",
                 "striker", "mutual_survival", "eliminated_any", "peace_frac",
                 "hide_frac", "signal_frac", "rounds_played", "final_b_a",
                 "final_b_b", "final_q_a", "final_q_b", "max_q_a", "max_q_b",
                 "payoff_a", "payoff_b", "mal_a", "mal_b", "tech_a", "tech_b"]
    with open(os.path.join(HERE, "episodes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ep_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(all_rows)

    # summary.csv (union of keys, stable order)
    keys = []
    for s in summaries:
        for k in s:
            if k not in keys:
                keys.append(k)
    with open(os.path.join(HERE, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(summaries)

    config = {
        "track": "6/8 heterogeneity & deception",
        "preset": "book_preset() with per-cell overrides below",
        "book_preset": asdict(book_preset()),
        "n_completed_per_cell": N,
        "seed_block": f"{SEED0}+, cell i base {SEED0}+i*{BLOCK}, disjoint",
        "cells": [{"idx": i, "section": sec, "cell": lab, "overrides": kw,
                   "seed_base": SEED0 + i * BLOCK}
                  for i, (sec, lab, kw) in enumerate(cs)],
        "crash_log": crash_log,
        "crash_note": ("core run_episode sorted(inbox) TypeError on tied "
                       "in-flight items; crashed seeds replaced by next seed "
                       "in block, counts in summary.csv"),
        "survival_derivation": "dead iff payoff < -50 (elim_loss=200)",
        "ci": "Wilson 95% for proportions in summary.csv (_lo/_hi)",
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    print(f"TOTAL cells={len(cs)} episodes={len(all_rows)} "
          f"crashes={sum(len(v) for v in crash_log.values())}")


if __name__ == "__main__":
    main()
