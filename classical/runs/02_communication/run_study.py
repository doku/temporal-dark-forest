#!/usr/bin/env python3
"""Track 2/8 COMMUNICATION. Book preset, force_both_benevolent headline.
Seeds: disjoint blocks starting 1_200_000, allocated sequentially per cell
(cell i gets seed0=1_200_000 + i*1000, n<=500 <1000 so blocks disjoint).
"""
import csv, json, math, os, sys, itertools
from dataclasses import asdict
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from book_dark_forest import book_preset, run_batch  # noqa: E402

SEED_BASE = 1_200_000
N_MAIN = 300
N_THRESH = 300
P_MAIN = [0.05, 0.10, 0.25]
P_GRID = [0.0, 0.01, 0.02, 0.035, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50]

CRED = {
    "cheap_0.85_0.85":    dict(signal_lik_h=0.85, signal_lik_b=0.85),
    "cheap_0.5_0.5":      dict(signal_lik_h=0.50, signal_lik_b=0.50),
    "weak_0.4_0.6":       dict(signal_lik_h=0.40, signal_lik_b=0.60),
    "shipped_0.15_0.85":  dict(signal_lik_h=0.15, signal_lik_b=0.85),
    "strong_0.05_0.95":   dict(signal_lik_h=0.05, signal_lik_b=0.95),
    "perverse_0.85_0.15": dict(signal_lik_h=0.85, signal_lik_b=0.15),
}
CHEAP = CRED["cheap_0.85_0.85"]
CREDIBLE = CRED["shipped_0.15_0.85"]


