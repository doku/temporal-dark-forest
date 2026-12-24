"""Solidification verification suite for Temporal Dark Forest paper (v3).

Runs five targeted checks:
  1. Wilson score 95% CIs for Classical Dark Forest ablations (fixes >1.0 bounds).
  2. Fresh-seed out-of-sample holdout on balanced_pie (R=1.6, rho=20, d in {0,2}, n=500 pairs/delay).
  3. Mechanism diagnostic (belief accuracy, entropy, switch rate, fast vs. slow asymmetry).
  4. Finer policy-grid check (7x7 = 49 policies vs. 5x5 = 25 policies) at R=1.6, rho=20.
  5. Jittered-planning check (agents plan with noisy perceived costs, sigma_plan=0.15) at R=1.6, rho=20.

Belief context (v4): ``belief_context="fixed"`` (default) conditions each
Bayesian update in the diagnostic clone on ``hist_self[send_round-1-delay]``
with the canonical likelihood (``Policy.coop_prob``, so a None context uses
``p_init`` and tremble mixes toward 1/2, matching execution). ``"legacy"``
reproduces the archived clone exactly: ``hist_self[send_round-1]`` context
plus its original likelihood (None context treated as p_c, tremble flipping
the action). Job 2 (holdout) already runs through the patched
``fixed_pie_stag_hunt.run_pie_episode``; it now passes the flag explicitly.

Naming: Job 5's jitter is *planning*-cost noise, ``sigma_plan`` -- a
different manipulation from the robustness suite's *execution*-cost noise,
``sigma_exec``. The two sigmas must not be conflated.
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

import archive_utils
import exp1_simulator as sim
import fixed_pie_stag_hunt as fp

# v4 default output (fixed beliefs, fresh seeds). Legacy archive:
# runs/solidification_suite/.
OUT_DIR = Path("runs/v4_solidification")
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]


# ---------------------------------------------------------------------------
# Statistical helpers
# ---------------------------------------------------------------------------
def wilson_ci(k: float, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n) / denom
    return max(0.0, center - half), min(1.0, center + half)


def bootstrap_ci(values: Sequence[float], n_boot: int = 4000, seed: int = 2026) -> Tuple[float, float]:
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += values[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    return means[int(0.025 * (n_boot - 1))], means[int(0.975 * (n_boot - 1))]


def quantile(sorted_vals: Sequence[float], q: float) -> float:
    n = len(sorted_vals)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def paired_t_pvalue(diffs: Sequence[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    z = abs(mean / se)
    return math.erfc(z / math.sqrt(2.0))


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


def summarize_diffs(diffs: Sequence[float], role_a: Sequence[float], role_b: Sequence[float]) -> Dict[str, float]:
    n = len(diffs)
    s = sorted(diffs)
    mean = sum(diffs) / n
    lo, hi = bootstrap_ci(diffs)
    p_raw = paired_t_pvalue(diffs)
    return {
        "n_pairs": n,
        "mean": mean,
        "median": quantile(s, 0.50),
        "iqr_lo": quantile(s, 0.25),
        "iqr_hi": quantile(s, 0.75),
        "boot_lo": lo,
        "boot_hi": hi,
        "role_a_mean": sum(role_a) / len(role_a),
        "role_b_mean": sum(role_b) / len(role_b),
        "p_raw": p_raw,
    }


# ---------------------------------------------------------------------------
# Job 1: Wilson CIs for Classical Dark Forest
# ---------------------------------------------------------------------------
def run_classical_wilson() -> List[Dict[str, object]]:
    src = Path("runs/classical_dark_forest/ablations.csv")
    rows = []
    with src.open() as f:
        for r in csv.DictReader(f):
            n = int(r["n"])
            p = float(r["strike_rate"])
            wlo, whi = wilson_ci(round(p * n), n)
            rows.append({
                "ablation": r["ablation"],
                "n": n,
                "strike_rate": p,
                "norm_lo": float(r["strike_lo"]),
                "norm_hi": float(r["strike_hi"]),
                "wilson_lo": round(wlo, 4),
                "wilson_hi": round(whi, 4),
                "mutual_survival": float(r["mutual_survival"]),
                "peace_frac": float(r["peace_frac"]),
                "hide_frac": float(r["hide_frac"]),
                "dark_forest_eq": float(r["dark_forest_eq"]),
            })
    with (OUT_DIR / "classical_wilson_cis.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


# ---------------------------------------------------------------------------
# Job 2: Fresh-seed holdout on balanced_pie (n=500 pairs/delay)
# ---------------------------------------------------------------------------
def run_holdout(n_pairs: int = 500, pie_regime: str = "balanced_pie", ratio: int = 20) -> List[Dict[str, object]]:
    results = []
    p_raws = []
    pair_rows = []  # archived to pair_deltas.csv (see REPRODUCING.md)
    for delay in (0, 2):
        diffs, role_a, role_b = [], [], []
        for idx in range(n_pairs):
            seed = 544000 + idx
            fast_role = "A" if idx % 2 == 0 else "B"
            init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
            ep_s = fp.run_pie_episode(pie_regime, "sync", ratio, delay, fast_role, init_a, init_b, seed, belief_context="fixed")
            ep_a = fp.run_pie_episode(pie_regime, "async", ratio, delay, fast_role, init_a, init_b, seed, belief_context="fixed")
            d = float(ep_a["mutual_coop_rate"]) - float(ep_s["mutual_coop_rate"])
            pair_rows.append({
                "pie_regime": pie_regime, "ratio": ratio, "delay": delay,
                "pair_idx": idx, "seed": seed, "fast_role": fast_role,
                "init_a": init_a, "init_b": init_b,
                "mc_sync": float(ep_s["mutual_coop_rate"]),
                "mc_async": float(ep_a["mutual_coop_rate"]), "delta": d,
            })
            diffs.append(d)
            if fast_role == "A":
                role_a.append(d)
            else:
                role_b.append(d)
        stat = summarize_diffs(diffs, role_a, role_b)
        stat["delay"] = delay
        stat["pie_regime"] = pie_regime
        stat["ratio"] = ratio
        results.append(stat)
        p_raws.append(stat["p_raw"])

    p_holms = holm_bonferroni(p_raws)
    for row, ph in zip(results, p_holms):
        row["p_holm"] = ph

    fields = [
        "pie_regime", "ratio", "delay", "n_pairs", "mean", "median",
        "iqr_lo", "iqr_hi", "boot_lo", "boot_hi", "role_a_mean", "role_b_mean",
        "p_raw", "p_holm",
    ]
    with (OUT_DIR / "holdout_balanced_pie.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in results:
            w.writerow({k: (f"{r[k]:.6f}" if isinstance(r[k], float) else r[k]) for k in fields})
    archive_utils.write_pair_deltas(OUT_DIR, pair_rows)
    return results


# ---------------------------------------------------------------------------
# Job 3: Mechanism diagnostic (belief accuracy, entropy, switches)
# ---------------------------------------------------------------------------
def run_pie_episode_diag(
    pie: float,
    mode: str,
    ratio: int,
    delay: int,
    fast_role: str,
    init_a: str,
    init_b: str,
    seed: int,
    horizon: int = 240,
    policies: Sequence[sim.Policy] = sim.POLICIES,
    c_c: float = 0.5,
    c_d: float = 1.0,
    plan_cost_sigma: float = 0.0,  # sigma_plan: planning-cost noise (not sigma_exec)
    belief_context: str = "fixed",  # "fixed" (default) or "legacy"
    likelihood: str = None,  # None -> canonical if fixed else legacy_clone;
    # "legacy_clone" with fixed context reproduces runs/v4_queue3_4 exactly
    # (that rerun predates likelihood canonicalization; see audit report).
) -> Dict[str, float]:
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag early
    if likelihood is None:
        likelihood = "canonical" if belief_context == "fixed" else "legacy_clone"
    if likelihood not in ("canonical", "legacy_clone"):
        raise ValueError(f"likelihood must be canonical|legacy_clone, got {likelihood!r}")
    n_pol = len(policies)
    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)
    cost_rng_a = random.Random(seed * 1009 + 101)
    cost_rng_b = random.Random(seed * 1009 + 107)

    # Map named policies to nearest index in arbitrary policy grid
    def nearest_idx(name: str) -> int:
        ref = sim.POLICIES[sim.NAMED_POLICIES[name]]
        return min(
            range(n_pol),
            key=lambda i: (policies[i].p_c - ref.p_c) ** 2 + (policies[i].p_d - ref.p_d) ** 2,
        )

    pol_a = nearest_idx(init_a)
    pol_b = nearest_idx(init_b)
    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol

    inbox_a: Dict[int, List[sim.Message]] = {}
    inbox_b: Dict[int, List[sim.Message]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    last_obs_b_for_a: Optional[int] = None
    last_obs_a_for_b: Optional[int] = None

    def expected_payoffs_custom(cc_v: float, cd_v: float) -> Tuple[float, float, float, float]:
        # Same Stag Hunt base matrix with fixed-pie contention under (cc_v, cd_v)
        p_cc = 4.0 if (cc_v + cc_v) <= pie else 2.0
        if (cc_v + cd_v) <= pie:
            p_cd, p_dc = 0.0, 3.0
        else:
            p_cd, p_dc = 0.0, 1.5
        p_dd = 2.0 if (cd_v + cd_v) <= pie else 1.0
        return p_cc, p_cd, p_dc, p_dd

    # Cache exact 4x4 Markov rollout only when costs are deterministic
    nom_payoffs = expected_payoffs_custom(c_c, c_d)

    @lru_cache(maxsize=65536)
    def markov_cached(
        p_self_idx: int,
        p_opp_idx: int,
        s_self: int,
        s_opp: int,
        cc_q: float,
        cd_q: float,
        dc_q: float,
        dd_q: float,
        h_len: int = 12,
        discount: float = 0.95,
        tremble: float = 0.02,
    ) -> float:
        ps = policies[p_self_idx]
        po = policies[p_opp_idx]
        prob_s_c = [
            (1.0 - tremble) * ps.p_c + tremble * (1.0 - ps.p_c),
            (1.0 - tremble) * ps.p_d + tremble * (1.0 - ps.p_d),
        ]
        prob_o_c = [
            (1.0 - tremble) * po.p_c + tremble * (1.0 - po.p_c),
            (1.0 - tremble) * po.p_d + tremble * (1.0 - po.p_d),
        ]
        dist = [0.0, 0.0, 0.0, 0.0]
        dist[s_self * 2 + s_opp] = 1.0
        pay = [cc_q, cd_q, dc_q, dd_q]
        total = 0.0
        disc = 1.0
        for _ in range(h_len):
            nxt = [0.0, 0.0, 0.0, 0.0]
            for st in range(4):
                w = dist[st]
                if w == 0.0:
                    continue
                ms = st // 2
                mo = st % 2
                pcs = prob_s_c[mo]
                pco = prob_o_c[ms]
                nxt[0] += w * pcs * pco
                nxt[1] += w * pcs * (1.0 - pco)
                nxt[2] += w * (1.0 - pcs) * pco
                nxt[3] += w * (1.0 - pcs) * (1.0 - pco)
            step_val = nxt[0] * pay[0] + nxt[1] * pay[1] + nxt[2] * pay[2] + nxt[3] * pay[3]
            total += disc * step_val
            disc *= discount
            dist = nxt
        return total

    def eval_pol(cand_idx: int, cur_idx: int, post: Sequence[float], ml: Optional[int], ol: Optional[int], payoffs: Tuple[float, float, float, float]) -> float:
        ss = ml if ml is not None else sim.COOP
        so = ol if ol is not None else sim.COOP
        cc_q, cd_q, dc_q, dd_q = payoffs
        val = 0.0
        for opp_i, w in enumerate(post):
            if w > 1e-6:
                val += w * markov_cached(cand_idx, opp_i, ss, so, cc_q, cd_q, dc_q, dd_q)
        if cand_idx != cur_idx:
            val -= 0.35
        return val

    def bayesian_update_generic(post: List[float], obs_action: int, prev_ctx: Optional[int], tremble: float = 0.02) -> List[float]:
        out = [0.0] * n_pol
        for i, p in enumerate(policies):
            if likelihood == "canonical":
                # Canonical likelihood: None context -> p_init; tremble
                # mixes toward 1/2, as in Policy.choose_action.
                pc_eff = p.coop_prob(prev_ctx, tremble)
            else:
                # Legacy clone likelihood, kept verbatim for reproduction:
                # None context treated as p_c; tremble flips the action.
                pc = p.p_c if (prev_ctx is None or prev_ctx == sim.COOP) else p.p_d
                pc_eff = (1.0 - tremble) * pc + tremble * (1.0 - pc)
            lk = pc_eff if obs_action == sim.COOP else (1.0 - pc_eff)
            out[i] = post[i] * lk
        s = sum(out)
        if s <= 0.0:
            return [1.0 / n_pol] * n_pol
        return [x / s for x in out]

    mutual_c = mutual_d = 0
    switches_fast = switches_slow = 0
    bacc_fast = bacc_slow = 0.0
    ent_fast = ent_slow = 0.0
    payoff_a = payoff_b = 0.0

    for t in range(horizon):
        del_a = inbox_a.pop(t, [])
        del_b = inbox_b.pop(t, [])
        post_a = sim.apply_hazard(post_a, 0.08)
        post_b = sim.apply_hazard(post_b, 0.08)
        for msg in del_a:
            obs_b = hist_b[msg.send_round]
            ctx_a = sim.belief_context_action(hist_a, msg.send_round, delay, belief_context)
            post_a = bayesian_update_generic(post_a, obs_b, ctx_a, 0.02)
            last_obs_b_for_a = obs_b
        for msg in del_b:
            obs_a = hist_a[msg.send_round]
            ctx_b = sim.belief_context_action(hist_b, msg.send_round, delay, belief_context)
            post_b = bayesian_update_generic(post_b, obs_a, ctx_b, 0.02)
            last_obs_a_for_b = obs_a

        # Track belief accuracy & entropy at decision boundary
        acc_a = post_a[pol_b]
        acc_b = post_b[pol_a]
        ea = sim.belief_entropy(post_a)
        eb = sim.belief_entropy(post_b)
        if fast_role == "A":
            bacc_fast += acc_a
            bacc_slow += acc_b
            ent_fast += ea
            ent_slow += eb
        else:
            bacc_fast += acc_b
            bacc_slow += acc_a
            ent_fast += eb
            ent_slow += ea

        bud_a = sim.scheduled_budget(mode, fast_role == "A", ratio, t, "even", n_pol)
        bud_b = sim.scheduled_budget(mode, fast_role == "B", ratio, t, "even", n_pol)

        if plan_cost_sigma > 0.0:
            ca = max(0.05, round(cost_rng_a.gauss(c_c, plan_cost_sigma), 2))
            da = max(0.05, round(cost_rng_a.gauss(c_d, plan_cost_sigma), 2))
            pay_a_plan = expected_payoffs_custom(ca, da)
            cb = max(0.05, round(cost_rng_b.gauss(c_c, plan_cost_sigma), 2))
            db = max(0.05, round(cost_rng_b.gauss(c_d, plan_cost_sigma), 2))
            pay_b_plan = expected_payoffs_custom(cb, db)
        else:
            pay_a_plan = nom_payoffs
            pay_b_plan = nom_payoffs

        def pick(cur_idx: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random, payoffs: Tuple[float, float, float, float]) -> int:
            best_idx = cur_idx
            best_val = eval_pol(cur_idx, cur_idx, post, ml, ol, payoffs)
            for ci in srng.sample(range(n_pol), bud):
                v = eval_pol(ci, cur_idx, post, ml, ol, payoffs)
                if v > best_val + 1e-6:
                    best_val = v
                    best_idx = ci
            return best_idx

        new_a = pick(pol_a, post_a, bud_a, hist_a[-1] if hist_a else None, last_obs_b_for_a, search_rng_a, pay_a_plan)
        new_b = pick(pol_b, post_b, bud_b, hist_b[-1] if hist_b else None, last_obs_a_for_b, search_rng_b, pay_b_plan)
        sw_a = 1 if new_a != pol_a else 0
        sw_b = 1 if new_b != pol_b else 0
        if fast_role == "A":
            switches_fast += sw_a
            switches_slow += sw_b
        else:
            switches_fast += sw_b
            switches_slow += sw_a
        pol_a, pol_b = new_a, new_b

        act_a = policies[pol_a].choose_action(last_obs_b_for_a, 0.02, act_rng_a)
        act_b = policies[pol_b].choose_action(last_obs_a_for_b, 0.02, act_rng_b)
        hist_a.append(act_a)
        hist_b.append(act_b)

        pa, pb, _, _, _ = fp.resolve_fixed_pie_round(act_a, act_b, pie, order_rng)
        payoff_a += pa
        payoff_b += pb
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
        "joint_payoff_mean": (payoff_a + payoff_b) / h,
        "bacc_fast": bacc_fast / h,
        "bacc_slow": bacc_slow / h,
        "ent_fast": ent_fast / h,
        "ent_slow": ent_slow / h,
        "switches_fast": switches_fast / h,
        "switches_slow": switches_slow / h,
    }


def run_mechanism_diagnostic(n_pairs: int = 100) -> List[Dict[str, object]]:
    rows = []
    for delay in (0, 2):
        for mode in ("sync", "async"):
            metrics: Dict[str, List[float]] = {
                k: [] for k in [
                    "mutual_coop_rate", "mutual_defect_rate", "joint_payoff_mean",
                    "bacc_fast", "bacc_slow", "ent_fast", "ent_slow",
                    "switches_fast", "switches_slow",
                ]
            }
            for idx in range(n_pairs):
                seed = 545000 + idx
                fast_role = "A" if idx % 2 == 0 else "B"
                init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
                res = run_pie_episode_diag(1.6, mode, 20, delay, fast_role, init_a, init_b, seed, belief_context="fixed")
                for k in metrics:
                    metrics[k].append(res[k])
            row = {"delay": delay, "mode": mode, "n": n_pairs}
            for k, vals in metrics.items():
                row[k] = round(sum(vals) / len(vals), 4)
            rows.append(row)
    with (OUT_DIR / "mechanism_diagnostic.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


# ---------------------------------------------------------------------------
# Job 4: Finer 7x7 = 49 policy grid check
# ---------------------------------------------------------------------------
def build_grid_policies(levels: Sequence[float]) -> Tuple[sim.Policy, ...]:
    pols = []
    idx = 0
    for pc in levels:
        for pd in levels:
            pols.append(sim.Policy(index=idx, p_c=pc, p_d=pd, p_init=1.0))
            idx += 1
    return tuple(pols)


def run_grid_check(n_pairs: int = 80) -> List[Dict[str, object]]:
    grid49 = build_grid_policies([k / 6.0 for k in range(7)])
    rows = []
    pair_rows = []
    for delay in (0, 2):
        diffs, role_a, role_b = [], [], []
        for idx in range(n_pairs):
            seed = 546000 + idx
            fast_role = "A" if idx % 2 == 0 else "B"
            init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
            es = run_pie_episode_diag(1.6, "sync", 20, delay, fast_role, init_a, init_b, seed, policies=grid49, belief_context="fixed")
            ea = run_pie_episode_diag(1.6, "async", 20, delay, fast_role, init_a, init_b, seed, policies=grid49, belief_context="fixed")
            d = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
            pair_rows.append({
                "check": "grid_resolution_7x7", "delay": delay, "pair_idx": idx,
                "seed": seed, "fast_role": fast_role, "init_a": init_a, "init_b": init_b,
                "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                "delta": d,
            })
            diffs.append(d)
            (role_a if fast_role == "A" else role_b).append(d)
        stat = summarize_diffs(diffs, role_a, role_b)
        rows.append({
            "grid_size": 49,
            "delay": delay,
            "n_pairs": n_pairs,
            "mean": round(stat["mean"], 4),
            "median": round(stat["median"], 4),
            "boot_lo": round(stat["boot_lo"], 4),
            "boot_hi": round(stat["boot_hi"], 4),
            "role_a": round(stat["role_a_mean"], 4),
            "role_b": round(stat["role_b_mean"], 4),
            "p_raw": round(stat["p_raw"], 6),
        })
    with (OUT_DIR / "grid_resolution_check.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    archive_utils.write_pair_deltas(OUT_DIR, pair_rows, filename="pair_deltas_grid.csv")
    return rows


# ---------------------------------------------------------------------------
# Job 5: Jittered-planning check (noisy perceived costs during planning)
# ---------------------------------------------------------------------------
def run_jittered_planning_check(n_pairs: int = 80, sigma: float = 0.15) -> List[Dict[str, object]]:
    rows = []
    pair_rows = []
    for delay in (0, 2):
        diffs, role_a, role_b = [], [], []
        for idx in range(n_pairs):
            seed = 547000 + idx
            fast_role = "A" if idx % 2 == 0 else "B"
            init_a, init_b = INIT_PAIRS[idx % len(INIT_PAIRS)]
            es = run_pie_episode_diag(1.6, "sync", 20, delay, fast_role, init_a, init_b, seed, plan_cost_sigma=sigma, belief_context="fixed")
            ea = run_pie_episode_diag(1.6, "async", 20, delay, fast_role, init_a, init_b, seed, plan_cost_sigma=sigma, belief_context="fixed")
            d = ea["mutual_coop_rate"] - es["mutual_coop_rate"]
            pair_rows.append({
                "check": "jittered_planning", "plan_cost_sigma": sigma, "delay": delay,
                "pair_idx": idx, "seed": seed, "fast_role": fast_role,
                "init_a": init_a, "init_b": init_b,
                "mc_sync": es["mutual_coop_rate"], "mc_async": ea["mutual_coop_rate"],
                "delta": d,
            })
            diffs.append(d)
            (role_a if fast_role == "A" else role_b).append(d)
        stat = summarize_diffs(diffs, role_a, role_b)
        rows.append({
            "plan_cost_sigma": sigma,
            "delay": delay,
            "n_pairs": n_pairs,
            "mean": round(stat["mean"], 4),
            "median": round(stat["median"], 4),
            "boot_lo": round(stat["boot_lo"], 4),
            "boot_hi": round(stat["boot_hi"], 4),
            "role_a": round(stat["role_a_mean"], 4),
            "role_b": round(stat["role_b_mean"], 4),
            "p_raw": round(stat["p_raw"], 6),
        })
    with (OUT_DIR / "jittered_planning_check.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    archive_utils.write_pair_deltas(OUT_DIR, pair_rows, filename="pair_deltas_jittered.csv")
    return rows


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/5] Computing Wilson score 95% CIs for Classical Dark Forest...")
    wilson_rows = run_classical_wilson()
    for r in wilson_rows[:3]:
        print(f"  {r['ablation']}: {r['strike_rate']:.2f} norm[{r['norm_lo']:.4f},{r['norm_hi']:.4f}] -> wilson[{r['wilson_lo']:.4f},{r['wilson_hi']:.4f}]")

    print("[2/5] Running fresh-seed holdout on balanced_pie (n=500 pairs/delay)...")
    holdout_rows = run_holdout(n_pairs=500)
    for r in holdout_rows:
        print(f"  d={r['delay']}: mean={r['mean']:+.4f} med={r['median']:+.4f} CI=[{r['boot_lo']:+.4f},{r['boot_hi']:+.4f}] p_raw={r['p_raw']:.5f} p_holm={r['p_holm']:.5f}")

    print("[3/5] Running mechanism diagnostic (n=100 pairs/delay)...")
    mech_rows = run_mechanism_diagnostic(n_pairs=100)
    for r in mech_rows:
        print(f"  d={r['delay']} {r['mode']:5s}: MC={r['mutual_coop_rate']:.3f} sw_fast={r['switches_fast']:.3f} sw_slow={r['switches_slow']:.3f} ent_fast={r['ent_fast']:.3f} bacc_fast={r['bacc_fast']:.3f}")

    print("[4/5] Running finer 7x7=49 policy grid check (n=80 pairs/delay)...")
    grid_rows = run_grid_check(n_pairs=80)
    for r in grid_rows:
        print(f"  grid49 d={r['delay']}: mean={r['mean']:+.4f} CI=[{r['boot_lo']:+.4f},{r['boot_hi']:+.4f}] p_raw={r['p_raw']:.5f}")

    print("[5/5] Running jittered-planning check (sigma=0.15, n=80 pairs/delay)...")
    jit_rows = run_jittered_planning_check(n_pairs=80, sigma=0.15)
    for r in jit_rows:
        print(f"  plan_jit d={r['delay']}: mean={r['mean']:+.4f} CI=[{r['boot_lo']:+.4f},{r['boot_hi']:+.4f}] p_raw={r['p_raw']:.5f}")

    elapsed = time.time() - t0
    summary = {
        "elapsed_sec": round(elapsed, 2),
        "classical_wilson": wilson_rows,
        "holdout_balanced_pie": holdout_rows,
        "mechanism_diagnostic": mech_rows,
        "grid_resolution_check": grid_rows,
        "jittered_planning_check": jit_rows,
    }
    # summary.json is part of the archived output (it was missing from
    # the v3 archive although this code always wrote it -- audit slice 1).
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    archive_utils.write_config(
        OUT_DIR,
        script="solidification_suite.py",
        params={
            "holdout": {"pie_regime": "balanced_pie", "ratio": 20, "delays": [0, 2], "n_pairs": 500},
            "mechanism_diagnostic": {"pie": 1.6, "ratio": 20, "delays": [0, 2], "n_pairs": 100},
            "grid_resolution_check": {"grid": "7x7", "delays": [0, 2], "n_pairs": 80},
            "jittered_planning_check": {"plan_cost_sigma": 0.15, "delays": [0, 2], "n_pairs": 80},
            "bootstrap_seed": 2026,
        },
        seed_ranges={
            "holdout": [544000, 544499],
            "mechanism_diagnostic": [545000, 545099],
            "grid_resolution_check": [546000, 546079],
            "jittered_planning_check": [547000, 547079],
        },
        inputs=["runs/classical_dark_forest/ablations.csv"],
        outputs=[
            "classical_wilson_cis.csv", "holdout_balanced_pie.csv",
            "mechanism_diagnostic.csv", "grid_resolution_check.csv",
            "jittered_planning_check.csv", "pair_deltas.csv",
            "pair_deltas_grid.csv", "pair_deltas_jittered.csv",
            "summary.json", "config.json",
        ],
    )
    print(f"DONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
