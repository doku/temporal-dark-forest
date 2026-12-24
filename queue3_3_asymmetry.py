"""Queue 3.3: Asymmetric perception delay and asymmetric betrayal stakes.

Part A: (d_fast, d_slow) pairs using native delay_a/delay_b in FastMarkovTable.
Part B: Asymmetric sucker payoff (CD_fast in {0, -1, -2} vs CD_slow = 0) at d in {0, 1, 2}.

LABELS (v4 audit, 2026-12-23):
- Part B stakes are PERCEIVED-ONLY: CD_fast changes only the fast agent's
  planner payoff table; realized rounds still resolve via
  resolve_fixed_pie_round(pie=1.6) for both agents and the outcome is the
  mutual-cooperation rate. It is not a realized asymmetric-payoff game.
- Part B's cloned simulator takes belief_context='fixed' (default;
  hist_self[sr-1-delay]) | 'legacy' (pre-fix hist_self[sr-1], which
  contaminated the archived queue_3_3 results). Part A uses
  fast_markov_engine, already patched the same way (Track A).
"""

from __future__ import annotations

import csv
import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

OUT_DIR = Path("runs/queue_3_3_asymmetry")
INIT_PAIRS = [
    ("ALL_C", "ALL_C"),
    ("ALL_D", "ALL_D"),
    ("TFT", "TFT"),
    ("GENEROUS", "GENEROUS"),
    ("CAUTIOUS", "CAUTIOUS"),
]


def paired_t_pvalue(diffs: List[float]) -> float:
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / max(1, n - 1)
    se = math.sqrt(var / n) if var > 0 else 0.0
    if se == 0.0:
        return 1.0 if mean == 0.0 else 0.0
    return math.erfc(abs(mean / se) / math.sqrt(2.0))


def build_custom_payoff_table(cd_payoff: float, pie: float = 1.6) -> fme.FastMarkovTable:
    """Build FastMarkovTable with custom sucker payoff (CD) while keeping pie=1.6."""
    table = fme.FastMarkovTable(sim.POLICIES, pie=pie)
    base_cc, _, base_dc, base_dd = table.payoffs
    pols = table.policies
    n = table.n
    eff_states = [
        [p.coop_prob(0, 0.02), p.coop_prob(1, 0.02), p.coop_prob(None, 0.02)]
        for p in pols
    ]
    tables: List[List[List[float]]] = [[[0.0] * n for _ in range(n)] for _ in range(9)]
    pay0, pay1, pay2, pay3 = base_cc, cd_payoff, base_dc, base_dd
    for i in range(n):
        ps_all = eff_states[i]
        for j in range(n):
            po_all = eff_states[j]
            pm_0, pm_1, po_0, po_1 = ps_all[0], ps_all[1], po_all[0], po_all[1]
            t0 = (pm_0 * po_0, pm_0 * (1.0 - po_0), (1.0 - pm_0) * po_0, (1.0 - pm_0) * (1.0 - po_0))
            t1 = (pm_1 * po_0, pm_1 * (1.0 - po_0), (1.0 - pm_1) * po_0, (1.0 - pm_1) * (1.0 - po_0))
            t2 = (pm_0 * po_1, pm_0 * (1.0 - po_1), (1.0 - pm_0) * po_1, (1.0 - pm_0) * (1.0 - po_1))
            t3 = (pm_1 * po_1, pm_1 * (1.0 - po_1), (1.0 - pm_1) * po_1, (1.0 - pm_1) * (1.0 - po_1))
            for ml_c in range(3):
                po_i = po_all[ml_c]
                for ol_c in range(3):
                    pm_i = ps_all[ol_c]
                    d0, d1, d2, d3 = pm_i * po_i, pm_i * (1 - po_i), (1 - pm_i) * po_i, (1 - pm_i) * (1 - po_i)
                    total = 0.0
                    disc = 1.0
                    for _ in range(12):
                        total += disc * (d0 * pay0 + d1 * pay1 + d2 * pay2 + d3 * pay3)
                        disc *= 0.95
                        n0 = d0 * t0[0] + d1 * t1[0] + d2 * t2[0] + d3 * t3[0]
                        n1 = d0 * t0[1] + d1 * t1[1] + d2 * t2[1] + d3 * t3[1]
                        n2 = d0 * t0[2] + d1 * t1[2] + d2 * t2[2] + d3 * t3[2]
                        n3 = d0 * t0[3] + d1 * t1[3] + d2 * t2[3] + d3 * t3[3]
                        d0, d1, d2, d3 = n0, n1, n2, n3
                    tables[ml_c * 3 + ol_c][i][j] = total
    table.tables = tables
    return table


