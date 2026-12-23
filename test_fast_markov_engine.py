"""Unit tests and numerical equivalence verification for fast_markov_engine.py."""

import random
import time
import unittest

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp


class TestFastMarkovEngine(unittest.TestCase):
    def test_exact_markov_table_matches_reference(self) -> None:
        pie = 1.6
        table = fme.FastMarkovTable(sim.POLICIES, pie=pie, horizon_lookahead=12, discount=0.95, tremble=0.02)
        rng = random.Random(42)
        for _ in range(100):
            i = rng.randrange(len(sim.POLICIES))
            j = rng.randrange(len(sim.POLICIES))
            ss = rng.randrange(2)
            so = rng.randrange(2)
            ref = fp.markov_pie_payoff(i, j, ss, so, pie, 12, 0.95, 0.02)
            got = table.lookup(i, j, ss, so)
            self.assertAlmostEqual(got, ref, places=11)

    def test_episode_matches_fixed_pie_reference(self) -> None:
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6, horizon_lookahead=12, discount=0.95, tremble=0.02)
        for mode in ("sync", "async"):
            for delay in (0, 2):
                for seed in (0, 7, 19):
                    ref = fp.run_pie_episode("balanced_pie", mode, 20, delay, "A", "TFT", "TFT", seed, horizon=240)
                    got = fme.run_fast_episode(
                        table,
                        fme.FastEpisodeParams(mode=mode, ratio=20, delay_a=delay, delay_b=delay, fast_role="A", init_a="TFT", init_b="TFT", seed=seed, horizon=240),
                    )
                    self.assertAlmostEqual(got["mutual_coop_rate"], float(ref["mutual_coop_rate"]), places=12)
                    self.assertAlmostEqual(got["mutual_defect_rate"], float(ref["mutual_defect_rate"]), places=12)
                    self.assertAlmostEqual(got["joint_payoff_mean"], float(ref["joint_payoff_mean"]), places=12)

    def test_reveal_policy_matches_reference(self) -> None:
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        ref = fp.run_pie_episode("balanced_pie", "async", 20, 2, "B", "ALL_D", "ALL_C", 5, horizon=240, reveal_policy=True)
        got = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(mode="async", ratio=20, delay_a=2, delay_b=2, fast_role="B", init_a="ALL_D", init_b="ALL_C", seed=5, horizon=240, p_reveal=1.0),
        )
        self.assertAlmostEqual(got["mutual_coop_rate"], float(ref["mutual_coop_rate"]), places=12)

    def test_grid_sizes_construct(self) -> None:
        for k, expected in ((5, 25), (7, 49), (9, 81)):
            grid = fme.build_uniform_grid(k)
            self.assertEqual(len(grid), expected)
            table = fme.FastMarkovTable(grid, pie=1.6)
            self.assertEqual(len(table.tables[0]), expected)
            self.assertEqual(len(table.tables[0][0]), expected)

    def test_cooldown_prevents_switching(self) -> None:
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        res = fme.run_fast_episode(
            table,
            fme.FastEpisodeParams(mode="async", ratio=20, delay_a=2, delay_b=2, seed=1, horizon=240, cooldown_k=999),
        )
        # Only initial switch at t=0 is possible when cooldown_k=999
        self.assertLessEqual(res["switches_fast"] * 240, 1.0 + 1e-9)
        self.assertLessEqual(res["switches_slow"] * 240, 1.0 + 1e-9)


if __name__ == "__main__":
    unittest.main()