def cells():
    """Yield (section, condition_label, overrides dict, p_hostile, n)."""
    out = []
    # (a) credibility spectrum
    for lab, kw in CRED.items():
        for p in P_MAIN:
            out.append(("a_credibility", lab, dict(kw), p, N_MAIN))
    # (b) silence
    for lr in [1.0, 1.01, 1.02, 1.05, 1.1, 1.2]:
        for after in [False, True]:
            for p in P_MAIN:
                out.append(("b_silence", f"lr{lr}_after{int(after)}",
                            dict(silence_lr=lr, silence_after_delay_only=after), p, N_MAIN))
    # (c) repeated signalling x credibility (4 levels)
    for lab in ["cheap_0.85_0.85", "weak_0.4_0.6", "shipped_0.15_0.85", "strong_0.05_0.95"]:
        for decay in [0.0, 0.5, 1.0]:
            for p in P_MAIN:
                out.append(("c_repeat", f"{lab}_decay{decay}",
                            dict(CRED[lab], signal_repeat_decay=decay), p, N_MAIN))
    # (d) costly signalling x cheap/credible
    for clab, ckw in [("cheap", CHEAP), ("credible", CREDIBLE)]:
        for cost in [0, 1, 5, 20]:
            for p in P_MAIN:
                out.append(("d_signal_cost", f"{clab}_cost{cost}",
                            dict(ckw, signal_cost=float(cost)), p, N_MAIN))
        for dis in [0, 5, 20, 60]:
            for p in P_MAIN:
                out.append(("d_disarm", f"{clab}_disarm{dis}",
                            dict(ckw, disarm_rounds=dis), p, N_MAIN))
    # (e) communication impossibility (+ decomposition)
    e_conds = {
        "baseline_book": {},
        "no_detect_signal_only": dict(p_detect_signal=0.0),
        "no_signal_payoff_only": dict(verify_prob_benevolent=0.0, peace_payoff=1.0),  # =hide_payoff
        "impossible_combined": dict(p_detect_signal=0.0, verify_prob_benevolent=0.0, peace_payoff=1.0),
        "detection_hazard_0": dict(detection_hazard=0.0),
        "impossible_plus_detection0": dict(p_detect_signal=0.0, verify_prob_benevolent=0.0,
                                           peace_payoff=1.0, detection_hazard=0.0),
    }
    for lab, kw in e_conds.items():
        for p in P_MAIN:
            out.append(("e_impossibility", lab, dict(kw), p, N_MAIN))
    # (f) verification
    for vr in [0, 3, 10, 30]:
        for p in P_MAIN:
            out.append(("f_verify_rounds", f"verify_rounds{vr}", dict(verify_rounds=vr), p, N_MAIN))
    for vp in [0.2, 0.5, 0.8, 1.0]:
        for p in P_MAIN:
            out.append(("f_verify_prob", f"verify_prob{vp}",
                        dict(verify_prob_benevolent=vp), p, N_MAIN))
    for ub in [0, 10, 50]:
        for p in P_MAIN:
            out.append(("f_unverified_bonus", f"unverified{ub}",
                        dict(unverified_peace_bonus=float(ub)), p, N_MAIN))
    # threshold p* sweep for main levers (independent cells/seeds)
    thresh = {}
    for lab, kw in CRED.items():
        thresh[f"cred_{lab}"] = dict(kw)
    thresh["silence_lr1.0"] = dict(silence_lr=1.0)
    thresh["silence_lr1.2_after0"] = dict(silence_lr=1.2, silence_after_delay_only=False)
    thresh["silence_lr1.2_after1"] = dict(silence_lr=1.2, silence_after_delay_only=True)
    thresh["cheap_cost20"] = dict(CHEAP, signal_cost=20.0)
    thresh["cheap_disarm60"] = dict(CHEAP, disarm_rounds=60)
    thresh["verify_prob0.2"] = dict(verify_prob_benevolent=0.2)
    thresh["verify_prob1.0"] = dict(verify_prob_benevolent=1.0)
    thresh["unverified10"] = dict(unverified_peace_bonus=10.0)
    thresh["unverified50"] = dict(unverified_peace_bonus=50.0)
    thresh["impossible_combined"] = dict(p_detect_signal=0.0, verify_prob_benevolent=0.0, peace_payoff=1.0)
    thresh["detection_hazard_0"] = dict(detection_hazard=0.0)
    for lab, kw in thresh.items():
        for p in P_GRID:
            out.append(("threshold_pstar", lab, dict(kw), p, N_THRESH))
    return out


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 0.0)
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def run_cell(args):
    idx, section, label, kw, p, n = args
    seed0 = SEED_BASE + idx * 1000
    cfg = book_preset(force_both_benevolent=True, p_hostile=p, **kw)
    try:
        rows = run_batch(cfg, n, seed0)
    except TypeError:
        # core bug: sorted(inbox) compares payload dicts when two strikes
        # share (arrival, kind, sender). Retry within same 1000-seed block.
        seed0 = seed0 + 500
        rows = run_batch(cfg, n, seed0)
    def mean(key):
        return sum(float(r[key]) for r in rows) / n
    k_strike = sum(int(r["any_strike"]) for r in rows)
    k_surv = sum(int(r["mutual_survival"]) for r in rows)
    lo, hi = wilson(k_strike, n)
    slo, shi = wilson(k_surv, n)
    fsr = [r["first_strike_round"] for r in rows if r["first_strike_round"] >= 0]
    return {
        "cell_idx": idx, "section": section, "condition": label,
        "p_hostile": p, "n": n, "seed0": seed0,
        "overrides": json.dumps(kw, sort_keys=True),
        "any_strike": k_strike / n, "strike_lo": lo, "strike_hi": hi,
        "mutual_survival": k_surv / n, "surv_lo": slo, "surv_hi": shi,
        "eliminated_any": mean("eliminated_any"),
        "peace_frac": mean("peace_frac"), "hide_frac": mean("hide_frac"),
        "signal_frac": mean("signal_frac"),
        "mean_max_q": (mean("max_q_a") + mean("max_q_b")) / 2,
        "mean_final_b": (mean("final_b_a") + mean("final_b_b")) / 2,
        "mean_payoff": (mean("payoff_a") + mean("payoff_b")) / 2,
        "mean_first_strike_round": (sum(fsr) / len(fsr)) if fsr else "",
        "frac_strike_by_round16": sum(1 for r in rows if 0 <= r["first_strike_round"] <= 16) / n,
    }


def pstar(rows_for_cond, level=0.5):
    """Linear interpolation of any_strike vs p crossing `level` (first crossing)."""
    pts = sorted((r["p_hostile"], r["any_strike"]) for r in rows_for_cond)
    if pts[0][1] >= level:
        return 0.0, "at_or_below_grid_min"
    for (p0, y0), (p1, y1) in zip(pts, pts[1:]):
        if y0 < level <= y1:
            return p0 + (level - y0) * (p1 - p0) / (y1 - p0), "interpolated"
    return None, f"never_reaches_{level}_max_{pts[-1][1]:.3f}_at_p{pts[-1][0]}"


