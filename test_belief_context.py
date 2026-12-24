"""Regression tests for the belief-context fix and delay-aware planner.

Audit reference: 03-code-stats.md §1.1. The Bayesian update on delivery of
an opponent action sent at round sr must condition on the self-action the
opponent had actually received, hist_self[sr-1-delay] ("fixed"), not on
hist_self[sr-1] ("legacy", correct only at delay=0). The planner flag
planner_delay_aware switches the zero-delay Markov rollout for an exact
lagged-reaction rollout.
"""

import itertools
import math
import unittest

import exp1_simulator as sim
import fast_markov_engine as fme
import fixed_pie_stag_hunt as fp

C, D = sim.COOP, sim.DEFECT


class TestDelayTiming(unittest.TestCase):
    def test_action_delivered_at_t_plus_1_plus_delay(self):
        # B = ALL_D with no tremble and frozen policies: A's last observed
        # B-action must be None through round delay, first arrive at round
        # delay+1 (B's round-0 action, a p_init coin flip). B itself has no
        # context until round delay+1, so its first certain D is its
        # round-(delay+1) action, delivered to A at round 2*delay+2.
        for delay in (0, 1, 2, 8):
            cfg = sim.EpisodeConfig(
                mode="sync", ratio=1, delay=delay, fast_role="A",
                init_a="TFT", init_b="ALL_D", seed=3, horizon=2 * delay + 6,
                tremble=0.0, freeze_policy=True, record_trace=True,
            )
            _, traces = sim.run_episode(cfg)
            for row in traces:
                t = row["round"]
                if t <= delay:
                    self.assertIsNone(row["last_obs_b_for_a"], f"d={delay} t={t}")
                elif t < 2 * delay + 2:
                    self.assertIn(row["last_obs_b_for_a"], ("C", "D"), f"d={delay} t={t}")
                else:
                    self.assertEqual(row["last_obs_b_for_a"], "D", f"d={delay} t={t}")
                    # TFT reacting to observed D defects (tremble=0).
                    self.assertEqual(row["act_a"], "D", f"d={delay} t={t}")