def run_asym_stakes_ep(
    table_fast: fme.FastMarkovTable,
    table_slow: fme.FastMarkovTable,
    mode: str,
    delay: int,
    fast_role: str,
    init_a: str,
    init_b: str,
    seed: int,
    belief_context: str = "fixed",
) -> float:
    """One Part-B episode. belief_context: 'fixed' (default) conditions the
    Bayesian update on hist_self[sr-1-delay] (what the opponent had
    received); 'legacy' reproduces the pre-fix hist_self[sr-1] clone.
    Stakes are perceived-only (see module docstring)."""
    sim.belief_context_action([], 0, delay, belief_context)  # validate flag
    pols = table_fast.policies
    n_pol = table_fast.n
    ta = table_fast if fast_role == "A" else table_slow
    tb = table_slow if fast_role == "A" else table_fast

    act_rng_a = random.Random(seed * 1009 + 11)
    act_rng_b = random.Random(seed * 1009 + 23)
    search_rng_a = random.Random(seed * 1009 + 37)
    search_rng_b = random.Random(seed * 1009 + 59)
    order_rng = random.Random(seed * 1009 + 83)

    pol_a = fme.nearest_policy_index(pols, init_a)
    pol_b = fme.nearest_policy_index(pols, init_b)
    post_a = [1.0 / n_pol] * n_pol
    post_b = [1.0 / n_pol] * n_pol
    inbox_a: Dict[int, List[Tuple[int, int]]] = {}
    inbox_b: Dict[int, List[Tuple[int, int]]] = {}
    hist_a: List[int] = []
    hist_b: List[int] = []
    lo_b: Optional[int] = None
    lo_a: Optional[int] = None
    mc = 0

    for t in range(240):
        da = inbox_a.pop(t, ())
        db = inbox_b.pop(t, ())
        post_a = sim.apply_hazard(post_a, 0.08)
        post_b = sim.apply_hazard(post_b, 0.08)
        for sr, ob in da:
            post_a = fme._bayesian_update_fast(post_a, ob, sim.belief_context_action(hist_a, sr, delay, belief_context), pols, 0.02)
            lo_b = ob
        for sr, oa in db:
            post_b = fme._bayesian_update_fast(post_b, oa, sim.belief_context_action(hist_b, sr, delay, belief_context), pols, 0.02)
            lo_a = oa

        ba = sim.scheduled_budget(mode, fast_role == "A", 20, t, "even", n_pol)
        bb = sim.scheduled_budget(mode, fast_role == "B", 20, t, "even", n_pol)

        def pick(tbl: fme.FastMarkovTable, cur: int, post: List[float], bud: int, ml: Optional[int], ol: Optional[int], srng: random.Random) -> int:
            bi = cur
            bv = tbl.eval_policy(cur, cur, post, ml, ol, 0.35)
            for ci in srng.sample(range(n_pol), min(bud, n_pol)):
                v = tbl.eval_policy(ci, cur, post, ml, ol, 0.35)
                if v > bv + 1e-6:
                    bv, bi = v, ci
            return bi

        pol_a = pick(ta, pol_a, post_a, ba, hist_a[-1] if hist_a else None, lo_b, search_rng_a)
        pol_b = pick(tb, pol_b, post_b, bb, hist_b[-1] if hist_b else None, lo_a, search_rng_b)
        aa = pols[pol_a].choose_action(lo_b, 0.02, act_rng_a)
        ab = pols[pol_b].choose_action(lo_a, 0.02, act_rng_b)
        hist_a.append(aa)
        hist_b.append(ab)
        fp.resolve_fixed_pie_round(aa, ab, 1.6, order_rng)
        if aa == sim.COOP and ab == sim.COOP:
            mc += 1
        arr = t + 1 + delay
        inbox_b.setdefault(arr, []).append((t, aa))
        inbox_a.setdefault(arr, []).append((t, ab))

    return mc / 240.0


