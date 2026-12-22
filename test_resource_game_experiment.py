"""Unit tests for resource_game_experiment.py (compatible with unittest & pytest)."""

import math
import unittest

import resource_game_experiment as rge


class TestResourceGameExperiment(unittest.TestCase):
    def test_posterior_normalization(self):
        post = [1.0 / len(rge.POLICIES)] * len(rge.POLICIES)
        post = rge.apply_hazard(post, 0.05)
        self.assertTrue(math.isclose(sum(post), 1.0, rel_tol=1e-9, abs_tol=1e-9))
        self.assertTrue(all(p >= 0.0 for p in post))

        post2 = rge.bayesian_update(post, rge.DEFECT, rge.COOP)
        self.assertTrue(math.isclose(sum(post2), 1.0, rel_tol=1e-9, abs_tol=1e-9))
        self.assertTrue(all(p >= 0.0 for p in post2))

        # NOOP should leave posterior unchanged
        post3 = rge.bayesian_update(post2, rge.NOOP, rge.COOP)
        self.assertEqual(post2, post3)

    def test_resource_bounds_and_external_actions(self):
        for reg_name, reg in rge.REGIMES.items():
            cfg = rge.EpisodeConfig(
                regime=reg_name, mode="async", ratio=20, delay=2, fast_role="A", seed=0, horizon=120
            )
            res = rge.run_episode(cfg)
            self.assertGreaterEqual(res["pool_min"], rge.RESERVE_FLOOR - 1e-9)
            self.assertLessEqual(res["pool_mean"], reg.capacity + 1e-9)
            self.assertEqual(res["external_actions_a"], 120)
            self.assertEqual(res["external_actions_b"], 120)

    def test_sync_invariant_to_nominal_ratio(self):
        base = rge.run_episode(
            rge.EpisodeConfig(regime="balanced", mode="sync", ratio=1, delay=2, fast_role="A", seed=3, horizon=80)
        )
        for ratio in (5, 20, 100):
            other = rge.run_episode(
                rge.EpisodeConfig(regime="balanced", mode="sync", ratio=ratio, delay=2, fast_role="A", seed=3, horizon=80)
            )
            self.assertEqual(base["mutual_coop_rate"], other["mutual_coop_rate"])
            self.assertEqual(base["joint_payoff_mean"], other["joint_payoff_mean"])
            self.assertEqual(base["policy_divergence_mean"], other["policy_divergence_mean"])
            self.assertEqual(base["actual_updates_a"], 80)
            self.assertEqual(base["actual_updates_b"], 80)

    def test_actual_update_counts_audit(self):
        res = rge.run_episode(
            rge.EpisodeConfig(regime="abundant", mode="async", ratio=20, delay=2, fast_role="B", seed=1, horizon=40)
        )
        self.assertEqual(res["slow_actual_updates"], 40)
        self.assertEqual(res["fast_actual_updates"], 40 * 20)

    def test_reproducibility(self):
        cfg = rge.EpisodeConfig(regime="scarce", mode="async", ratio=5, delay=8, fast_role="A", seed=42, horizon=60)
        self.assertEqual(rge.run_episode(cfg), rge.run_episode(cfg))


if __name__ == "__main__":
    unittest.main()
