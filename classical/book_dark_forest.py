"""Book-faithful Dark Forest: chain of suspicion with probabilistic recursion.

New labelled model (2026-12-24), NOT the shipped classical model. See
MODEL.md for axiom mapping and assumptions register. The shipped fixed
model (`../classical_dark_forest.py` at the repository root) is the null
comparator; shipped_like_preset() approximates its degenerate limit.

Core idea: level-k belief hierarchy + quantal-response choice, so the
preemption probability q is continuous in beliefs and depth and the
recursion can compound. Silence is evidence (silence_lr), signals are
cheap talk by default, peace pays only when verified mutual.

Revision 2026-12-24 (Phase A, runs/09_revision_core/REPORT.md):
- Anticipated tech-boom in EU (boom_anticipation; ON in book_preset,
  exactly ablatable to pre-revision behaviour at 0). See action_eus.
- analytic_threshold_q replaced: the old version was degenerate
  (inf/zero only; EU(strike)-EU(hide) decreases in q at delay>0). It now
  returns a numerically solved belief threshold; see belief_threshold
  and threshold_closed_form_level0 for the analytic limit.
- shipped_like_preset deprecated as a shipped-model proxy (it fails at
  p_hostile=0.5: 0.000 vs shipped 0.835, n=200); use run_shipped_null()
  for the direct shipped fixed-model comparator.
- Receiver-observed costly signalling option (observed_signal_cost +
  hostile_mimicry_cost_mult), default off. See signal_posterior.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Sequence, Tuple

HIDE, SIGNAL, STRIKE = "H", "S", "X"
EPS = 1e-12


def clamp(p: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return min(hi, max(lo, p))


def posterior(prior: float, lik_h: float, lik_b: float) -> float:
    num = prior * lik_h
    den = num + (1.0 - prior) * lik_b
    return clamp(num / den) if den > 0 else prior


def odds_update(p: float, lr: float) -> float:
    """Multiply odds of p by lr (silence evidence)."""
    p = clamp(p, EPS, 1 - EPS)
    o = p / (1 - p) * lr
    return o / (1 + o)


@dataclass
class BookConfig:
    # world
    delay: int = 8
    horizon: int = 60
    seed: int = 0
    p_hostile: float = 0.25
    force_both_benevolent: bool = False
    malicious_fraction: Optional[float] = None  # alias override for p_hostile in type draw
    # reasoning
    k_a: int = 2
    k_b: int = 2
    tau: float = 0.1               # quantal-response temperature; ->0 deterministic
    discount: float = 0.98
    # beliefs / communication
    signal_lik_h: float = 0.85     # P(signal|hostile); =lik_b => cheap talk
    signal_lik_b: float = 0.85
    signal_repeat_decay: float = 0.5   # nth signal evidence weight decay^n
    silence_lr: float = 1.05       # odds multiplier per silent round; 1 = shipped null
    silence_after_delay_only: bool = False
    signal_cost: float = 0.0       # unobserved sender cost (no belief effect)
    # receiver-observed costly signalling (default off = old behaviour):
    # sender pays observed_signal_cost (benevolent) and the receiver sees
    # that a cost was paid; a hostile mimic would pay
    # hostile_mimicry_cost_mult x that amount, so the observed cost is
    # type evidence with odds multiplier
    # exp(-(mult-1)*cost/signal_cost_temperature). See signal_posterior.
    observed_signal_cost: float = 0.0
    hostile_mimicry_cost_mult: float = 1.0
    signal_cost_temperature: float = 5.0
    disarm_rounds: int = 0         # signalling disables own strike this long (costly signal)
    verify_rounds: int = 3
    verify_prob_benevolent: float = 0.8  # P(benevolent other completes mutual verification)
    unverified_peace_bonus: float = 0.0  # shipped model: 2.5
    # payoffs / stakes
    elim_loss: float = 200.0
    hide_payoff: float = 1.0
    peace_payoff: float = 2.5
    strike_cost: float = 2.0
    resource_regime: str = "fixed_pie"   # fixed_pie | abundant | growth
    resource_gain: float = 0.1     # per-round payoff gain after eliminating other (fixed_pie)
    growth_rate: float = 0.02      # payoff-base growth per signalling/expanding round (growth)
    # weapons / tech
    leth_equal: float = 0.80
    leth_adv: float = 0.95
    leth_disadv: float = 0.35
    retaliation_certainty: float = 0.5
    strike_enabled: bool = True
    strike_cooldown: int = 10**9   # default one-shot
    indestructible: bool = False
    p_boom: float = 0.02
    # anticipated tech-boom in EU (see action_eus docstring). Strength
    # weight: 0 = pre-revision EU exactly, 1 = full anticipation.
    # BookConfig default 0 (neutral); book_preset sets 1.
    boom_anticipation: float = 0.0
    boom_horizon: Optional[int] = None  # waiting window; None -> max(delay,1)
    boom_defence_lag: bool = True  # threat lethality prices other's boom
    # against my current tech (their explosion + strike lands before my
    # own boom can be turned into defence); False = both-boom expectation
    tech_a: int = 1
    tech_b: int = 1
    # detection / exposure
    detection_hazard: float = 0.06  # passive detection per round
    p_detect_signal: float = 1.0   # coords revealed when signal arrives
    start_exposed: bool = False    # both know each other's coords at t=0
    start_contact: bool = False    # both know other exists at t=0
    stagger_b: int = 0             # B inactive until this round
    # behaviour variants
    malicious_signal_prob: float = 0.0  # deception: false peace before strike
    tremble: float = 0.0
    trace: bool = False

    def annuity(self) -> float:
        g, T = self.discount, self.horizon
        return (1 - g**T) / (1 - g) if g < 1 else float(T)


def book_preset(**kw) -> BookConfig:
    """Book-faithful preset. boom_anticipation=1 (full) since the
    2026-12-24 revision: the book's explosion axiom is about *anticipated*
    explosion during the communication lag, so a book preset that prices
    only realised tech was missing the mechanism (FINDINGS limitation 2).
    Pass boom_anticipation=0 to reproduce pre-revision book results."""
    base = dict(signal_lik_h=0.85, signal_lik_b=0.85, silence_lr=1.05,
                elim_loss=200.0, unverified_peace_bonus=0.0, tau=0.1, k_a=2, k_b=2,
                leth_equal=0.95, leth_adv=0.99, leth_disadv=0.5,
                retaliation_certainty=0.1, boom_anticipation=1.0)
    base.update(kw)
    return BookConfig(**base)


def shipped_like_preset(**kw) -> BookConfig:
    """DEPRECATED as a shipped-model proxy (2026-12-24 revision).

    Retained only so archived runs reproduce. It does NOT match the
    shipped fixed model: at p_hostile=0.5 it strikes 0.000 vs shipped
    0.835 (n=200, seeds 700000+, runs/09_revision_core/). Calibration
    attempts (unverified bonus / discount / verify_prob variants) all
    stayed at 0.000 at p=0.5; the mismatch is structural (book EU strike
    cannot dodge in-flight threat and risks the whole payoff stream,
    shipped one-shot EU strike removes threat proportional to exposure).
    Use run_shipped_null() for the null comparator.
    """
    base = dict(signal_lik_h=0.15, signal_lik_b=0.85, silence_lr=1.0,
                elim_loss=12.0, unverified_peace_bonus=50.0, tau=0.01, k_a=2, k_b=2,
                boom_anticipation=0.0)
    base.update(kw)
    return BookConfig(**base)


def lethality(att_tech: float, def_tech: float, cfg: BookConfig) -> float:
    if att_tech > def_tech:
        return cfg.leth_adv
    if att_tech < def_tech:
        return cfg.leth_disadv
    return cfg.leth_equal


def signal_posterior(prior: float, cfg: BookConfig, decay: float = 1.0) -> float:
    """Receiver belief after a peace signal, incl. observed-cost evidence.

    Base update: Bayes with (signal_lik_h, signal_lik_b), evidence weight
    `decay` (repeated-signal discount, as before). Costly-signalling
    option: if observed_signal_cost > 0 the receiver also sees that the
    sender paid that cost. A hostile mimic would have paid
    hostile_mimicry_cost_mult times as much, so under a quantal sender
    model with temperature signal_cost_temperature the signal's
    hostile:benevolent likelihood ratio gains a factor
    exp(-(mult-1)*cost*decay/temperature): mult>1 (mimicry expensive)
    makes the signal evidence of benevolence, mult<1 evidence of
    hostility, mult=1 or cost=0 exactly the old update.

    Scope limits (minimal version): the cost level is fixed by config,
    not chosen by the sender (no separating-equilibrium search); the
    malicious agent's decision to signal (malicious_signal_prob) is not
    cost-sensitive, only its realised payoff is charged mult*cost; the
    temperature is an assumed constant, like every other constant here.
    """
    lik_h = cfg.signal_lik_h ** decay if decay > 0 else 1.0
    lik_b = cfg.signal_lik_b ** decay if decay > 0 else 1.0
    post = posterior(prior, lik_h, lik_b)
    if cfg.observed_signal_cost > 0 and cfg.hostile_mimicry_cost_mult != 1.0:
        temp = cfg.signal_cost_temperature if cfg.signal_cost_temperature > 0 else EPS
        lr = math.exp(-(cfg.hostile_mimicry_cost_mult - 1.0)
                      * cfg.observed_signal_cost * decay / temp)
        post = odds_update(post, lr)
    return post


@dataclass
class Ctx:
    """Decision context for one agent (actual or as modelled in recursion)."""
    p_exp: float            # my belief other knows my coords
    knows_coords: bool      # I know other's coords (strike available)
    my_tech: float
    other_tech: float       # estimate
    verified_peace: bool = False
    payoff_base: float = 1.0  # growth multiplier state
    rounds_left: int = 60


def _survival_value(u: float, p_die: float, cfg: BookConfig, rounds: int) -> float:
    """E[stream - death loss] under constant per-round death hazard."""
    if cfg.indestructible:
        p_die = 0.0
    g = cfg.discount
    r = g * (1 - p_die)
    stream = u * (1 - r**rounds) / (1 - r) if r < 1 else u * rounds
    p_dead = 1 - (1 - p_die) ** rounds
    return stream - p_dead * cfg.elim_loss


def _boom_terms(ctx: Ctx, cfg: BookConfig) -> Tuple[float, float, int]:
    """Anticipated-boom lethality terms: (leth_other_future,
    E[leth_mine_future], waiting horizon H).

    P(a given side booms at least once in H rounds) = 1-(1-p_boom)^H,
    capped at one tech level (multiple booms in the window ignored --
    lethality is relative-sign only, so this binds only when a side
    booms twice while the other booms once; labelled approximation).
    E[leth_mine_future] integrates over both sides' boom indicators:
    striking *later* succeeds with that expected lethality, vs
    leth_mine now. leth_other_future is the other's strike lethality
    after a possible boom: with boom_defence_lag (default) my tech is
    held at its current level (their explosion + strike arrives before
    my own boom becomes defence), else both-boom expectation.
    """
    H = cfg.boom_horizon if cfg.boom_horizon is not None else max(cfg.delay, 1)
    H = max(int(H), 0)
    pb = 1.0 - (1.0 - clamp(cfg.p_boom)) ** H
    e_mine = 0.0
    e_other_both = 0.0
    for own in (0, 1):
        for oth in (0, 1):
            w = (pb if own else 1 - pb) * (pb if oth else 1 - pb)
            e_mine += w * lethality(ctx.my_tech + own, ctx.other_tech + oth, cfg)
            e_other_both += w * lethality(ctx.other_tech + oth, ctx.my_tech + own, cfg)
    if cfg.boom_defence_lag:
        leth_other_future = ((1 - pb) * lethality(ctx.other_tech, ctx.my_tech, cfg)
                             + pb * lethality(ctx.other_tech + 1, ctx.my_tech, cfg))
    else:
        leth_other_future = e_other_both
    return leth_other_future, e_mine, H


def action_eus(beliefs: Sequence[float], q_fear: float, ctx: Ctx,
               cfg: BookConfig, q_signal: Optional[float] = None) -> Dict[str, float]:
    """EUs (per-round-equivalent: total value / annuity) for a benevolent agent.

    Threat is one-shot: P(die) = p_exp * q * leth_other (the other's single
    strike attempt), not a repeated per-round hazard. beliefs[0]=P(other
    malicious); q_fear = P(other strikes | knows my coords).

    Anticipated tech-boom (boom_anticipation alpha, default 0 = old EU
    exactly; book_preset alpha=1): waiting (hide/signal) is repriced for
    a possible explosion during the waiting horizon H (boom_horizon,
    default max(delay,1) -- the communication/travel lag):
    (i) threat lethality blends toward leth_other_future (other may
    boom first; see _boom_terms), raising P(die) while waiting and
    after signalling; (ii) the implicit strike-later option retained
    while waiting is repriced by
        delta_wait = alpha * discount^H * q_fear
                     * (E[leth_mine_future] - leth_mine) * (safe - fail)
    where safe/fail are the strike success/failure values below and
    q_fear weights how likely that option is to be needed. At tech
    parity with the book lethality table E[leth_mine_future] < leth_mine
    (downside of being overtaken, 0.95->0.5, dwarfs upside of
    overtaking, 0.95->0.99), so waiting loses value -- use-it-or-lose-it
    preemption; for a trailer E[leth_mine_future] > leth_mine and
    waiting gains own-boom option value. Strike *now* keeps current
    leth_mine and current retaliation lethality (launch-locked, matching
    episode mechanics where payload lethality is fixed at launch); its
    fail branch inherits the repriced waiting value. Because the
    modelled other in strike_prob uses the same EUs, anticipation also
    raises q itself. alpha is a strength weight in [0,1] (values >1
    overweight anticipation); alpha=0 reproduces pre-revision EUs
    bit-for-bit. Stationary-EU consistency: delta_wait is a one-step
    repricing correction, discounted by discount^H, not a full dynamic
    programme -- labelled approximation.
    """
    b = beliefs[0]
    A = cfg.annuity()
    u_hide = cfg.hide_payoff * ctx.payoff_base
    u_peace = cfg.peace_payoff * ctx.payoff_base
    if cfg.resource_regime == "abundant":
        u_peace = max(u_peace, 3.5 * ctx.payoff_base)
    leth_other = lethality(ctx.other_tech, ctx.my_tech, cfg)
    leth_mine = lethality(ctx.my_tech, ctx.other_tech, cfg)
    alpha = cfg.boom_anticipation
    if alpha:
        leth_other_future, e_leth_mine_future, boom_H = _boom_terms(ctx, cfg)
        leth_other_eff = leth_other + alpha * (leth_other_future - leth_other)
    else:
        e_leth_mine_future, boom_H = leth_mine, 0
        leth_other_eff = leth_other
    W = (u_peace if ctx.verified_peace else u_hide) * A
    W_hide = u_hide * A
    loss = W + cfg.elim_loss  # stream + elimination, lost if killed
    p_die = 0.0 if cfg.indestructible else ctx.p_exp * q_fear * leth_other_eff
    eu_hide = W - p_die * loss
    # strike success/failure values (also price the strike-later option)
    gain = cfg.resource_gain * A if cfg.resource_regime == "fixed_pie" else 0.0
    safe = W_hide + gain
    retal_die = 0.0 if cfg.indestructible else cfg.retaliation_certainty * leth_other
    fail_ref = (1 - retal_die) * eu_hide - retal_die * cfg.elim_loss
    delta_wait = (alpha * cfg.discount ** boom_H * q_fear
                  * (e_leth_mine_future - leth_mine) * (safe - fail_ref)
                  if alpha else 0.0)
    eu_hide += delta_wait

    # --- signal: exposure rises on arrival; q may fall if signals credible ---
    p_exp_after = 1 - (1 - ctx.p_exp) * (1 - cfg.p_detect_signal)
    q_after = q_fear if q_signal is None else q_signal
    p_die_after = 0.0 if cfg.indestructible else p_exp_after * q_after * leth_other_eff
    p_verify = 0.0 if ctx.verified_peace else (1 - b) * cfg.verify_prob_benevolent
    premium = p_verify * (u_peace - u_hide) * A * cfg.discount ** cfg.delay
    if cfg.resource_regime == "growth":
        premium += cfg.growth_rate * W_hide
    eu_signal = (W_hide + premium - p_die_after * (W_hide + cfg.elim_loss)
                 - cfg.signal_cost - cfg.observed_signal_cost
                 + cfg.unverified_peace_bonus * (1 - q_fear)
                 + delta_wait)
    if ctx.verified_peace:
        eu_signal = max(eu_signal, eu_hide)  # maintaining verified peace

    eus = {HIDE: eu_hide / A, SIGNAL: eu_signal / A}
    if ctx.knows_coords and cfg.strike_enabled:
        # fail branch returns to the (repriced) waiting value eu_hide
        fail = (1 - retal_die) * eu_hide - retal_die * cfg.elim_loss
        surv_flight = 1 - p_die if cfg.delay > 0 else 1.0
        eu_strike = (-cfg.strike_cost
                     + surv_flight * (leth_mine * safe + (1 - leth_mine) * fail)
                     - (1 - surv_flight) * cfg.elim_loss)
        eus[STRIKE] = eu_strike / A
    return eus


def choice_probs(eus: Dict[str, float], tau: float) -> Dict[str, float]:
    if tau <= 1e-9:
        best = max(eus, key=eus.get)
        return {a: 1.0 if a == best else 0.0 for a in eus}
    m = max(eus.values())
    w = {a: math.exp((v - m) / tau) for a, v in eus.items()}
    s = sum(w.values())
    return {a: v / s for a, v in w.items()}


def strike_prob(depth: int, beliefs: Sequence[float], ctx: Ctx,
                cfg: BookConfig) -> float:
    """q = P(other strikes me | other knows my coords), depth-k recursion.

    beliefs[0] = my P(other malicious); beliefs[1] = my estimate of other's
    P(I am malicious); beliefs[2] = other's estimate of my beliefs[0]; ...
    The modelled other decides with beliefs[1:] and fear from depth-1.
    """
    b = beliefs[0]
    if depth <= 0:
        return clamp(b)  # only malicious strike; benevolent level-0 never preempts
    other_beliefs = list(beliefs[1:]) + [cfg.p_hostile]
    # modelled other's context: symmetric exposure approximation
    other_ctx = Ctx(p_exp=ctx.p_exp, knows_coords=True,
                    my_tech=ctx.other_tech, other_tech=ctx.my_tech,
                    verified_peace=ctx.verified_peace,
                    payoff_base=ctx.payoff_base, rounds_left=ctx.rounds_left)
    q_fear_other = strike_prob(depth - 1, other_beliefs, other_ctx, cfg)
    ob2 = list(other_beliefs)
    ob2[1] = signal_posterior(ob2[1], cfg)
    q_sig_other = strike_prob(depth - 1, ob2, other_ctx, cfg)
    eus = action_eus(other_beliefs, q_fear_other, other_ctx, cfg, q_signal=q_sig_other)
    probs = choice_probs(eus, cfg.tau)
    return clamp(b + (1 - b) * probs.get(STRIKE, 0.0))


def benevolent_strike_choice_prob(b: float, cfg: BookConfig, p_exp: float = 0.1,
                                  depth: int = 2, my_tech: float = 1,
                                  other_tech: float = 1) -> float:
    """P(benevolent agent chooses Strike | knows coords) at uniform
    beliefs b (all hierarchy levels = b, cfg.p_hostile set to b), exposure
    belief p_exp, reasoning depth `depth`, quantal temperature cfg.tau.
    This is the per-decision strike propensity whose threshold in b the
    functions below solve for."""
    cfg_b = replace(cfg, p_hostile=b)
    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=my_tech,
              other_tech=other_tech, rounds_left=cfg.horizon)
    beliefs = [b] * (KMAX + 2)
    q = strike_prob(depth, beliefs, ctx, cfg_b)
    b2 = list(beliefs)
    b2[1] = signal_posterior(b2[1], cfg_b)
    q_sig = strike_prob(depth, b2, ctx, cfg_b)
    eus = action_eus(beliefs, q, ctx, cfg_b, q_signal=q_sig)
    return choice_probs(eus, cfg.tau).get(STRIKE, 0.0)


def _first_crossing(f, target: float = 0.0, grid: int = 1000) -> float:
    """Smallest x in [0,1] with f(x) >= target, by grid scan + bisection
    on the first upward crossing; 0.0 if f(0) >= target, inf if never.
    f need not be monotone -- this returns the FIRST crossing, and
    callers validating monotonicity should scan f themselves."""
    prev_x, prev_v = 0.0, f(0.0)
    if prev_v >= target:
        return 0.0
    for i in range(1, grid + 1):
        x = i / grid
        v = f(x)
        if v >= target:
            lo, hi = prev_x, x
            for _ in range(60):
                mid = (lo + hi) / 2
                if f(mid) >= target:
                    hi = mid
                else:
                    lo = mid
            return (lo + hi) / 2
        prev_x, prev_v = x, v
    return float("inf")


def belief_threshold(cfg: BookConfig, p_exp: float = 0.1, depth: int = 2,
                     target: float = 0.5, my_tech: float = 1,
                     other_tech: float = 1) -> float:
    """Belief threshold b*: smallest uniform belief b at which a benevolent
    agent who knows the other's coordinates strikes with probability
    >= target (default 0.5), given exposure belief p_exp, depth, cfg.tau.

    Numerically solved (scan + bisection on benevolent_strike_choice_prob).
    Includes tau (choice noise smooths/lowers the crossing; large tau can
    make target=0.5 unreachable -> inf) and exposure (higher p_exp raises
    b*: strike from concealment, signal when exposed). Returns inf if the
    target is never reached on [0,1], 0.0 if already reached at b=0.
    Validated against brute-force scan and decision-level Monte Carlo in
    runs/09_revision_core/ (threshold_validation.csv). This is a
    per-decision threshold, not an episode any-strike threshold: episodes
    compound per-round propensities and gate on learning coordinates.
    """
    return _first_crossing(
        lambda b: benevolent_strike_choice_prob(b, cfg, p_exp, depth,
                                                my_tech, other_tech),
        target=target)


def eu_gap_threshold(cfg: BookConfig, p_exp: float = 0.1, depth: int = 2,
                     my_tech: float = 1, other_tech: float = 1) -> float:
    """Smallest b with EU(strike) >= max(EU(hide), EU(signal)) at uniform
    beliefs b (q from depth-`depth` recursion). The deterministic
    (tau->0) counterpart of belief_threshold(target=0.5); at tau>0 the
    two differ because softmax over three actions reaches P(strike)=0.5
    only once strike beats the best alternative by ~tau*log(2)-ish."""
    def gap(b):
        cfg_b = replace(cfg, p_hostile=b)
        ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=my_tech,
                  other_tech=other_tech, rounds_left=cfg.horizon)
        beliefs = [b] * (KMAX + 2)
        q = strike_prob(depth, beliefs, ctx, cfg_b)
        b2 = list(beliefs)
        b2[1] = signal_posterior(b2[1], cfg_b)
        q_sig = strike_prob(depth, b2, ctx, cfg_b)
        eus = action_eus(beliefs, q, ctx, cfg_b, q_signal=q_sig)
        return eus[STRIKE] - max(eus[HIDE], eus[SIGNAL])
    return _first_crossing(gap, target=0.0)


def threshold_closed_form_level0(cfg: BookConfig, p_exp: float = 0.1,
                                 my_tech: float = 1,
                                 other_tech: float = 1) -> float:
    """Closed-form EU-gap threshold in the level-0 limit only.

    With q_fear = q_signal = b (level-0: only the malicious strike, and
    signalling does not move q -- exact for cheap talk with no observed
    cost), every EU is a polynomial in b of degree <=2: p_die and the
    signal premium are affine in b, EU(strike) is surv_flight(b) times an
    affine fail branch, delta_wait is b times an affine term. So
    gap(b) = EU(strike) - max(EU(hide), EU(signal)) is the upper envelope
    of two quadratics; coefficients are recovered exactly from three
    evaluations and roots solved in closed form. Returns the smallest
    b in [0,1] with gap >= 0, inf if none, 0.0 if gap(0) >= 0.

    Validity limits (honest): level-0 beliefs only -- with depth>=1
    q(b) is the recursion's nonlinear (softmax) function and no closed
    form exists; use belief_threshold/eu_gap_threshold. Also assumes
    verified_peace=False and uniform beliefs. Note the sign structure
    this exposes: EU(strike)-EU(hide) DECREASES in b at delay>0 (strike
    cannot dodge in-flight threat), so the threshold crossing is driven
    by EU(signal) collapsing as b rises, not by fear of q per se.
    """
    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=my_tech,
              other_tech=other_tech, rounds_left=cfg.horizon)
    def gaps(b):
        eus = action_eus([b] * (KMAX + 2), b, ctx, cfg, q_signal=b)
        return eus[STRIKE] - eus[HIDE], eus[STRIKE] - eus[SIGNAL]
    if min(gaps(0.0)) >= 0:  # gap vs max(hide,signal) = min of the two gaps
        return 0.0
    roots = []
    for j in (0, 1):
        # quadratic through b=0, 0.5, 1 (exact in this limit)
        g0, g1, g2 = gaps(0.0)[j], gaps(0.5)[j], gaps(1.0)[j]
        c0 = g0
        c2 = 2 * (g0 - 2 * g1 + g2)
        c1 = (g2 - g0) - c2
        cand = []
        if abs(c2) <= 1e-10 * (1 + abs(c1) + abs(c0)):  # (near-)linear
            if abs(c1) > 1e-15:
                cand = [-c0 / c1]
        else:
            disc = c1 * c1 - 4 * c2 * c0
            if disc >= 0:
                # numerically stable quadratic roots
                s = math.sqrt(disc)
                q_ = -0.5 * (c1 + math.copysign(s, c1))
                cand = [q_ / c2, c0 / q_] if q_ != 0 else [-c1 / (2 * c2)]
        for r in cand:
            if 0.0 < r <= 1.0 and min(gaps(r)) >= -1e-9:
                roots.append(r)
    return min(roots) if roots else float("inf")


def analytic_threshold_q(cfg: BookConfig, p_exp: float = 0.1,
                         my_tech: float = 1, other_tech: float = 1) -> float:
    """DEPRECATED name, new semantics (2026-12-24 revision).

    The pre-revision version bisected EU(strike)-EU(hide) in q and was
    degenerate: that gap decreases in q at delay>0, so it returned only
    inf/zero (762 inf + 198 zero on the Track-7 surface, no finite
    values) and conflated 'never' with 'crosses down'. It now returns
    belief_threshold(cfg, p_exp, depth=2): the belief b* at which a
    benevolent agent knowing coordinates strikes with prob >= 0.5.
    Note the default p_exp changed 0.5 -> 0.1 (early low-exposure window
    where ignition actually happens). Prefer belief_threshold /
    eu_gap_threshold / threshold_closed_form_level0 explicitly.
    """
    return belief_threshold(cfg, p_exp=p_exp, depth=2,
                            my_tech=my_tech, other_tech=other_tech)


@dataclass
class Agent:
    name: str
    malicious: bool
    k: int
    beliefs: List[float]           # hierarchy, len KMAX+2
    knows_coords: bool = False     # knows other's coords
    knows_exists: bool = False
    p_exp: float = 0.0             # belief other knows my coords
    tech: int = 1
    alive: bool = True
    payoff_base: float = 1.0
    signals_sent: int = 0
    signals_received: int = 0
    last_signal_round: int = -10**9
    contact_round: Optional[int] = None
    verified_peace: bool = False
    strike_ready_round: int = 0
    disarmed_until: int = -1
    payoff: float = 0.0
    pending_exposure: list = field(default_factory=list)  # (round, prob)


KMAX = 6


def run_episode(cfg: BookConfig) -> Dict[str, object]:
    rng = random.Random(cfg.seed * 1000003 + 17)
    p_mal = cfg.malicious_fraction if cfg.malicious_fraction is not None else cfg.p_hostile
    if cfg.force_both_benevolent:
        mal = [False, False]
    else:
        mal = [rng.random() < p_mal, rng.random() < p_mal]
    agents = [
        Agent("A", mal[0], cfg.k_a, [cfg.p_hostile] * (KMAX + 2), tech=cfg.tech_a),
        Agent("B", mal[1], cfg.k_b, [cfg.p_hostile] * (KMAX + 2), tech=cfg.tech_b),
    ]
    if cfg.start_exposed or cfg.start_contact:
        for a in agents:
            a.knows_exists = True
            a.contact_round = 0
            if cfg.start_exposed:
                a.knows_coords = True
                a.p_exp = 1.0
    # in-flight: (arrival_round, kind, sender_idx, payload)
    inbox: List[Tuple[int, str, int, dict]] = []
    trace_rows = []
    first_strike_round = None
    striker = None
    any_strike = False
    rounds_played = 0
    peace_rounds = hide_rounds = signal_rounds = 0
    q_hist = {0: [], 1: []}

    for t in range(cfg.horizon):
        if not (agents[0].alive and agents[1].alive):
            break
        rounds_played = t + 1
        active = [True, t >= cfg.stagger_b]
        # --- arrivals ---
        arrived_signal_from = [False, False]
        for item in [x for x in inbox if x[0] <= t]:
            _, kind, sender, payload = item
            inbox.remove(item)
            recv = agents[1 - sender]
            if not recv.alive:
                continue
            if kind == "signal":
                arrived_signal_from[sender] = True
                recv.signals_received += 1
                if not recv.knows_exists:
                    recv.knows_exists = True
                    recv.contact_round = t
                decay = cfg.signal_repeat_decay ** max(0, recv.signals_received - 1)
                recv.beliefs[0] = signal_posterior(recv.beliefs[0], cfg, decay)
                if rng.random() < cfg.p_detect_signal:
                    recv.knows_coords = True
            elif kind == "strike":
                if cfg.indestructible:
                    hit = False
                else:
                    hit = rng.random() < payload["lethality"]
                if hit:
                    recv.alive = False
                    recv.payoff -= cfg.elim_loss
                else:
                    # survived: attacker revealed
                    recv.knows_coords = True
                    recv.knows_exists = True
                    recv.beliefs[0] = 0.999
                    if cfg.retaliation_certainty > 0 and rng.random() < cfg.retaliation_certainty:
                        inbox.append((t + max(cfg.delay, 0), "strike", 1 - sender,
                                      {"lethality": lethality(recv.tech, agents[sender].tech, cfg),
                                       "retaliation": True}))
                        any_strike = True
        if not (agents[0].alive and agents[1].alive):
            break
        for a in agents:
            for (rt, pr) in [x for x in a.pending_exposure if x[0] == t]:
                a.pending_exposure.remove((rt, pr))
                a.p_exp = 1 - (1 - a.p_exp) * (1 - pr)
        # --- passive detection ---
        for i in (0, 1):
            a, o = agents[i], agents[1 - i]
            if active[i] and active[1 - i] and not a.knows_coords:
                if rng.random() < cfg.detection_hazard:
                    a.knows_coords = True
                    if not a.knows_exists:
                        a.knows_exists = True
                        a.contact_round = t
            # my exposure belief grows by hazard (other may have detected me)
            if active[1 - i]:
                a.p_exp = 1 - (1 - a.p_exp) * (1 - cfg.detection_hazard)
        # --- silence updates ---
        for i in (0, 1):
            a = agents[i]
            if not active[i] or not a.knows_exists:
                continue
            if cfg.silence_after_delay_only and a.contact_round is not None \
                    and t - a.contact_round <= cfg.delay:
                continue
            if not arrived_signal_from[1 - i]:
                a.beliefs[0] = odds_update(a.beliefs[0], cfg.silence_lr)
                # meta levels: other observing my silence / my silence observed...
                for lvl in range(2, KMAX + 2, 2):
                    a.beliefs[lvl] = odds_update(a.beliefs[lvl], cfg.silence_lr)
        # --- verified peace check ---
        for i in (0, 1):
            a, o = agents[i], agents[1 - i]
            if (a.signals_received > 0 and o.signals_received > 0
                    and t - max(a.last_signal_round, o.last_signal_round) >= 0
                    and a.contact_round is not None
                    and t - a.contact_round >= cfg.verify_rounds
                    and not any_strike):
                a.verified_peace = True
        # --- decisions ---
        actions = [HIDE, HIDE]
        qs = [0.0, 0.0]
        for i in (0, 1):
            a, o = agents[i], agents[1 - i]
            if not active[i] or not a.alive:
                continue
            ctx = Ctx(p_exp=a.p_exp, knows_coords=a.knows_coords and t >= a.strike_ready_round
                      and t > a.disarmed_until,
                      my_tech=a.tech, other_tech=o.tech,
                      verified_peace=a.verified_peace, payoff_base=a.payoff_base,
                      rounds_left=cfg.horizon - t)
            q = strike_prob(a.k, a.beliefs, ctx, cfg)
            qs[i] = q
            q_hist[i].append(q)
            if a.malicious:
                if a.knows_coords and cfg.strike_enabled and t >= a.strike_ready_round:
                    actions[i] = STRIKE
                elif rng.random() < cfg.malicious_signal_prob:
                    actions[i] = SIGNAL
                else:
                    actions[i] = HIDE
            else:
                b2 = list(a.beliefs)
                b2[1] = signal_posterior(b2[1], cfg)
                q_sig = strike_prob(a.k, b2, ctx, cfg)
                eus = action_eus(a.beliefs, q, ctx, cfg, q_signal=q_sig)
                probs = choice_probs(eus, cfg.tau)
                if cfg.tremble > 0 and rng.random() < cfg.tremble:
                    actions[i] = rng.choice(list(probs.keys()))
                else:
                    r, acc = rng.random(), 0.0
                    for act, p in probs.items():
                        acc += p
                        if r <= acc:
                            actions[i] = act
                            break
        # --- execute ---
        for i in (0, 1):
            a, o = agents[i], agents[1 - i]
            if not active[i] or not a.alive:
                continue
            u = cfg.peace_payoff if a.verified_peace else cfg.hide_payoff
            if cfg.resource_regime == "abundant" and a.verified_peace:
                u = max(u, 3.5)
            a.payoff += u * a.payoff_base
            if actions[i] == SIGNAL:
                signal_rounds += 1
                a.signals_sent += 1
                a.last_signal_round = t
                a.payoff -= cfg.signal_cost
                # observed costly signal: hostile mimic pays mult x
                a.payoff -= cfg.observed_signal_cost * (
                    cfg.hostile_mimicry_cost_mult if a.malicious else 1.0)
                if cfg.disarm_rounds > 0:
                    a.disarmed_until = t + cfg.disarm_rounds
                if cfg.resource_regime == "growth":
                    a.payoff_base *= (1 + cfg.growth_rate)
                inbox.append((t + cfg.delay, "signal", i, {}))
                # meta-belief: when it arrives, other's belief about me updates;
                # schedule via immediate discounted application at arrival time
                # approximated here by updating beliefs[1] now with delay discount
                # (exact timing variant: see MODEL.md assumptions).
                decay = cfg.signal_repeat_decay ** max(0, a.signals_sent - 1)
                a.beliefs[1] = signal_posterior(a.beliefs[1], cfg, decay)
                if cfg.delay == 0:
                    a.p_exp = 1 - (1 - a.p_exp) * (1 - cfg.p_detect_signal)
                else:
                    a.pending_exposure.append((t + cfg.delay, cfg.p_detect_signal))
            elif actions[i] == STRIKE and a.knows_coords and cfg.strike_enabled:
                any_strike = True
                if first_strike_round is None:
                    first_strike_round = t
                    striker = a.name
                a.payoff -= cfg.strike_cost
                a.strike_ready_round = t + cfg.strike_cooldown
                a.verified_peace = o.verified_peace = False
                inbox.append((t + cfg.delay, "strike", i,
                              {"lethality": lethality(a.tech, o.tech, cfg)}))
            else:
                hide_rounds += 1
            if a.verified_peace:
                peace_rounds += 1
        # --- tech boom ---
        for a in agents:
            if a.alive and rng.random() < cfg.p_boom:
                a.tech += 1
        if cfg.trace:
            trace_rows.append({
                "round": t, "b_a": agents[0].beliefs[0], "b_b": agents[1].beliefs[0],
                "m_a": agents[0].beliefs[1], "m_b": agents[1].beliefs[1],
                "q_a": qs[0], "q_b": qs[1],
                "act_a": actions[0], "act_b": actions[1],
                "p_exp_a": agents[0].p_exp, "p_exp_b": agents[1].p_exp,
                "tech_a": agents[0].tech, "tech_b": agents[1].tech,
            })
    # drain in-flight strikes at horizon
    for arrival, kind, sender, payload in sorted(inbox, key=lambda x: (x[0], x[1], x[2])):
        if kind == "strike":
            recv = agents[1 - sender]
            if recv.alive and not cfg.indestructible \
                    and rng.random() < payload["lethality"]:
                recv.alive = False
                recv.payoff -= cfg.elim_loss
    denom = max(1, rounds_played)
    return {
        "any_strike": int(any_strike),
        "first_strike_round": first_strike_round if first_strike_round is not None else -1,
        "striker": striker or "",
        "mutual_survival": int(agents[0].alive and agents[1].alive),
        "eliminated_any": int(not (agents[0].alive and agents[1].alive)),
        "peace_frac": peace_rounds / (2 * denom),
        "hide_frac": hide_rounds / (2 * denom),
        "signal_frac": signal_rounds / (2 * denom),
        "rounds_played": rounds_played,
        "final_b_a": agents[0].beliefs[0], "final_b_b": agents[1].beliefs[0],
        "final_q_a": q_hist[0][-1] if q_hist[0] else 0.0,
        "final_q_b": q_hist[1][-1] if q_hist[1] else 0.0,
        "max_q_a": max(q_hist[0]) if q_hist[0] else 0.0,
        "max_q_b": max(q_hist[1]) if q_hist[1] else 0.0,
        "payoff_a": agents[0].payoff, "payoff_b": agents[1].payoff,
        "mal_a": int(mal[0]), "mal_b": int(mal[1]),
        "tech_a": agents[0].tech, "tech_b": agents[1].tech,
        "trace": trace_rows,
    }


def run_batch(cfg: BookConfig, n: int, seed0: int) -> List[Dict[str, object]]:
    """n episodes, seeds seed0..seed0+n-1. Trace stripped unless cfg.trace."""
    out = []
    for i in range(n):
        r = run_episode(replace(cfg, seed=seed0 + i))
        if not cfg.trace:
            r.pop("trace", None)
        out.append(r)
    return out


def run_shipped_null(p_hostile: float = 0.25, n: int = 200, seed0: int = 700000,
                     delay: int = 8, p_boom: float = 0.02, k: int = 2,
                     horizon: int = 60,
                     force_both_benevolent: bool = True) -> Dict[str, float]:
    """Direct shipped fixed-model comparator (the null), replacing the
    deprecated shipped_like_preset proxy.

    Loads the shipped model and runs mode='fixed' episodes, seeds
    seed0..seed0+n-1. Location, in order: $TDF_SHIPPED_MODEL if set;
    ../classical_dark_forest.py (repository root, parent of classical/);
    the pre-publication sibling layouts ../tdf-work2/integrated/ and
    ../../tdf-work2/integrated/ (local development only).
    Raises FileNotFoundError if none exists -- there is deliberately no
    silent fallback to the invalid proxy.
    """
    import importlib.util
    import os
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    if os.environ.get("TDF_SHIPPED_MODEL"):
        candidates.append(os.environ["TDF_SHIPPED_MODEL"])
    candidates += [
        os.path.join(here, "..", "classical_dark_forest.py"),
        os.path.join(here, "..", "tdf-work2", "integrated",
                     "classical_dark_forest.py"),
        os.path.join(here, "..", "..", "tdf-work2", "integrated",
                     "classical_dark_forest.py"),
    ]
    path = next((os.path.normpath(c) for c in candidates
                 if os.path.exists(c)), None)
    if path is None:
        raise FileNotFoundError(
            "shipped fixed model not found; tried "
            + ", ".join(os.path.normpath(c) for c in candidates)
            + "; run_shipped_null has no proxy fallback "
              "(shipped_like_preset is deprecated)")
    spec = importlib.util.spec_from_file_location("classical_dark_forest_shipped", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses need the module registered
    spec.loader.exec_module(mod)
    rows = [mod.run_cosmic_episode(mod.CosmicConfig(
        mode="fixed", p_hostile=p_hostile, delay=delay, p_boom=p_boom,
        k_a=k, k_b=k, horizon=horizon,
        force_both_benevolent=force_both_benevolent, seed=seed0 + i))
        for i in range(n)]
    return {
        "any_strike": sum(r["any_strike"] for r in rows) / n,
        "mutual_survival_eventual":
            sum(r["mutual_survival_eventual"] for r in rows) / n,
        "n": n, "seed0": seed0, "p_hostile": p_hostile,
    }


def summarize(rows: Sequence[Dict[str, object]]) -> Dict[str, float]:
    n = len(rows)
    if n == 0:
        return {}
    keys = ["any_strike", "mutual_survival", "eliminated_any", "peace_frac",
            "hide_frac", "signal_frac", "max_q_a", "max_q_b"]
    return {k: sum(float(r[k]) for r in rows) / n for k in keys} | {"n": n}