def main() -> None:
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
    n_pairs = 150

    print("=== Part A: Asymmetric perception delay (d_fast, d_slow), n=150 pairs/cell ===")
    delay_pairs = [(0, 0), (0, 2), (2, 0), (2, 2), (0, 4), (4, 0), (1, 4), (4, 1)]
    delay_rows = []
    for df, ds in delay_pairs:
        diffs = []
        mc_s = mc_a = 0.0
        for idx in range(n_pairs):
            seed = 130000 + idx
            fr = "A" if idx % 2 == 0 else "B"
            ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
            da = df if fr == "A" else ds
            db = ds if fr == "A" else df
            es = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", ratio=20, delay_a=da, delay_b=db, fast_role=fr, init_a=ia, init_b=ib, seed=seed))
            ea = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", ratio=20, delay_a=da, delay_b=db, fast_role=fr, init_a=ia, init_b=ib, seed=seed))
            diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
            mc_s += es["mutual_coop_rate"]
            mc_a += ea["mutual_coop_rate"]
        md = sum(diffs) / n_pairs
        pv = paired_t_pvalue(diffs)
        star = "*" if pv < 0.05 else " "
        delay_rows.append({
            "d_fast": df, "d_slow": ds, "n_pairs": n_pairs,
            "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
            "mean_delta": round(md, 4), "p_raw": round(pv, 6),
        })
        print(f"  d_fast={df}, d_slow={ds} | delta={md:+.4f}{star} (sync={mc_s/n_pairs:.3f}, async={mc_a/n_pairs:.3f}) p={pv:.5f}")

    with (OUT_DIR / "asymmetric_delay_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(delay_rows[0].keys()))
        w.writeheader()
        w.writerows(delay_rows)

    print("\n=== Part B: Asymmetric betrayal stakes (CD_fast vs CD_slow=0.0), n=150 pairs/cell ===")
    base_tbl = table
    stake_rows = []
    for cd_fast in (0.0, -1.0, -2.0):
        tf = base_tbl if cd_fast == 0.0 else build_custom_payoff_table(cd_fast)
        line = []
        for d in (0, 1, 2):
            diffs = []
            mc_s = mc_a = 0.0
            for idx in range(n_pairs):
                seed = 135000 + idx
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                ms = run_asym_stakes_ep(tf, base_tbl, "sync", d, fr, ia, ib, seed)
                ma = run_asym_stakes_ep(tf, base_tbl, "async", d, fr, ia, ib, seed)
                diffs.append(ma - ms)
                mc_s += ms
                mc_a += ma
            md = sum(diffs) / n_pairs
            pv = paired_t_pvalue(diffs)
            star = "*" if pv < 0.05 else " "
            stake_rows.append({
                "cd_fast": cd_fast, "cd_slow": 0.0, "delay": d, "n_pairs": n_pairs,
                "mc_sync": round(mc_s / n_pairs, 4), "mc_async": round(mc_a / n_pairs, 4),
                "mean_delta": round(md, 4), "p_raw": round(pv, 6),
            })
            line.append(f"d={d}:{md:+.3f}{star}(sync={mc_s/n_pairs:.2f})")
        print(f"  CD_fast={cd_fast:+.1f} | " + "  ".join(line))

    with (OUT_DIR / "asymmetric_stakes_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(stake_rows[0].keys()))
        w.writeheader()
        w.writerows(stake_rows)

    elapsed = time.time() - t0
    (OUT_DIR / "summary.json").write_text(json.dumps({"elapsed_sec": round(elapsed, 2), "asym_delay": delay_rows, "asym_stakes": stake_rows}, indent=2))
    print(f"\nDONE in {elapsed:.1f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
