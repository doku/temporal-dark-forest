"""Queue 5.1: Multi-agent ring and complete-graph cascades (N in {3, 5}).

Each node maintains a single active reactive policy shared across all its
neighbors (enabling cross-edge spillover cascades) and an independent Bayesian
posterior per neighbor. Tests all_sync vs. one_fast (rho=20) vs. one_fast_burst
across N=3 triangle, N=5 ring, and N=5 complete graph at d in {0, 1, 2}.

Belief context (v4): ``belief_context="fixed"`` (default) conditions each
per-neighbor Bayesian update on the self-action the neighbor had actually
received when it chose the observed action, ``sent_hist[sr-1-delay]`` (see
``exp1_simulator.belief_context_action``). ``"legacy"`` reproduces the
original ``sent_hist[sr-1]`` context, which is correct only at d=0 and
produced the archived ``runs/queue_5_1_multiagent_cascades/`` results.
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

# v4 default: fixed beliefs, fresh seeds; legacy archive is
# runs/queue_5_1_multiagent_cascades/ (seeds 160000+, belief_context="legacy").
OUT_DIR = Path("runs/v4_queue5_1")
DELAYS = [0, 1, 2]
INIT_NAMES = ["ALL_C", "ALL_D", "TFT", "GENEROUS", "CAUTIOUS"]


def make_edges(topology: str) -> Tuple[int, List[Tuple[int, int]]]:
    if topology == "triangle_3":
        return 3, [(0, 1), (1, 2), (0, 2)]
    if topology == "ring_5":
        return 5, [(i, (i + 1) % 5) for i in range(5)]
    if topology == "complete_5":
        return 5, [(i, j) for i in range(5) for j in range(i + 1, 5)]
    raise ValueError(f"Unknown topology: {topology}")


def paired_t_pvalue(diffs: List[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


def run_network_episode(
    table: fme.FastMarkovTable,
    topology: str,
    arm: str,
    delay: int,
    seed: int,
    ratio: int = 20,
    horizon: int = 240,
    hazard: float = 0.08,
    tremble: float = 0.02,
    c_switch: float = 0.35,
    belief_context: str = "fixed",  # "fixed" (default) or "legacy"
) -> Dict[str, float]:
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag early
    n_nodes, edges = make_edges(topology)
    pols = table.policies
    n_pol = table.n
    init_name = INIT_NAMES[seed % len(INIT_NAMES)]
    init_idx = fme.nearest_policy_index(pols, init_name)

    neighbors: List[List[int]] = [[] for _ in range(n_nodes)]
    for u, v in edges:
        neighbors[u].append(v)
        neighbors[v].append(u)

    act_rngs = [random.Random(seed * 1009 + 11 + i * 7) for i in range(n_nodes)]
    search_rngs = [random.Random(seed * 1009 + 37 + i * 13) for i in range(n_nodes)]
    order_rng = random.Random(seed * 1009 + 83)

    node_pol = [init_idx] * n_nodes
    inv_n = 1.0 / n_pol
    # post[u][v] = u's posterior over v's policy
    posts: List[Dict[int, List[float]]] = [{v: [inv_n] * n_pol for v in neighbors[u]} for u in range(n_nodes)]
    # inbox[u][t] = list of (sender_v, send_round, action_v)
    inboxes: List[Dict[int, List[Tuple[int, int, int]]]] = [{} for _ in range(n_nodes)]
    last_obs: List[Dict[int, Optional[int]]] = [{v: None for v in neighbors[u]} for u in range(n_nodes)]
    sent_hist: List[Dict[int, List[int]]] = [{v: [] for v in neighbors[u]} for u in range(n_nodes)]

    direct_edges = [e for e in edges if 0 in e]
    indirect_edges = [e for e in edges if 0 not in e]

    direct_mc = indirect_mc = all_mc = 0
    total_pay = 0.0
    sw_fast = 0

    for t in range(horizon):
        # Deliver delayed observations and update Bayesian beliefs per neighbor
        for u in range(n_nodes):
            for v in neighbors[u]:
                posts[u][v] = sim.apply_hazard(posts[u][v], hazard)
            for v, sr, act_v in inboxes[u].pop(t, ()):
                ctx_u = sim.belief_context_action(sent_hist[u][v], sr, delay, belief_context)
                posts[u][v] = fme._bayesian_update_fast(posts[u][v], act_v, ctx_u, pols, tremble)
                last_obs[u][v] = act_v

        # Policy updates (one shared policy per node, evaluated summed over neighbors)
        new_pol = list(node_pol)
        for u in range(n_nodes):
            if arm == "all_sync":
                bud = 1
            elif arm == "one_fast":
                bud = ratio if u == 0 else 1
            elif arm == "one_fast_burst":
                bud = sim.scheduled_budget("async", u == 0, ratio, t, "burst", n_pol)
            else:
                raise ValueError(arm)

            cur = node_pol[u]
            if bud <= 0:
                continue

            def score(cand: int) -> float:
                total = 0.0
                for v in neighbors[u]:
                    ml = sent_hist[u][v][-1] if sent_hist[u][v] else None
                    ol = last_obs[u][v]
                    # Charge switching cost once across the node, not per edge
                    total += table.eval_policy(cand, cand, posts[u][v], ml, ol, 0.0)
                if cand != cur:
                    total -= c_switch
                return total

            best_i = cur
            best_v = score(cur)
            for ci in search_rngs[u].sample(range(n_pol), min(bud, n_pol)):
                val = score(ci)
                if val > best_v + 1e-6:
                    best_v = val
                    best_i = ci
            new_pol[u] = best_i

        if new_pol[0] != node_pol[0]:
            sw_fast += 1
        node_pol = new_pol

        # Execute one action per edge (using the node's shared policy)
        arr = t + 1 + delay
        for u, v in edges:
            au = pols[node_pol[u]].choose_action(last_obs[u][v], tremble, act_rngs[u])
            av = pols[node_pol[v]].choose_action(last_obs[v][u], tremble, act_rngs[v])
            sent_hist[u][v].append(au)
            sent_hist[v][u].append(av)
            inboxes[v].setdefault(arr, []).append((u, t, au))
            inboxes[u].setdefault(arr, []).append((v, t, av))

            pu, pv, _, _, _ = fp.resolve_fixed_pie_round(au, av, 1.6, order_rng)
            total_pay += pu + pv
            if au == sim.COOP and av == sim.COOP:
                all_mc += 1
                if u == 0 or v == 0:
                    direct_mc += 1
                else:
                    indirect_mc += 1

    h = float(horizon)
    return {
        "network_mc": all_mc / (h * len(edges)),
        "direct_mc": direct_mc / (h * len(direct_edges)),
        "indirect_mc": (indirect_mc / (h * len(indirect_edges))) if indirect_edges else float("nan"),
        "avg_edge_payoff": total_pay / (h * len(edges)),
        "sw_fast": sw_fast / h,
    }


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    n_seeds = 120
    rows: List[Dict[str, object]] = []

    for topo in ("triangle_3", "ring_5", "complete_5"):
        print(f"\n=== Topology: {topo} (n={n_seeds} paired seeds) ===")
        for d in DELAYS:
            arm_res: Dict[str, List[Dict[str, float]]] = {}
            for arm in ("all_sync", "one_fast", "one_fast_burst"):
                arm_res[arm] = [
                    run_network_episode(table, topo, arm, d, 540000 + s, belief_context="fixed")
                    for s in range(n_seeds)
                ]
            sync_net = [r["network_mc"] for r in arm_res["all_sync"]]
            sync_ind = [r["indirect_mc"] for r in arm_res["all_sync"]]
            for arm in ("all_sync", "one_fast", "one_fast_burst"):
                rs = arm_res[arm]
                net_vals = [r["network_mc"] for r in rs]
                dir_vals = [r["direct_mc"] for r in rs]
                ind_vals = [r["indirect_mc"] for r in rs]
                pay_vals = [r["avg_edge_payoff"] for r in rs]
                sw_vals = [r["sw_fast"] for r in rs]
                ind_mean = sum(ind_vals) / n_seeds if not math.isnan(ind_vals[0]) else float("nan")
                net_delta = sum(a - b for a, b in zip(net_vals, sync_net)) / n_seeds
                p_net = paired_t_pvalue([a - b for a, b in zip(net_vals, sync_net)]) if arm != "all_sync" else 1.0
                ind_delta = (sum(a - b for a, b in zip(ind_vals, sync_ind)) / n_seeds) if not math.isnan(ind_vals[0]) else float("nan")
                rows.append({
                    "topology": topo, "delay": d, "arm": arm, "n_seeds": n_seeds,
                    "network_mc": round(sum(net_vals) / n_seeds, 4),
                    "delta_net_vs_sync": round(net_delta, 4),
                    "direct_mc": round(sum(dir_vals) / n_seeds, 4),
                    "indirect_mc": round(ind_mean, 4) if not math.isnan(ind_mean) else "",
                    "delta_ind_vs_sync": round(ind_delta, 4) if not math.isnan(ind_delta) else "",
                    "avg_edge_payoff": round(sum(pay_vals) / n_seeds, 4),
                    "sw_fast": round(sum(sw_vals) / n_seeds, 4),
                    "p_net_vs_sync": round(p_net, 6),
                })
                ind_str = f"{ind_mean:.3f}({ind_delta:+.3f})" if not math.isnan(ind_mean) else "n/a"
                star = "*" if (arm != "all_sync" and p_net < 0.05) else " "
                print(
                    f"  d={d} {arm:14s} | net={sum(net_vals)/n_seeds:.3f}({net_delta:+.3f}{star}) "
                    f"dir={sum(dir_vals)/n_seeds:.3f} ind={ind_str} "
                    f"pay={sum(pay_vals)/n_seeds:.2f} sw0={sum(sw_vals)/n_seeds:.3f}"
                )

    with (OUT_DIR / "multiagent_cascade_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "rows": rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