class TestBeliefContext(unittest.TestCase):
    def test_context_round_selection(self):
        hist = [C, C, D, D, C]  # hist_self by round
        # sr=4, d=2: opponent reacted to hist[1]=C; legacy peeks at hist[3]=D.
        self.assertEqual(sim.belief_context_action(hist, 4, 2, "fixed"), C)
        self.assertEqual(sim.belief_context_action(hist, 4, 2, "legacy"), D)
        # sr <= delay: opponent had received nothing -> p_init context.
        self.assertIsNone(sim.belief_context_action(hist, 2, 2, "fixed"))
        self.assertIsNone(sim.belief_context_action(hist, 0, 2, "fixed"))
        self.assertEqual(sim.belief_context_action(hist, 2, 2, "legacy"), hist[1])
        # d=0: fixed and legacy coincide for every send round.
        for sr in range(6):
            self.assertEqual(
                sim.belief_context_action(hist, sr, 0, "fixed"),
                sim.belief_context_action(hist, sr, 0, "legacy"),
            )
        with self.assertRaises(ValueError):
            sim.belief_context_action(hist, 4, 2, "bogus")

    def test_fixed_posterior_matches_hand_computation(self):
        # Uniform prior, observe opponent play C at sr=4 with d=2 and
        # hist_self as above: fixed context is C, legacy context is D.
        hist = [C, C, D, D, C]
        tremble = 0.02
        prior = [1.0 / len(sim.POLICIES)] * len(sim.POLICIES)

        def hand_posterior(ctx):
            # Independent computation from policy definitions only.
            weights = []
            for pol in sim.POLICIES:
                base = pol.p_c if ctx == C else pol.p_d
                p_coop = (1.0 - tremble) * base + 0.5 * tremble
                weights.append(p_coop)  # observed action is C; uniform prior
            total = sum(weights)
            return [w / total for w in weights]

        fixed_ctx = sim.belief_context_action(hist, 4, 2, "fixed")
        legacy_ctx = sim.belief_context_action(hist, 4, 2, "legacy")
        post_fixed = sim.bayesian_update(prior, C, fixed_ctx, tremble)
        post_legacy = sim.bayesian_update(prior, C, legacy_ctx, tremble)
        for got, want in zip(post_fixed, hand_posterior(C)):
            self.assertAlmostEqual(got, want, places=12)
        for got, want in zip(post_legacy, hand_posterior(D)):
            self.assertAlmostEqual(got, want, places=12)
        # The two posteriors genuinely differ: TFT (p_C=1, p_D=0) is
        # strongly supported under the fixed context and ruled out under
        # the legacy context, for the same observed cooperation.
        tft = sim.NAMED_POLICIES["TFT"]
        self.assertGreater(post_fixed[tft], 5.0 * post_legacy[tft])

    def test_episode_level_d0_identity_and_d2_difference(self):
        for belief_context in ("legacy", "fixed"):
            ep = fp.run_pie_episode(
                "balanced_pie", "async", 20, 0, "A", "TFT", "TFT", 200000,
                belief_context=belief_context,
            )
            if belief_context == "legacy":
                legacy_d0 = ep["mutual_coop_rate"]
            else:
                self.assertEqual(ep["mutual_coop_rate"], legacy_d0)
        # At d=2 the fix changes trajectories (seed 200000, verified).
        legacy = fp.run_pie_episode(
            "balanced_pie", "async", 20, 2, "A", "TFT", "TFT", 200000,
            belief_context="legacy",
        )
        fixed = fp.run_pie_episode(
            "balanced_pie", "async", 20, 2, "A", "TFT", "TFT", 200000,
            belief_context="fixed",
        )
        self.assertNotEqual(legacy["mutual_coop_rate"], fixed["mutual_coop_rate"])

    def test_fast_engine_belief_context_flag(self):
        table = fme.FastMarkovTable(sim.POLICIES, pie=1.6)
        base = dict(mode="async", ratio=20, fast_role="A", init_a="TFT",
                    init_b="TFT", seed=200000, horizon=240)
        legacy_d0 = fme.run_fast_episode(
            table, fme.FastEpisodeParams(delay_a=0, delay_b=0,
                                         belief_context="legacy", **base))
        fixed_d0 = fme.run_fast_episode(
            table, fme.FastEpisodeParams(delay_a=0, delay_b=0,
                                         belief_context="fixed", **base))
        self.assertEqual(legacy_d0["mutual_coop_rate"], fixed_d0["mutual_coop_rate"])
        fixed_d2 = fme.run_fast_episode(
            table, fme.FastEpisodeParams(delay_a=2, delay_b=2,
                                         belief_context="fixed", **base))
        self.assertTrue(0.0 <= fixed_d2["mutual_coop_rate"] <= 1.0)
        with self.assertRaises(ValueError):
            fme.run_fast_episode(
                table, fme.FastEpisodeParams(delay_a=2, delay_b=2,
                                             belief_context="bogus", **base))


def brute_force_delayed_value(my_idx, opp_idx, payoff, delay, my_tail,
                              opp_last_obs, lookahead, discount, tremble):
    """Independent tree enumeration of the lagged-reaction rollout."""
    my_p, op_p = sim.POLICIES[my_idx], sim.POLICIES[opp_idx]
    # Past joint actions, rounds t-1-delay .. t-1; opponent components of
    # rounds t-delay..t-1 are unobserved and enumerated.
    past_options = [[(my_tail[delay], opp_last_obs, 1.0)]]
    for j in range(delay):
        my_act = my_tail[delay + 1 + j]
        if my_act < 0:
            past_options.append([(-1, -1, 1.0)])
        else:
            gen_ctx = my_tail[j] if my_tail[j] >= 0 else None
            p_c = op_p.coop_prob(gen_ctx, tremble)
            past_options.append([(my_act, C, p_c), (my_act, D, 1.0 - p_c)])

    def recurse(step, joint_hist):
        if step >= lookahead:
            return 0.0
        ctx_my, ctx_opp = joint_hist[step]  # joint action of round t+step-1-delay
        pm = my_p.coop_prob(ctx_opp if ctx_opp >= 0 else None, tremble)
        po = op_p.coop_prob(ctx_my if ctx_my >= 0 else None, tremble)
        total = 0.0
        for my_act, p_my in ((C, pm), (D, 1.0 - pm)):
            for opp_act, p_op in ((C, po), (D, 1.0 - po)):
                p = p_my * p_op
                if p == 0.0:
                    continue
                total += p * (
                    (discount ** step) * payoff[my_act * 2 + opp_act]
                    + recurse(step + 1, joint_hist + [(my_act, opp_act)])
                )
        return total

    total = 0.0
    for combo in itertools.product(*past_options):
        weight = math.prod(w for _, _, w in combo)
        if weight == 0.0:
            continue
        total += weight * recurse(0, [(m, o) for m, o, _ in combo])
    return total