def main():
    all_cells = cells()
    print(f"{len(all_cells)} cells, {sum(c[4] for c in all_cells)} episodes", flush=True)
    args = [(i, s, l, kw, p, n) for i, (s, l, kw, p, n) in enumerate(all_cells)]
    partial = os.path.join(HERE, "results_partial.csv")
    done = {}
    if os.path.exists(partial):
        with open(partial) as f:
            for r in csv.DictReader(f):
                done[int(r["cell_idx"])] = r
        print(f"resuming: {len(done)} cells already done", flush=True)
    todo = [a for a in args if a[0] not in done]
    fields0 = None
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_cell, a) for a in todo]
        for fut in as_completed(futs):
            r = fut.result()
            if fields0 is None:
                fields0 = list(r.keys())
            write_header = not os.path.exists(partial)
            with open(partial, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields0)
                if write_header:
                    w.writeheader()
                w.writerow(r)
            done[r["cell_idx"]] = r
            if len(done) % 25 == 0:
                print(f"{len(done)}/{len(args)} cells", flush=True)
    # coerce resumed rows to numeric where needed
    results = []
    for i in sorted(done):
        r = dict(done[i])
        for k, v in r.items():
            if k in ("section", "condition", "overrides"):
                continue
            try:
                r[k] = float(v) if v not in ("", None) else ""
            except (TypeError, ValueError):
                pass
        r["cell_idx"] = int(float(r["cell_idx"])); r["n"] = int(float(r["n"]))
        r["seed0"] = int(float(r["seed0"]))
        results.append(r)

    fields = list(results[0].keys())
    with open(os.path.join(HERE, "results_all.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(results)
    # per-section CSVs
    for sec in sorted({r["section"] for r in results}):
        sub = [r for r in results if r["section"] == sec]
        with open(os.path.join(HERE, f"results_{sec}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(sub)
    # p* table
    thr = [r for r in results if r["section"] == "threshold_pstar"]
    pstar_rows = []
    for cond in sorted({r["condition"] for r in thr}):
        sub = [r for r in thr if r["condition"] == cond]
        v50, note50 = pstar(sub, 0.5)
        v10, note10 = pstar(sub, 0.1)
        pstar_rows.append({"condition": cond, "pstar_50": v50 if v50 is not None else "",
                           "pstar_50_note": note50, "pstar_10": v10 if v10 is not None else "",
                           "pstar_10_note": note10,
                           "strike_at_p0.05": next(r["any_strike"] for r in sub if r["p_hostile"] == 0.05),
                           "strike_at_p0.25": next(r["any_strike"] for r in sub if r["p_hostile"] == 0.25),
                           "strike_at_p0.5": next(r["any_strike"] for r in sub if r["p_hostile"] == 0.5)})
    with open(os.path.join(HERE, "pstar.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pstar_rows[0].keys())); w.writeheader(); w.writerows(pstar_rows)

    cfg0 = book_preset(force_both_benevolent=True)
    config = {
        "track": "02_communication",
        "base_preset": "book_preset(force_both_benevolent=True)",
        "base_config_p_hostile_default": asdict(cfg0),
        "n_main_per_cell": N_MAIN, "n_threshold_per_cell": N_THRESH,
        "p_main": P_MAIN, "p_grid_threshold": P_GRID,
        "seed_base": SEED_BASE,
        "seed_rule": "cell i (in cells() order) seed0=1200000+i*1000, episodes seed0..seed0+n-1; blocks disjoint (n<=500<1000)",
        "n_cells": len(all_cells),
        "total_episodes": sum(c[4] for c in all_cells),
        "ci": "Wilson 95% on any_strike and mutual_survival",
        "pstar_definition": "first p_hostile where any_strike crosses 0.5 (and 0.1), linear interpolation on threshold sweep",
        "notes": [
            "Headline: both agents actually benevolent; p_hostile is belief prior only.",
            "signal_cost/disarm/verify_prob/unverified_bonus act in EU calculus; see REPORT.md mechanism audit.",
        ],
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    print("done", len(results))


if __name__ == "__main__":
    main()
