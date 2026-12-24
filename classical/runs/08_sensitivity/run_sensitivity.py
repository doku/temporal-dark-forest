"""Track 8/8: sensitivity, robustness, null comparison (book-faithful model).

Writes only under runs/08_sensitivity/. Core model not modified.
All cells benevolent-forced (force_both_benevolent=True) so strike rate
isolates the suspicion chain, not malicious-type draws.
Seeds: disjoint blocks starting 1_800_000 (see config.json / REPORT.md).
Usage: python3 run_sensitivity.py [--report-only]
"""
from __future__ import annotations
import csv, json, math, sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                      # classical/
# Shipped model: repository root (parent of classical/) in the final tree;
# pre-publication sibling layouts as local-development fallbacks.
SHIPPED_DIR = next(
    (d for d in (ROOT.parent,
                 ROOT.parent / "tdf-work2" / "integrated",
                 ROOT.parent.parent / "tdf-work2" / "integrated")
     if (d / "classical_dark_forest.py").exists()),
    ROOT.parent)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SHIPPED_DIR))

# ---------------- design constants ----------------
LHS_N_SETS, LHS_N = 400, 100
TORNADO_N, CENTER_N = 300, 600
BLOCK_N, HORIZON_N, NULL_N = 300, 300, 400
LHS_RNG_SEED = 20261224

# param: (lo, hi, transform, book-preset centre value)
PARAMS = {
    "p_hostile":        (0.01, 0.5,  "uniform", 0.25),
    "silence_lr":       (1.0, 1.15,  "uniform", 1.05),
    "elim_loss":        (12, 5000,   "log",     200.0),
    "tau":              (0.01, 0.5,  "log",     0.1),
    "delay":            (0, 30,      "int",     8),
    "detection_hazard": (0.0, 0.2,   "uniform", 0.06),
    "retaliation_certainty": (0.0, 1.0, "uniform", 0.1),
    "leth_equal":       (0.4, 1.0,   "uniform", 0.95),
    "strike_cost":      (0.0, 20.0,  "uniform", 2.0),
    "signal_lik_h":     (0.05, 0.85, "uniform", 0.85),   # lik_b fixed 0.85
    "peace_payoff":     (1.0, 5.0,   "uniform", 2.5),
    "resource_gain":    (0.0, 1.0,   "uniform", 0.1),
    "p_boom":           (0.0, 0.1,   "uniform", 0.02),
    "k":                (0, 3,       "int",     2),
}
# seed blocks (disjoint; stride 1000 > max n per cell except convergence)
SEED_LHS, SEED_TORNADO, SEED_BLOCKS = 1_800_000, 2_400_000, 2_500_000
SEED_HORIZON, SEED_CONV, SEED_NULL = 2_600_000, 2_700_000, 2_800_000


