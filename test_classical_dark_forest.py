"""Tests for classical_dark_forest legacy reproduction + fixed-mode leakage fix."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from classical_dark_forest import (
    CosmicConfig, _other_belief_about_me, _q_strike_fixed,
    choose_fixed_action, p_exposed_belief, run_classical_suite,
    run_cosmic_episode, update_hostile_belief,
)

ROOT = Path(__file__).resolve().parent


class LegacyReproduction(unittest.TestCase):
    def test_legacy_golden_episodes(self):
        cases = [
            (CosmicConfig(seed=0, force_both_benevolent=True),
             dict(any_strike=1, mutual_survival=1, peace_frac=0.0,
                  hide_frac=0.4, first_strike_round=24)),
            (CosmicConfig(delay=0, seed=3, force_both_benevolent=True),
             dict(any_strike=0, mutual_survival=1, peace_frac=1.0,
                  hide_frac=0.0, first_strike_round=-1)),
            (CosmicConfig(seed=11),
             dict(any_strike=1, mutual_survival=0, first_strike_round=8)),
        ]
        for cfg, expected in cases:
            out = run_cosmic_episode(cfg)  # default mode must stay legacy
            for key, val in expected.items():
                self.assertEqual(out[key], val, (cfg, key))

    def test_legacy_suite_byte_identical_to_archive(self):
        archived = ROOT / "runs" / "classical_dark_forest"
        if not archived.exists():
            self.skipTest("archived legacy runs not present")
        with tempfile.TemporaryDirectory() as td:
            run_classical_suite(Path(td))
            for name in ("ablations.csv", "episodes.csv", "report.md"):
                self.assertEqual(
                    hashlib.md5((Path(td) / name).read_bytes()).hexdigest(),
                    hashlib.md5((archived / name).read_bytes()).hexdigest(),
                    name)


class FixedNoLeakage(unittest.TestCase):
    def test_exposure_belief_waits_for_message_travel(self):
        cfg = CosmicConfig(mode="fixed", delay=8, p_detect=1.0)
        # Signal sent round 0: before round 8 only passive hazard counts.
        self.assertAlmostEqual(p_exposed_belief([0], 7, cfg),
                               1 - 0.94 ** 8)
        self.assertEqual(p_exposed_belief([0], 8, cfg), 1.0)
        # Zero delay: usable next decision, not the sending round.
        cfg0 = CosmicConfig(mode="fixed", delay=0, p_detect=1.0)
        self.assertLess(p_exposed_belief([0], 0, cfg0), 0.1)
        self.assertEqual(p_exposed_belief([0], 1, cfg0), 1.0)

    def test_other_belief_about_me_waits_for_arrival(self):
        cfg = CosmicConfig(mode="fixed", delay=8)
        self.assertEqual(_other_belief_about_me([0], 7, cfg), cfg.p_hostile)
        self.assertAlmostEqual(_other_belief_about_me([0], 8, cfg),
                               update_hostile_belief(cfg.p_hostile, True))

    def test_suspicion_not_manufactured_by_delay_or_k(self):
        # At the reference prior, derived q equals the belief at every k:
        # a benevolent other is predicted to signal, not preempt.
        for delay in (0, 2, 8, 20):
            cfg = CosmicConfig(mode="fixed", delay=delay)
            for k in (0, 1, 2):
                self.assertEqual(
                    _q_strike_fixed(k, 0.25, 0.25, 0.5, 0.8, 0.8, cfg), 0.25)
        # k=0 is exactly the belief even at a high prior.
        cfg = CosmicConfig(mode="fixed", delay=8)
        self.assertEqual(_q_strike_fixed(0, 0.5, 0.5, 0.5, 0.8, 0.8, cfg), 0.5)

    def test_choice_delay_invariant_given_same_beliefs(self):
        # With p_boom=0, delay must not enter the decision at all: it acts
        # only through belief/exposure timing, which are inputs here.
        acts = []
        for delay in (0, 2, 8, 20):
            cfg = CosmicConfig(mode="fixed", delay=delay, p_boom=0.0)
            act, diag = choose_fixed_action(
                False, 2, 0.25, True, 0.5, 0.25, 1, 10, False, cfg)
            acts.append((act, diag["q_passive"], diag["q_signal"]))
        self.assertEqual(len(set(acts)), 1)

    def test_signal_belief_arrives_after_delay_and_applies_once(self):
        cfg = CosmicConfig(mode="fixed", delay=8, seed=0,
                           force_both_benevolent=True, trace=True)
        trace = run_cosmic_episode(cfg)["trace"]
        first_a_signal = next(r["t"] for r in trace if r["act_a"] == "S")
        for row in trace:
            if row["t"] < first_a_signal + 8:
                self.assertEqual(row["b_hostile_b"], cfg.p_hostile)
        arrived = [r for r in trace if r["t"] >= first_a_signal + 8]
        self.assertTrue(arrived)
        # One update only, however many signals follow.
        for row in arrived:
            self.assertAlmostEqual(
                row["b_hostile_b"],
                update_hostile_belief(cfg.p_hostile, True))

    def test_eventual_survival_never_exceeds_horizon_survival(self):
        for seed in range(30):
            out = run_cosmic_episode(CosmicConfig(
                mode="fixed", delay=20, p_hostile=0.5, seed=seed,
                force_both_benevolent=True))
            self.assertLessEqual(out["mutual_survival_eventual"],
                                 out["mutual_survival"])
            self.assertEqual(out["eliminated_any"],
                             1 - out["mutual_survival_eventual"])

    def test_invalid_mode_rejected(self):
        with self.assertRaises(ValueError):
            run_cosmic_episode(CosmicConfig(mode="oracle"))


if __name__ == "__main__":
    unittest.main()
