"""Phase B track 1: headline / phase / sensitivity rerun after core revision.

Old (boom_anticipation alpha=0, exactly pre-revision) vs revised (alpha=1,
current book_preset) side by side, paired episode seeds within each cell.
All cells force_both_benevolent=True. Fresh seed blocks from 710000
(documented in config.json). Core model not modified.

Sections:
  headline    prior sweep, book preset (delay 8, k=2), n=1000/cell/alpha
  phase       prior x k(0..3) x delay(0,2,8,20), n=500/cell/alpha
  lhs         Track 8's exact 400 LHS parameter sets (runs/08_sensitivity/
              lhs_sets.csv), n=100/set/alpha, paired; alpha x p_boom
              interaction from per-set paired deltas
  factorial   alpha(0,.5,1,2) x p_boom(0,.02,.05,.1,.2) x prior(.10,.25),
              n=500/cell, paired across alpha
  shipped     run_shipped_null() prior sweep, n=1000/cell (aggregate only;
              helper returns no episode rows)

Outputs: config.json, *_cells.csv (Wilson 95% CIs, paired deltas),
episodes_*.csv.gz (episode-level archive), lhs_sets_paired.csv,
sensitivity_rank.csv, summary.json. REPORT.md is written from these.
Usage: python3 run_headline_phase_sensitivity.py
"""
from __future__ import annotations
import csv, gzip, hashlib, json, math, os, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

HEADLINE_PRIORS = [0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.35, 0.5]
PHASE_PRIORS = [0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.25]
PHASE_K = [0, 1, 2, 3]
PHASE_DELAY = [0, 2, 8, 20]
SHIPPED_PRIORS = HEADLINE_PRIORS + [0.40, 0.44, 0.48]
SEED_HEADLINE, SEED_PHASE, SEED_LHS = 710000, 820000, 1000000
SEED_FACTORIAL, SEED_SHIPPED = 1500000, 1600000
N_HEADLINE, N_PHASE, N_LHS, N_FACT, N_SHIPPED = 1000, 500, 100, 500, 1000
EP_KEYS = ["any_strike", "first_strike_round", "striker", "mutual_survival",
           "eliminated_any", "peace_frac", "hide_frac", "signal_frac",
           "rounds_played", "final_b_a", "final_b_b", "final_q_a",
           "final_q_b", "max_q_a", "max_q_b", "payoff_a", "payoff_b",
           "mal_a", "mal_b", "tech_a", "tech_b"]


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def paired_delta(a0, a1):
    """Paired binary delta (alpha1-alpha0) with normal-approx 95% CI."""
    n = len(a0)
    b = sum(1 for x, y in zip(a0, a1) if y == 1 and x == 0)
    c = sum(1 for x, y in zip(a0, a1) if y == 0 and x == 1)
    d = (b - c) / n
    se = math.sqrt(max(b + c - (b - c) ** 2 / n, 0.0)) / n
    return d, d - 1.959964 * se, d + 1.959964 * se, b, c


def p_star(priors, rates, target=0.5):
    """First crossing of target, linear interpolation in prior.
    Returns (value, note); value nan if not bracketed."""
    for i in range(len(priors)):
        if rates[i] >= target:
            if i == 0:
                return float("nan"), f"<{priors[0]}"
            x0, x1, y0, y1 = priors[i-1], priors[i], rates[i-1], rates[i]
            if y1 == y0:
                return x1, ""
            return x0 + (target - y0) * (x1 - x0) / (y1 - y0), ""
    return float("nan"), f">{priors[-1]}"


def run_cell(task):
    """task: (section, meta dict, overrides dict, n, seed0).
    Returns (section, meta, seed0, episode rows as tuples)."""
    section, meta, ov, n, seed0 = task
    from dataclasses import replace
    from book_dark_forest import book_preset, run_episode
    cfg = book_preset(force_both_benevolent=True, **ov)
    rows = []
    for i in range(n):
        r = run_episode(replace(cfg, seed=seed0 + i))
        rows.append(tuple(r[k] for k in EP_KEYS))
    return section, meta, seed0, rows


