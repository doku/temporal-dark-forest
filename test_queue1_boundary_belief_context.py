"""Regression tests for the queue1/boundary scripts' belief_context wiring.

Covers queue1_3_delay_speed_heatmap, queue1_2_matched_coverage and
balanced_pie_phase_sweep (Track T1, v4 fixed-belief rerun):

1. All three scripts default to belief_context="fixed".
2. belief_context="legacy" with archived parameters reproduces archived
   legacy cell means exactly (queue1_3 d=1/rho=16 headline cell,
   queue1_2 screen 5x5 d=2 cell, balanced-pie R=1.6 d=2 cell).
3. Fixed vs legacy are identical at d=0 and differ at d=2.
4. R in [1.5, 2.0) is one condition: identical expected payoffs and
   bit-identical episodes at R=1.5 vs R=1.8.
5. Sync episodes are independent of rho (justifies the sync cache).

Run: python3 -m unittest test_queue1_boundary_belief_context -v
"""

from __future__ import annotations

import inspect
import unittest

import balanced_pie_phase_sweep as bps
import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp
import queue1_2_matched_coverage as q12
import queue1_3_delay_speed_heatmap as q13


def _fast_pair(table, ratio, delay, seed, idx, belief_context, init_pairs):
    ia, ib = init_pairs[idx % len(init_pairs)]
    role = "A" if idx % 2 == 0 else "B"
    kw = dict(ratio=ratio, delay_a=delay, delay_b=delay, fast_role=role,
              init_a=ia, init_b=ib, seed=seed, belief_context=belief_context)
    es = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", **kw))
    ea = fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", **kw))
    return es, ea


class TestDefaults(unittest.TestCase):
    def test_scripts_default_to_fixed(self):
        for fn in (q13.run_heatmap, q12.run_matched_coverage,
                   bps.run_phase_sweep):
            default = inspect.signature(fn).parameters["belief_context"].default
            self.assertEqual(default, "fixed", fn.__name__)

    def test_default_output_dirs_are_v4(self):
        self.assertEqual(str(q13.OUT_DIR), "runs/v4_queue1_3")
        self.assertEqual(str(q12.OUT_DIR), "runs/v4_queue1_2")
        self.assertEqual(str(bps.OUT_DIR), "runs/v4_balanced_pie")


class TestLegacyReproducesArchive(unittest.TestCase):
    def test_queue1_3_headline_cell_legacy(self):
        # Archived runs/queue_1_3_delay_speed_heatmap: d=1, rho=16,
        # n=120, seeds 70000+, mean_delta=-0.11934, mc_sync=0.5756,
        # mc_async=0.4563.
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        diffs, mc_s, mc_a = [], [], []
        for idx in range(120):
            es, ea = _fast_pair(table, 16, 1, 70000 + idx, idx, "legacy",
                                q13.INIT_PAIRS)
            diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
            mc_s.append(es["mutual_coop_rate"])
            mc_a.append(ea["mutual_coop_rate"])
        self.assertAlmostEqual(sum(diffs) / 120, -0.11934, places=5)
        self.assertAlmostEqual(sum(mc_s) / 120, 0.5756, places=4)
        self.assertAlmostEqual(sum(mc_a) / 120, 0.4563, places=4)

    def test_queue1_2_screen_cell_legacy(self):
        # Archived runs/queue_1_2_matched_coverage screen 5x5 rho=20 d=2:
        # n=80, seeds 50000+, mean_delta=0.05349, mc_sync=0.7197.
        table = fme.FastMarkovTable(fme.build_uniform_grid(5), pie=1.6)
        diffs, mc_s = [], []
        for idx in range(80):
            es, ea = _fast_pair(table, 20, 2, 50000 + idx, idx, "legacy",
                                q12.INIT_PAIRS)
            diffs.append(ea["mutual_coop_rate"] - es["mutual_coop_rate"])
            mc_s.append(es["mutual_coop_rate"])
        self.assertAlmostEqual(sum(diffs) / 80, 0.05349, places=5)
        self.assertAlmostEqual(sum(mc_s) / 80, 0.7197, places=4)

    def test_balanced_pie_cell_legacy(self):
        # Archived runs/balanced_pie_phase_sweep R=1.6 d=2: 25 seeds 0-24
        # x 4 init pairs x 2 roles, delta_coop=-0.0588, sync_coop=0.5475.
        bps._register_pie_grid()
        diffs, mc_s = [], []
        for ia, ib in fp.INIT_PAIRS:
            for role in ("A", "B"):
                for seed in range(25):
                    kw = dict(ratio=20, delay=2, fast_role=role,
                              init_a=ia, init_b=ib, seed=seed)
                    es = fp.run_pie_episode("pie_1.6", "sync",
                                            belief_context="legacy", **kw)
                    ea = fp.run_pie_episode("pie_1.6", "async",
                                            belief_context="legacy", **kw)
                    diffs.append(float(ea["mutual_coop_rate"])
                                 - float(es["mutual_coop_rate"]))
                    mc_s.append(float(es["mutual_coop_rate"]))
        self.assertEqual(len(diffs), 200)
        self.assertAlmostEqual(sum(diffs) / 200, -0.0588, places=4)
        self.assertAlmostEqual(sum(mc_s) / 200, 0.5475, places=4)


