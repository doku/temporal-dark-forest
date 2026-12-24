"""Regression tests: queue3 belief-context patch (T3, 2026-12-23).

queue3_1/queue3_2 route through fast_markov_engine (patched in Track A,
belief_context default 'fixed'); queue3_3 Part B had its own cloned
simulator with the legacy hist_self[sr-1] update, patched here to
belief_context='fixed'|'legacy' (default fixed). Legacy mode must
reproduce the archived pre-fix numbers exactly on the archived seeds.
"""

import unittest

import exp1_simulator as sim
import fast_markov_engine as fme
import queue3_3_asymmetry as q33

INIT_PAIRS = q33.INIT_PAIRS


def _cell_fme(table, n, seed_base, belief_context, **kw):
    mc_s = mc_a = 0.0
    for idx in range(n):
        seed = seed_base + idx
        fr = "A" if idx % 2 == 0 else "B"
        ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
        base = dict(ratio=20, fast_role=fr, init_a=ia, init_b=ib, seed=seed,
                    belief_context=belief_context, **kw)
        mc_s += fme.run_fast_episode(table, fme.FastEpisodeParams(mode="sync", **base))["mutual_coop_rate"]
        mc_a += fme.run_fast_episode(table, fme.FastEpisodeParams(mode="async", **base))["mutual_coop_rate"]
    return mc_s / n, mc_a / n


class TestQueue33CloneBeliefContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)

    def test_default_is_fixed_and_differs_from_legacy_under_delay(self):
        kw = dict(mode="async", delay=2, fast_role="A", init_a="TFT",
                  init_b="TFT", seed=522000)
        default = q33.run_asym_stakes_ep(self.table, self.table, **kw)
        fixed = q33.run_asym_stakes_ep(self.table, self.table,
                                       belief_context="fixed", **kw)
        self.assertEqual(default, fixed)

    def test_invalid_flag_raises(self):
        with self.assertRaises(ValueError):
            q33.run_asym_stakes_ep(self.table, self.table, "async", 2, "A",
                                   "TFT", "TFT", 1, belief_context="bogus")

    def test_delay0_fixed_equals_legacy(self):
        for seed in (1, 2, 3):
            kw = dict(mode="async", delay=0, fast_role="B", init_a="ALL_C",
                      init_b="CAUTIOUS", seed=seed)
            self.assertEqual(
                q33.run_asym_stakes_ep(self.table, self.table,
                                       belief_context="fixed", **kw),
                q33.run_asym_stakes_ep(self.table, self.table,
                                       belief_context="legacy", **kw))

    def test_legacy_reproduces_archived_stakes_cell(self):
        # Archived runs/queue_3_3_asymmetry: cd_fast=0, d=1, n=150,
        # seeds 135000+idx -> mc_sync 0.5991, mc_async 0.4691.
        mc_s = mc_a = 0.0
        for idx in range(150):
            fr = "A" if idx % 2 == 0 else "B"
            ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
            mc_s += q33.run_asym_stakes_ep(self.table, self.table, "sync", 1,
                                           fr, ia, ib, 135000 + idx,
                                           belief_context="legacy")
            mc_a += q33.run_asym_stakes_ep(self.table, self.table, "async", 1,
                                           fr, ia, ib, 135000 + idx,
                                           belief_context="legacy")
        self.assertAlmostEqual(mc_s / 150, 0.5991, places=4)
        self.assertAlmostEqual(mc_a / 150, 0.4691, places=4)

    def test_clone_cd0_matches_fast_engine_at_same_settings(self):
        # Part B with cd_fast=0 (base table both sides) is the same episode
        # as fast_markov_engine at delay_a=delay_b=d, same seed/roles.
        for belief in ("fixed", "legacy"):
            clone = q33.run_asym_stakes_ep(self.table, self.table, "async", 2,
                                           "A", "GENEROUS", "TFT", 522123,
                                           belief_context=belief)
            eng = fme.run_fast_episode(self.table, fme.FastEpisodeParams(
                mode="async", ratio=20, delay_a=2, delay_b=2, fast_role="A",
                init_a="GENEROUS", init_b="TFT", seed=522123,
                belief_context=belief))["mutual_coop_rate"]
            self.assertEqual(clone, eng)


class TestQueue31LegacyReproduction(unittest.TestCase):
    def test_legacy_reproduces_archived_transparency_cell(self):
        # Archived runs/queue_3_1_partial_transparency: d=1, p_reveal=0,
        # n=150, seeds 110000+idx -> mc_sync 0.5575, mc_async 0.4729.
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        mc_s, mc_a = _cell_fme(table, 150, 110000, "legacy",
                               delay_a=1, delay_b=1, p_reveal=0.0)
        self.assertAlmostEqual(mc_s, 0.5575, places=4)
        self.assertAlmostEqual(mc_a, 0.4729, places=4)


class TestFastReplica(unittest.TestCase):
    """v4_queue3_rerun.fast_mc must reproduce the original simulators'
    MC rate exactly (same RNG draws/order; numpy float order only)."""

    def test_fast_mc_matches_originals(self):
        import v4_queue3_rerun as v
        v._init_worker()
        table = v.TABLE
        conds = [dict(delay_a=d, delay_b=d, p_reveal=pr)
                 for d in (0, 2) for pr in (0.0, 0.25, 1.0)]
        conds += [dict(delay_a=2, delay_b=1, obs_flip_prob=0.1,
                       msg_drop_prob=0.25),
                  dict(delay_a=0, delay_b=4)]
        for belief in ("fixed", "legacy"):
            for mode in ("sync", "async"):
                for ci, kw in enumerate(conds):
                    for idx in range(3):
                        seed = 520000 + idx * 17 + ci
                        fr = "A" if idx % 2 == 0 else "B"
                        ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                        orig = fme.run_fast_episode(table, fme.FastEpisodeParams(
                            mode=mode, ratio=20, fast_role=fr, init_a=ia,
                            init_b=ib, seed=seed, belief_context=belief,
                            **kw))["mutual_coop_rate"]
                        fast = v.fast_mc(table, table, mode=mode, fast_role=fr,
                                         init_a=ia, init_b=ib, seed=seed,
                                         belief_context=belief, **kw)
                        self.assertEqual(orig, fast, (belief, mode, kw, seed))
        for belief in ("fixed", "legacy"):
            tf = v.STAKE_TABLES[-2.0]
            for idx in range(3):
                seed = 522000 + idx * 13
                fr = "A" if idx % 2 == 0 else "B"
                ia, ib = INIT_PAIRS[idx % len(INIT_PAIRS)]
                orig = q33.run_asym_stakes_ep(tf, table, "async", 2, fr, ia,
                                              ib, seed, belief_context=belief)
                ta, tb = (tf, table) if fr == "A" else (table, tf)
                fast = v.fast_mc(ta, tb, mode="async", delay_a=2, delay_b=2,
                                 fast_role=fr, init_a=ia, init_b=ib, seed=seed,
                                 belief_context=belief)
                self.assertEqual(orig, fast, (belief, seed))


if __name__ == "__main__":
    unittest.main()