def wilson(x, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


# ---------------- workers ----------------
def book_task(task):
    """task: (idx, preset, overrides, n, seed0) -> aggregate counts."""
    idx, preset, ov, n, seed0 = task
    from dataclasses import replace
    from book_dark_forest import book_preset, shipped_like_preset, run_episode
    cfg = (book_preset if preset == "book" else shipped_like_preset)(
        force_both_benevolent=True, **ov)
    rows, crashes = [], 0
    for i in range(n):
        try:
            rows.append(run_episode(replace(cfg, seed=seed0 + i)))
        except TypeError:
            # core bug (not modified here): sorted(inbox) compares payload
            # dicts when two same-sender/same-kind items share an arrival
            # round at horizon drain. Episode excluded, counted.
            crashes += 1
    m = max(1, len(rows))
    return idx, {
        "n": len(rows), "n_requested": n, "crashes": crashes, "strikes": sum(r["any_strike"] for r in rows),
        "eliminated": sum(r["eliminated_any"] for r in rows),
        "signal_frac": sum(r["signal_frac"] for r in rows) / m,
        "peace_frac": sum(r["peace_frac"] for r in rows) / m,
        "max_q": sum((r["max_q_a"] + r["max_q_b"]) / 2 for r in rows) / m,
    }


def shipped_task(task):
    idx, ov, n, seed0 = task
    from classical_dark_forest import CosmicConfig, run_cosmic_episode
    rows = [run_cosmic_episode(CosmicConfig(
        mode="fixed", force_both_benevolent=True, seed=seed0 + i, **ov))
        for i in range(n)]
    return idx, {
        "n": n, "n_requested": n, "crashes": 0,
        "strikes": sum(r["any_strike"] for r in rows),
        "eliminated": sum(r["eliminated_any"] for r in rows),
        "signal_frac": float("nan"), "peace_frac":
            sum(r["peace_frac"] for r in rows) / n,
        "max_q": float("nan"),
    }


def run_tasks(tasks, fn):
    out = {}
    with Pool(4) as pool:
        for j, (idx, r) in enumerate(pool.imap_unordered(fn, tasks, chunksize=2), 1):
            out[idx] = r
            if j % 50 == 0:
                print(f"  {j}/{len(tasks)} tasks", flush=True)
    return [out[i] for i in range(len(tasks))]


def ov_from_params(p):
    ov = dict(p)
    k = int(ov.pop("k"))
    ov.update(k_a=k, k_b=k, signal_lik_b=0.85)
    return ov


# ---------------- (a) LHS ----------------
def lhs_sets():
    import numpy as np
    rng = np.random.default_rng(LHS_RNG_SEED)
    names = list(PARAMS)
    # Latin hypercube: permuted strata + jitter, independent per dimension
    u = np.empty((LHS_N_SETS, len(names)))
    for j in range(len(names)):
        u[:, j] = (rng.permutation(LHS_N_SETS) + rng.random(LHS_N_SETS)) / LHS_N_SETS
    sets = []
    for i in range(LHS_N_SETS):
        p = {}
        for j, name in enumerate(names):
            lo, hi, tr, _ = PARAMS[name]
            x = u[i, j]
            if tr == "log":
                v = math.exp(math.log(lo) + x * (math.log(hi) - math.log(lo)))
            elif tr == "int":
                v = lo + min(hi - lo, int(x * (hi - lo + 1)))
            else:
                v = lo + x * (hi - lo)
            p[name] = v
        sets.append(p)
    return sets


def do_lhs():
    sets = lhs_sets()
    tasks = [(i, "book", ov_from_params(p), LHS_N, SEED_LHS + i * 1000)
             for i, p in enumerate(sets)]
    res = run_tasks(tasks, book_task)
    rows = []
    for i, (p, r) in enumerate(zip(sets, res)):
        rate, lo, hi = wilson(r["strikes"], r["n"])
        rows.append({"set": i, "seed0": SEED_LHS + i * 1000, **p,
                     "n": r["n"], "crashes": r["crashes"], "strikes": r["strikes"], "strike_rate": rate,
                     "wilson_lo": lo, "wilson_hi": hi,
                     "eliminated_rate": r["eliminated"] / r["n"],
                     "signal_frac": r["signal_frac"], "peace_frac": r["peace_frac"],
                     "max_q": r["max_q"]})
    write_csv("lhs_sets.csv", rows)
    return rows


def sensitivity_rank(lhs_rows):
    import numpy as np
    from scipy import stats
    y = np.array([r["strike_rate"] for r in lhs_rows])
    out = []
    for name, (lo, hi, tr, centre) in PARAMS.items():
        x = np.array([float(r[name]) for r in lhs_rows])
        rho, pval = stats.spearmanr(x, y)
        # low/high tercile strike-rate contrast (effect size in rate units)
        q1, q2 = np.quantile(x, [1/3, 2/3])
        low = y[x <= q1].mean(); high = y[x >= q2].mean()
        out.append({"param": name, "range": f"[{lo}, {hi}]", "transform": tr,
                    "book_centre": centre, "spearman_rho": rho, "p_value": pval,
                    "tercile_low_rate": low, "tercile_high_rate": high,
                    "tercile_diff_high_minus_low": high - low})
    out.sort(key=lambda r: -abs(r["spearman_rho"]))
    for i, r in enumerate(out, 1):
        r2 = {"rank": i}; r2.update(r); out[i-1] = r2
    write_csv("sensitivity_rank.csv", out)
    return out


def do_tornado():
    tasks, meta = [], []
    tasks.append((0, "book", {}, CENTER_N, SEED_TORNADO))
    meta.append({"param": "(book preset centre)", "level": "centre", "value": ""})
    idx = 1
    for name, (lo, hi, tr, centre) in PARAMS.items():
        for level, val in (("low", lo), ("high", hi)):
            p = {n: PARAMS[n][3] for n in PARAMS}
            p[name] = val
            tasks.append((idx, "book", ov_from_params(p), TORNADO_N,
                          SEED_TORNADO + idx * 1000))
            meta.append({"param": name, "level": level, "value": val})
            idx += 1
    res = run_tasks(tasks, book_task)
    rows = []
    for m, r in zip(meta, res):
        rate, lo, hi = wilson(r["strikes"], r["n"])
        rows.append({**m, "n": r["n"], "crashes": r["crashes"], "strikes": r["strikes"],
                     "strike_rate": rate, "wilson_lo": lo, "wilson_hi": hi})
    # span per param
    spans = {}
    for name in PARAMS:
        lr = next(r["strike_rate"] for r in rows if r["param"] == name and r["level"] == "low")
        hr = next(r["strike_rate"] for r in rows if r["param"] == name and r["level"] == "high")
        spans[name] = abs(hr - lr)
    for r in rows:
        r["span_abs_high_minus_low"] = spans.get(r["param"], "")
    write_csv("tornado.csv", rows)
    return rows


# ---------------- (b) robustness ----------------
def do_seed_blocks():
    cells = [("book", "book", {}),
             ("shipped_like", "shipped_like", {}),
             ("book_p_hostile_0.05", "book", {"p_hostile": 0.05}),
             ("book_silence_lr_1.0", "book", {"silence_lr": 1.0})]
    tasks, meta = [], []
    idx = 0
    for cname, preset, ov in cells:
        for b in range(5):
            tasks.append((idx, preset, ov, BLOCK_N, SEED_BLOCKS + idx * 1000))
            meta.append({"cell": cname, "block": b, "seed0": SEED_BLOCKS + idx * 1000})
            idx += 1
    res = run_tasks(tasks, book_task)
    rows = []
    for m, r in zip(meta, res):
        rate, lo, hi = wilson(r["strikes"], r["n"])
        rows.append({**m, "n": r["n"], "crashes": r["crashes"], "strikes": r["strikes"],
                     "strike_rate": rate, "wilson_lo": lo, "wilson_hi": hi})
    write_csv("robustness_seedblocks.csv", rows)
    return rows


def do_horizon():
    tasks, meta, idx = [], [], 0
    for preset in ("book", "shipped_like"):
        for h in (30, 60, 120, 300):
            tasks.append((idx, preset, {"horizon": h}, HORIZON_N,
                          SEED_HORIZON + idx * 1000))
            meta.append({"preset": preset, "horizon": h})
            idx += 1
    res = run_tasks(tasks, book_task)
    rows = []
    for m, r in zip(meta, res):
        rate, lo, hi = wilson(r["strikes"], r["n"])
        rows.append({**m, "n": r["n"], "crashes": r["crashes"], "strikes": r["strikes"],
                     "strike_rate": rate, "wilson_lo": lo, "wilson_hi": hi,
                     "eliminated_rate": r["eliminated"] / r["n"]})
    write_csv("horizon.csv", rows)
    return rows


def do_convergence():
    # nested prefixes of one 3200-episode book-preset run
    from dataclasses import replace
    from book_dark_forest import book_preset, run_episode
    cfg = book_preset(force_both_benevolent=True)
    strikes = []
    for i in range(1600):
        try:
            strikes.append(run_episode(replace(cfg, seed=SEED_CONV + i))["any_strike"])
        except TypeError:
            strikes.append(None)  # core sorted(inbox) bug; excluded below
    rows = []
    for n in (50, 100, 200, 400, 800, 1600):
        pref = [v for v in strikes[:n] if v is not None]
        x = sum(pref); rate, lo, hi = wilson(x, len(pref))
        rows.append({"n_requested": n, "n": len(pref),
                     "crashes": n - len(pref), "strikes": x, "strike_rate": rate,
                     "wilson_lo": lo, "wilson_hi": hi, "wilson_width": hi - lo})
    write_csv("n_convergence.csv", rows)
    return rows


# ---------------- (c) null comparison ----------------
def do_null():
    ps, delays = (0.05, 0.1, 0.25, 0.4, 0.5), (0, 8, 20)
    book_tasks, ship_tasks, meta = [], [], []
    idx = 0
    for p in ps:
        for d in delays:
            seed0 = SEED_NULL + idx * 1000
            meta.append({"p_hostile": p, "delay": d, "k": 2, "seed0": seed0})
            book_tasks.append((2 * idx, "book",
                               {"p_hostile": p, "delay": d, "k_a": 2, "k_b": 2},
                               NULL_N, seed0))
            book_tasks.append((2 * idx + 1, "shipped_like",
                               {"p_hostile": p, "delay": d, "k_a": 2, "k_b": 2},
                               NULL_N, seed0))
            ship_tasks.append((idx, {"p_hostile": p, "delay": d, "k_a": 2, "k_b": 2},
                               NULL_N, seed0))
            idx += 1
    bres = run_tasks(book_tasks, book_task)
    sres = run_tasks(ship_tasks, shipped_task)
    rows = []
    for i, m in enumerate(meta):
        row = dict(m)
        for label, r in (("shipped_fixed", sres[i]),
                         ("shipped_like", bres[2 * i + 1]),
                         ("book", bres[2 * i])):
            rate, lo, hi = wilson(r["strikes"], r["n"])
            row[f"{label}_n"] = r["n"]; row[f"{label}_crashes"] = r["crashes"]; row[f"{label}_strikes"] = r["strikes"]
            row[f"{label}_rate"] = rate
            row[f"{label}_wilson_lo"] = lo; row[f"{label}_wilson_hi"] = hi
        row["abs_shippedlike_minus_shipped"] = abs(row["shipped_like_rate"] - row["shipped_fixed_rate"])
        row["book_minus_shipped"] = row["book_rate"] - row["shipped_fixed_rate"]
        row["book_minus_shippedlike"] = row["book_rate"] - row["shipped_like_rate"]
        rows.append(row)
    write_csv("null_comparison.csv", rows)
    return rows


# ---------------- io / report ----------------
def write_csv(name, rows):
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print("wrote", name, len(rows))


def read_csv(name):
    with open(HERE / name) as f:
        return list(csv.DictReader(f))


def f3(x):
    return f"{float(x):.3f}"


def ci(r, prefix=""):
    return f"{f3(r[prefix+'strike_rate'])} [{f3(r[prefix+'wilson_lo'])}, {f3(r[prefix+'wilson_hi'])}]"


def write_report():
    lhs = read_csv("lhs_sets.csv"); rank = read_csv("sensitivity_rank.csv")
    torn = read_csv("tornado.csv"); blocks = read_csv("robustness_seedblocks.csv")
    hor = read_csv("horizon.csv"); conv = read_csv("n_convergence.csv")
    null = read_csv("null_comparison.csv")
    import statistics as st
    rates = [float(r["strike_rate"]) for r in lhs]
    centre = torn[0]
    spans = sorted({r["param"]: float(r["span_abs_high_minus_low"])
                    for r in torn if r["param"] in PARAMS}.items(),
                   key=lambda kv: -kv[1])
    L = []
    A = L.append
    A("# Track 8/8 — Sensitivity, robustness & null comparison")
    A("")
    A("Book-faithful model (`book_dark_forest.py`, unmodified), benevolent-forced "
      "in every cell (strike rate = suspicion-chain preemption, not malicious draws). "
      "Wilson 95% CIs throughout. Seeds disjoint from 1,800,000 (blocks in config.json).")
    tot_crashes = (sum(int(r.get("crashes") or 0) for r in lhs + torn + blocks + hor)
                   + int(conv[-1].get("crashes") or 0)
                   + sum(int(r.get(f"{m}_crashes") or 0) for r in null
                         for m in ("shipped_fixed", "shipped_like", "book")))
    A("")
    A(f"Core-bug note (core not modified): {tot_crashes} book-model episodes "
      "crashed in `run_episode` horizon drain (`sorted(inbox)` compares payload "
      "dicts when two same-sender/same-kind items share an arrival round). "
      "Crashed episodes are excluded and counted per cell (`crashes` columns); "
      "rates/CIs use completed n.")
    A("")
    A("## (a) Global sensitivity — Latin hypercube")
    A("")
    A(f"{LHS_N_SETS} parameter sets (LHS, RNG seed {LHS_RNG_SEED}; uniform except "
      f"elim_loss/tau log-uniform, delay/k integer), n={LHS_N} episodes/set, "
      "non-swept parameters at book-preset values, signal_lik_b=0.85 fixed. "
      f"Strike rate across sets: mean {st.mean(rates):.3f}, median {st.median(rates):.3f}, "
      f"IQR [{sorted(rates)[len(rates)//4]:.3f}, {sorted(rates)[3*len(rates)//4]:.3f}], "
      f"fraction of sets with rate 0: {sum(r==0 for r in rates)/len(rates):.3f}, "
      f"with rate >0.5: {sum(r>0.5 for r in rates)/len(rates):.3f}.")
    A("")
    A("| rank | parameter | range | Spearman ρ | p | low-tercile rate | high-tercile rate | Δ (high−low) |")
    A("|---|---|---|---|---|---|---|---|")
    for r in rank:
        A(f"| {r['rank']} | {r['param']} | {r['range']} | {float(r['spearman_rho']):+.3f} | "
          f"{float(r['p_value']):.2g} | {f3(r['tercile_low_rate'])} | {f3(r['tercile_high_rate'])} | "
          f"{float(r['tercile_diff_high_minus_low']):+.3f} |")
    A("")
    A("LHS dimensions are independent by construction, so ρ is an unconfounded "
      "marginal association (monotone effect only; non-monotone effects are "
      "understated — see tornado). Per-set rate noise at n=100 (SE ≤0.050) "
      "attenuates ρ somewhat but does not reorder strong effects.")
    A("")
    A(f"### One-at-a-time tornado from book preset (range endpoints, n={TORNADO_N}/level)")
    A("")
    A(f"Book-preset centre strike rate: {ci(centre)} (n={centre['n']}).")
    A("")
    A("| parameter | low value → rate [95% CI] | high value → rate [95% CI] | span |")
    A("|---|---|---|---|")
    for name, span in spans:
        lr = next(r for r in torn if r["param"] == name and r["level"] == "low")
        hr = next(r for r in torn if r["param"] == name and r["level"] == "high")
        A(f"| {name} | {lr['value']} → {ci(lr)} | {hr['value']} → {ci(hr)} | {span:.3f} |")
    A("")
    A("Tornado spans use full range endpoints, so they overstate plausible-range "
      "importance for parameters whose book value sits near one end "
      "(e.g. signal_lik_h=0.85 is the cheap-talk endpoint; leth_equal=0.95 near max). "
      "Read together with LHS ρ, which weights the whole range evenly.")
    A("")
    A("### Shape check (LHS quintile mean strike rates; k by value)")
    A("")
    A("Spearman misses non-monotone effects; quintiles (80 sets each) expose them:")
    A("")
    A("| parameter | Q1 | Q2 | Q3 | Q4 | Q5 |")
    A("|---|---|---|---|---|---|")
    for p in ("elim_loss", "p_boom", "delay", "detection_hazard",
              "silence_lr", "signal_lik_h", "tau", "peace_payoff"):
        srt = sorted(lhs, key=lambda r: float(r[p]))
        qs = [sum(float(r["strike_rate"]) for r in srt[i*80:(i+1)*80]) / 80
              for i in range(5)]
        A(f"| {p} | " + " | ".join(f"{q:.3f}" for q in qs) + " |")
    kvals = []
    for k in range(4):
        v = [float(r["strike_rate"]) for r in lhs if int(float(r["k"])) == k]
        kvals.append(f"k={k}: {sum(v)/len(v):.3f} ({len(v)} sets)")
    A("")
    A("Mean strike rate by reasoning depth: " + "; ".join(kvals) + ".")
    A("")
    A("## (b) Robustness")
    A("")
    A(f"### Seed-block stability (5 disjoint blocks × n={BLOCK_N} per headline cell)")
    A("")
    A("| cell | block rates | pooled rate [95% CI] | range | SD across blocks | binomial SD expected |")
    A("|---|---|---|---|---|---|")
    for cell in dict.fromkeys(r["cell"] for r in blocks):
        rs = [r for r in blocks if r["cell"] == cell]
        vals = [float(r["strike_rate"]) for r in rs]
        x = sum(int(r["strikes"]) for r in rs); n = sum(int(r["n"]) for r in rs)
        p, lo, hi = wilson(x, n)
        A(f"| {cell} | {', '.join(f'{v:.3f}' for v in vals)} | {p:.3f} [{lo:.3f}, {hi:.3f}] | "
          f"{max(vals)-min(vals):.3f} | {st.stdev(vals):.3f} | {math.sqrt(p*(1-p)/BLOCK_N):.3f} |")
    A("")
    A(f"### Horizon (n={HORIZON_N}/cell)")
    A("")
    A("| preset | " + " | ".join(f"T={h}" for h in (30, 60, 120, 300)) + " |")
    A("|---|" + "---|" * 4)
    for preset in ("book", "shipped_like"):
        cells = [next(r for r in hor if r["preset"] == preset and int(r["horizon"]) == h)
                 for h in (30, 60, 120, 300)]
        A(f"| {preset} | " + " | ".join(ci(r) for r in cells) + " |")
    A("")
    A("Note horizon also enters the annuity A in EU (stationary approximation), "
      "so this is not a pure censoring check: longer T raises stream value W "
      "relative to elim_loss.")
    A("")
    A("### n convergence (book preset, nested prefixes of one 1,600-episode run)")
    A("")
    A("| n | strike rate [95% CI] | Wilson width |")
    A("|---|---|---|")
    for r in conv:
        A(f"| {r['n']} | {ci(r)} | {float(r['wilson_width']):.3f} |")
    A("")
    A("Prefixes are nested, not independent replicates; the point is CI width "
      "scaling (~1/√n) and estimate drift, cross-checked by the seed blocks above.")
    A("")
    A(f"## (c) Null comparison — shipped fixed vs shipped-like vs book (k=2, n={NULL_N}/cell)")
    A("")
    A("| p_hostile | delay | shipped fixed [95% CI] | shipped-like [95% CI] | book [95% CI] | book − shipped |")
    A("|---|---|---|---|---|---|")
    for r in null:
        def c(lbl):
            return (f"{f3(r[lbl+'_rate'])} [{f3(r[lbl+'_wilson_lo'])}, {f3(r[lbl+'_wilson_hi'])}]")
        A(f"| {r['p_hostile']} | {r['delay']} | {c('shipped_fixed')} | {c('shipped_like')} | "
          f"{c('book')} | {float(r['book_minus_shipped']):+.3f} |")
    A("")
    mad = st.mean(float(r["abs_shippedlike_minus_shipped"]) for r in null)
    mx = max(float(r["abs_shippedlike_minus_shipped"]) for r in null)
    bmd = [float(r["book_minus_shipped"]) for r in null]
    A(f"Shipped-like vs shipped fixed: mean |Δ| = {mad:.3f}, max |Δ| = {mx:.3f} "
      f"over 15 cells. Book − shipped: mean {st.mean(bmd):+.3f}, "
      f"range [{min(bmd):+.3f}, {max(bmd):+.3f}]. Same seed0 per cell across the "
      "three models (seed streams are not paired episode-by-episode — RNG "
      "consumption differs by model — so treat as independent samples).")
    A("")
    A("## Verdicts")
    A("")
    A(VERDICTS)
    A("")
    A("## Files")
    A("")
    A("- `run_sensitivity.py` — this study (rerun regenerates CSVs + report; "
      "`--report-only` rebuilds report from CSVs)")
    A("- `lhs_sets.csv`, `sensitivity_rank.csv`, `tornado.csv`, "
      "`robustness_seedblocks.csv`, `horizon.csv`, `n_convergence.csv`, "
      "`null_comparison.csv`, `config.json`")
    (HERE / "REPORT.md").write_text("\n".join(L) + "\n")
    print("wrote REPORT.md")


VERDICTS = """1. **Payoff geometry and choice noise move the chain; the signature
   book mechanisms barely do (over these ranges).** LHS ranking:
   tau ρ=+0.476, peace_payoff −0.425, resource_gain +0.306,
   p_hostile +0.253, strike_cost −0.183 (all p≤2e-4); elim_loss,
   p_boom, leth_equal, retaliation_certainty weak (ρ≈0.10–0.14).
   Silence-as-evidence (silence_lr ρ=+0.010), signal credibility
   (signal_lik_h ρ=+0.027), detection_hazard (−0.011), delay (+0.069)
   and reasoning depth k (−0.033) are marginal-null globally, and
   their tornado spans at the book centre are also small
   (silence 0.077, signal_lik_h 0.073, delay 0.054, detection 0.093,
   k 0.000 — k=0 and k=3 both 227/300 strikes). Caveat: the book
   centre already strikes at 0.81, so ceiling compression shrinks
   upward OAT effects; the global LHS nulls are the stronger evidence.
2. **Depth does not compound monotonically.** LHS mean strike rate by
   k is U-shaped (k=0: 0.497, k=1: 0.399, k=2: 0.382, k=3: 0.455):
   level-0 agents already preempt on the prior alone, shallow
   recursion initially brakes, deeper recursion re-accelerates.
   Any "chain compounds with k" claim needs this qualifier.
3. **Several effects are non-monotone, so Spearman understates them.**
   elim_loss is an inverted U (tornado: L=12 → 0.050, centre L=200 →
   0.808, L=5000 → 0.610; LHS quintiles peak in Q4): existential
   stakes also deter one's own strike via flight/retaliation risk.
   Delay dips in the middle (0 → 1.000, 8 → 0.808, 30 → 0.946;
   same dip at delay=8 in the null table). p_boom is positive in LHS
   (ρ=+0.133) yet its tornado endpoints fall (0 → 0.913, 0.1 → 0.660)
   — interaction-driven, sign depends on where you stand.
   detection_hazard quintiles peak in Q2 then decline (more
   detection = more strike opportunities but also more exposure fear).
4. **Tau is a first-order driver, not a smoothing detail.** Strike
   rate rises monotonically across tau quintiles (0.240 → 0.747);
   tornado tau=0.01 → 0.283 vs tau=0.5 → 1.000. Conclusions drawn at
   tau=0.1 do not transfer to near-deterministic agents.
5. **Robustness: seed-stable within binomial noise, horizon-sensitive.**
   Book-preset block rates span 0.723–0.780 (pooled 0.753, n=1500);
   other headline cells are near-degenerate (shipped-like 0/1500,
   book p_hostile=0.05 pooled 0.003, book silence_lr=1 pooled 0.729 —
   silence off costs only ~0.02 vs book pooled, confirming verdict 1).
   Independent book-preset estimates (tornado centre 0.808 [n=600],
   convergence 0.773 [n=1600], horizon T=60 0.790 [n=300]) sit
   0.75–0.81: quote the headline as ≈0.75–0.81, not a point.
   Horizon is not a pure censoring knob: book strike rate is
   0.780/0.790/0.717/1.000 at T=30/60/120/300 (T=300 saturates;
   shipped-like stays 0 at all T). n-convergence: Wilson width
   0.210 (n=50) → 0.041 (n=1600), estimate drifting 0.820 → 0.773
   within CIs — n≥400/cell is adequate for ±0.04 claims.
6. **Null comparison: shipped-like approximates shipped only below
   the shipped threshold.** Identical 0.000 rates in all 12 cells
   with p_hostile≤0.4, but at p_hostile=0.5 shipped fixed strikes
   0.550–0.850 while shipped-like stays 0.000 (mean |Δ|=0.135,
   max 0.850, entirely from that row). The shipped-like preset's
   strike threshold lies above p=0.5 where the shipped model's lies
   between 0.4 and 0.5 — do not use shipped-like as a shipped proxy
   near/above threshold. (Code note: shipped_like_preset sets
   unverified_peace_bonus=50, not the 2.5 MODEL.md mentions; that
   large bonus plausibly suppresses its threshold crossing.)
7. **Book-vs-null divergence is large but not mainly
   chain-of-suspicion.** Book − shipped averages +0.616 (range
   +0.003 at p=0.05/delay=8 to +1.000); book strikes 0.955 even at
   p_hostile=0.05 with delay=0. But per verdict 1, the preset gap is
   carried mostly by generic parameters that differ between presets
   (elim_loss 200 vs 12, tau 0.1 vs 0.01, lethality, retaliation
   certainty, unverified-peace bonus, peace/resource payoffs), while
   silence_lr, cheap-talk signals and k — the book-specific
   mechanisms — contribute little marginal movement. Attributing the
   book preset's strike rate to the suspicion chain specifically is
   not supported by this sensitivity analysis; it is primarily a
   stakes/payoff/noise effect in this parameterisation."""


def main():
    cfg = {
        "track": "08_sensitivity", "benevolent_forced": True,
        "lhs": {"n_sets": LHS_N_SETS, "n_per_set": LHS_N, "rng_seed": LHS_RNG_SEED,
                "seed0_block": SEED_LHS, "stride": 1000,
                "params": {k: {"range": [v[0], v[1]], "transform": v[2],
                               "book_centre": v[3]} for k, v in PARAMS.items()},
                "fixed": {"signal_lik_b": 0.85, "non_swept": "book_preset values"}},
        "tornado": {"n_per_level": TORNADO_N, "centre_n": CENTER_N,
                    "seed0_block": SEED_TORNADO, "levels": "range endpoints"},
        "seed_blocks": {"blocks": 5, "n_per_block": BLOCK_N, "seed0_block": SEED_BLOCKS,
                        "cells": ["book", "shipped_like", "book p_hostile=0.05",
                                  "book silence_lr=1.0"]},
        "horizon": {"values": [30, 60, 120, 300], "n": HORIZON_N,
                    "seed0_block": SEED_HORIZON, "presets": ["book", "shipped_like"]},
        "n_convergence": {"ns": [50, 100, 200, 400, 800, 1600],
                          "seed0": SEED_CONV, "preset": "book", "nested_prefixes": True},
        "null_comparison": {"p_hostile": [0.05, 0.1, 0.25, 0.4, 0.5],
                            "delay": [0, 8, 20], "k": 2, "n": NULL_N,
                            "seed0_block": SEED_NULL,
                            "models": ["shipped fixed (classical_dark_forest.py "
                                       "at repository root, mode='fixed')",
                                       "shipped_like_preset()", "book_preset()"]},
        "ci": "Wilson 95%",
    }
    (HERE / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    if "--report-only" not in sys.argv:
        if (HERE / "lhs_sets.csv").exists():
            print("lhs_sets.csv exists, reusing", flush=True)
            lhs = [{k: (float(v) if k not in ("set", "seed0", "n", "strikes", "crashes") else int(float(v)))
                    for k, v in r.items()} for r in read_csv("lhs_sets.csv")]
        else:
            lhs = do_lhs()
        sensitivity_rank(lhs)
        for fn, name in ((do_tornado, "tornado.csv"),
                         (do_seed_blocks, "robustness_seedblocks.csv"),
                         (do_horizon, "horizon.csv"),
                         (do_convergence, "n_convergence.csv"),
                         (do_null, "null_comparison.csv")):
            if (HERE / name).exists():
                print(name, "exists, reusing", flush=True)
            else:
                fn()
    write_report()


if __name__ == "__main__":
    main()
