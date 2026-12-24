"""Queued robustness suite for Temporal Dark Forest paper.

Runs sequentially with clear progress logs:
  Job 1: Statistical audit (Holm-Bonferroni, bootstrap 95% CIs, IQR, role symmetry)
  Job 2: Parameter sensitivity sweep (H, discount, c_switch, hazard, tremble)
  Job 3: Smooth continuous-cost robustness check (jittered costs across R = 1.2..2.2)
  Job 4: Publication-grade matplotlib figures (vector PDF + 300 DPI PNG)

Belief context (v4): ``belief_context="fixed"`` (default) conditions each
Bayesian update on ``hist_self[send_round-1-delay]`` (see
``exp1_simulator.belief_context_action``); ``"legacy"`` reproduces the
original ``hist_self[send_round-1]`` context behind the archived
``runs/robustness_suite/`` results (correct only at d=0).

Naming: Job 3's cost jitter is *execution*-cost noise, ``sigma_exec``
(agents plan with nominal costs; realized costs are jittered). It is a
different manipulation from the solidification suite's *planning*-cost
noise, ``sigma_plan`` (agents plan with jittered perceived costs;
execution is nominal). The two sigmas must not be conflated.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim
import fixed_pie_stag_hunt as fp

# v4 default output (fixed beliefs, fresh seeds). Legacy archive:
# runs/robustness_suite/. Job 1 still audits the archived legacy phase
# sweep; the fresh fixed-belief Job 1 is in run_v4_t5.py.
OUT_DIR = Path("runs/v4_robustness")
FIG_DIR = OUT_DIR / "figures"


# ---------------------------------------------------------------------------
# Helpers: stats
# ---------------------------------------------------------------------------
def bootstrap_ci(values: Sequence[float], n_boot: int = 2000, seed: int = 12345) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += values[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    lo = means[int(0.025 * (n_boot - 1))]
    hi = means[int(0.975 * (n_boot - 1))]
    return lo, hi


def quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def holm_bonferroni(p_vals: Sequence[float]) -> List[float]:
    m = len(p_vals)
    order = sorted(range(m), key=lambda i: p_vals[i])
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p_vals[idx])
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj


def paired_p_val(diffs: Sequence[float]) -> Tuple[float, float, float, float]:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n) if n > 0 else 0.0
    if se <= 1e-12:
        return mean, mean, mean, (1.0 if abs(mean) <= 1e-12 else 0.0)
    t_stat = mean / se
    p_val = math.erfc(abs(t_stat) / math.sqrt(2.0))
    return mean, mean - 1.972 * se, mean + 1.972 * se, p_val


# ---------------------------------------------------------------------------
# Parameterized fixed-pie episode runner for Job 2 (sensitivity sweep)
# ---------------------------------------------------------------------------
def run_pie_param_episode(
    pie: float,
    mode: str,
    ratio: int,
    delay: int,
    fast_role: str,
    init_a: str,
    init_b: str,
    seed: int,
    lookahead: int = 12,
    discount: float = 0.95,
    switching_cost: float = 0.35,
    hazard: float = 0.08,
    tremble: float = 0.02,
    horizon: int = 240,
    sigma_exec: float = 0.0,
    belief_context: str = "fixed",  # "fixed" (default) or "legacy"
    cost_jitter: Optional[float] = None,  # deprecated alias for sigma_exec
) -> Dict[str, object]:
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag early
    if cost_jitter is not None:
        if sigma_exec != 0.0 and sigma_exec != cost_jitter:
            raise ValueError("pass only one of sigma_exec / cost_jitter")
        sigma_exec = cost_jitter
    n_pol = len(sim.POLICIES)
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)
    jitter_rng = random.Random(seed * 1009 + 97)

    pol_a = sim.NAMED_POLICIES[init_a]
    pol_b = sim.NAMED_POLICIES[init_b]
    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol
    inbox_a: Dict[int, List[sim.Message]] = {}
    inbox_b: Dict[int, List[sim.Message]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    mutual_c = mutual_d = squeeze = 0
    payoff_a = payoff_b = 0.0

    for t in range(horizon):
        del_a = inbox_a.pop(t, [])
        del_b = inbox_b.pop(t, [])
        post_a = sim.apply_hazard(post_a, hazard)
        post_b = sim.apply_hazard(post_b, hazard)

        for msg in del_a:
            obs_b = hist_b[msg.send_round]
            ctx_a = sim.belief_context_action(hist_a, msg.send_round, delay, belief_context)
            post_a = sim.bayesian_update(post_a, obs_b, ctx_a, tremble)
            last_obs_b_for_a = obs_b
        for msg in del_b:
            obs_a = hist_a[msg.send_round]
            ctx_b = sim.belief_context_action(hist_b, msg.send_round, delay, belief_context)
            post_b = sim.bayesian_update(post_b, obs_a, ctx_b, tremble)
            last_obs_a_for_b = obs_a

        bud_a = sim.scheduled_budget(mode, fast_role == "A", ratio, t, "even", n_pol)
        bud_b = sim.scheduled_budget(mode, fast_role == "B", ratio, t, "even", n_pol)

        def pick(cur_idx: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random) -> int:
            best_idx = cur_idx
            best_val = fp.eval_pie_policy(
                cur_idx, cur_idx, post, ml, ol, pie,
                lookahead=lookahead, discount=discount, tremble=tremble, switching_cost=switching_cost,
            )
            for ci in srng.sample(range(n_pol), bud):
                v = fp.eval_pie_policy(
                    ci, cur_idx, post, ml, ol, pie,
                    lookahead=lookahead, discount=discount, tremble=tremble, switching_cost=switching_cost,
                )
                if v > best_val + 1e-6:
                    best_val = v
                    best_idx = ci
            return best_idx

        pol_a = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a)
        pol_b = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b)

        act_a = sim.POLICIES[pol_a].choose_action(last_obs_b_for_a, tremble, act_rng_a)
        act_b = sim.POLICIES[pol_b].choose_action(last_obs_a_for_b, tremble, act_rng_b)
        hist_a.append(act_a)
        hist_b.append(act_b)

        if sigma_exec > 0.0:
            base_ca = fp.COST_C if act_a == sim.COOP else fp.COST_D
            base_cb = fp.COST_C if act_b == sim.COOP else fp.COST_D
            ca = max(0.05, base_ca + jitter_rng.gauss(0.0, sigma_exec))
            cb = max(0.05, base_cb + jitter_rng.gauss(0.0, sigma_exec))
            a_first = order_rng.random() < 0.5
            rem = pie
            ok_a = ok_b = False
            if a_first:
                if ca <= rem + 1e-9:
                    ok_a = True
                    rem -= ca
                if cb <= rem + 1e-9:
                    ok_b = True
            else:
                if cb <= rem + 1e-9:
                    ok_b = True
                    rem -= cb
                if ca <= rem + 1e-9:
                    ok_a = True
            if act_a == sim.COOP and act_b == sim.COOP:
                ba, bb = 4.0, 4.0
            elif act_a == sim.COOP and act_b == sim.DEFECT:
                ba, bb = 0.0, 3.0
            elif act_a == sim.DEFECT and act_b == sim.COOP:
                ba, bb = 3.0, 0.0
            else:
                ba, bb = 2.0, 2.0
            pa = ba if ok_a else 0.0
            pb = bb if ok_b else 0.0
            sq = 1 if (not ok_a or not ok_b) else 0
        else:
            pa, pb, sqa, sqb, _ = fp.resolve_fixed_pie_round(act_a, act_b, pie, order_rng)
            sq = 1 if (sqa or sqb) else 0

        payoff_a += pa
        payoff_b += pb
        squeeze += sq
        if act_a == sim.COOP and act_b == sim.COOP:
            mutual_c += 1
        elif act_a == sim.DEFECT and act_b == sim.DEFECT:
            mutual_d += 1

        arr = t + 1 + delay
        inbox_b.setdefault(arr, []).append(sim.Message("A", t, arr, pol_a, act_a))
        inbox_a.setdefault(arr, []).append(sim.Message("B", t, arr, pol_b, act_b))

    h = float(horizon)
    return {
        "mutual_coop_rate": mutual_c / h,
        "mutual_defect_rate": mutual_d / h,
        "squeeze_rate": squeeze / h,
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
    }


# ---------------------------------------------------------------------------
# Job 1: Statistical Audit of Existing 6,000-Episode Phase Sweep
# ---------------------------------------------------------------------------
def job1_statistical_audit() -> Dict[str, object]:
    print("[Job 1/4] Running statistical audit (Holm-Bonferroni, bootstrap CIs, IQR, role symmetry)...")
    ep_path = Path("runs/balanced_pie_phase_sweep/episodes.csv")
    with ep_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    idx = {
        (float(r["pie_R"]), r["mode"], int(r["delay"]), r["init_pair"], r["fast_role"], int(r["seed"])): r
        for r in rows
    }

    # Test the 6 unique structural cells: R in {1.4, 1.6} x delay in {0, 2, 8}
    targets = [(1.4, 0), (1.4, 2), (1.4, 8), (1.6, 0), (1.6, 2), (1.6, 8)]
    audit_rows = []
    raw_ps = []
    for r_val, d in targets:
        diffs = []
        diffs_a = []
        diffs_b = []
        for ia, ib in fp.INIT_PAIRS:
            pair = f"{ia}_{ib}"
            for role in ("A", "B"):
                for seed in range(25):
                    ea = idx[(r_val, "async", d, pair, role, seed)]
                    es = idx[(r_val, "sync", d, pair, role, seed)]
                    diff = float(ea["mutual_coop_rate"]) - float(es["mutual_coop_rate"])
                    diffs.append(diff)
                    if role == "A":
                        diffs_a.append(diff)
                    else:
                        diffs_b.append(diff)
        mean, lo_p, hi_p, p_val = paired_p_val(diffs)
        lo_b, hi_b = bootstrap_ci(diffs, n_boot=2000)
        sd = sorted(diffs)
        raw_ps.append(p_val)
        audit_rows.append({
            "zone": "tight (R=1.4)" if r_val == 1.4 else "balanced (R=1.5-1.8)",
            "delay": d,
            "n_pairs": len(diffs),
            "mean": round(mean, 4),
            "median": round(quantile(sd, 0.5), 4),
            "iqr_lo": round(quantile(sd, 0.25), 4),
            "iqr_hi": round(quantile(sd, 0.75), 4),
            "boot_lo": round(lo_b, 4),
            "boot_hi": round(hi_b, 4),
            "p_raw": p_val,
            "role_A_mean": round(sum(diffs_a) / len(diffs_a), 4),
            "role_B_mean": round(sum(diffs_b) / len(diffs_b), 4),
        })

    adj_ps = holm_bonferroni(raw_ps)
    for row, ap in zip(audit_rows, adj_ps):
        row["p_holm"] = round(ap, 5)
        row["p_raw"] = round(float(row["p_raw"]), 5)

    with (OUT_DIR / "stat_audit.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(audit_rows[0].keys()))
        w.writeheader()
        w.writerows(audit_rows)

    print("  -> Job 1 complete.")
    return {"audit_rows": audit_rows}


# ---------------------------------------------------------------------------
# Job 2: Parameter Sensitivity Sweep on balanced_pie (R = 1.6)
# ---------------------------------------------------------------------------
def job2_sensitivity_sweep(seeds: int = 8) -> List[Dict[str, object]]:
    print(f"[Job 2/4] Running parameter sensitivity sweep (seeds={seeds}, 64 pairs/cell)...")
    t0 = time.time()
    base = dict(lookahead=12, discount=0.95, switching_cost=0.35, hazard=0.08, tremble=0.02)
    grid = [
        ("lookahead", [4, 12, 24]),
        ("discount", [0.80, 0.95, 0.99]),
        ("switching_cost", [0.00, 0.35, 0.70]),
        ("hazard", [0.02, 0.08, 0.20]),
        ("tremble", [0.005, 0.02, 0.05]),
    ]

    results = []
    for param, vals in grid:
        for val in vals:
            kw = dict(base)
            kw[param] = val
            rec: Dict[str, object] = {"param": param, "value": val}
            for d in (0, 2):
                diffs = []
                for ia, ib in fp.INIT_PAIRS:
                    for role in ("A", "B"):
                        for s in range(seeds):
                            ea = run_pie_param_episode(1.6, "async", 20, d, role, ia, ib, 542000 + s, belief_context="fixed", **kw)
                            es = run_pie_param_episode(1.6, "sync", 20, d, role, ia, ib, 542000 + s, belief_context="fixed", **kw)
                            diffs.append(float(ea["mutual_coop_rate"]) - float(es["mutual_coop_rate"]))
                m, lo, hi, p = paired_p_val(diffs)
                rec[f"d{d}_delta"] = round(m, 4)
                rec[f"d{d}_lo"] = round(lo, 4)
                rec[f"d{d}_hi"] = round(hi, 4)
                rec[f"d{d}_p"] = round(p, 4)
            rec["sign_flip"] = int(float(rec["d0_delta"]) > 0.0 and float(rec["d2_delta"]) < 0.0)
            results.append(rec)
            print(f"    {param}={val}: d0={rec['d0_delta']:+.3f}, d2={rec['d2_delta']:+.3f} (flip={rec['sign_flip']})")

    with (OUT_DIR / "sensitivity_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"  -> Job 2 complete in {time.time() - t0:.1f}s.")
    return results


# ---------------------------------------------------------------------------
# Job 3: Smooth Continuous-Cost Robustness Check (jitter sigma = 0.15)
# ---------------------------------------------------------------------------
def job3_smooth_cost_check(seeds: int = 10) -> List[Dict[str, object]]:
    print(f"[Job 3/4] Running smooth continuous-cost check (sigma_exec=0.15, seeds={seeds}, 80 pairs/cell)...")
    t0 = time.time()
    r_grid = [1.2, 1.4, 1.5, 1.6, 1.8, 2.0, 2.2]
    rows = []
    for r_val in r_grid:
        for d in (0, 2):
            sync_c, async_c, diffs = [], [], []
            for ia, ib in fp.INIT_PAIRS:
                for role in ("A", "B"):
                    for s in range(seeds):
                        ea = run_pie_param_episode(r_val, "async", 20, d, role, ia, ib, 543000 + s, sigma_exec=0.15, belief_context="fixed")
                        es = run_pie_param_episode(r_val, "sync", 20, d, role, ia, ib, 543000 + s, sigma_exec=0.15, belief_context="fixed")
                        sync_c.append(float(es["mutual_coop_rate"]))
                        async_c.append(float(ea["mutual_coop_rate"]))
                        diffs.append(float(ea["mutual_coop_rate"]) - float(es["mutual_coop_rate"]))
            m, lo, hi, p = paired_p_val(diffs)
            rows.append({
                "pie_R": r_val,
                "delay": d,
                "sync_coop": round(sum(sync_c) / len(sync_c), 4),
                "async_coop": round(sum(async_c) / len(async_c), 4),
                "delta_coop": round(m, 4),
                "ci_lo": round(lo, 4),
                "ci_hi": round(hi, 4),
                "p_val": round(p, 4),
            })
            print(f"    R={r_val:.1f}, d={d}: sync={rows[-1]['sync_coop']:.3f}, async={rows[-1]['async_coop']:.3f}, Δ={m:+.3f}")

    with (OUT_DIR / "smooth_cost_check.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  -> Job 3 complete in {time.time() - t0:.1f}s.")
    return rows


# ---------------------------------------------------------------------------
# Job 4: Publication-Grade Matplotlib Figures
# ---------------------------------------------------------------------------
def job4_generate_figures(
    audit_rows: List[Dict[str, object]],
    sens_rows: List[Dict[str, object]],
    smooth_rows: List[Dict[str, object]],
) -> None:
    print("[Job 4/4] Generating publication-grade figures (PDF + PNG)...")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "figure.dpi": 150,
    })

    # Fig 1: Balanced-Pie Sign Flip (with bootstrap 95% CIs)
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    bal = [r for r in audit_rows if "balanced" in str(r["zone"])]
    tight = [r for r in audit_rows if "tight" in str(r["zone"])]
    xs = [0, 1, 2]
    labels = ["d = 0\n(immediate)", "d = 2\n(short lag)", "d = 8\n(long lag)"]

    by_b = [float(r["mean"]) for r in bal]
    eb_b = [[float(r["mean"]) - float(r["boot_lo"]) for r in bal], [float(r["boot_hi"]) - float(r["mean"]) for r in bal]]
    by_t = [float(r["mean"]) for r in tight]
    eb_t = [[float(r["mean"]) - float(r["boot_lo"]) for r in tight], [float(r["boot_hi"]) - float(r["mean"]) for r in tight]]

    ax.axhline(0, color="#333333", linestyle="--", linewidth=1.0)
    ax.errorbar([x - 0.08 for x in xs], by_t, yerr=eb_t, fmt="s-", capsize=4, color="#2a6f97", label="Tight pie (R = 1.4)", linewidth=1.8)
    ax.errorbar([x + 0.08 for x in xs], by_b, yerr=eb_b, fmt="o-", capsize=4, color="#9e2a2b", label="Balanced pie (R = 1.5–1.8)", linewidth=2.0)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Δ Mutual Cooperation (Async − Sync)")
    ax.set_title("Sign Flip in Balanced-Pie Zone (n = 200 pairs/cell, Bootstrap 95% CI)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_sign_flip.pdf")
    fig.savefig(FIG_DIR / "fig1_sign_flip.png", dpi=300)
    plt.close(fig)

    # Fig 2: Stag Hunt Ablation Sweep (reveal_policy vs baseline vs burst_compute)
    with Path("runs/stag_hunt_ablation_sweep/ablation_sweep.csv").open(encoding="utf-8") as f:
        sh_rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=True)
    colors = {"reveal_policy": "#2a9d8f", "burst_compute": "#e9c46a", "baseline": "#9e2a2b"}
    names = {"reveal_policy": "Reveal policy", "burst_compute": "Burst compute", "baseline": "Baseline (opaque)"}
    for ax, d_val, title in [(axes[0], 0, "Immediate (d = 0)"), (axes[1], 2, "Delayed (d = 2)")]:
        for abl in ("reveal_policy", "burst_compute", "baseline"):
            sub = [r for r in sh_rows if r["ablation"] == abl and int(r["delay"]) == d_val]
            sub.sort(key=lambda r: int(r["ratio"]))
            rx = [str(r["ratio"]) for r in sub]
            ry = [float(r["mutual_coop_rate_mean"]) for r in sub]
            lo = [float(r["mutual_coop_rate_mean"]) - float(r["mutual_coop_rate_ci95_lo"]) for r in sub]
            hi = [float(r["mutual_coop_rate_ci95_hi"]) - float(r["mutual_coop_rate_mean"]) for r in sub]
            ax.errorbar(rx, ry, yerr=[lo, hi], fmt="o-", capsize=4, color=colors[abl], label=names[abl], linewidth=1.8)
        ax.set_xlabel("Speed Ratio (ρ)")
        ax.set_title(title)
        ax.set_ylim(-0.05, 1.05)
    axes[0].set_ylabel("Mutual Cooperation Rate")
    axes[1].legend(frameon=False, loc="center right")
    fig.suptitle("Stag Hunt: Transparency vs. Update Timing vs. Delay")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_stag_hunt_ablations.pdf")
    fig.savefig(FIG_DIR / "fig2_stag_hunt_ablations.png", dpi=300)
    plt.close(fig)

    # Fig 3: Smooth Continuous-Cost Curve (R = 1.2 .. 2.2, jitter sigma = 0.15)
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for d_val, color, lbl in [(0, "#2a6f97", "d = 0 (immediate)"), (2, "#9e2a2b", "d = 2 (delayed)")]:
        sub = [r for r in smooth_rows if int(r["delay"]) == d_val]
        rx = [float(r["pie_R"]) for r in sub]
        ry = [float(r["delta_coop"]) for r in sub]
        lo = [float(r["delta_coop"]) - float(r["ci_lo"]) for r in sub]
        hi = [float(r["ci_hi"]) - float(r["delta_coop"]) for r in sub]
        ax.errorbar(rx, ry, yerr=[lo, hi], fmt="o-", capsize=4, color=color, label=lbl, linewidth=1.8)
    ax.axhline(0, color="#333333", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Fixed-Pie Resource Budget R (Gaussian cost jitter σ = 0.15)")
    ax.set_ylabel("Δ Mutual Cooperation (Async − Sync)")
    ax.set_title("Smooth-Cost Robustness Check Across Resource Budget R")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_smooth_cost_curve.pdf")
    fig.savefig(FIG_DIR / "fig3_smooth_cost_curve.png", dpi=300)
    plt.close(fig)

    # Fig 4: Classical Dark Forest Ablations Bar Chart
    with Path("runs/classical_dark_forest/ablations.csv").open(encoding="utf-8") as f:
        cl_rows = list(csv.DictReader(f))
    keep = ["baseline_fixed_pie", "abundant_resources", "zero_delay", "zero_hostile_prior", "naive_k0", "low_detect_10pct"]
    pretty = {
        "baseline_fixed_pie": "Baseline\n(fixed pie)",
        "abundant_resources": "Abundant\nresources",
        "zero_delay": "Zero delay\n(d = 0)",
        "zero_hostile_prior": "Zero prior\n(p_h = 0)",
        "naive_k0": "Naive\n(k = 0)",
        "low_detect_10pct": "Stealth\n(10% det.)",
    }
    sub_cl = [next(r for r in cl_rows if r["ablation"] == k) for k in keep]
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    x = list(range(len(sub_cl)))
    sr = [float(r["strike_rate"]) for r in sub_cl]
    sv = [float(r["mutual_survival"]) for r in sub_cl]
    w = 0.36
    ax.bar([i - w / 2 for i in x], sr, width=w, color="#9e2a2b", label="Preemptive strike rate")
    ax.bar([i + w / 2 for i in x], sv, width=w, color="#2a9d8f", label="Mutual survival rate")
    ax.set_xticks(x)
    ax.set_xticklabels([pretty[k] for k in keep], fontsize=8.5)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Fraction of Encounters")
    ax.set_title("Classical (Three-Body Problem) Baseline — Benevolent Pairs Only")
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_classical_ablations.pdf")
    fig.savefig(FIG_DIR / "fig4_classical_ablations.png", dpi=300)
    plt.close(fig)

    print("  -> Job 4 complete (4 figures saved as PDF + 300 DPI PNG).")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    audit = job1_statistical_audit()
    sens = job2_sensitivity_sweep(seeds=8)
    smooth = job3_smooth_cost_check(seeds=10)
    job4_generate_figures(audit["audit_rows"], sens, smooth)
    summary = {
        "total_runtime_s": round(time.time() - t_start, 2),
        "audit_rows": audit["audit_rows"],
        "sign_flips_held": sum(int(r["sign_flip"]) for r in sens),
        "sign_flips_total": len(sens),
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"=== ALL 4 ROBUSTNESS JOBS COMPLETE in {summary['total_runtime_s']}s ===")


if __name__ == "__main__":
    main()
