"""Track T4: queue4 mitigations + equal-compute under FIXED beliefs.

One paired simulation covering the union of the queue4 mitigation arms and
the Track B equal-compute / honest-burst arms (26 arms, settling_b ARMS),
run under belief_context="fixed" (ctx = hist_self[send_round-1-delay]) on
fresh seeds 530000..530499 (n=500 pairs/cell), delays d in {0,1,2}. The
same 500 pairs (seed, symmetric init, fast role) are run under every arm
and delay, so every contrast is paired. Outputs are split into:

  runs/v4_queue4_mitigations/   queue4 arms (+ honest-burst / pure-cooldown
                                reference arms), re-ranked vs async20
  runs/v4_equal_compute_fixed/  equal-compute + commit-pacing arms

Legacy dirs (runs/queue_4_mitigations/, runs/settling_b_equal_compute/,
both legacy-belief) are read for the legacy-vs-fixed table, never written.

Declared Holm families (declared here, before the run; paired-t p-values,
Holm via stats_helper.holm_adjust; CIs are stats_helper cluster-mean t
intervals clustered by seed -- one row per seed per cell, so this is the
paired t interval, df=499):
  queue4_d2_vs_async  m=15  queue4 arms vs async20 at d=2
  queue4_d0_vs_async  m=15  same at d=0 (overhead check)
  equal_compute       m=16  8 contrasts x d in {0,2}
  commit_pacing       m=20  10 contrasts x d in {0,2}
d=1 contrasts are reported as exploratory (unadjusted). Central d=2
contrasts also get stats_helper bootstrap CIs and sign-flip p-values.

Candidate-eval accounting is asserted per episode against the arm spec
(deterministic budgets exact; cooldown/entropy arms via search-round
identities). See verify_eval_accounting.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import exp1_simulator as sim
import fast_markov_engine as fme
import settling_b_equal_compute as sb
import stats_helper as sh

SEED0 = 530000
N_PAIRS = 500
DELAYS = (0, 1, 2)
BELIEF_CONTEXT = "fixed"
QUEUE4_DIR = Path("runs/v4_queue4_mitigations")
EQUAL_DIR = Path("runs/v4_equal_compute_fixed")
LEGACY_QUEUE4_CSV = Path("runs/queue_4_mitigations/mitigation_comparison.csv")
LEGACY_SETTLING_EPISODES = Path("runs/settling_b_equal_compute/episodes.csv")

QUEUE4_ARMS = [
    "sync_both1", "async20",
    "cooldown_k2", "cooldown_k3", "cooldown_k5", "cooldown_k8",
    "hysteresis_c0.70", "hysteresis_c1.25", "hysteresis_c2.00", "hysteresis_c3.00",
    "entropy_H1.5", "entropy_H2.0", "entropy_H2.3", "entropy_H2.6",
    "legacy_burst20", "reveal_p0.25",
    # v4 reference arms (not in the original queue4 ranking / Holm family)
    "burst20_honest_q20", "cooldown20_aligned_even20",
]
QUEUE4_LABELS = {
    "sync_both1": "Baseline sync (u=1)", "async20": "Baseline async (no fix)",
    "cooldown_k2": "Cooldown k=2", "cooldown_k3": "Cooldown k=3",
    "cooldown_k5": "Cooldown k=5", "cooldown_k8": "Cooldown k=8",
    "hysteresis_c0.70": "Hysteresis c=0.70", "hysteresis_c1.25": "Hysteresis c=1.25",
    "hysteresis_c2.00": "Hysteresis c=2.00", "hysteresis_c3.00": "Hysteresis c=3.00",
    "entropy_H1.5": "Entropy pace H>1.5", "entropy_H2.0": "Entropy pace H>2.0",
    "entropy_H2.3": "Entropy pace H>2.3", "entropy_H2.6": "Entropy pace H>2.6",
    "legacy_burst20": "Burst compute (legacy, 240 evals)",
    "reveal_p0.25": "Partial reveal (25%)",
    "burst20_honest_q20": "Honest burst q20 (4800 evals) [v4 ref]",
    "cooldown20_aligned_even20": "Pure cooldown q20, search q1 (4800 evals) [v4 ref]",
}
EQUAL_ARMS = [
    "sync_both1", "async20", "both10", "both20", "staggered20",
    "even5", "burst5_honest", "burst20_honest_q20", "burst20_honest_q5",
    "legacy_burst20", "cooldown20_aligned_even20",
    "cooldown5_aligned_even20", "cooldown5_aligned_even5", "reveal_p0.25",
]

QUEUE4_VS_ASYNC = [a for a in QUEUE4_ARMS[:16] if a != "async20"]  # m=15
EQUAL_CONTRASTS = [
    ("async20", "sync_both1"), ("both10", "sync_both1"),
    ("both20", "sync_both1"), ("staggered20", "sync_both1"),
    ("both10", "async20"), ("both20", "async20"),
    ("staggered20", "both20"), ("staggered20", "async20"),
]
PACING_CONTRASTS = [
    ("burst20_honest_q20", "async20"),
    ("cooldown20_aligned_even20", "async20"),
    ("burst20_honest_q20", "cooldown20_aligned_even20"),
    ("legacy_burst20", "async20"),
    ("reveal_p0.25", "async20"),
    ("burst5_honest", "even5"),
    ("burst20_honest_q5", "async20"),
    ("cooldown5_aligned_even20", "async20"),
    ("burst20_honest_q5", "cooldown5_aligned_even20"),
    ("cooldown5_aligned_even5", "even5"),
]
HOLM_FAMILIES: Dict[str, List[Tuple[str, str, int]]] = {
    "queue4_d2_vs_async": [(a, "async20", 2) for a in QUEUE4_VS_ASYNC],
    "queue4_d0_vs_async": [(a, "async20", 0) for a in QUEUE4_VS_ASYNC],
    "equal_compute": [(a, b, d) for (a, b) in EQUAL_CONTRASTS for d in (0, 2)],
    "commit_pacing": [(a, b, d) for (a, b) in PACING_CONTRASTS for d in (0, 2)],
}
CENTRAL = [
    ("async20", "sync_both1", 0), ("async20", "sync_both1", 1),
    ("async20", "sync_both1", 2), ("both10", "async20", 2),
    ("both20", "async20", 2), ("staggered20", "both20", 2),
    ("burst20_honest_q20", "async20", 2),
    ("cooldown20_aligned_even20", "async20", 2),
    ("burst20_honest_q20", "cooldown20_aligned_even20", 2),
    ("reveal_p0.25", "async20", 2), ("legacy_burst20", "async20", 2),
]


def make_pairs(seed0: int, n: int) -> List[Tuple[int, str, str]]:
    return [(seed0 + i, sb.INIT_PAIRS[i % 5], "A" if (i // 5) % 2 == 0 else "B")
            for i in range(n)]


# ---------------- eval accounting ----------------

def _budget_total(spec: Sequence[object]) -> Tuple[int, int]:
    """(candidate evals, search rounds) over the horizon for a budget spec."""
    if spec[0] == "even":
        return sb.HORIZON * int(spec[1]), sb.HORIZON
    period, n = int(spec[1]), int(spec[2])
    bursts = -(-sb.HORIZON // period)
    return bursts * n, bursts


def verify_eval_accounting(episodes: List[Dict[str, object]]) -> Dict[str, object]:
    """Assert per-episode candidate-eval counts against the arm spec."""
    checked = 0
    for ep in episodes:
        arm = sb.ARM_BY_NAME[str(ep["arm"])]
        cf, cs = int(ep["cand_evals_fast"]), int(ep["cand_evals_slow"])
        srf, srs = int(ep["search_rounds_fast"]), int(ep["search_rounds_slow"])
        assert int(ep["incumbent_evals_fast"]) == srf, ep
        assert int(ep["incumbent_evals_slow"]) == srs, ep
        assert int(ep["distinct_evals_fast"]) <= cf, ep
        assert int(ep["distinct_evals_slow"]) <= cs, ep
        if "cooldown_k" in arm:
            # search (20 cand fast / 1 cand slow) only when not cooling down
            assert cf == 20 * srf and cs == srs, ep
            assert srf <= sb.HORIZON and srs <= sb.HORIZON, ep
        elif "entropy_throttle" in arm:
            # fast budget throttled 20 -> 1 on high-entropy rounds
            assert srf == sb.HORIZON and cs == sb.HORIZON and srs == sb.HORIZON, ep
            assert (cf - srf) % 19 == 0 and srf <= cf <= 20 * srf, ep
        else:
            exp_f, exp_srf = _budget_total(arm["fast_budget"])  # type: ignore[arg-type]
            exp_s, exp_srs = _budget_total(arm["slow_budget"])  # type: ignore[arg-type]
            assert (cf, srf) == (exp_f, exp_srf), (ep, exp_f, exp_srf)
            assert (cs, srs) == (exp_s, exp_srs), (ep, exp_s, exp_srs)
            # without-replacement draws are all distinct
            if arm["fast_budget"][0] == "even" or not arm["fast_budget"][3]:  # type: ignore[index]
                assert int(ep["distinct_evals_fast"]) == cf, ep
            else:  # with replacement: distinct capped by 25 policies/burst
                assert int(ep["distinct_evals_fast"]) <= 25 * exp_srf, ep
        checked += 1
    return {"episodes_checked": checked, "all_exact": True,
            "note": "deterministic budgets exact per episode; cooldown_k: "
                    "cand=20*search_rounds (fast), =search_rounds (slow); "
                    "entropy: cand-search_rounds divisible by 19, slow=240; "
                    "incumbent evals = search rounds everywhere"}


# ---------------- statistics ----------------

def paired_contrast(mc: Dict[Tuple[str, int], List[float]],
                    pairs: List[Tuple[int, str, str]],
                    arm: str, base: str, delay: int) -> Dict[str, object]:
    from scipy import stats as _st
    diffs = [a - b for a, b in zip(mc[(arm, delay)], mc[(base, delay)])]
    rows = [{"seed": pairs[i][0], "diff": diffs[i]} for i in range(len(diffs))]
    est = sh.cluster_robust_mean_ci(rows)  # stats_helper, clustered by seed
    n = len(diffs)
    sd = statistics.stdev(diffs)
    se = sd / math.sqrt(n)
    p = float(2 * _st.t.sf(abs(est.estimate / se), n - 1)) if se > 0 else 1.0
    return {"arm": arm, "base": base, "delay": delay, "n": n,
            "mean": est.estimate, "sd": sd, "se": se,
            "ci_lo": est.lo, "ci_hi": est.hi, "ci_method": est.method,
            "p_raw": p}


def build_contrasts(mc, pairs) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for fam, specs in HOLM_FAMILIES.items():
        rows = []
        for a, b, d in specs:
            c = paired_contrast(mc, pairs, a, b, d)
            c["family"] = fam
            rows.append(c)
        adj = sh.holm_adjust({f"{c['arm']}-{c['base']}@d{c['delay']}": c["p_raw"]
                              for c in rows})
        for c in rows:
            a = adj[f"{c['arm']}-{c['base']}@d{c['delay']}"]
            c["p_holm"] = a["p_holm"]
            c["holm_reject_0.05"] = a["reject"]
        out.extend(rows)
    # d=1 exploratory, unadjusted
    for a in QUEUE4_VS_ASYNC:
        c = paired_contrast(mc, pairs, a, "async20", 1)
        c.update(family="exploratory_d1_queue4", p_holm=None)
        out.append(c)
    for a, b in EQUAL_CONTRASTS + PACING_CONTRASTS:
        c = paired_contrast(mc, pairs, a, b, 1)
        c.update(family="exploratory_d1_equal_pacing", p_holm=None)
        out.append(c)
    # central contrasts: bootstrap CI + sign-flip p (stats_helper)
    central = {}
    for i, (a, b, d) in enumerate(CENTRAL):
        diffs = [x - y for x, y in zip(mc[(a, d)], mc[(b, d)])]
        boot = sh.bootstrap_ci(diffs, n_boot=10000, seed=910000 + i)
        p_flip, method = sh.sign_flip_p(diffs, n_perm=20000, seed=920000 + i)
        central[(a, b, d)] = {"bootstrap_ci": boot.as_dict(),
                              "sign_flip_p": p_flip, "sign_flip_method": method}
    for c in out:
        key = (c["arm"], c["base"], c["delay"])
        if key in central:
            c.update(central[key])
    return out


# ---------------- output writers ----------------

def quantile(vals: List[float], q: float) -> float:
    s = sorted(vals)
    pos = q * (len(s) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    return s[lo] if lo == hi else s[lo] + (pos - lo) * (s[hi] - s[lo])


def write_dir(out_dir: Path, arm_names: List[str], episodes, mc, pairs,
              contrasts, config, legacy_rows) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    eps = [e for e in episodes if e["arm"] in arm_names]
    with (out_dir / "episodes.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(eps[0].keys()))
        w.writeheader()
        w.writerows(eps)
    # pair_deltas: stats_helper schema (diff = arm - sync) + vs-async extras
    with (out_dir / "pair_deltas.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seed", "init", "role", "delay", "arm", "mc_async", "mc_sync",
                    "diff", "mc_async20", "diff_vs_async20", "belief_context"])
        for name in arm_names:
            for d in DELAYS:
                for i, (seed, init, role) in enumerate(pairs):
                    a, s, a20 = mc[(name, d)][i], mc[("sync_both1", d)][i], mc[("async20", d)][i]
                    w.writerow([seed, init, role, d, name, f"{a:.10f}", f"{s:.10f}",
                                f"{a - s:.10f}", f"{a20:.10f}", f"{a - a20:.10f}",
                                BELIEF_CONTEXT])
    # arm summary with paired CIs vs sync and vs async20
    by_key: Dict[Tuple[str, int], List[Dict[str, object]]] = {}
    for e in eps:
        by_key.setdefault((str(e["arm"]), int(e["delay"])), []).append(e)
    rows = []
    for name in arm_names:
        for d in DELAYS:
            er = sorted(by_key[(name, d)], key=lambda r: int(r["seed"]))
            vs_sync = paired_contrast(mc, pairs, name, "sync_both1", d)
            vs_async = paired_contrast(mc, pairs, name, "async20", d)
            rows.append({
                "arm": name, "label": QUEUE4_LABELS.get(name, name),
                "family": sb.ARM_BY_NAME[name]["family"], "delay": d,
                "n": len(er), "belief_context": BELIEF_CONTEXT,
                "mc_mean": statistics.fmean(mc[(name, d)]),
                "mc_p05": quantile(mc[(name, d)], 0.05),
                "joint_payoff_mean": statistics.fmean(float(r["joint_payoff"]) for r in er),
                "switches_fast_mean": statistics.fmean(float(r["switches_fast"]) for r in er),
                "switches_slow_mean": statistics.fmean(float(r["switches_slow"]) for r in er),
                "cand_evals_fast_mean": statistics.fmean(float(r["cand_evals_fast"]) for r in er),
                "cand_evals_fast_min": min(int(r["cand_evals_fast"]) for r in er),
                "cand_evals_fast_max": max(int(r["cand_evals_fast"]) for r in er),
                "cand_evals_slow_mean": statistics.fmean(float(r["cand_evals_slow"]) for r in er),
                "distinct_evals_fast_mean": statistics.fmean(float(r["distinct_evals_fast"]) for r in er),
                "incumbent_evals_fast_mean": statistics.fmean(float(r["incumbent_evals_fast"]) for r in er),
                "vs_sync_mean": vs_sync["mean"], "vs_sync_lo": vs_sync["ci_lo"],
                "vs_sync_hi": vs_sync["ci_hi"],
                "vs_async20_mean": vs_async["mean"], "vs_async20_lo": vs_async["ci_lo"],
                "vs_async20_hi": vs_async["ci_hi"],
            })
    with (out_dir / "arm_summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v)
                        for k, v in r.items()})
    # contrasts relevant to this dir's arms
    rel = [c for c in contrasts if c["arm"] in arm_names and c["base"] in arm_names]
    flat = [{k: v for k, v in c.items() if not isinstance(v, dict)} for c in rel]
    fields = ["family", "arm", "base", "delay", "n", "mean", "sd", "se",
              "ci_lo", "ci_hi", "ci_method", "p_raw", "p_holm",
              "holm_reject_0.05", "sign_flip_p"]
    with (out_dir / "contrasts.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(flat)
    summary = {"config": config, "arm_summary": rows, "contrasts": rel}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, default=str))
    if legacy_rows:
        with (out_dir / "legacy_vs_fixed.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(legacy_rows[0].keys()))
            w.writeheader()
            w.writerows(legacy_rows)


def legacy_vs_fixed(mc, pairs) -> List[Dict[str, object]]:
    """Legacy-belief Track B episodes (n=500, seeds 300000+) vs fixed (this run).
    Different seeds: unpaired difference with unpaired SE, descriptive."""
    legacy: Dict[Tuple[str, int], List[float]] = {}
    with LEGACY_SETTLING_EPISODES.open(newline="") as f:
        for r in csv.DictReader(f):
            legacy.setdefault((r["arm"], int(r["delay"])), []).append(float(r["mc"]))
    rows = []
    for name in [str(a["name"]) for a in sb.ARMS]:
        for d in (0, 2):
            lv, fv = legacy[(name, d)], mc[(name, d)]
            lm, fm = statistics.fmean(lv), statistics.fmean(fv)
            se = math.sqrt(statistics.variance(lv) / len(lv)
                           + statistics.variance(fv) / len(fv))
            rows.append({"arm": name, "delay": d,
                         "legacy_mc_mean": round(lm, 6), "legacy_n": len(lv),
                         "legacy_seeds": "300000-300499",
                         "fixed_mc_mean": round(fm, 6), "fixed_n": len(fv),
                         "fixed_seeds": f"{pairs[0][0]}-{pairs[-1][0]}",
                         "fixed_minus_legacy": round(fm - lm, 6),
                         "unpaired_se": round(se, 6)})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed0", type=int, default=SEED0)
    parser.add_argument("--n-pairs", type=int, default=N_PAIRS)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--from-episodes", action="store_true",
                        help="rebuild summaries from existing v4 episodes.csv files")
    args = parser.parse_args()
    t0 = time.time()
    pairs = make_pairs(args.seed0, args.n_pairs)
    arm_names = [str(a["name"]) for a in sb.ARMS]

    if args.from_episodes:
        seen: Dict[Tuple[str, int, int], Dict[str, object]] = {}
        for d in (QUEUE4_DIR, EQUAL_DIR):
            with (d / "episodes.csv").open(newline="") as f:
                for row in csv.DictReader(f):
                    ep: Dict[str, object] = dict(row)
                    for k in ("delay", "seed", "switches_fast", "switches_slow",
                              "cand_evals_fast", "cand_evals_slow",
                              "distinct_evals_fast", "distinct_evals_slow",
                              "incumbent_evals_fast", "incumbent_evals_slow",
                              "search_rounds_fast", "search_rounds_slow"):
                        ep[k] = int(float(row[k]))
                    for k in ("mc", "md", "joint_payoff"):
                        ep[k] = float(row[k])
                    seen[(str(ep["arm"]), int(ep["delay"]), int(ep["seed"]))] = ep
        episodes = list(seen.values())
        prev = json.loads((EQUAL_DIR / "config.json").read_text())
        elapsed = float(prev.get("elapsed_sec", 0.0))
        print(f"loaded {len(episodes)} episodes from v4 dirs")
    else:
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        sb.validate_against_fast_engine(table, BELIEF_CONTEXT, DELAYS, pairs)
        sb.validate_against_fast_engine(table, "legacy", DELAYS, pairs)
        sb._BELIEF_CONTEXT = BELIEF_CONTEXT
        sb._PAIRS = pairs
        tasks = [(name, d, i) for name in arm_names for d in DELAYS
                 for i in range(args.n_pairs)]
        print(f"{len(tasks)} episodes: {len(arm_names)} arms x {len(DELAYS)} delays "
              f"x {args.n_pairs} pairs, belief_context={BELIEF_CONTEXT}, "
              f"seeds {args.seed0}-{args.seed0 + args.n_pairs - 1}", flush=True)
        episodes = []
        with Pool(args.workers, initializer=sb._init_worker) as pool:
            for j, ep in enumerate(pool.imap_unordered(sb._task, tasks, chunksize=32), 1):
                episodes.append(ep)
                if j % 5000 == 0:
                    print(f"  {j}/{len(tasks)} episodes, {time.time() - t0:.0f}s",
                          flush=True)
        elapsed = time.time() - t0
        print(f"episodes done in {elapsed:.1f}s", flush=True)

    # checkpoint raw episodes before statistics (crash recovery)
    if not args.from_episodes:
        EQUAL_DIR.mkdir(parents=True, exist_ok=True)
        with (EQUAL_DIR / "episodes_checkpoint.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
            w.writeheader(); w.writerows(episodes)
    order = {name: i for i, name in enumerate(arm_names)}
    episodes.sort(key=lambda e: (order[str(e["arm"])], int(e["delay"]), int(e["seed"])))
    assert len(episodes) == len(arm_names) * len(DELAYS) * args.n_pairs
    assert all(e["belief_context"] == BELIEF_CONTEXT for e in episodes)
    eval_check = verify_eval_accounting(episodes)
    print("eval accounting:", eval_check)

    mc: Dict[Tuple[str, int], List[float]] = {}
    for name in arm_names:
        for d in DELAYS:
            rows = [e for e in episodes if e["arm"] == name and int(e["delay"]) == d]
            assert [int(r["seed"]) for r in rows] == [p[0] for p in pairs]
            mc[(name, d)] = [float(r["mc"]) for r in rows]

    contrasts = build_contrasts(mc, pairs)
    # interaction (async-sync) d2-d0 and d1-d0 via stats_helper
    pair_rows = [{"seed": pairs[i][0], "init": pairs[i][1], "role": pairs[i][2],
                  "delay": d, "arm": "async20",
                  "diff": mc[("async20", d)][i] - mc[("sync_both1", d)][i]}
                 for d in DELAYS for i in range(len(pairs))]
    interactions = {
        f"async_minus_sync_d{d}_minus_d0": sh.interaction_test(
            pair_rows, delay_low=0, delay_high=d, arm="async20",
            n_boot=10000, seed=930000 + d).as_dict()
        for d in (1, 2)
    }
    legacy_rows = legacy_vs_fixed(mc, pairs)
    config = {
        "track": "T4 queue4 mitigations + equal-compute under fixed beliefs",
        "belief_context": BELIEF_CONTEXT,
        "belief_context_definition": "ctx = hist_self[send_round-1-delay] "
                                     "(sim.belief_context_action)",
        "pie_R": 1.6, "horizon": sb.HORIZON,
        "n_pairs_per_cell": args.n_pairs,
        "seed_range": [args.seed0, args.seed0 + args.n_pairs - 1],
        "delays": list(DELAYS),
        "init_population": "queue4 symmetric pairs " + "/".join(sb.INIT_PAIRS)
                           + "; init=pairs[idx%5], fast role in blocks of 5",
        "arms_all": [{k: (list(v) if isinstance(v, tuple) else v)
                      for k, v in a.items()} for a in sb.ARMS],
        "queue4_arms": QUEUE4_ARMS, "equal_compute_arms": EQUAL_ARMS,
        "holm_families_declared": {k: [list(s) for s in v]
                                   for k, v in HOLM_FAMILIES.items()},
        "holm_family_sizes": {k: len(v) for k, v in HOLM_FAMILIES.items()},
        "d1_status": "exploratory, unadjusted",
        "ci_method": "stats_helper cluster_robust_mean_ci clustered by seed "
                     "(paired t, df=n-1); central contrasts also bootstrap_ci "
                     "B=10000 + sign_flip_p B=20000 (stats_helper)",
        "eval_accounting_verification": eval_check,
        "interactions_async_minus_sync": interactions,
        "legacy_sources_read_only": [str(LEGACY_QUEUE4_CSV),
                                     str(LEGACY_SETTLING_EPISODES)],
        "elapsed_sec": round(elapsed, 1),
        "runner": "v4_queue4_compute.py (imports settling_b_equal_compute arms)",
    }
    write_dir(QUEUE4_DIR, QUEUE4_ARMS, episodes, mc, pairs, contrasts, config,
              [r for r in legacy_rows if r["arm"] in QUEUE4_ARMS])
    write_dir(EQUAL_DIR, EQUAL_ARMS, episodes, mc, pairs, contrasts, config,
              [r for r in legacy_rows if r["arm"] in EQUAL_ARMS])
    print(f"\n{'arm':28s} {'d0':>6s} {'d1':>6s} {'d2':>6s}  vs_async_d2 [95% CI]")
    cmap = {(c["arm"], c["base"], c["delay"]): c for c in contrasts}
    for name in arm_names:
        c = cmap.get((name, "async20", 2)) or paired_contrast(mc, pairs, name, "async20", 2)
        print(f"{name:28s} {statistics.fmean(mc[(name,0)]):6.3f} "
              f"{statistics.fmean(mc[(name,1)]):6.3f} "
              f"{statistics.fmean(mc[(name,2)]):6.3f}  "
              f"{c['mean']:+.4f} [{c['ci_lo']:+.4f},{c['ci_hi']:+.4f}]")
    print(f"\nDONE total {time.time() - t0:.1f}s -> {QUEUE4_DIR}, {EQUAL_DIR}")


if __name__ == "__main__":
    main()
