"""Unit tests for exp1_simulator.py covering Section 10 validation checklist."""

import math
import unittest

import exp1_simulator as sim


class TestExp1Simulator(unittest.TestCase):
    def test_posterior_and_hazard_normalization(self):
        post = [1.0 / len(sim.POLICIES)] * len(sim.POLICIES)
        post = sim.apply_hazard(post, 0.08)
        self.assertTrue(math.isclose(sum(post), 1.0, rel_tol=1e-9, abs_tol=1e-9))
        post = sim.bayesian_update(post, sim.DEFECT, sim.COOP, 0.02)
        self.assertTrue(math.isclose(sum(post), 1.0, rel_tol=1e-9, abs_tol=1e-9))
        # ALL_D must have strictly higher posterior than ALL_C after observing D
        self.assertGreater(post[sim.NAMED_POLICIES["ALL_D"]], post[sim.NAMED_POLICIES["ALL_C"]])

    def test_markov_rollout_sanity(self):
        tft = sim.POLICIES[sim.NAMED_POLICIES["TFT"]]
        all_c = sim.POLICIES[sim.NAMED_POLICIES["ALL_C"]]
        all_d = sim.POLICIES[sim.NAMED_POLICIES["ALL_D"]]
        # Against ALL_C, ALL_D dominates TFT from CC state
        v_d = sim.markov_expected_payoff(all_d, all_c, sim.COOP, sim.COOP, 12, 0.95, 0.0)
        v_t = sim.markov_expected_payoff(tft, all_c, sim.COOP, sim.COOP, 12, 0.95, 0.0)
        self.assertGreater(v_d, v_t)

    def test_ratio_one_sync_async_equivalence(self):
        base, _ = sim.run_episode(
            sim.EpisodeConfig(mode="sync", ratio=1, delay=2, fast_role="A", seed=7, horizon=100)
        )
        asyn, _ = sim.run_episode(
            sim.EpisodeConfig(mode="async", ratio=1, delay=2, fast_role="A", seed=7, horizon=100)
        )
        self.assertEqual(base["mutual_coop_rate"], asyn["mutual_coop_rate"])
        self.assertEqual(base["joint_payoff_mean"], asyn["joint_payoff_mean"])
        self.assertEqual(base["policy_divergence_mean"], asyn["policy_divergence_mean"])
        self.assertEqual(base["actual_updates_a"], 100)
        self.assertEqual(base["actual_updates_b"], 100)

    def test_external_actions_equal_and_updates_audited(self):
        res, _ = sim.run_episode(
            sim.EpisodeConfig(mode="async", ratio=100, delay=2, fast_role="B", seed=3, horizon=50)
        )
        self.assertEqual(res["external_actions_a"], 50)
        self.assertEqual(res["external_actions_b"], 50)
        # ratio=100 saturates at policy space size (25)
        self.assertEqual(res["fast_actual_updates"], 50 * 25)
        self.assertEqual(res["slow_actual_updates"], 50)

    def test_ablation_flags(self):
        fp, _ = sim.run_episode(
            sim.EpisodeConfig(mode="async", ratio=20, delay=2, freeze_policy=True, seed=2, horizon=60)
        )
        self.assertEqual(fp["revisions_a"], 0)
        self.assertEqual(fp["revisions_b"], 0)

        rev, _ = sim.run_episode(
            sim.EpisodeConfig(mode="async", ratio=20, delay=2, reveal_policy=True, seed=2, horizon=60)
        )
        self.assertTrue(math.isclose(rev["curr_belief_acc_a"], 1.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(rev["curr_belief_acc_b"], 1.0, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
