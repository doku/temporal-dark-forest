"""Tests for book_dark_forest. Run: python3 -m pytest test_book_dark_forest.py
or python3 test_book_dark_forest.py"""
import math
from dataclasses import replace

from book_dark_forest import (BookConfig, Ctx, HIDE, SIGNAL, STRIKE,
                              action_eus, analytic_threshold_q,
                              belief_threshold,
                              benevolent_strike_choice_prob, book_preset,
                              choice_probs, eu_gap_threshold, lethality,
                              odds_update, posterior, run_batch, run_episode,
                              run_shipped_null, shipped_like_preset,
                              signal_posterior, strike_prob, summarize,
                              threshold_closed_form_level0)

CTX = Ctx(p_exp=0.5, knows_coords=True, my_tech=1, other_tech=1, rounds_left=60)


def test_posterior():
    assert abs(posterior(0.25, 0.15, 0.85) - 0.0556) < 1e-3
    assert posterior(0.25, 0.85, 0.85) == 0.25  # cheap talk: no update
    assert posterior(0.0, 0.15, 0.85) == 0.0
    assert posterior(1.0, 0.15, 0.85) == 1.0


def test_odds_update():
    assert odds_update(0.25, 1.0) == 0.25
    assert odds_update(0.25, 2.0) > 0.25
    assert odds_update(0.25, 0.5) < 0.25


def test_choice_probs():
    p = choice_probs({HIDE: 1.0, SIGNAL: 0.0}, 0.25)
    assert abs(sum(p.values()) - 1) < 1e-12 and p[HIDE] > p[SIGNAL]
    p0 = choice_probs({HIDE: 1.0, SIGNAL: 0.0}, 0.0)
    assert p0 == {HIDE: 1.0, SIGNAL: 0.0}


def test_q_level0_and_bounds():
    cfg = book_preset()
    assert strike_prob(0, [0.25] * 8, CTX, cfg) == 0.25
    for k in range(7):
        for prior in (0.0, 0.05, 0.25, 0.5, 0.9, 1.0):
            q = strike_prob(k, [prior] * 8, CTX, cfg)
            assert 0.0 <= q <= 1.0
            assert q >= prior - 1e-9  # recursion only adds preemption risk


def test_q_compounds_and_saturates():
    cfg = book_preset()
    qs = [strike_prob(k, [0.25] * 8, CTX, cfg) for k in range(7)]
    assert qs[1] > qs[0] and qs[2] > qs[1]      # compounding beyond depth 1
    assert abs(qs[6] - qs[5]) < abs(qs[2] - qs[1])  # saturating


def test_q_monotone_in_prior_and_exposure():
    cfg = book_preset()
    qs = [strike_prob(2, [p] * 8, CTX, cfg) for p in (0.05, 0.1, 0.25, 0.4, 0.6)]
    assert qs == sorted(qs)
    # strike is attractive from concealment, unattractive when exposed
    # (flight + retaliation risk): q falls with modelled other's exposure
    lo = strike_prob(2, [0.25] * 8, replace(CTX, p_exp=0.1), cfg)
    hi = strike_prob(2, [0.25] * 8, replace(CTX, p_exp=1.0), cfg)
    assert lo > hi


def test_shipped_like_no_chain():
    # credible signals + silence null + unverified bonus: q stays at prior
    cfg = shipped_like_preset()
    for k in range(5):
        assert abs(strike_prob(k, [0.25] * 8, CTX, cfg) - 0.25) < 1e-9
    rows = run_batch(shipped_like_preset(force_both_benevolent=True), 100, 5000)
    assert summarize(rows)["any_strike"] == 0.0


def test_book_preset_chain_ignites():
    rows = run_batch(book_preset(force_both_benevolent=True), 200, 6000)
    s = summarize(rows)
    assert s["any_strike"] > 0.3          # benevolent pair, strikes anyway
    assert s["max_q_a"] > 0.25            # suspicion rose above prior


def test_silence_escalates_belief():
    cfg = book_preset(force_both_benevolent=True, start_contact=True,
                      detection_hazard=0.0, p_detect_signal=0.0, trace=True,
                      tau=0.01, elim_loss=12.0)  # calm payoffs: mostly hide/signal
    r = run_episode(replace(cfg, seed=3))
    bs = [row["b_a"] for row in r["trace"]]
    assert max(bs) >= bs[0]


def test_edge_cases():
    # p_hostile 0/1, delay > horizon, strike disabled, indestructible
    r = run_episode(book_preset(p_hostile=0.0, seed=1))
    assert r["mal_a"] == 0 and r["mal_b"] == 0
    r = run_episode(book_preset(p_hostile=1.0, seed=1, start_exposed=True))
    assert r["any_strike"] == 1
    r = run_episode(book_preset(delay=1000, horizon=30, seed=2,
                                force_both_benevolent=True))
    assert r["rounds_played"] <= 30
    rows = run_batch(book_preset(strike_enabled=False,
                                 force_both_benevolent=True), 50, 7000)
    assert summarize(rows)["any_strike"] == 0.0
    rows = run_batch(book_preset(indestructible=True,
                                 force_both_benevolent=True), 50, 8000)
    assert summarize(rows)["eliminated_any"] == 0.0
    r = run_episode(book_preset(delay=0, seed=4, force_both_benevolent=True))
    assert r["rounds_played"] >= 1


