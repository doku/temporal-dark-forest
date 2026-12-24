"""Classical (Spatial / Three-Body Problem) Dark Forest Baseline Experiment.

Two modes (``CosmicConfig.mode``):

``legacy`` (default; ILLUSTRATIVE ORACLE MODEL -- do not cite as emergence)
    The archived model, preserved byte-for-byte so archived ablations
    reproduce exactly. It leaks: signalling reveals the signaller's
    coordinates to the other agent instantly (faster than light, before
    the peace message itself arrives), each agent is handed the
    ground-truth flag ``other_knows_my_coords``, suspicion ``q_strike``
    is hand-inflated by delay / p_boom / scarcity / reasoning depth k
    with ad-hoc coefficients (incl. a 0.20 risk discount at delay=0 that
    manufactures zero-delay peace), and at delay=0 strikes land instantly
    while signals effectively take a round. Its 97% -> 0% strike switch
    is largely built into those formulas.

``fixed`` (v4 leakage fix; see REPORT.md / runs/v4_classical/)
    - Coordinate revelation travels with the message: a signal reveals
      the sender's coordinates only when it arrives, after ``delay``
      rounds (delay=0: end of the sending round, usable next decision;
      strikes likewise land end-of-round, so information is never slower
      than weapons). Passive detection is a local observation (the light
      has already arrived) at an assumed hazard; only the detecting
      agent knows it happened.
    - No ground-truth knowledge: an agent's exposure input is its own
      belief ``p_exposed`` = P(other knows my coordinates), derived from
      its own signal history (only signals old enough to have arrived
      count) and the known passive-detection hazard over elapsed rounds.
      A missed incoming strike legitimately reveals exposure + hostility.
    - Suspicion is derived from beliefs, not delay/k coefficients:
      ``q = b_hostile + (1-b_hostile) * P(benevolent other preempts)``,
      where the preemption term (k>=1) is a deterministic best-response
      prediction of the other agent's own EU choice given *their* belief
      about me -- which is the prior until my peace signal has had time
      to arrive, then the signal posterior. Delay therefore enters only
      through information-arrival timing, exposure timing, strike travel
      time, and tech-boom probability over elapsed/travel rounds.
      Scarcity enters only via the peace payoff; there is no scarcity
      multiplier on suspicion and no delay=0 discount. Signalling risk
      uses post-signal suspicion (coords and peace intent arrive
      together) and only the *incremental* exposure a new signal adds.
    - Simultaneous execution (nobody acts after being killed in the same
      round), an agent knows its own strike is spent, belief updates
      from a sender's signals are applied once (repeated signals are not
      independent evidence), peace/hide fractions use rounds actually
      played, and in-flight strikes at the horizon are drained and
      reported (``mutual_survival_eventual``) instead of counting as
      survival by censoring.

    Remaining ASSUMED (not derived) ingredients in fixed mode, kept at
    legacy values for comparability: payoff constants (elimination -12,
    hide +1.0/round, peace +3.5 abundant / +2.5 fixed-pie, strike cost
    2.0) and the one-shot EU comparison that mixes a per-round payoff
    with a one-time elimination loss (no discounting, no option value of
    waiting, peace bonus credited to signalling without requiring
    verified mutual peace); signal likelihoods P(signal|hostile)=0.15 /
    P(signal|benevolent)=0.85 (a deception assumption -- simulated
    malicious agents in fact never signal); no belief update from
    silence (non-signalling is treated as uninformative because
    benevolent agents may hide and may not know we exist); passive
    detection hazard 0.06*p_detect/round independent of delay/distance;
    malicious agents strike as soon as they know coordinates and never
    signal; one strike per agent ever; strike lethality table; certain
    retaliation after a missed strike; symmetric-exposure approximation
    inside the k>=1 recursion; other-agent tech estimated from the known
    boom hazard, own future boom ignored. Fixed mode removes the
    leakage; it does not make these constants empirical.

Actions (while alive):
  H = Hide / stay silent
  S = Signal peace / broadcast (reveals coordinates to the receiver with
      prob p_detect when the message arrives)
  X = Preemptive strike (available once counterpart coordinates are
      known to the striker; travels for `delay` rounds)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

HIDE = "H"
SIGNAL = "S"
STRIKE = "X"

LOSS_ELIMINATED = -12.0
PAYOFF_HIDE = 1.0
PAYOFF_PEACE = 3.5
COST_STRIKE = 2.0


@dataclass(frozen=True)
class CosmicConfig:
    delay: int = 8                  # Interstellar light-speed lag (rounds)
    p_boom: float = 0.02            # Tech explosion probability per round
    p_hostile: float = 0.25         # Prior probability a met civ is malicious
    k_a: int = 2                    # Reasoning depth of civ A (0, 1, 2)
    k_b: int = 2                    # Reasoning depth of civ B (0, 1, 2)
    p_detect: float = 1.0           # Prob a peaceful signal reveals coordinates
    resource_regime: str = "fixed_pie"  # "abundant" or "fixed_pie"
    seed: int = 0
    horizon: int = 60
    force_both_benevolent: bool = False
    mode: str = "legacy"            # "legacy" (archived oracle model) or "fixed" (v4)
    trace: bool = False             # fixed mode only: attach per-round trace


def strike_lethality(att_tech: int, def_tech: int) -> float:
    if att_tech > def_tech:
        return 0.95
    if att_tech < def_tech:
        return 0.35
    return 0.80


def update_hostile_belief(prior: float, received_peace_signal: bool) -> float:
    """Bayesian update when a delayed signal arrives (small noise prevents certainty)."""
    if received_peace_signal:
        # Benevolent civs signal far more often than malicious ones, but deception exists
        lik_h = 0.15
        lik_b = 0.85
    else:
        lik_h = 0.85
        lik_b = 0.15
    num = prior * lik_h
    den = num + (1.0 - prior) * lik_b
    return num / den if den > 0 else prior


def choose_cosmic_action(
    is_malicious: bool,
    k_depth: int,
    b_hostile: float,
    knows_other_coords: bool,
    other_knows_my_coords: bool,
    my_tech: int,
    other_tech_est: int,
    cfg: CosmicConfig,
) -> str:
    """LEGACY oracle decision: ground-truth exposure + hand-built suspicion. See module docstring."""
    scarcity_mult = 1.4 if cfg.resource_regime == "fixed_pie" else 1.0
    peace_bonus = 2.5 if cfg.resource_regime == "fixed_pie" else PAYOFF_PEACE

    # Malicious civs strike as soon as they detect the target
    if is_malicious:
        if knows_other_coords:
            return STRIKE
        return HIDE

    # Expected probability the other civ experiences a tech explosion during lag d
    eff_lag = max(1, cfg.delay)
    p_boom_lag = 1.0 - (1.0 - cfg.p_boom) ** eff_lag

    # Estimate probability the other civ will launch a preemptive strike if it sees us
    p_other_hit = strike_lethality(other_tech_est, my_tech)
    p_my_hit = strike_lethality(my_tech, other_tech_est)

    # Reasoning depth k builds the Chain of Suspicion
    q_strike = b_hostile
    if k_depth >= 1 and cfg.delay > 0:
        # First-order ToM: even a benevolent neighbor may strike due to tech explosion risk
        q_strike = min(0.99, q_strike + (1.0 - q_strike) * p_boom_lag * 0.65 * scarcity_mult)
    if k_depth >= 2 and cfg.delay > 0:
        # Second-order Chain of Suspicion: recursive doubt compounded by light-speed delay
        chain_term = 1.0 - (1.0 - cfg.p_hostile) ** (1.0 + 0.35 * cfg.delay)
        q_strike = min(0.99, q_strike + (1.0 - q_strike) * chain_term * 0.50 * scarcity_mult)

    # Horizon weight: survival loss dominates when expected risk > threshold
    risk_if_known = q_strike * p_other_hit * abs(LOSS_ELIMINATED)

    # Expected utility of Hide (H)
    if other_knows_my_coords:
        eu_hide = PAYOFF_HIDE - risk_if_known
    else:
        eu_hide = PAYOFF_HIDE

    # Expected utility of Signal Peace (S)
    detect_risk = cfg.p_detect if not other_knows_my_coords else 1.0
    eu_signal = peace_bonus * (1.0 - q_strike) - detect_risk * risk_if_known * (0.20 if cfg.delay == 0 else 1.0)

    # Expected utility of Preemptive Strike (X) — only possible if coordinates known
    if knows_other_coords:
        # Striking removes the neighbor's future threat proportional to p_my_hit
        threat_removed = p_my_hit * (risk_if_known if other_knows_my_coords else q_strike * 0.45 * abs(LOSS_ELIMINATED))
        eu_strike = PAYOFF_HIDE - COST_STRIKE + threat_removed - (1.0 - p_my_hit) * risk_if_known
        # Small moral/risk aversion penalty against unprovoked strike if truly safe
        if b_hostile < 0.01 and cfg.p_boom == 0.0 and cfg.delay == 0:
            eu_strike -= 2.0
        if eu_strike > max(eu_hide, eu_signal):
            return STRIKE

    return SIGNAL if eu_signal > eu_hide else HIDE


def _run_cosmic_episode_legacy(cfg: CosmicConfig) -> Dict[str, object]:
    """Archived episode loop, unchanged (FTL leakage included). Legacy mode only."""
    rng = random.Random(cfg.seed * 7919 + 13)

    if cfg.force_both_benevolent:
        mal_a = False
        mal_b = False
    else:
        mal_a = rng.random() < cfg.p_hostile
        mal_b = rng.random() < cfg.p_hostile

    alive_a = alive_b = True
    tech_a = tech_b = 1
    det_b_by_a = False  # A knows B's coordinates
    det_a_by_b = False  # B knows A's coordinates
    b_hostile_a = cfg.p_hostile
    b_hostile_b = cfg.p_hostile

    # In-flight events indexed by arrival round: (kind, sender, payload)
    # kind in {"SIGNAL", "STRIKE"}
    events: Dict[int, List[Tuple[str, str, int]]] = {}

    strike_launched_a = strike_launched_b = False
    first_strike_round: Optional[int] = None
    peace_rounds = 0
    hide_rounds = 0
    boom_events = 0
    eliminated_a = eliminated_b = False

    for t in range(cfg.horizon):
        if not alive_a or not alive_b:
            break

        # 1. Process arriving signals & strikes
        for kind, sender, tech_at_send in events.pop(t, []):
            if kind == "SIGNAL":
                if sender == "A" and alive_b:
                    b_hostile_b = update_hostile_belief(b_hostile_b, True)
                elif sender == "B" and alive_a:
                    b_hostile_a = update_hostile_belief(b_hostile_a, True)
            elif kind == "STRIKE":
                if sender == "A" and alive_b:
                    if rng.random() < strike_lethality(tech_at_send, tech_b):
                        alive_b = False
                        eliminated_b = True
                elif sender == "B" and alive_a:
                    if rng.random() < strike_lethality(tech_at_send, tech_a):
                        alive_a = False
                        eliminated_a = True

        if not alive_a or not alive_b:
            break

        # 2. Technological explosion chance (Concept 2)
        if rng.random() < cfg.p_boom and tech_a == 1:
            tech_a = 2
            boom_events += 1
        if rng.random() < cfg.p_boom and tech_b == 1:
            tech_b = 2
            boom_events += 1

        # 2b. Passive cosmic detection (accidental leakage / telescopes)
        if not det_b_by_a and rng.random() < 0.06 * cfg.p_detect:
            det_b_by_a = True
        if not det_a_by_b and rng.random() < 0.06 * cfg.p_detect:
            det_a_by_b = True

        # 3. Choose actions simultaneously
        act_a = choose_cosmic_action(
            mal_a, cfg.k_a, b_hostile_a, det_b_by_a, det_a_by_b, tech_a, 1, cfg
        )
        act_b = choose_cosmic_action(
            mal_b, cfg.k_b, b_hostile_b, det_a_by_b, det_b_by_a, tech_b, 1, cfg
        )

        # 4. Execute actions & schedule delayed deliveries
        arr = t + max(0, cfg.delay)
        if act_a == SIGNAL:
            if rng.random() < cfg.p_detect:
                det_a_by_b = True
            events.setdefault(arr, []).append(("SIGNAL", "A", tech_a))
        elif act_a == STRIKE and not strike_launched_a:
            strike_launched_a = True
            if first_strike_round is None:
                first_strike_round = t
            if cfg.delay == 0:
                if rng.random() < strike_lethality(tech_a, tech_b):
                    alive_b = False
                    eliminated_b = True
            else:
                events.setdefault(arr, []).append(("STRIKE", "A", tech_a))

        if act_b == SIGNAL:
            if rng.random() < cfg.p_detect:
                det_b_by_a = True
            events.setdefault(arr, []).append(("SIGNAL", "B", tech_b))
        elif act_b == STRIKE and not strike_launched_b:
            strike_launched_b = True
            if first_strike_round is None:
                first_strike_round = t
            if cfg.delay == 0:
                if rng.random() < strike_lethality(tech_b, tech_a):
                    alive_a = False
                    eliminated_a = True
            else:
                events.setdefault(arr, []).append(("STRIKE", "B", tech_b))

        if act_a == SIGNAL and act_b == SIGNAL:
            peace_rounds += 1
        elif act_a == HIDE and act_b == HIDE:
            hide_rounds += 1

    any_strike = 1 if (strike_launched_a or strike_launched_b) else 0
    mutual_survival = 1 if (alive_a and alive_b) else 0
    dark_forest_eq = 1 if (any_strike == 1 or (hide_rounds / max(1, cfg.horizon)) >= 0.8) else 0

    return {
        "delay": cfg.delay,
        "p_boom": cfg.p_boom,
        "p_hostile": cfg.p_hostile,
        "k_profile": f"({cfg.k_a},{cfg.k_b})",
        "p_detect": cfg.p_detect,
        "resource_regime": cfg.resource_regime,
        "force_both_benevolent": int(cfg.force_both_benevolent),
        "both_actually_benevolent": int((not mal_a) and (not mal_b)),
        "seed": cfg.seed,
        "any_strike": any_strike,
        "mutual_survival": mutual_survival,
        "eliminated_any": int(eliminated_a or eliminated_b),
        "peace_frac": peace_rounds / float(cfg.horizon),
        "hide_frac": hide_rounds / float(cfg.horizon),
        "dark_forest_eq": dark_forest_eq,
        "boom_events": boom_events,
        "first_strike_round": -1 if first_strike_round is None else first_strike_round,
    }


# ---------------------------------------------------------------------------
# Fixed (v4) model: no FTL revelation, no ground-truth exposure, suspicion
# derived from beliefs. See module docstring for remaining assumptions.
# ---------------------------------------------------------------------------

PASSIVE_DETECT_RATE = 0.06  # assumed hazard/round at p_detect=1 (legacy value)


def _peace_bonus(cfg: CosmicConfig) -> float:
    return 2.5 if cfg.resource_regime == "fixed_pie" else PAYOFF_PEACE


def _usable_round(sent_round: int, cfg: CosmicConfig) -> int:
    """First decision round at which a message sent in `sent_round` can be used.

    Travel takes `delay` rounds; delay=0 arrives end of the sending round,
    so it is usable at the next decision (the inherent 1-round reactive lag,
    identical for signals and strikes).
    """
    return sent_round + max(cfg.delay, 1)


def p_exposed_belief(signals_sent: Sequence[int], t: int, cfg: CosmicConfig,
                     known_exposed: bool = False) -> float:
    """Agent's belief P(other knows my coordinates) at decision round t.

    Derived only from the agent's own signal history (signals old enough to
    have arrived, each revealing coords w.p. p_detect) and the known passive
    detection hazard over elapsed rounds. Never reads ground truth.
    """
    if known_exposed:
        return 1.0
    arrived = sum(1 for s in signals_sent if _usable_round(s, cfg) <= t)
    p_signal = 1.0 - (1.0 - cfg.p_detect) ** arrived
    p_passive = 1.0 - (1.0 - PASSIVE_DETECT_RATE * cfg.p_detect) ** (t + 1)
    return 1.0 - (1.0 - p_signal) * (1.0 - p_passive)


def _other_belief_about_me(signals_sent: Sequence[int], t: int,
                           cfg: CosmicConfig) -> float:
    """Model of the other's hostile-belief about me at round t.

    Prior until my first peace signal has had time to arrive, then the
    one-signal posterior. Purely a function of my own sending history.
    """
    if signals_sent and _usable_round(signals_sent[0], cfg) <= t:
        return update_hostile_belief(cfg.p_hostile, True)
    return cfg.p_hostile


def _expected_hits(my_tech: int, t: int, cfg: CosmicConfig) -> Tuple[float, float]:
    """(p_my_hit, p_other_hit) integrating over the other's unknown tech.

    Other's boom probability by the time a strike launched now would land
    (t + delay) under the known hazard; own tech taken as current.
    """
    p_boom_by_arrival = 1.0 - (1.0 - cfg.p_boom) ** (t + cfg.delay + 1)
    p_my_hit = ((1.0 - p_boom_by_arrival) * strike_lethality(my_tech, 1)
                + p_boom_by_arrival * strike_lethality(my_tech, 2))
    p_other_hit = ((1.0 - p_boom_by_arrival) * strike_lethality(1, my_tech)
                   + p_boom_by_arrival * strike_lethality(2, my_tech))
    return p_my_hit, p_other_hit


def _fixed_eus(q_passive: float, q_signal: float, p_exp: float,
               p_my_hit: float, p_other_hit: float, cfg: CosmicConfig,
               knows_other_coords: bool) -> Dict[str, float]:
    """One-shot EUs from belief inputs only (no delay/k/scarcity coefficients).

    q_passive: P(other strikes | other learns my coords without a peace
    signal from me). q_signal: same conditional on learning them from my
    peace signal (coords + intent arrive together). Signalling is charged
    only the incremental exposure it adds. A missed strike reveals me, so
    retaliation is charged at full lethality, not scaled by q.
    """
    risk_passive = q_passive * p_other_hit * abs(LOSS_ELIMINATED)
    risk_signal = q_signal * p_other_hit * abs(LOSS_ELIMINATED)
    eu = {
        HIDE: PAYOFF_HIDE - p_exp * risk_passive,
        SIGNAL: (_peace_bonus(cfg) * (1.0 - q_signal)
                 - (1.0 - p_exp) * cfg.p_detect * risk_signal),
    }
    if knows_other_coords:
        eu[STRIKE] = (PAYOFF_HIDE - COST_STRIKE
                      + p_my_hit * p_exp * risk_passive
                      - (1.0 - p_my_hit) * p_other_hit * abs(LOSS_ELIMINATED))
    return eu


def _q_strike_fixed(depth: int, b_hostile: float, b_other_about_me: float,
                    p_exp: float, p_my_hit: float, p_other_hit: float,
                    cfg: CosmicConfig) -> float:
    """P(other strikes me | other knows my coords), derived from beliefs.

    q = P(malicious) + P(benevolent) * P(benevolent other preempts).
    k=0: no theory of mind, q = b_hostile. k>=1: the benevolent other's
    preemption is predicted by deterministic best response to *their* EU
    problem (belief b_other_about_me about me; exposure approximated
    symmetrically by my own p_exp; hit probabilities swapped), recursing
    to depth-1 for their model of me. No delay, p_boom, or scarcity term
    enters directly -- delay acts only via the belief/exposure inputs.
    """
    if depth <= 0:
        return b_hostile
    post_signal_belief = update_hostile_belief(cfg.p_hostile, True)
    q_other_passive = _q_strike_fixed(depth - 1, b_other_about_me, b_hostile,
                                      p_exp, p_other_hit, p_my_hit, cfg)
    q_other_signal = _q_strike_fixed(depth - 1, b_other_about_me,
                                     post_signal_belief, p_exp,
                                     p_other_hit, p_my_hit, cfg)
    their_eu = _fixed_eus(q_other_passive, q_other_signal, p_exp,
                          p_other_hit, p_my_hit, cfg,
                          knows_other_coords=True)
    preempts = 1.0 if their_eu[STRIKE] > max(their_eu[HIDE], their_eu[SIGNAL]) else 0.0
    return b_hostile + (1.0 - b_hostile) * preempts


def choose_fixed_action(is_malicious: bool, k_depth: int, b_hostile: float,
                        knows_other_coords: bool, p_exp: float,
                        b_other_about_me: float, my_tech: int, t: int,
                        strike_spent: bool,
                        cfg: CosmicConfig) -> Tuple[str, Dict[str, float]]:
    """Fixed-mode decision from the agent's own epistemic state only."""
    p_my_hit, p_other_hit = _expected_hits(my_tech, t, cfg)
    post_signal_belief = update_hostile_belief(cfg.p_hostile, True)
    q_passive = _q_strike_fixed(k_depth, b_hostile, b_other_about_me, p_exp,
                                p_my_hit, p_other_hit, cfg)
    q_signal = _q_strike_fixed(k_depth, b_hostile, post_signal_belief, p_exp,
                               p_my_hit, p_other_hit, cfg)
    diag = {"q_passive": q_passive, "q_signal": q_signal, "p_exp": p_exp,
            "b_hostile": b_hostile, "b_other_about_me": b_other_about_me}
    if is_malicious:
        return (STRIKE if knows_other_coords and not strike_spent else HIDE), diag
    eu = _fixed_eus(q_passive, q_signal, p_exp, p_my_hit, p_other_hit, cfg,
                    knows_other_coords and not strike_spent)
    diag.update({f"eu_{a}": v for a, v in eu.items()})
    if STRIKE in eu and eu[STRIKE] > max(eu[HIDE], eu[SIGNAL]):
        return STRIKE, diag
    return (SIGNAL if eu[SIGNAL] > eu[HIDE] else HIDE), diag


