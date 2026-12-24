"""Belief-context regression tests for the cloned simulators (Track T5, v4).

Covers queue5_1_multiagent_ring, robustness_pipeline,
solidification_suite (diagnostic clone), and resource_game_experiment.
Each clone must: default to belief_context="fixed", reject bogus values,
reproduce its pre-patch (legacy) numbers exactly under "legacy", and
coincide fixed==legacy at d=0 where the context formulas coincide
(queue5 / robustness; the solidification diagnostic and resource game
also fix a likelihood/NOOP-context detail that applies at d=0 too, so
there only the context-round selection is asserted identical at d=0).
"""

import inspect
import unittest

import exp1_simulator as sim
import fast_markov_engine as fme
import queue5_1_multiagent_ring as q5
import resource_game_experiment as rge
import robustness_pipeline as rp
import solidification_suite as sol


class TestQueue5BeliefContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)

    def test_default_is_fixed(self):
        sig = inspect.signature(q5.run_network_episode)
        self.assertEqual(sig.parameters["belief_context"].default, "fixed")

    def test_legacy_reproduces_prepatch(self):
        r = q5.run_network_episode(
            self.table, "triangle_3", "one_fast", 2, 160000,
            belief_context="legacy",
        )
        self.assertEqual(r["network_mc"], 0.8611111111111112)
        self.assertEqual(r["indirect_mc"], 0.8125)

    def test_d0_identity_and_d2_difference(self):
        kw = dict(topology="ring_5", arm="one_fast", seed=540000)
        legacy0 = q5.run_network_episode(self.table, delay=0, belief_context="legacy", **kw)
        fixed0 = q5.run_network_episode(self.table, delay=0, belief_context="fixed", **kw)
        self.assertEqual(legacy0, fixed0)
        legacy2 = q5.run_network_episode(
            self.table, "triangle_3", "one_fast", 2, 160000, belief_context="legacy")
        fixed2 = q5.run_network_episode(
            self.table, "triangle_3", "one_fast", 2, 160000, belief_context="fixed")
        self.assertNotEqual(legacy2["network_mc"], fixed2["network_mc"])

    def test_bogus_rejected(self):
        with self.assertRaises(ValueError):
            q5.run_network_episode(
                self.table, "ring_5", "one_fast", 2, 540000,
                belief_context="bogus")


class TestRobustnessBeliefContext(unittest.TestCase):
    def test_default_is_fixed(self):
        sig = inspect.signature(rp.run_pie_param_episode)
        self.assertEqual(sig.parameters["belief_context"].default, "fixed")
        self.assertIn("sigma_exec", sig.parameters)

    def test_legacy_reproduces_prepatch(self):
        r = rp.run_pie_param_episode(
            1.6, "sync", 20, 2, "A", "TFT", "TFT", 540000,
            belief_context="legacy")
        self.assertEqual(r["mutual_coop_rate"], 0.9583333333333334)
        self.assertEqual(r["joint_payoff_mean"], 7.791666666666667)

    def test_d0_identity(self):
        args = (1.6, "sync", 20, 0, "A", "ALL_D", "ALL_D", 540000)
        self.assertEqual(
            rp.run_pie_param_episode(*args, belief_context="legacy"),
            rp.run_pie_param_episode(*args, belief_context="fixed"),
        )

    def test_sigma_exec_alias_and_bogus(self):
        args = (1.6, "async", 20, 2, "A", "TFT", "TFT", 540000)
        self.assertEqual(
            rp.run_pie_param_episode(*args, sigma_exec=0.15),
            rp.run_pie_param_episode(*args, cost_jitter=0.15),
        )
        with self.assertRaises(ValueError):
            rp.run_pie_param_episode(*args, belief_context="bogus")


class TestSolidificationDiagBeliefContext(unittest.TestCase):
    def test_default_is_fixed(self):
        sig = inspect.signature(sol.run_pie_episode_diag)
        self.assertEqual(sig.parameters["belief_context"].default, "fixed")

    def test_legacy_reproduces_prepatch(self):
        r = sol.run_pie_episode_diag(
            1.6, "async", 20, 2, "A", "TFT", "TFT", 540000,
            belief_context="legacy")
        self.assertEqual(r["mutual_coop_rate"], 0.9666666666666667)
        self.assertEqual(r["bacc_fast"], 0.20576229238085852)
        self.assertEqual(r["ent_fast"], 2.0038539121939323)

    def test_fixed_changes_beliefs_at_d2(self):
        # Same seed: MC happens to coincide, belief accuracy must not.
        args = (1.6, "async", 20, 2, "A", "TFT", "TFT", 540000)
        legacy = sol.run_pie_episode_diag(*args, belief_context="legacy")
        fixed = sol.run_pie_episode_diag(*args, belief_context="fixed")
        self.assertNotEqual(legacy["bacc_fast"], fixed["bacc_fast"])
        self.assertGreater(fixed["bacc_fast"], legacy["bacc_fast"])

    def test_bogus_rejected(self):
        with self.assertRaises(ValueError):
            sol.run_pie_episode_diag(
                1.6, "async", 20, 2, "A", "TFT", "TFT", 540000,
                belief_context="bogus")


class TestResourceBeliefContext(unittest.TestCase):
    def test_default_is_fixed(self):
        self.assertEqual(rge.EpisodeConfig(
            regime="balanced", mode="sync", ratio=20, delay=2,
            fast_role="A", seed=0).belief_context, "fixed")

    def test_context_round_selection(self):
        hist = ["C", "N", "D", "N", "C"]
        # sr=4, d=2: opponent reacted to last non-NOOP at/before round 1.
        self.assertEqual(rge.belief_context_action(hist, 4, 2, "fixed"), "C")
        self.assertEqual(rge.belief_context_action(hist, 4, 2, "legacy"), "N")
        # sr <= delay: nothing received yet -> p_init context.
        self.assertIsNone(rge.belief_context_action(hist, 2, 2, "fixed"))
        self.assertEqual(rge.belief_context_action(hist, 2, 2, "legacy"), "N")
        # d=0, previous action NOOP: fixed retains earlier non-NOOP
        # (opponent's last_obs), legacy reads NOOP as p_init context.
        self.assertEqual(rge.belief_context_action(hist, 4, 0, "fixed"), "D")
        self.assertEqual(rge.belief_context_action(hist, 4, 0, "legacy"), "N")
        with self.assertRaises(ValueError):
            rge.belief_context_action(hist, 4, 2, "bogus")

    def test_legacy_reproduces_prepatch(self):
        r = rge.run_episode(rge.EpisodeConfig(
            regime="balanced", mode="async", ratio=20, delay=2,
            fast_role="A", seed=540000, belief_context="legacy"))
        self.assertEqual(r["mutual_coop_rate"], 0.0125)
        self.assertEqual(r["joint_payoff_mean"], 0.175)
        self.assertEqual(r["curr_belief_acc_a"], 0.10652468229149824)

    def test_fixed_improves_belief_accuracy_same_seed(self):
        kw = dict(regime="balanced", mode="async", ratio=20, delay=2,
                  fast_role="A", seed=540000)
        legacy = rge.run_episode(rge.EpisodeConfig(belief_context="legacy", **kw))
        fixed = rge.run_episode(rge.EpisodeConfig(belief_context="fixed", **kw))
        self.assertGreater(fixed["curr_belief_acc_a"], legacy["curr_belief_acc_a"])
        with self.assertRaises(ValueError):
            rge.run_episode(rge.EpisodeConfig(belief_context="bogus", **kw))


if __name__ == "__main__":
    unittest.main()
