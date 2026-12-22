"""Classical (Spatial / Three-Body Problem) Dark Forest Baseline Experiment.

Models Liu Cixin's two axioms and two concepts of cosmic sociology:
  - Axiom 1 (Survival): Elimination is absorbing (-100 existential loss).
  - Axiom 2 (Finite Resources): Abundant vs. fixed_pie scarcity pressure.
  - Concept 1 (Chain of Suspicion): Recursive theory-of-mind depth k in {0, 1, 2}
    plus asymmetric intelligence k=(2, 0), interacting with light-speed delay d.
  - Concept 2 (Technological Explosion): Sudden capability jump p_boom per round
    that shifts strike lethality while messages or strikes are in transit.

Actions (while alive):
  H = Hide / stay silent (safe +1.0/round, zero detection risk)
  S = Signal peace / broadcast (reveals coordinates with prob p_detect;
      mutual verified peace pays +2.0/round)
  X = Preemptive strike (available once counterpart coordinates are detected;
      travels for `delay` rounds; hits with tech-dependent lethality)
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
    """Expected-utility decision under Chain of Suspicion & Tech Explosion."""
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


def run_cosmic_episode(cfg: CosmicConfig) -> Dict[str, object]:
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
    run_classical_suite(Path("runs/classical_dark_forest"))
    print("Completed Classical Dark Forest baseline -> runs/classical_dark_forest")