class TestPlannerDelayAware(unittest.TestCase):
    def test_delay0_reduces_to_zero_delay_rollout(self):
        for my_name, opp_name in (("TFT", "ALL_C"), ("CAUTIOUS", "GENEROUS")):
            my_idx, opp_idx = sim.NAMED_POLICIES[my_name], sim.NAMED_POLICIES[opp_name]
            for my_last, opp_last in ((C, D), (D, C), (C, C)):
                got = sim.delayed_markov_expected_payoff(
                    my_idx, opp_idx, sim.PAYOFF_MY, 0, (my_last,), opp_last,
                    12, 0.95, 0.02)
                want = sim.markov_expected_payoff(
                    sim.POLICIES[my_idx], sim.POLICIES[opp_idx],
                    my_last, opp_last, 12, 0.95, 0.02)
                self.assertAlmostEqual(got, want, places=10)

    def test_hand_computed_delayed_value(self):
        # Me ALL_C, opponent TFT, tremble 0, delay 2, my recent actions all
        # D: opponent defects for the first delay+1=3 rollout steps (still
        # reacting to my old D's), then cooperates. PD payoff CD=0, CC=3.
        got = sim.delayed_markov_expected_payoff(
            sim.NAMED_POLICIES["ALL_C"], sim.NAMED_POLICIES["TFT"],
            sim.PAYOFF_MY, 2, (D, D, D, D, D), C, 12, 0.95, 0.0)
        want = 3.0 * sum(0.95 ** k for k in range(3, 12))
        self.assertAlmostEqual(got, want, places=10)

    def test_matches_brute_force_enumeration(self):
        cases = [
            # (my, opp, delay, my_tail, opp_last_obs)
            ("CAUTIOUS", "GENEROUS", 1, (C, D, C), D),
            ("TFT", "CAUTIOUS", 2, (D, C, D, C, D), C),
            ("GENEROUS", "TFT", 2, (-1, -1, -1, C, D), -1),
            ("ALL_D", "CAUTIOUS", 3, (C, D, C, D, C, D, C), D),
        ]
        for my_name, opp_name, delay, tail, last_obs in cases:
            my_idx, opp_idx = sim.NAMED_POLICIES[my_name], sim.NAMED_POLICIES[opp_name]
            got = sim.delayed_markov_expected_payoff(
                my_idx, opp_idx, sim.PAYOFF_MY, delay, tail, last_obs,
                7, 0.95, 0.02)
            want = brute_force_delayed_value(
                my_idx, opp_idx, sim.PAYOFF_MY, delay, tail, last_obs,
                7, 0.95, 0.02)
            self.assertAlmostEqual(got, want, places=9,
                                   msg=f"{my_name} vs {opp_name} d={delay}")

    def test_planner_flag_episode_smoke(self):
        ep = fp.run_pie_episode(
            "balanced_pie", "async", 20, 2, "A", "TFT", "TFT", 200000,
            horizon=60, planner_delay_aware=True)
        self.assertTrue(0.0 <= ep["mutual_coop_rate"] <= 1.0)
        self.assertTrue(ep["planner_delay_aware"])
        summary, _ = sim.run_episode(sim.EpisodeConfig(
            mode="async", ratio=20, delay=1, seed=200000, horizon=60,
            planner_delay_aware=True))
        self.assertTrue(0.0 <= summary["mutual_coop_rate"] <= 1.0)
        # Delay-aware planner is only implemented for delay <= 3.
        with self.assertRaises(ValueError):
            fp.run_pie_episode(
                "balanced_pie", "async", 20, 8, "A", "TFT", "TFT", 200000,
                horizon=10, planner_delay_aware=True)


if __name__ == "__main__":
    unittest.main()