def build_tasks():
    tasks = []
    for pi, p in enumerate(HEADLINE_PRIORS):
        for alpha in (0.0, 1.0):
            tasks.append(("headline", {"p_hostile": p, "alpha": alpha},
                          {"p_hostile": p, "boom_anticipation": alpha},
                          N_HEADLINE, SEED_HEADLINE + pi * 10000))
    cell = 0
    for p in PHASE_PRIORS:
        for k in PHASE_K:
            for delay in PHASE_DELAY:
                for alpha in (0.0, 1.0):
                    tasks.append(("phase",
                                  {"p_hostile": p, "k": k, "delay": delay,
                                   "alpha": alpha},
                                  {"p_hostile": p, "k_a": k, "k_b": k,
                                   "delay": delay, "boom_anticipation": alpha},
                                  N_PHASE, SEED_PHASE + cell * 1000))
                cell += 1
    # LHS: reuse Track 8 parameter sets exactly
    lhs_path = os.path.join(ROOT, "runs", "08_sensitivity", "lhs_sets.csv")
    with open(lhs_path) as f:
        lhs_sets = list(csv.DictReader(f))
    param_names = ["p_hostile", "silence_lr", "elim_loss", "tau", "delay",
                   "detection_hazard", "retaliation_certainty", "leth_equal",
                   "strike_cost", "signal_lik_h", "peace_payoff",
                   "resource_gain", "p_boom", "k"]
    for s in lhs_sets:
        ov = {}
        for name in param_names:
            v = float(s[name])
            if name == "delay":
                ov["delay"] = int(v)
            elif name == "k":
                ov["k_a"] = ov["k_b"] = int(v)
            else:
                ov[name] = v
        meta = {"set": int(s["set"])}
        meta.update({name: float(s[name]) for name in param_names})
        for alpha in (0.0, 1.0):
            tasks.append(("lhs", dict(meta, alpha=alpha),
                          dict(ov, boom_anticipation=alpha),
                          N_LHS, SEED_LHS + int(s["set"]) * 1000))
    cell = 0
    for p in (0.10, 0.25):
        for pb in (0.0, 0.02, 0.05, 0.1, 0.2):
            for alpha in (0.0, 0.5, 1.0, 2.0):
                tasks.append(("factorial",
                              {"p_hostile": p, "p_boom": pb, "alpha": alpha},
                              {"p_hostile": p, "p_boom": pb,
                               "boom_anticipation": alpha},
                              N_FACT, SEED_FACTORIAL + cell * 1000))
            cell += 1
    return tasks, lhs_sets, param_names


