"""Regression tests: belief_context flag in the queue2 / queue3.4 clones.

Per clone (queue2_1 continuous, queue2_2 memory-1, queue2_3 asymmetric
hazard, solidification diag behind queue3_4):
  * default == "fixed"
  * d=0: fixed == legacy exactly (fix is a no-op at zero delay)
  * d=2: legacy reproduces the pinned pre-fix episode values, fixed differs
  * bogus flag raises ValueError
Legacy pins were captured from the patched code in legacy mode, which is
formula-identical to the pre-patch hist_self[sr-1] context.
Run: python3 -m unittest test_belief_context_queue2 -v
"""
import unittest

import exp1_simulator as sim
import fast_markov_engine as fme
import queue2_1_continuous_policies as q21
import queue2_2_memory1_strategies as q22
import queue2_3_belief_stress_test as q23
import solidification_suite as ss


class TestQueue21(unittest.TestCase):
    def ep(self, d, bc=None):
        kw = {} if bc is None else {"belief_context": bc}
        return q21.run_cont_episode(0.5, "async", d, "A", (1.0, 0.0), (1.0, 0.0),
                                    12345, horizon=60, **kw)

    def test_default_is_fixed(self):
        self.assertEqual(self.ep(2), self.ep(2, "fixed"))

    def test_d0_noop(self):
        self.assertEqual(self.ep(0, "legacy"), self.ep(0, "fixed"))

    def test_d2_legacy_pin_and_fixed_differs(self):
        leg = self.ep(2, "legacy")
        self.assertAlmostEqual(leg["mutual_coop_rate"], 0.9333333333333333)
        self.assertAlmostEqual(leg["sw_fast"], 0.1)
        self.assertAlmostEqual(leg["jump_fast"], 0.04174304664546278)
        self.assertNotEqual(leg, self.ep(2, "fixed"))

    def test_bogus_raises(self):
        with self.assertRaises(ValueError):
            self.ep(2, "bogus")


class TestQueue22(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = q22.build_mem1_table()

    def ep(self, d, bc=None, adaptive=True):
        kw = {} if bc is None else {"belief_context": bc}
        return q22.run_mem1_episode(self.tables, "async", d, "A", 2, 2, 12345,
                                    horizon=120, adaptive=adaptive, **kw)

    def test_default_is_fixed(self):
        self.assertEqual(self.ep(2), self.ep(2, "fixed"))

    def test_d0_noop(self):
        self.assertEqual(self.ep(0, "legacy"), self.ep(0, "fixed"))

    def test_d2_legacy_pin_and_fixed_differs(self):
        leg = self.ep(2, "legacy")
        self.assertAlmostEqual(leg["mutual_coop_rate"], 0.9416666666666667)
        self.assertAlmostEqual(leg["sw_fast"], 0.05)
        self.assertNotEqual(leg, self.ep(2, "fixed"))

    def test_self_play_has_no_beliefs(self):
        # Part A (adaptive=False): flag must not change anything at any delay.
        self.assertEqual(self.ep(2, "legacy", adaptive=False),
                         self.ep(2, "fixed", adaptive=False))

    def test_bogus_raises(self):
        with self.assertRaises(ValueError):
            self.ep(2, "bogus")


class TestQueue23Asym(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)

    def ep(self, d, bc=None):
        kw = {} if bc is None else {"belief_context": bc}
        return q23.run_asym_hazard_episode(self.table, "async", d, "A", "TFT", "TFT",
                                           12345, 0.25, 0.02, horizon=120, **kw)

    def test_default_is_fixed(self):
        self.assertEqual(self.ep(2), self.ep(2, "fixed"))

    def test_d0_noop(self):
        self.assertEqual(self.ep(0, "legacy"), self.ep(0, "fixed"))

    def test_d2_legacy_pin_and_fixed_differs(self):
        leg = self.ep(2, "legacy")
        self.assertAlmostEqual(leg["mutual_coop_rate"], 0.5083333333333333)
        self.assertAlmostEqual(leg["switches_fast"], 0.3416666666666667)
        fix = self.ep(2, "fixed")
        self.assertAlmostEqual(fix["mutual_coop_rate"], 0.925)
        self.assertNotEqual(leg, fix)

    def test_bogus_raises(self):
        with self.assertRaises(ValueError):
            self.ep(2, "bogus")


class TestQueue34Diag(unittest.TestCase):
    """queue3_4's simulator is solidification_suite.run_pie_episode_diag."""

    def ep(self, d, bc=None, sigma_plan=0.15):
        kw = {} if bc is None else {"belief_context": bc}
        return ss.run_pie_episode_diag(1.6, "async", 20, d, "A", "TFT", "TFT",
                                       12345, horizon=120,
                                       plan_cost_sigma=sigma_plan, **kw)

    def test_default_is_fixed(self):
        self.assertEqual(self.ep(2), self.ep(2, "fixed"))

    def test_d0_noop(self):
        # Context fix is a no-op at d=0 holding likelihood fixed; the
        # integrated default also canonicalizes the clone likelihood
        # (T5), so compare against fixed+legacy_clone (queue3_4 mode).
        leg = self.ep(0, "legacy")
        fix_clone = ss.run_pie_episode_diag(
            1.6, "async", 20, 0, "A", "TFT", "TFT", 12345, horizon=120,
            plan_cost_sigma=0.15, belief_context="fixed",
            likelihood="legacy_clone")
        self.assertEqual(leg, fix_clone)

    def test_d2_legacy_pin_and_fixed_differs(self):
        leg = self.ep(2, "legacy")
        self.assertAlmostEqual(leg["mutual_coop_rate"], 0.6166666666666667)
        self.assertAlmostEqual(leg["switches_fast"], 0.24166666666666666)
        fix = self.ep(2, "fixed")
        self.assertAlmostEqual(fix["mutual_coop_rate"], 0.9333333333333333)
        self.assertNotEqual(leg, fix)

    def test_bogus_raises(self):
        with self.assertRaises(ValueError):
            self.ep(2, "bogus")


if __name__ == "__main__":
    unittest.main()