class TestFixedVsLegacy(unittest.TestCase):
    def test_identical_at_d0_differ_at_d2_fast_engine(self):
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        for delay, should_match in ((0, True), (2, False)):
            means = {}
            for ctx in ("legacy", "fixed"):
                diffs = []
                for idx in range(20):
                    es, ea = _fast_pair(table, 20, delay, 500000 + idx, idx,
                                        ctx, q13.INIT_PAIRS)
                    diffs.append(ea["mutual_coop_rate"]
                                 - es["mutual_coop_rate"])
                means[ctx] = sum(diffs) / len(diffs)
            if should_match:
                self.assertEqual(means["legacy"], means["fixed"])
            else:
                self.assertNotAlmostEqual(means["legacy"], means["fixed"],
                                          places=3)

    def test_sync_independent_of_rho(self):
        # Justifies caching sync episodes across rho cells.
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        base = dict(mode="sync", delay_a=2, delay_b=2, fast_role="A",
                    init_a="TFT", init_b="TFT", seed=500000,
                    belief_context="fixed")
        a = fme.run_fast_episode(table, fme.FastEpisodeParams(ratio=2, **base))
        b = fme.run_fast_episode(table, fme.FastEpisodeParams(ratio=20, **base))
        self.assertEqual(a, b)


class TestRDegeneracy(unittest.TestCase):
    def test_payoffs_identical_on_1p5_to_2p0(self):
        ref = fp.expected_pie_payoffs(1.6)
        for r_val in (1.5, 1.6, 1.7, 1.8, 1.9, 1.99):
            self.assertEqual(fp.expected_pie_payoffs(r_val), ref, r_val)
        self.assertNotEqual(fp.expected_pie_payoffs(1.4), ref)
        self.assertNotEqual(fp.expected_pie_payoffs(2.0), ref)

    def test_episodes_identical_r1p5_vs_r1p8(self):
        bps._register_pie_grid()
        for mode in ("sync", "async"):
            for seed in (503000, 503001, 503002):
                kw = dict(ratio=20, delay=2, fast_role="A", init_a="TFT",
                          init_b="TFT", seed=seed, belief_context="fixed")
                a = fp.run_pie_episode("pie_1.5", mode, **kw)
                b = fp.run_pie_episode("pie_1.8", mode, **kw)
                for key in ("mutual_coop_rate", "mutual_defect_rate",
                            "squeeze_rate", "joint_payoff_mean"):
                    self.assertEqual(a[key], b[key], (mode, seed, key))


if __name__ == "__main__":
    unittest.main()