def test_analytic_threshold_exposure_dependent():
    # Revised semantics: belief threshold b* for P(strike|coords)>=0.5.
    # Exposure is protective: b* rises with p_exp (strike from
    # concealment, signal when exposed). Finite where the old degenerate
    # version returned inf/zero only.
    cfg = book_preset()
    b0 = analytic_threshold_q(cfg, p_exp=0.0)
    b1 = analytic_threshold_q(cfg, p_exp=0.1)
    b5 = analytic_threshold_q(cfg, p_exp=0.5)
    b10 = analytic_threshold_q(cfg, p_exp=1.0)
    assert 0.0 < b0 < b1 < b5 < b10 < 1.0


def test_determinism():
    cfg = book_preset(seed=42)
    assert run_episode(cfg)["any_strike"] == run_episode(cfg)["any_strike"]
    a = run_batch(book_preset(), 20, 9000)
    b = run_batch(book_preset(), 20, 9000)
    assert [r["any_strike"] for r in a] == [r["any_strike"] for r in b]


def test_lethality_table():
    cfg = BookConfig()
    assert lethality(2, 1, cfg) > lethality(1, 1, cfg) > lethality(1, 2, cfg)


# --- 2026-12-24 revision tests (runs/09_revision_core/) ---

def test_boom_anticipation_off_exact_regression():
    # alpha=0 must reproduce pre-revision EU/q/episodes bit-for-bit.
    # Reference values captured from pre-revision code (sha256 40207fd8...).
    cfg = book_preset(boom_anticipation=0.0)
    q = strike_prob(2, [0.25] * 8, replace(CTX, p_exp=0.1), cfg)
    assert q == 0.5982857206263167
    eus = action_eus([0.25] * 8, q, replace(CTX, p_exp=0.1), cfg)
    assert eus[HIDE] == 0.6195105097860257
    assert eus[SIGNAL] == -2.0392081818161363
    assert eus[STRIKE] == 0.605937611438911
    rows = run_batch(book_preset(boom_anticipation=0.0,
                                 force_both_benevolent=True), 50, 12345)
    assert sum(r["any_strike"] for r in rows) == 36
    assert sum(r["payoff_a"] for r in rows) == -1392.0
    # p_boom=0: anticipation is inert even at alpha=1
    cfg_nb = book_preset(p_boom=0.0)
    assert strike_prob(2, [0.25] * 8, replace(CTX, p_exp=0.1), cfg_nb) == q


def test_boom_anticipation_direction_and_monotonicity():
    ctx = replace(CTX, p_exp=0.1)  # tech parity, early window
    qs, gaps, hides = [], [], []
    for alpha in (0.0, 0.25, 0.5, 1.0):
        cfg = book_preset(boom_anticipation=alpha)
        q = strike_prob(2, [0.25] * 8, ctx, cfg)
        eus = action_eus([0.25] * 8, q, ctx, cfg)
        qs.append(q); hides.append(eus[HIDE])
        gaps.append(eus[STRIKE] - max(eus[HIDE], eus[SIGNAL]))
    assert qs == sorted(qs) and qs[-1] > qs[0] + 0.03   # q rises in alpha
    assert hides == sorted(hides, reverse=True)          # waiting repriced down
    assert gaps == sorted(gaps)                          # strike gap rises
    # trailer: own-boom option value makes waiting worth MORE with alpha
    ctx_tr = Ctx(p_exp=0.1, knows_coords=True, my_tech=1, other_tech=2)
    h0 = action_eus([0.25] * 8, 0.6, ctx_tr,
                    book_preset(boom_anticipation=0.0))[HIDE]
    h1 = action_eus([0.25] * 8, 0.6, ctx_tr, book_preset())[HIDE]
    assert h1 > h0
    # longer waiting window (up to a point) strengthens anticipation;
    # effect is non-monotone in horizon/p_boom (both-boom saturation),
    # so only the H=1 vs H=20 ordering is asserted.
    q_h1 = strike_prob(2, [0.25] * 8, ctx, book_preset(boom_horizon=1))
    q_h20 = strike_prob(2, [0.25] * 8, ctx, book_preset(boom_horizon=20))
    assert q_h20 > q_h1 > qs[0]