def cell_row(meta, seed0, rows):
    n = len(rows)
    strikes = sum(r[0] for r in rows)
    lo, hi = wilson(strikes, n)
    row = dict(meta)
    row.update(seed0=seed0, n=n, strikes=strikes, strike_rate=strikes / n,
               wilson_lo=lo, wilson_hi=hi,
               eliminated_rate=sum(r[4] for r in rows) / n,
               mutual_survival=sum(r[3] for r in rows) / n,
               peace_frac=sum(r[5] for r in rows) / n,
               signal_frac=sum(r[7] for r in rows) / n,
               max_q=sum(max(r[12], r[13]) for r in rows) / n)
    fsr = [r[1] for r in rows if r[0] == 1 and r[1] is not None]
    row["median_first_strike_round"] = (
        sorted(fsr)[len(fsr) // 2] if fsr else "")
    return row


def write_csv(path, rows, fields=None):
    if fields is None:
        fields = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    import numpy as np
    from scipy import stats
    tasks, lhs_sets, param_names = build_tasks()
    print(f"{len(tasks)} cells, "
          f"{sum(t[3] for t in tasks)} book episodes", flush=True)
    results = {}
    with Pool(4) as pool:
        for j, (section, meta, seed0, rows) in enumerate(
                pool.imap_unordered(run_cell, tasks, chunksize=4)):
            results[(section, tuple(sorted(meta.items())))] = (meta, seed0, rows)
            if (j + 1) % 200 == 0:
                print(f"  {j+1}/{len(tasks)} cells", flush=True)

    def get(section, **meta):
        return results[(section, tuple(sorted(meta.items())))]

    def strikes_of(section, **meta):
        return [r[0] for r in get(section, **meta)[2]]

    # ---- archive episodes ----
    for section in ("headline", "phase", "lhs", "factorial"):
        cells = [v for (s, _), v in results.items() if s == section]
        cells.sort(key=lambda v: (v[1], str(sorted(v[0].items()))))
        meta_keys = sorted(cells[0][0].keys())
        with gzip.open(os.path.join(HERE, f"episodes_{section}.csv.gz"),
                       "wt", newline="") as f:
            w = csv.writer(f)
            w.writerow(meta_keys + ["seed"] + EP_KEYS)
            for meta, seed0, rows in cells:
                mv = [meta[k] for k in meta_keys]
                for i, r in enumerate(rows):
                    w.writerow(mv + [seed0 + i] + list(r))

    summary = {}

    # ---- headline ----
    h_rows = []
    for p in HEADLINE_PRIORS:
        a0 = strikes_of("headline", p_hostile=p, alpha=0.0)
        a1 = strikes_of("headline", p_hostile=p, alpha=1.0)
        d, dlo, dhi, b, c = paired_delta(a0, a1)
        for alpha, a in ((0.0, a0), (1.0, a1)):
            meta, seed0, rows = get("headline", p_hostile=p, alpha=alpha)
            r = cell_row(meta, seed0, rows)
            r.update(paired_delta_alpha1_minus_alpha0=d,
                     paired_delta_lo=dlo, paired_delta_hi=dhi,
                     discordant_alpha1_only=b, discordant_alpha0_only=c)
            h_rows.append(r)
    write_csv(os.path.join(HERE, "headline_cells.csv"), h_rows)
    rates = {alpha: [next(r["strike_rate"] for r in h_rows
                          if r["p_hostile"] == p and r["alpha"] == alpha)
                     for p in HEADLINE_PRIORS] for alpha in (0.0, 1.0)}
    summary["headline_p_star"] = {
        str(alpha): p_star(HEADLINE_PRIORS, rates[alpha])[0]
        for alpha in (0.0, 1.0)}
    # paired bootstrap CI for p* (resample episode indices per prior,
    # same indices for both alphas)
    rng = np.random.default_rng(710999)
    boot = {0.0: [], 1.0: []}
    boot_diff = []
    arr = {p: (np.array(strikes_of("headline", p_hostile=p, alpha=0.0)),
               np.array(strikes_of("headline", p_hostile=p, alpha=1.0)))
           for p in HEADLINE_PRIORS}
    for _ in range(2000):
        br = {0.0: [], 1.0: []}
        for p in HEADLINE_PRIORS:
            idx = rng.integers(0, N_HEADLINE, N_HEADLINE)
            br[0.0].append(arr[p][0][idx].mean())
            br[1.0].append(arr[p][1][idx].mean())
        ps = {alpha: p_star(HEADLINE_PRIORS, br[alpha])[0]
              for alpha in (0.0, 1.0)}
        for alpha in (0.0, 1.0):
            if not math.isnan(ps[alpha]):
                boot[alpha].append(ps[alpha])
        if not (math.isnan(ps[0.0]) or math.isnan(ps[1.0])):
            boot_diff.append(ps[1.0] - ps[0.0])
    summary["headline_p_star_boot95"] = {
        str(alpha): [float(np.quantile(boot[alpha], q)) for q in (0.025, 0.975)]
        for alpha in (0.0, 1.0)}
    summary["headline_p_star_diff_boot95"] = [
        float(np.quantile(boot_diff, q)) for q in (0.025, 0.975)]

    # ---- phase ----
    ph_rows = []
    for p in PHASE_PRIORS:
        for k in PHASE_K:
            for delay in PHASE_DELAY:
                a0 = strikes_of("phase", p_hostile=p, k=k, delay=delay, alpha=0.0)
                a1 = strikes_of("phase", p_hostile=p, k=k, delay=delay, alpha=1.0)
                d, dlo, dhi, b, c = paired_delta(a0, a1)
                for alpha in (0.0, 1.0):
                    meta, seed0, rows = get("phase", p_hostile=p, k=k,
                                            delay=delay, alpha=alpha)
                    r = cell_row(meta, seed0, rows)
                    r.update(paired_delta_alpha1_minus_alpha0=d,
                             paired_delta_lo=dlo, paired_delta_hi=dhi,
                             discordant_alpha1_only=b,
                             discordant_alpha0_only=c)
                    ph_rows.append(r)
    write_csv(os.path.join(HERE, "phase_cells.csv"), ph_rows)

    def phase_rate(p, k, delay, alpha):
        return next(r["strike_rate"] for r in ph_rows
                    if r["p_hostile"] == p and r["k"] == k
                    and r["delay"] == delay and r["alpha"] == alpha)

    summary["phase_p_star_by_k_delay8"] = {
        str(alpha): {str(k): p_star(PHASE_PRIORS,
                                    [phase_rate(p, k, 8, alpha)
                                     for p in PHASE_PRIORS])[0]
                     for k in PHASE_K} for alpha in (0.0, 1.0)}
    summary["phase_p_star_by_delay_k2"] = {
        str(alpha): {str(dl): p_star(PHASE_PRIORS,
                                     [phase_rate(p, 2, dl, alpha)
                                      for p in PHASE_PRIORS])[0]
                     for dl in PHASE_DELAY} for alpha in (0.0, 1.0)}
    summary["phase_p_star_by_k_delay"] = {
        str(alpha): {f"k{k}_delay{dl}": p_star(
            PHASE_PRIORS, [phase_rate(p, k, dl, alpha) for p in PHASE_PRIORS])
            for k in PHASE_K for dl in PHASE_DELAY}
        for alpha in (0.0, 1.0)}

    # ---- LHS paired ----
    lhs_rows = []
    for s in lhs_sets:
        i = int(s["set"])
        meta0 = {"set": i, "alpha": 0.0}
        meta0.update({name: float(s[name]) for name in param_names})
        a = {}
        for alpha in (0.0, 1.0):
            m = dict(meta0, alpha=alpha)
            a[alpha] = strikes_of("lhs", **m)
        d, dlo, dhi, b, c = paired_delta(a[0.0], a[1.0])
        row = {"set": i, "seed0": SEED_LHS + i * 1000, "n": N_LHS}
        row.update({name: float(s[name]) for name in param_names})
        for alpha, tag in ((0.0, "alpha0"), (1.0, "alpha1")):
            k_ = sum(a[alpha])
            lo, hi = wilson(k_, N_LHS)
            row[f"strikes_{tag}"] = k_
            row[f"strike_rate_{tag}"] = k_ / N_LHS
            row[f"wilson_lo_{tag}"] = lo
            row[f"wilson_hi_{tag}"] = hi
        row.update(paired_delta=d, paired_delta_lo=dlo, paired_delta_hi=dhi,
                   discordant_alpha1_only=b, discordant_alpha0_only=c)
        lhs_rows.append(row)
    write_csv(os.path.join(HERE, "lhs_sets_paired.csv"), lhs_rows)

    rank_rows = []
    for name in param_names:
        x = np.array([r[name] for r in lhs_rows])
        entry = {"param": name}
        for tag in ("alpha0", "alpha1"):
            y = np.array([r[f"strike_rate_{tag}"] for r in lhs_rows])
            rho, pval = stats.spearmanr(x, y)
            q1, q2 = np.quantile(x, [1/3, 2/3])
            entry[f"rho_{tag}"] = float(rho)
            entry[f"p_{tag}"] = float(pval)
            entry[f"tercile_delta_{tag}"] = float(
                y[x >= q2].mean() - y[x <= q1].mean())
        rank_rows.append(entry)
    rank_rows.sort(key=lambda r: -abs(r["rho_alpha1"]))
    for j, r in enumerate(rank_rows):
        r["rank_alpha1"] = j + 1
    by0 = sorted(rank_rows, key=lambda r: -abs(r["rho_alpha0"]))
    for j, r in enumerate(by0):
        r["rank_alpha0"] = j + 1
    write_csv(os.path.join(HERE, "sensitivity_rank.csv"), rank_rows,
              fields=["param", "rank_alpha0", "rho_alpha0", "p_alpha0",
                      "tercile_delta_alpha0", "rank_alpha1", "rho_alpha1",
                      "p_alpha1", "tercile_delta_alpha1"])
    # alpha x p_boom interaction within LHS
    pb = np.array([r["p_boom"] for r in lhs_rows])
    dl = np.array([r["paired_delta"] for r in lhs_rows])
    rho_pb, p_pb = stats.spearmanr(pb, dl)
    qs = np.quantile(pb, [0, .25, .5, .75, 1.0])
    quart = []
    for j in range(4):
        m = (pb >= qs[j]) & (pb <= qs[j+1] if j == 3 else pb < qs[j+1])
        quart.append({"p_boom_lo": float(qs[j]), "p_boom_hi": float(qs[j+1]),
                      "n_sets": int(m.sum()),
                      "mean_paired_delta": float(dl[m].mean()),
                      "mean_rate_alpha0": float(np.mean(
                          [r["strike_rate_alpha0"] for r in
                           np.array(lhs_rows, dtype=object)[m]])),
                      "mean_rate_alpha1": float(np.mean(
                          [r["strike_rate_alpha1"] for r in
                           np.array(lhs_rows, dtype=object)[m]]))})
    # pooled paired delta overall and by p_boom half (episode-level)
    def pooled_delta(rows_subset):
        b = sum(r["discordant_alpha1_only"] for r in rows_subset)
        c = sum(r["discordant_alpha0_only"] for r in rows_subset)
        n = sum(r["n"] for r in rows_subset)
        d = (b - c) / n
        se = math.sqrt(max(b + c - (b - c) ** 2 / n, 0)) / n
        return d, d - 1.959964 * se, d + 1.959964 * se
    med = float(np.median(pb))
    summary["lhs"] = {
        "mean_rate_alpha0": float(np.mean([r["strike_rate_alpha0"]
                                           for r in lhs_rows])),
        "mean_rate_alpha1": float(np.mean([r["strike_rate_alpha1"]
                                           for r in lhs_rows])),
        "pooled_paired_delta": pooled_delta(lhs_rows),
        "pooled_delta_pboom_below_median": pooled_delta(
            [r for r in lhs_rows if r["p_boom"] < med]),
        "pooled_delta_pboom_above_median": pooled_delta(
            [r for r in lhs_rows if r["p_boom"] >= med]),
        "p_boom_median": med,
        "spearman_delta_vs_pboom": [float(rho_pb), float(p_pb)],
        "pboom_quartiles": quart,
        "sets_delta_positive": int(sum(1 for r in lhs_rows
                                       if r["paired_delta"] > 0)),
        "sets_delta_zero": int(sum(1 for r in lhs_rows
                                   if r["paired_delta"] == 0)),
        "sets_delta_negative": int(sum(1 for r in lhs_rows
                                       if r["paired_delta"] < 0)),
    }
    # k means by alpha (depth shape, cf. Track 8 U-shape)
    summary["lhs_k_means"] = {
        tag: {str(k): float(np.mean([r[f"strike_rate_{tag}"]
                                     for r in lhs_rows if r["k"] == k]))
              for k in PHASE_K} for tag in ("alpha0", "alpha1")}

    # ---- factorial alpha x p_boom ----
    f_rows = []
    for p in (0.10, 0.25):
        for pbv in (0.0, 0.02, 0.05, 0.1, 0.2):
            a0 = strikes_of("factorial", p_hostile=p, p_boom=pbv, alpha=0.0)
            for alpha in (0.0, 0.5, 1.0, 2.0):
                a = strikes_of("factorial", p_hostile=p, p_boom=pbv,
                               alpha=alpha)
                d, dlo, dhi, b, c = paired_delta(a0, a)
                meta, seed0, rows = get("factorial", p_hostile=p,
                                        p_boom=pbv, alpha=alpha)
                r = cell_row(meta, seed0, rows)
                r.update(paired_delta_vs_alpha0=d, paired_delta_lo=dlo,
                         paired_delta_hi=dhi, discordant_alpha_only=b,
                         discordant_alpha0_only=c)
                f_rows.append(r)
    write_csv(os.path.join(HERE, "factorial_cells.csv"), f_rows)

    # ---- shipped null via helper ----
    from book_dark_forest import run_shipped_null
    s_rows = []
    for pi, p in enumerate(sorted(SHIPPED_PRIORS)):
        seed0 = SEED_SHIPPED + pi * 10000
        res = run_shipped_null(p_hostile=p, n=N_SHIPPED, seed0=seed0)
        k_ = round(res["any_strike"] * N_SHIPPED)
        lo, hi = wilson(k_, N_SHIPPED)
        s_rows.append({"p_hostile": p, "seed0": seed0, "n": N_SHIPPED,
                       "strikes": k_, "strike_rate": res["any_strike"],
                       "wilson_lo": lo, "wilson_hi": hi,
                       "mutual_survival_eventual":
                           res["mutual_survival_eventual"]})
        print(f"shipped p={p}: {res['any_strike']:.3f}", flush=True)
    write_csv(os.path.join(HERE, "shipped_null_cells.csv"), s_rows)
    sp = [r["p_hostile"] for r in s_rows]
    summary["shipped_p_star"] = p_star(sp, [r["strike_rate"] for r in s_rows])[0]

    # ---- config + summary ----
    from book_dark_forest import book_preset
    from dataclasses import asdict
    core_hash = hashlib.sha256(
        open(os.path.join(ROOT, "book_dark_forest.py"), "rb").read()).hexdigest()
    config = {
        "track": "10_headline_phase_sensitivity",
        "phase": "B track 1: headline/phase/sensitivity rerun after core revision",
        "core_sha256": core_hash,
        "benevolent_forced": True,
        "book_preset_alpha1": asdict(book_preset()),
        "book_preset_alpha0_note": "identical except boom_anticipation=0 "
                                   "(exactly pre-revision EU)",
        "headline": {"priors": HEADLINE_PRIORS, "n_per_cell_alpha": N_HEADLINE,
                     "seed0_block": SEED_HEADLINE,
                     "seed_rule": "710000 + prior_index*10000, same seeds "
                                  "alpha0/alpha1 (paired)"},
        "phase": {"priors": PHASE_PRIORS, "k": PHASE_K, "delay": PHASE_DELAY,
                  "n_per_cell_alpha": N_PHASE, "seed0_block": SEED_PHASE,
                  "seed_rule": "820000 + cell_index*1000 (prior,k,delay "
                               "nested), paired across alpha"},
        "lhs": {"design": "Track 8 exact 400 parameter sets reused from "
                          "runs/08_sensitivity/lhs_sets.csv (same ranges/"
                          "transforms; signal_lik_b=0.85, non-swept at book "
                          "preset); boom_anticipation added as paired "
                          "within-set factor 0 vs 1, interaction with "
                          "p_boom from per-set paired deltas",
                "n_per_set_alpha": N_LHS, "seed0_block": SEED_LHS,
                "seed_rule": "1000000 + set*1000, paired across alpha"},
        "factorial": {"priors": [0.10, 0.25],
                      "p_boom": [0.0, 0.02, 0.05, 0.1, 0.2],
                      "alpha": [0.0, 0.5, 1.0, 2.0],
                      "n_per_cell": N_FACT, "seed0_block": SEED_FACTORIAL,
                      "seed_rule": "1500000 + cell*1000, paired across alpha"},
        "shipped_null": {"priors": sorted(SHIPPED_PRIORS), "n": N_SHIPPED,
                         "seed0_block": SEED_SHIPPED,
                         "via": "run_shipped_null() helper (aggregate only)"},
        "ci": "Wilson 95% per cell; paired-delta normal approx on "
              "discordant pairs; headline p* paired-bootstrap 95% (2000 reps)",
        "p_star": "first crossing of strike rate 0.5, linear interpolation "
                  "in prior",
    }
    with open(os.path.join(HERE, "config.json"), "w") as f:
        json.dump(config, f, indent=2, default=str)
    with open(os.path.join(HERE, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
