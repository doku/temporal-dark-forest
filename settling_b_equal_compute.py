"""Track B settling checks: equal-compute controls + honest burst + queue4 re-rank.

BELIEF CONTEXT (patched 2026-12-23, Track T4): the original Track B run used
the legacy (buggy) belief context -- ctx = hist_self[send_round - 1] -- because
this file clones run_fast_episode. belief_context now defaults to "fixed"
(ctx = hist_self[send_round - 1 - delay], via sim.belief_context_action, the
same convention as exp1_simulator / fast_markov_engine / fixed_pie_stag_hunt).
Pass --belief-context legacy to reproduce the archived Track B numbers.
Writing fixed-belief results into the legacy output dir is refused.

Balanced pie R=1.6, horizon 240, canonical parameters (c_switch=0.35 unless an
arm varies it, hazard=0.08, tremble=0.02, lookahead=12, discount=0.95 via the
fast Markov table). Population: queue4/holdout symmetric init pairs
(ALL_C, ALL_D, TFT, GENEROUS, CAUTIOUS; both agents same init), 500 fresh
pairs, seeds 300000..300499, init = pairs[idx % 5], role alternates in blocks
of 5 so each init is split 50/50 across fast roles. The SAME 500 pairs are run
under every arm and both delays d in {0, 2}, so all contrasts are paired.

This runner replicates fast_markov_engine.run_fast_episode exactly for the
queue4 arms (asserted in validate_against_fast_engine) and generalises only:
per-agent candidate budgets, burst schedules with/without replacement,
aligned commit periods (search every round, commit only on aligned rounds),
and a 1-round commit lag for the slow agent (staggered20).

Candidate-eval accounting: a "candidate eval" is one sampled candidate policy
evaluated against the posterior (the original budget unit). The incumbent is
also evaluated once per search round; incumbent evals are counted separately.
Stochastic burst draws are evaluated literally, duplicates included, and
counted; distinct candidates per round are also tracked.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from multiprocessing import Pool
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/settling_b_equal_compute")
INIT_PAIRS = ["ALL_C", "ALL_D", "TFT", "GENEROUS", "CAUTIOUS"]
N_PAIRS = 500
SEED0 = 300000
DELAYS = (0, 2)
HORIZON = 240

# Arm spec fields:
#   fast_budget / slow_budget: ("even", n) or ("burst", period, n_per_burst, with_replacement)
#   fast_commit_period: commit search result only when t % period == 0 (search still runs)
#   slow_commit_lag: 1 => slow search result becomes effective next round
#   cooldown_k: queue4 semantics (both agents; no evals while cooling down)
#   c_switch, entropy_throttle (fast only, budget->1), p_reveal: queue4 semantics
ARMS: List[Dict[str, object]] = [
    # --- reference + equal-compute controls ---
    dict(name="sync_both1", family="reference", fast_budget=("even", 1), slow_budget=("even", 1)),
    dict(name="async20", family="reference", fast_budget=("even", 20), slow_budget=("even", 1)),
    dict(name="both20", family="equal_compute", fast_budget=("even", 20), slow_budget=("even", 20)),
    dict(name="both10", family="equal_compute", fast_budget=("even", 10), slow_budget=("even", 10)),
    dict(name="staggered20", family="equal_compute", fast_budget=("even", 20), slow_budget=("even", 20),
         slow_commit_lag=1),
    # --- honest burst + decomposition ---
    dict(name="even5", family="burst", fast_budget=("even", 5), slow_budget=("even", 1)),
    dict(name="burst5_honest", family="burst", fast_budget=("burst", 5, 25, False), slow_budget=("even", 1)),
    dict(name="burst20_honest_q20", family="burst", fast_budget=("burst", 20, 400, True), slow_budget=("even", 1)),
    dict(name="burst20_honest_q5", family="burst", fast_budget=("burst", 5, 100, True), slow_budget=("even", 1)),
    dict(name="legacy_burst20", family="burst", fast_budget=("burst", 20, 20, False), slow_budget=("even", 1)),
    dict(name="cooldown20_aligned_even20", family="burst", fast_budget=("even", 20), slow_budget=("even", 1),
         fast_commit_period=20),
    dict(name="cooldown5_aligned_even20", family="burst", fast_budget=("even", 20), slow_budget=("even", 1),
         fast_commit_period=5),
    dict(name="cooldown5_aligned_even5", family="burst", fast_budget=("even", 5), slow_budget=("even", 1),
         fast_commit_period=5),
    # --- queue4 mitigations (async20 base) ---
    dict(name="cooldown_k2", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), cooldown_k=2),
    dict(name="cooldown_k3", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), cooldown_k=3),
    dict(name="cooldown_k5", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), cooldown_k=5),
    dict(name="cooldown_k8", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), cooldown_k=8),
    dict(name="hysteresis_c0.70", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), c_switch=0.70),
    dict(name="hysteresis_c1.25", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), c_switch=1.25),
    dict(name="hysteresis_c2.00", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), c_switch=2.00),
    dict(name="hysteresis_c3.00", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), c_switch=3.00),
    dict(name="entropy_H1.5", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), entropy_throttle=1.5),
    dict(name="entropy_H2.0", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), entropy_throttle=2.0),
    dict(name="entropy_H2.3", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), entropy_throttle=2.3),
    dict(name="entropy_H2.6", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), entropy_throttle=2.6),
    dict(name="reveal_p0.25", family="queue4", fast_budget=("even", 20), slow_budget=("even", 1), p_reveal=0.25),
]
ARM_BY_NAME = {str(a["name"]): a for a in ARMS}

PAIRS: List[Tuple[int, str, str]] = [
    (SEED0 + idx, INIT_PAIRS[idx % 5], "A" if (idx // 5) % 2 == 0 else "B")
    for idx in range(N_PAIRS)
]

_TABLE: Optional[fme.FastMarkovTable] = None
_BELIEF_CONTEXT = "fixed"
_PAIRS = PAIRS


def _init_worker() -> None:
    global _TABLE
    _TABLE = fme.FastMarkovTable(sim.POLICIES, pie=1.6)


def budget_at(spec: Sequence[object], t: int) -> Tuple[int, bool]:
    """Return (n_candidate_draws, with_replacement) for round t."""
    if spec[0] == "even":
        return int(spec[1]), False
    period, n, repl = int(spec[1]), int(spec[2]), bool(spec[3])
    return (n, repl) if t % period == 0 else (0, repl)


def run_episode(table: fme.FastMarkovTable, arm: Dict[str, object], delay: int,
                seed: int, init: str, fast_role: str,
                belief_context: str = "fixed") -> Dict[str, object]:
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag
    policies = table.policies
    n_pol = table.n
    hazard, tremble = 0.08, 0.02
    c_switch = float(arm.get("c_switch", 0.35))
    cooldown_k = int(arm.get("cooldown_k", 0))
    entropy_throttle = arm.get("entropy_throttle")
    p_reveal = float(arm.get("p_reveal", 0.0))
    fast_commit_period = int(arm.get("fast_commit_period", 1))
    slow_commit_lag = int(arm.get("slow_commit_lag", 0))

    act_rng = {"A": random.Random(seed * 1009 + 11), "B": random.Random(seed * 1009 + 23)}
    search_rng = {"A": random.Random(seed * 1009 + 37), "B": random.Random(seed * 1009 + 59)}
    order_rng = random.Random(seed * 1009 + 83)
    chan_rng = random.Random(seed * 1009 + 131)

    pol = {"A": fme.nearest_policy_index(policies, init),
           "B": fme.nearest_policy_index(policies, init)}
    post = {"A": [1.0 / n_pol] * n_pol, "B": [1.0 / n_pol] * n_pol}
    inbox: Dict[str, Dict[int, List[Tuple[int, int]]]] = {"A": {}, "B": {}}
    hist: Dict[str, List[int]] = {"A": [], "B": []}
    last_obs: Dict[str, Optional[int]] = {"A": None, "B": None}  # last_obs[X] = last obs of opp seen by X
    last_switch = {"A": -9999, "B": -9999}
    pending_slow: Optional[int] = None

    mutual_c = mutual_d = 0
    payoff = {"A": 0.0, "B": 0.0}
    switches = {"A": 0, "B": 0}
    cand_evals = {"A": 0, "B": 0}
    distinct_evals = {"A": 0, "B": 0}
    incumbent_evals = {"A": 0, "B": 0}
    search_rounds = {"A": 0, "B": 0}

    fast, slow = fast_role, ("B" if fast_role == "A" else "A")

    for t in range(HORIZON):
        for me, opp in (("A", "B"), ("B", "A")):
            delivered = inbox[me].pop(t, ())
            if p_reveal < 1.0:
                post[me] = sim.apply_hazard(post[me], hazard)
            for send_round, obs in delivered:
                ctx = sim.belief_context_action(hist[me], send_round, delay, belief_context)
                if p_reveal < 1.0:
                    post[me] = fme._bayesian_update_fast(post[me], obs, ctx, policies, tremble)
                last_obs[me] = obs
        # NOTE: hazard/bayes interleaving above differs in order from
        # run_fast_episode (which hazards both, then updates both) but the two
        # agents' posteriors are independent, so results are identical.

        if p_reveal >= 1.0 or (p_reveal > 0.0 and chan_rng.random() < p_reveal):
            post["A"] = [1.0 if i == pol["B"] else 0.0 for i in range(n_pol)]
            post["B"] = [1.0 if i == pol["A"] else 0.0 for i in range(n_pol)]

        # Staggered commit: slow agent's pending search result takes effect now.
        if slow_commit_lag and pending_slow is not None:
            if pending_slow != pol[slow]:
                switches[slow] += 1
                last_switch[slow] = t
            pol[slow] = pending_slow
            pending_slow = None

        for me in ("A", "B"):
            is_fast = me == fast
            spec = arm["fast_budget"] if is_fast else arm["slow_budget"]
            bud, repl = budget_at(spec, t)  # type: ignore[arg-type]
            if is_fast and entropy_throttle is not None:
                if sim.belief_entropy(post[me]) > float(entropy_throttle):
                    bud, repl = 1, False
            can_switch = (t - last_switch[me]) >= cooldown_k
            if not can_switch or bud <= 0:
                continue
            srng = search_rng[me]
            if repl:
                draws = [srng.randrange(n_pol) for _ in range(bud)]
            else:
                draws = srng.sample(range(n_pol), min(bud, n_pol))
            cand_evals[me] += len(draws)
            distinct_evals[me] += len(set(draws))
            incumbent_evals[me] += 1
            search_rounds[me] += 1
            cur = pol[me]
            ml = hist[me][-1] if hist[me] else None
            ol = last_obs[me]
            best_idx = cur
            best_val = table.eval_policy(cur, cur, post[me], ml, ol, c_switch)
            for ci in draws:
                v = table.eval_policy(ci, cur, post[me], ml, ol, c_switch)
                if v > best_val + 1e-6:
                    best_val, best_idx = v, ci
            if is_fast and fast_commit_period > 1 and t % fast_commit_period != 0:
                continue  # evaluated and counted, result discarded (pure cooldown)
            if not is_fast and slow_commit_lag:
                pending_slow = best_idx
                continue
            if best_idx != cur:
                switches[me] += 1
                last_switch[me] = t
            pol[me] = best_idx

        act = {me: policies[pol[me]].choose_action(last_obs[me], tremble, act_rng[me])
               for me in ("A", "B")}
        hist["A"].append(act["A"])
        hist["B"].append(act["B"])
        pa, pb, _, _, _ = fp.resolve_fixed_pie_round(act["A"], act["B"], table.pie, order_rng)
        payoff["A"] += pa
        payoff["B"] += pb
        if act["A"] == sim.COOP and act["B"] == sim.COOP:
            mutual_c += 1
        elif act["A"] == sim.DEFECT and act["B"] == sim.DEFECT:
            mutual_d += 1
        inbox["B"].setdefault(t + 1 + delay, []).append((t, act["A"]))
        inbox["A"].setdefault(t + 1 + delay, []).append((t, act["B"]))

    h = float(HORIZON)
    return {
        "arm": arm["name"], "family": arm["family"], "delay": delay, "seed": seed,
        "belief_context": belief_context,
        "init": init, "role": fast_role,
        "mc": mutual_c / h, "md": mutual_d / h,
        "joint_payoff": (payoff["A"] + payoff["B"]) / h,
        "switches_fast": switches[fast], "switches_slow": switches[slow],
        "cand_evals_fast": cand_evals[fast], "cand_evals_slow": cand_evals[slow],
        "distinct_evals_fast": distinct_evals[fast], "distinct_evals_slow": distinct_evals[slow],
        "incumbent_evals_fast": incumbent_evals[fast], "incumbent_evals_slow": incumbent_evals[slow],
        "search_rounds_fast": search_rounds[fast], "search_rounds_slow": search_rounds[slow],
    }


def _task(args: Tuple[str, int, int]) -> Dict[str, object]:
    arm_name, delay, pair_idx = args
    assert _TABLE is not None
    seed, init, role = _PAIRS[pair_idx]
    return run_episode(_TABLE, ARM_BY_NAME[arm_name], delay, seed, init, role,
                       belief_context=_BELIEF_CONTEXT)


def validate_against_fast_engine(table: fme.FastMarkovTable,
                                 belief_context: str = "fixed",
                                 delays: Sequence[int] = DELAYS,
                                 pairs: Sequence[Tuple[int, str, str]] = PAIRS) -> None:
    """Queue4 arms must reproduce run_fast_episode exactly on a subset."""
    checks = [
        ("sync_both1", dict(mode="sync", ratio=20)),
        ("async20", dict(mode="async", ratio=20)),
        ("legacy_burst20", dict(mode="async", ratio=20, schedule="burst")),
        ("cooldown_k5", dict(mode="async", ratio=20, cooldown_k=5)),
        ("cooldown_k8", dict(mode="async", ratio=20, cooldown_k=8)),
        ("hysteresis_c2.00", dict(mode="async", ratio=20, c_switch=2.00)),
        ("entropy_H1.5", dict(mode="async", ratio=20, entropy_throttle=1.5)),
        ("reveal_p0.25", dict(mode="async", ratio=20, p_reveal=0.25)),
    ]
    for arm_name, kw in checks:
        for delay in delays:
            for seed, init, role in pairs[:10]:
                mine = run_episode(table, ARM_BY_NAME[arm_name], delay, seed, init, role,
                                   belief_context=belief_context)
                ref = fme.run_fast_episode(table, fme.FastEpisodeParams(
                    delay_a=delay, delay_b=delay, fast_role=role,
                    init_a=init, init_b=init, seed=seed,
                    belief_context=belief_context, **kw))
                assert abs(float(mine["mc"]) - ref["mutual_coop_rate"]) < 1e-12, (arm_name, delay, seed)
                assert abs(float(mine["joint_payoff"]) - ref["joint_payoff_mean"]) < 1e-9, (arm_name, delay, seed)
                assert abs(int(mine["switches_fast"]) / HORIZON - ref["switches_fast"]) < 1e-12, (arm_name, delay, seed)
                assert abs(int(mine["switches_slow"]) / HORIZON - ref["switches_slow"]) < 1e-12, (arm_name, delay, seed)
    print(f"validation vs run_fast_episode ({belief_context}): exact on "
          f"8 arms x {len(delays)} delays x 10 pairs")


# ---------------- statistics ----------------

def paired_stats(diffs: Sequence[float]) -> Dict[str, float]:
    from scipy import stats as _st
    n = len(diffs)
    m = sum(diffs) / n
    var = sum((x - m) ** 2 for x in diffs) / (n - 1)
    sd = math.sqrt(var)
    se = sd / math.sqrt(n)
    if se <= 1e-15:
        return dict(n=n, mean=m, sd=sd, se=se, lo=m, hi=m, p=1.0 if m == 0 else 0.0)
    tcrit = float(_st.t.ppf(0.975, n - 1))
    p = float(2 * _st.t.sf(abs(m / se), n - 1))
    return dict(n=n, mean=m, sd=sd, se=se, lo=m - tcrit * se, hi=m + tcrit * se, p=p)


def holm(pvals: Dict[str, float]) -> Dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out: Dict[str, float] = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, (m - i) * p)
        out[k] = min(1.0, running)
    return out


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-episodes", action="store_true",
                        help="regenerate summaries from existing episodes.csv without rerunning")
    parser.add_argument("--belief-context", choices=("fixed", "legacy"), default="fixed",
                        help="belief-update context (default fixed; legacy reproduces Track B)")
    parser.add_argument("--seed0", type=int, default=SEED0)
    parser.add_argument("--n-pairs", type=int, default=N_PAIRS)
    parser.add_argument("--delays", default=",".join(str(d) for d in DELAYS))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    if out_dir == OUT_DIR and args.belief_context != "legacy" and not args.from_episodes:
        parser.error("refusing to overwrite legacy Track B dir with fixed-belief "
                     "results; pass --out-dir or --belief-context legacy")
    delays = tuple(int(x) for x in args.delays.split(",") if x != "")
    pairs = [(args.seed0 + idx, INIT_PAIRS[idx % 5],
              "A" if (idx // 5) % 2 == 0 else "B") for idx in range(args.n_pairs)]
    global _BELIEF_CONTEXT, _PAIRS
    _BELIEF_CONTEXT = args.belief_context
    _PAIRS = pairs
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.from_episodes:
        with (out_dir / "episodes.csv").open(newline="") as f:
            episodes = []
            for row in csv.DictReader(f):
                ep: Dict[str, object] = dict(row)
                for k in ("delay", "seed", "switches_fast", "switches_slow",
                          "cand_evals_fast", "cand_evals_slow", "distinct_evals_fast",
                          "distinct_evals_slow", "incumbent_evals_fast",
                          "incumbent_evals_slow", "search_rounds_fast", "search_rounds_slow"):
                    ep[k] = int(float(row[k]))
                for k in ("mc", "md", "joint_payoff"):
                    ep[k] = float(row[k])
                episodes.append(ep)
        prev = out_dir / "summary.json"
        elapsed = float(json.loads(prev.read_text())["config"]["elapsed_sec"]) if prev.exists() else 0.0
        print(f"loaded {len(episodes)} episodes from {out_dir / 'episodes.csv'}")
    else:
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        validate_against_fast_engine(table, args.belief_context, delays, pairs)
        tasks = [(str(a["name"]), d, i) for a in ARMS for d in delays for i in range(args.n_pairs)]
        print(f"{len(tasks)} episodes: {len(ARMS)} arms x {len(delays)} delays x {args.n_pairs} pairs")
        with Pool(4, initializer=_init_worker) as pool:
            episodes = pool.map(_task, tasks, chunksize=64)
        elapsed = time.time() - t0
        print(f"episodes done in {elapsed:.1f}s")
        ep_fields = list(episodes[0].keys())
        with (out_dir / "episodes.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ep_fields)
            w.writeheader()
            w.writerows(episodes)

    # index: (arm, delay) -> list of mc aligned with PAIRS order
    mc: Dict[Tuple[str, int], List[float]] = {}
    by_key: Dict[Tuple[str, int], List[Dict[str, object]]] = {}
    for ep in episodes:
        by_key.setdefault((str(ep["arm"]), int(ep["delay"])), []).append(ep)
    for key, rows in by_key.items():
        rows_sorted = sorted(rows, key=lambda r: int(r["seed"]))
        assert [int(r["seed"]) for r in rows_sorted] == [p[0] for p in pairs]
        by_key[key] = rows_sorted
        mc[key] = [float(r["mc"]) for r in rows_sorted]

    # pair-level diffs vs sync reference, exact requested columns
    with (out_dir / "diffs.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seed", "init", "role", "delay", "arm", "mc_async", "mc_sync", "diff"])
        for arm in ARMS:
            name = str(arm["name"])
            for d in delays:
                for i, (seed, init, role) in enumerate(pairs):
                    a = mc[(name, d)][i]
                    s = mc[("sync_both1", d)][i]
                    w.writerow([seed, init, role, d, name, f"{a:.6f}", f"{s:.6f}", f"{a - s:.6f}"])

    def diffs(arm: str, base: str, d: int) -> List[float]:
        return [a - b for a, b in zip(mc[(arm, d)], mc[(base, d)])]

    def mean(vals: Sequence[float]) -> float:
        return sum(vals) / len(vals)

    summary: Dict[str, object] = {
        "config": {
            "pie_R": 1.6, "horizon": HORIZON, "n_pairs_per_cell": args.n_pairs,
            "seed_range": [args.seed0, args.seed0 + args.n_pairs - 1],
            "belief_context": args.belief_context,
            "init_population": "queue4 symmetric pairs " + "/".join(INIT_PAIRS),
            "delays": list(delays), "elapsed_sec": round(elapsed, 1),
            "arms": [{k: (list(v) if isinstance(v, tuple) else v) for k, v in a.items()} for a in ARMS],
        },
        "arm_means": {}, "contrasts": {}, "interactions_d2_minus_d0": {},
    }
    arm_means: Dict[str, object] = {}
    for arm in ARMS:
        name = str(arm["name"])
        entry: Dict[str, object] = {"family": arm["family"]}
        for d in delays:
            rows = by_key[(name, d)]
            entry[f"d{d}"] = {
                "mc_mean": mean(mc[(name, d)]),
                "joint_payoff_mean": mean([float(r["joint_payoff"]) for r in rows]),
                "switches_fast_mean": mean([float(r["switches_fast"]) for r in rows]),
                "switches_slow_mean": mean([float(r["switches_slow"]) for r in rows]),
                "cand_evals_fast_mean": mean([float(r["cand_evals_fast"]) for r in rows]),
                "cand_evals_slow_mean": mean([float(r["cand_evals_slow"]) for r in rows]),
                "cand_evals_fast_min": min(int(r["cand_evals_fast"]) for r in rows),
                "cand_evals_fast_max": max(int(r["cand_evals_fast"]) for r in rows),
                "cand_evals_slow_min": min(int(r["cand_evals_slow"]) for r in rows),
                "cand_evals_slow_max": max(int(r["cand_evals_slow"]) for r in rows),
                "distinct_evals_fast_mean": mean([float(r["distinct_evals_fast"]) for r in rows]),
                "incumbent_evals_fast_mean": mean([float(r["incumbent_evals_fast"]) for r in rows]),
                "incumbent_evals_slow_mean": mean([float(r["incumbent_evals_slow"]) for r in rows]),
                "search_rounds_fast_mean": mean([float(r["search_rounds_fast"]) for r in rows]),
            }
            entry[f"d{d}_vs_sync"] = paired_stats(diffs(name, "sync_both1", d))
            entry[f"d{d}_vs_async20"] = paired_stats(diffs(name, "async20", d))
        inter = [x - y for x, y in zip(diffs(name, "sync_both1", 2), diffs(name, "sync_both1", 0))]
        entry["interaction_vs_sync"] = paired_stats(inter)
        arm_means[name] = entry
    summary["arm_means"] = arm_means

    # declared primary contrast families (Holm within family)
    families: Dict[str, List[Tuple[str, str, int]]] = {
        "equal_compute": (
            [(a, "sync_both1", d) for a in ("async20", "both20", "both10", "staggered20") for d in delays]
            + [(a, b, d) for (a, b) in (("both10", "async20"), ("both20", "async20"),
                                         ("staggered20", "both20"), ("staggered20", "async20"))
               for d in delays]
        ),
        "burst_d2": [(a, b, 2) for (a, b) in (
            ("burst5_honest", "even5"), ("burst20_honest_q20", "async20"),
            ("burst20_honest_q5", "async20"), ("legacy_burst20", "async20"),
            ("legacy_burst20", "sync_both1"), ("cooldown20_aligned_even20", "async20"),
            ("burst20_honest_q20", "cooldown20_aligned_even20"),
            ("burst20_honest_q5", "cooldown5_aligned_even20"),
            ("burst5_honest", "cooldown5_aligned_even5"),
            ("cooldown5_aligned_even20", "async20"),
        )],
        "burst_d0": [(a, b, 0) for (a, b) in (
            ("burst5_honest", "even5"), ("burst20_honest_q20", "async20"),
            ("burst20_honest_q5", "async20"), ("legacy_burst20", "async20"),
            ("legacy_burst20", "sync_both1"), ("cooldown20_aligned_even20", "async20"),
            ("burst20_honest_q20", "cooldown20_aligned_even20"),
            ("burst20_honest_q5", "cooldown5_aligned_even20"),
            ("burst5_honest", "cooldown5_aligned_even5"),
            ("cooldown5_aligned_even20", "async20"),
        )],
        "queue4_d2_vs_async": [
            (a, "async20", 2) for a in (
                "sync_both1", "cooldown_k2", "cooldown_k3", "cooldown_k5", "cooldown_k8",
                "hysteresis_c0.70", "hysteresis_c1.25", "hysteresis_c2.00", "hysteresis_c3.00",
                "entropy_H1.5", "entropy_H2.0", "entropy_H2.3", "entropy_H2.6",
                "legacy_burst20", "reveal_p0.25")
        ],
    }
    contrasts: Dict[str, object] = {}
    for fam, specs in families.items():
        raw = {}
        stats_by_key = {}
        for a, b, d in specs:
            key = f"{a} - {b} @d{d}"
            st = paired_stats(diffs(a, b, d))
            stats_by_key[key] = st
            raw[key] = st["p"]
        adj = holm(raw)
        for key, st in stats_by_key.items():
            st["p_holm_family"] = adj[key]
            st["family"] = fam
        contrasts.update({f"{fam}: {k}": v for k, v in stats_by_key.items()})
    # extra labelled pairwise (unadjusted)
    for a, b, d in [("legacy_burst20", "reveal_p0.25", 2),
                    ("burst20_honest_q5", "reveal_p0.25", 2),
                    ("burst20_honest_q20", "reveal_p0.25", 2),
                    ("legacy_burst20", "hysteresis_c3.00", 2),
                    ("even5", "sync_both1", 2), ("even5", "async20", 2),
                    ("burst5_honest", "sync_both1", 2),
                    ("both20", "both10", 0), ("both20", "both10", 2)]:
        key = f"{a} - {b} @d{d} [unadjusted]"
        contrasts[key] = paired_stats(diffs(a, b, d))
    summary["contrasts"] = contrasts
    summary["interactions_d2_minus_d0"] = {
        name: arm_means[name]["interaction_vs_sync"] for name in arm_means  # type: ignore[index]
    }

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    (out_dir / "config.json").write_text(json.dumps(summary["config"], indent=2))

    # flat arm summary CSV
    with (out_dir / "arm_summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["arm", "family", "delay", "n", "mc_mean", "vs_sync_mean", "vs_sync_lo", "vs_sync_hi",
                    "vs_async20_mean", "vs_async20_lo", "vs_async20_hi", "joint_payoff_mean",
                    "switches_fast_mean", "switches_slow_mean", "cand_evals_fast_mean",
                    "cand_evals_slow_mean", "distinct_evals_fast_mean",
                    "incumbent_evals_fast_mean", "incumbent_evals_slow_mean"])
        for arm in ARMS:
            name = str(arm["name"])
            e = arm_means[name]  # type: ignore[index]
            for d in delays:
                dd, vs, va = e[f"d{d}"], e[f"d{d}_vs_sync"], e[f"d{d}_vs_async20"]  # type: ignore[index]
                w.writerow([name, arm["family"], d, args.n_pairs, f"{dd['mc_mean']:.4f}",
                            f"{vs['mean']:+.4f}", f"{vs['lo']:+.4f}", f"{vs['hi']:+.4f}",
                            f"{va['mean']:+.4f}", f"{va['lo']:+.4f}", f"{va['hi']:+.4f}",
                            f"{dd['joint_payoff_mean']:.3f}", f"{dd['switches_fast_mean']:.2f}",
                            f"{dd['switches_slow_mean']:.2f}", f"{dd['cand_evals_fast_mean']:.1f}",
                            f"{dd['cand_evals_slow_mean']:.1f}", f"{dd['distinct_evals_fast_mean']:.1f}",
                            f"{dd['incumbent_evals_fast_mean']:.1f}", f"{dd['incumbent_evals_slow_mean']:.1f}"])

    print(f"\n{'arm':28s} {'d0 MC':>7s} {'d2 MC':>7s} {'d2-sync':>16s} {'d2-async':>16s} {'candF':>7s} {'candS':>7s}")
    for arm in ARMS:
        name = str(arm["name"])
        e = arm_means[name]  # type: ignore[index]
        vs, va = e["d2_vs_sync"], e["d2_vs_async20"]  # type: ignore[index]
        print(f"{name:28s} {e['d0']['mc_mean']:7.3f} {e['d2']['mc_mean']:7.3f} "  # type: ignore[index]
              f"{vs['mean']:+.3f}[{vs['lo']:+.3f},{vs['hi']:+.3f}] "
              f"{va['mean']:+.3f}[{va['lo']:+.3f},{va['hi']:+.3f}] "
              f"{e['d2']['cand_evals_fast_mean']:7.0f} {e['d2']['cand_evals_slow_mean']:7.0f}")  # type: ignore[index]
    print(f"\nDONE total {time.time() - t0:.1f}s -> {out_dir}")


if __name__ == "__main__":
    main()