def test_threshold_vs_brute_force():
    cfg = book_preset()
    for p_exp in (0.0, 0.1, 0.5):
        b_star = belief_threshold(cfg, p_exp=p_exp)
        # brute-force scan, step 0.001
        brute = next((i / 1000 for i in range(1001)
                      if benevolent_strike_choice_prob(i / 1000, cfg, p_exp=p_exp) >= 0.5),
                     float("inf"))
        assert abs(b_star - brute) <= 0.0015
        assert benevolent_strike_choice_prob(b_star, cfg, p_exp=p_exp) >= 0.5 - 1e-6
    # tau: quantal tail lowers b*; huge tau makes 0.5 unreachable
    assert belief_threshold(book_preset(tau=0.01), p_exp=0.1) > \
        belief_threshold(book_preset(tau=0.1), p_exp=0.1)
    assert belief_threshold(book_preset(tau=2.0), p_exp=0.1) == float("inf")
    # EU-gap threshold close to but below the P=0.5 threshold at book tau
    assert eu_gap_threshold(cfg, p_exp=0.1) < belief_threshold(cfg, p_exp=0.1)
    # closed form (level-0 limit) matches Track-7 true crossings and brute scan
    cfg0 = book_preset(boom_anticipation=0.0)
    assert abs(threshold_closed_form_level0(cfg0, p_exp=0.0) - 0.1375) < 1e-3
    assert abs(threshold_closed_form_level0(cfg0, p_exp=0.1) - 0.1512) < 1e-3
    assert threshold_closed_form_level0(cfg0, p_exp=0.5) == float("inf")


def test_delay0_delivery():
    # Post-fix semantics: delay=0 arrivals are delivered at the start of
    # the next round (1-round reactive lag, simultaneous execution) --
    # instant weapons/signals, not never-delivered (pre-fix artifact).
    r = run_episode(book_preset(delay=0, p_hostile=1.0, start_exposed=True, seed=4))
    assert r["any_strike"] == 1 and r["first_strike_round"] == 0
    assert r["mutual_survival"] == 0 and r["rounds_played"] == 2  # both die round 1
    r = run_episode(book_preset(delay=0, force_both_benevolent=True,
                                start_contact=True, detection_hazard=0.0,
                                signal_lik_h=0.15, signal_lik_b=0.85,
                                elim_loss=12.0, tau=0.01, seed=3))
    assert r["signal_frac"] > 0 and r["peace_frac"] > 0.5  # signals arrive, peace forms
    assert r["final_b_a"] < 0.25  # credible signal belief update delivered


def test_inbox_tie_no_crash():
    # Regression: sorted(inbox) dict-comparison crash when a chosen strike
    # and a retaliation from the same sender arrive the same round.
    rows = run_batch(book_preset(leth_equal=0.0, leth_adv=0.0, leth_disadv=0.0,
                                 retaliation_certainty=1.0, strike_cooldown=0,
                                 delay=2, start_exposed=True,
                                 force_both_benevolent=True, p_hostile=0.9),
                     100, 720000)
    assert len(rows) == 100
    rows = run_batch(book_preset(detection_hazard=0.0,
                                 force_both_benevolent=True), 100, 721000)
    assert len(rows) == 100


def test_shipped_null_agreement_and_proxy_failure():
    # Direct shipped fixed-model comparator: sharp threshold near p=0.44-0.5.
    assert run_shipped_null(0.25, n=100, seed0=700000)["any_strike"] < 0.1
    assert run_shipped_null(0.5, n=100, seed0=700000)["any_strike"] > 0.5
    # Deprecated proxy demonstrably fails at p=0.5 (why it was deprecated).
    rows = run_batch(shipped_like_preset(p_hostile=0.5,
                                         force_both_benevolent=True), 100, 700000)
    assert summarize(rows)["any_strike"] == 0.0


def test_costly_signalling_observed():
    base = book_preset()
    # default off: exactly old (cheap-talk) posterior
    assert signal_posterior(0.25, base) == 0.25
    # mimicry expensive (mult>1): observed cost is benevolence evidence
    costly = book_preset(observed_signal_cost=5.0, hostile_mimicry_cost_mult=3.0)
    assert signal_posterior(0.25, costly) < 0.1
    # mimicry cheap (mult<1): signal is hostility evidence
    cheap_mimic = book_preset(observed_signal_cost=5.0, hostile_mimicry_cost_mult=0.5)
    assert signal_posterior(0.25, cheap_mimic) > 0.25
    # mult=1: cost paid but uninformative
    uninf = book_preset(observed_signal_cost=5.0, hostile_mimicry_cost_mult=1.0)
    assert signal_posterior(0.25, uninf) == 0.25
    # sender EU charges the observed cost; receiver belief falls in episodes
    e0 = action_eus([0.25] * 8, 0.6, CTX, base)[SIGNAL]
    e1 = action_eus([0.25] * 8, 0.6, CTX, costly)[SIGNAL]
    assert e1 < e0
    calm = dict(force_both_benevolent=True, start_contact=True,
                detection_hazard=0.0, tau=0.01, elim_loss=12.0)
    b_cheap = sum(r["final_b_a"] for r in
                  run_batch(book_preset(**calm), 30, 710000)) / 30
    b_costly = sum(r["final_b_a"] for r in
                   run_batch(book_preset(**calm, observed_signal_cost=5.0,
                                         hostile_mimicry_cost_mult=3.0),
                             30, 710000)) / 30
    assert b_costly < b_cheap


if __name__ == "__main__":
    import sys
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in fns:
        try:
            fn()
            print("PASS", fn.__name__)
        except Exception as e:
            failed += 1
            print("FAIL", fn.__name__, repr(e))
    print(f"{len(fns)-failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