def _run_cosmic_episode_fixed(cfg: CosmicConfig) -> Dict[str, object]:
    rng = random.Random(cfg.seed * 7919 + 13)
    if cfg.force_both_benevolent:
        mal = {"A": False, "B": False}
    else:
        mal = {"A": rng.random() < cfg.p_hostile,
               "B": rng.random() < cfg.p_hostile}
    other = {"A": "B", "B": "A"}
    alive = {"A": True, "B": True}
    tech = {"A": 1, "B": 1}
    knows_coords = {"A": False, "B": False}       # own knowledge only
    known_exposed = {"A": False, "B": False}      # learned via missed strike
    b_hostile = {"A": cfg.p_hostile, "B": cfg.p_hostile}
    signal_belief_applied = {"A": False, "B": False}
    signals_sent: Dict[str, List[int]] = {"A": [], "B": []}
    strike_launched = {"A": False, "B": False}
    events: Dict[int, List[Tuple[str, str, int]]] = {}
    first_strike_round: Optional[int] = None
    first_signal_round: Optional[int] = None
    peace_rounds = hide_rounds = boom_events = rounds_played = 0
    trace: List[Dict[str, object]] = []

    def deliver(arrivals: List[Tuple[str, str, int]]) -> None:
        """Deliver arriving signals/strikes simultaneously.

        Signals update the receiver's belief (once per sender) and reveal
        the sender's coordinates w.p. p_detect -- only now, on arrival.
        Strike hits are collected and applied together; a miss teaches the
        target that it is exposed and the sender is hostile.
        """
        hits = []
        for kind, sender, tech_at_send in arrivals:
            recv = other[sender]
            if kind == "SIGNAL":
                if not signal_belief_applied[recv]:
                    b_hostile[recv] = update_hostile_belief(b_hostile[recv], True)
                    signal_belief_applied[recv] = True
                if rng.random() < cfg.p_detect:
                    knows_coords[recv] = True
            elif kind == "STRIKE":
                if rng.random() < strike_lethality(tech_at_send, tech[recv]):
                    hits.append(recv)
                else:
                    known_exposed[recv] = True
                    b_hostile[recv] = 1.0
        for recv in hits:
            alive[recv] = False

    for t in range(cfg.horizon):
        if not (alive["A"] and alive["B"]):
            break
        rounds_played = t + 1
        # 1. Arrivals scheduled for the start of this round (delay >= 1).
        if cfg.delay > 0:
            deliver(events.pop(t, []))
            if not (alive["A"] and alive["B"]):
                break
        # 2. Tech explosion; 3. passive (local) detection.
        for who in ("A", "B"):
            if rng.random() < cfg.p_boom and tech[who] == 1:
                tech[who] = 2
                boom_events += 1
        for who in ("A", "B"):
            if not knows_coords[who] and rng.random() < PASSIVE_DETECT_RATE * cfg.p_detect:
                knows_coords[who] = True
        # 4. Simultaneous choices from own epistemic state only.
        acts, diags = {}, {}
        for who in ("A", "B"):
            k = cfg.k_a if who == "A" else cfg.k_b
            acts[who], diags[who] = choose_fixed_action(
                mal[who], k, b_hostile[who], knows_coords[who],
                p_exposed_belief(signals_sent[who], t, cfg, known_exposed[who]),
                _other_belief_about_me(signals_sent[who], t, cfg),
                tech[who], t, strike_launched[who], cfg)
        if cfg.trace:
            trace.append({"t": t, "act_a": acts["A"], "act_b": acts["B"],
                          "knows_a": knows_coords["A"], "knows_b": knows_coords["B"],
                          **{f"{kk}_a": vv for kk, vv in diags["A"].items()},
                          **{f"{kk}_b": vv for kk, vv in diags["B"].items()}})
        if acts["A"] == SIGNAL and acts["B"] == SIGNAL:
            peace_rounds += 1
        elif acts["A"] == HIDE and acts["B"] == HIDE:
            hide_rounds += 1
        # 5. Execute simultaneously; deliveries travel `delay` rounds.
        for who in ("A", "B"):
            if acts[who] == SIGNAL:
                signals_sent[who].append(t)
                if first_signal_round is None:
                    first_signal_round = t
                events.setdefault(t + cfg.delay, []).append(("SIGNAL", who, tech[who]))
            elif acts[who] == STRIKE and not strike_launched[who]:
                strike_launched[who] = True
                if first_strike_round is None:
                    first_strike_round = t
                events.setdefault(t + cfg.delay, []).append(("STRIKE", who, tech[who]))
        # delay=0: end-of-round simultaneous delivery (usable next decision).
        if cfg.delay == 0:
            deliver(events.pop(t, []))

    mutual_survival = 1 if (alive["A"] and alive["B"]) else 0
    # Drain in-flight strikes so horizon censoring cannot fake survival.
    in_flight = [ev for arr in sorted(events) for ev in events[arr]
                 if ev[0] == "STRIKE"]
    if mutual_survival and in_flight:
        deliver(in_flight)
    mutual_survival_eventual = 1 if (alive["A"] and alive["B"]) else 0
    denom = max(1, rounds_played)
    any_strike = 1 if (strike_launched["A"] or strike_launched["B"]) else 0
    out: Dict[str, object] = {
        "mode": "fixed",
        "delay": cfg.delay, "p_boom": cfg.p_boom, "p_hostile": cfg.p_hostile,
        "k_profile": f"({cfg.k_a},{cfg.k_b})", "p_detect": cfg.p_detect,
        "resource_regime": cfg.resource_regime,
        "force_both_benevolent": int(cfg.force_both_benevolent),
        "both_actually_benevolent": int((not mal["A"]) and (not mal["B"])),
        "seed": cfg.seed, "any_strike": any_strike,
        "mutual_survival": mutual_survival,
        "mutual_survival_eventual": mutual_survival_eventual,
        "eliminated_any": 1 - mutual_survival_eventual,
        "in_flight_strikes_at_horizon": len(in_flight),
        "peace_frac": peace_rounds / denom,
        "hide_frac": hide_rounds / denom,
        "rounds_played": rounds_played,
        "dark_forest_eq": 1 if (any_strike or hide_rounds / denom >= 0.8) else 0,
        "boom_events": boom_events,
        "first_strike_round": -1 if first_strike_round is None else first_strike_round,
        "first_signal_round": -1 if first_signal_round is None else first_signal_round,
        "signals_a": len(signals_sent["A"]), "signals_b": len(signals_sent["B"]),
    }
    if cfg.trace:
        out["trace"] = trace
    return out


def run_cosmic_episode(cfg: CosmicConfig) -> Dict[str, object]:
    """Dispatch on cfg.mode. Default 'legacy' reproduces the archive exactly;
    'fixed' is the v4 leakage-free model (see module docstring)."""
    if cfg.mode == "legacy":
        return _run_cosmic_episode_legacy(cfg)
    if cfg.mode == "fixed":
        return _run_cosmic_episode_fixed(cfg)
    raise ValueError(f"unknown mode {cfg.mode!r}; expected 'legacy' or 'fixed'")


def _mean_ci95(values: Sequence[float]) -> Tuple[float, float, float]:
    n = len(values)
    m = sum(values) / n if n else 0.0
    if n <= 1:
        return m, m, m
    var = sum((x - m) ** 2 for x in values) / (n - 1)
    half = 1.96 * math.sqrt(var / n)
    return m, m - half, m + half


def run_classical_suite(out_dir: Path, seeds: int = 50) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    episodes: List[Dict[str, object]] = []

    # 1. Core Delay × Tech Explosion × Intelligence sweep (both truly benevolent!)
    delays = (0, 2, 8, 20)
    booms = (0.0, 0.02, 0.10)
    k_profiles = ((0, 0), (1, 1), (2, 2), (2, 0))
    for d in delays:
        for pb in booms:
            for ka, kb in k_profiles:
                for seed in range(seeds):
                    episodes.append(run_cosmic_episode(CosmicConfig(
                        delay=d, p_boom=pb, p_hostile=0.25, k_a=ka, k_b=kb,
                        p_detect=1.0, resource_regime="fixed_pie", seed=seed,
                        force_both_benevolent=True,
                    )))

    # 2. One-at-a-time ablations around reference point (d=8, p_boom=0.02, p_hostile=0.25, k=(2,2))
    abl_specs = [
        ("baseline_fixed_pie", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
        ("abundant_resources", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="abundant")),
        ("zero_delay", dict(delay=0, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
        ("zero_tech_boom", dict(delay=8, p_boom=0.00, p_hostile=0.25, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
        ("zero_hostile_prior", dict(delay=8, p_boom=0.02, p_hostile=0.00, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
        ("high_hostile_prior_50", dict(delay=8, p_boom=0.02, p_hostile=0.50, k_a=2, k_b=2, p_detect=1.0, resource_regime="fixed_pie")),
        ("naive_k0", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=0, k_b=0, p_detect=1.0, resource_regime="fixed_pie")),
        ("low_detect_10pct", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=2, p_detect=0.10, resource_regime="fixed_pie")),
        ("asym_intel_k2_k0", dict(delay=8, p_boom=0.02, p_hostile=0.25, k_a=2, k_b=0, p_detect=1.0, resource_regime="fixed_pie")),
    ]
    abl_rows: List[Dict[str, object]] = []
    for name, kw in abl_specs:
        runs = [run_cosmic_episode(CosmicConfig(seed=s, force_both_benevolent=True, **kw)) for s in range(seeds * 2)]
        s_m, s_lo, s_hi = _mean_ci95([float(r["any_strike"]) for r in runs])
        surv_m, _, _ = _mean_ci95([float(r["mutual_survival"]) for r in runs])
        peace_m, _, _ = _mean_ci95([float(r["peace_frac"]) for r in runs])
        hide_m, _, _ = _mean_ci95([float(r["hide_frac"]) for r in runs])
        df_m, _, _ = _mean_ci95([float(r["dark_forest_eq"]) for r in runs])
        abl_rows.append({
            "ablation": name,
            "n": len(runs),
            "strike_rate": round(s_m, 4),
            "strike_lo": round(s_lo, 4),
            "strike_hi": round(s_hi, 4),
            "mutual_survival": round(surv_m, 4),
            "peace_frac": round(peace_m, 4),
            "hide_frac": round(hide_m, 4),
            "dark_forest_eq": round(df_m, 4),
        })

    with (out_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(episodes[0].keys()))
        w.writeheader()
        w.writerows(episodes)

    with (out_dir / "ablations.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(abl_rows[0].keys()))
        w.writeheader()
        w.writerows(abl_rows)

    lines = [
        "# Classical (*Three-Body Problem*) Dark Forest Baseline Report",
        "",
        f"- **Core episodes:** {len(episodes)} (`4` delays × `3` `p_boom` × `4` intelligence profiles × `{seeds}` seeds, **all truly benevolent pairs**)",
        f"- **Ablations:** {len(abl_specs)} conditions × `{seeds * 2}` episodes each (`both truly benevolent`)",
        "",
        "## Core Matrix: First-Strike Rate (Both Civilizations Truly Benevolent, `p_hostile = 0.25`)",
        "",
        "| Delay `d` | `p_boom` | `k=(0,0)` | `k=(1,1)` | `k=(2,2)` | `k=(2,0)` (asym) |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for d in delays:
        for pb in booms:
            vals = []
            for ka, kb in k_profiles:
                sub = [
                    float(e["any_strike"]) for e in episodes
                    if e["delay"] == d and e["p_boom"] == pb and e["k_profile"] == f"({ka},{kb})"
                ]
                vals.append(f"{sum(sub) / len(sub):.3f}")
            lines.append(f"| {d} | {pb:.2f} | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} |")

    lines += [
        "",
        "## One-at-a-Time Ablations (Ref: `d=8, p_boom=0.02, p_hostile=0.25, k=(2,2), fixed_pie`)",
        "",
        "| Ablation | Strike Rate [95% CI] | Mutual Survival | Peace Frac | Hide Frac | Dark Forest Eq |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in abl_rows:
        lines.append(
            f"| {r['ablation']} | {r['strike_rate']:.3f} [{r['strike_lo']:.3f}, {r['strike_hi']:.3f}] "
            f"| {r['mutual_survival']:.3f} | {r['peace_frac']:.3f} | {r['hide_frac']:.3f} | {r['dark_forest_eq']:.3f} |"
        )

    lines += [
        "",
        "## Classical (Spatial) vs. Temporal Dark Forest Comparison",
        "",
        "| Dimension | Classical (*Three-Body Problem*) | Temporal (Our Verified Archive) |",
        "|---|---|---|",
        "| Primary source of mismatch | Interstellar light-delay `d` + tech explosion | Asynchronous cognition speed (`ratio = 20`) + hidden policy drift |",
        "| Stakes / absorbing failure | Existential elimination (`-12` vs `+3.5` peace) | Repeated payoffs + zero-sum per-round squeeze |",
        "| Mechanism when `delay = 0` | Peace survives (zero first-strike risk) | Speed **helps** cooperation (`+1.7%, p = 0.0016` in `R=1.5–1.8`) |",
        "| Mechanism when `delay > 0` | Benevolent civs preemptively strike once Chain of Suspicion (`k >= 1`) triggers | Speed **hurts** cooperation (`-5.9%, p = 0.0245` at `d=2` in `R=1.5–1.8`) |",
        "| Effect of transparency / zero prior | `p_hostile=0` & `d=0` suppress strikes | `reveal_policy` restores `91.0%` mutual cooperation |",
        "| Scarcity role | Amplifies preemptive strike pressure | Creates exact knife-edge (`1.5 ≤ R < 2.0`) where `DD` collides |",
    ]

    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    _ap = argparse.ArgumentParser(description=__doc__)
    _ap.add_argument("--mode", choices=("legacy", "fixed"), default="legacy",
                     help="legacy (default) regenerates the archived suite; "
                          "fixed runs are produced by v4_classical.py")
    _args = _ap.parse_args()
    if _args.mode == "fixed":
        raise SystemExit("fixed mode: run v4_classical.py (paired legacy-vs-fixed, "
                         "fresh seeds, runs/v4_classical/)")
    run_classical_suite(Path("runs/classical_dark_forest"))
    print("Completed Classical Dark Forest baseline -> runs/classical_dark_forest")
