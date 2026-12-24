"""Phase B track 3: tau tail-multiplicity in population cascades.

Adapted copy of runs/05_population/population.py (Track 5), extended for
the revised core: boom_anticipation alpha (book_preset alpha=1; alpha=0 =
pre-revision exactly), p_boom in EU anticipation only (realised tech still
fixed equal, as Track 5), and tau split into tau_q (modelled-other
recursion) / tau_choice (actual quantal draws), defaulting equal.
Original Track-5 design below.

Reuses primitives from ../../book_dark_forest.py (posterior, odds_update,
action_eus, choice_probs, strike_prob, Ctx, BookConfig, book_preset) and does
not modify the core.  For N=50 the pairwise matrices and aggregate EUs are
computed with a vectorised algebraic replica of strike_prob(depth=1) +
action_eus + choice_probs (equal tech, unverified peace, payoff_base=1);
validate_replica() checks the replica against the primitives on a grid
(max abs diff reported in config.json).  Scalar belief events (pairwise
signal posterior, observed-elimination odds_update) call the primitives
directly.

Design (see REPORT.md for simplifications vs the 2-agent core):
- Ring geometry, spacing = near 1 / far 4; dist_ij = ring distance * spacing;
  delay_ij = max(1, round(dist_ij)); detection hazard h_ij = 0.06 / dist_ij
  (0.06 = core detection_hazard at unit distance).
- Pairwise beliefs only: b_ij = i's P(j malicious), m_ij = i's estimate of
  j's P(i malicious) (level 0/1 hierarchy; deeper levels fixed at prior).
  Depth-1 reasoning: q_ij = strike_prob(1, [b_ij, m_ij, prior], ctx_ij, cfg_ij)
  with ctx_ij p_exp = p_exp_ij, knows_coords=True (modelled other can strike).
- Broadcast signal: every alive civ receives it after its own delay and
  learns the sender's coordinates (p_detect_signal=1, cheap talk: b unchanged
  by posterior with equal likelihoods, silence clock reset that round).
  Pairwise signal: directed to nearest known-exists civ (else nearest civ),
  no third-party exposure.
- Aggregate Hide/Signal EUs are action_eus with p_exp=1, q_hide = p_die_hide
  / lethality, q_signal = p_die_after / lethality, b_agg = mean recipient b,
  delay = mean recipient delay -- i.e. the primitive evaluated at the
  population-aggregate death probability.  Benevolent strike target = known-
  coords civ with highest pairwise EU gain (EU_strike - EU_hide); aggregate
  strike EU = aggregate hide EU + that gain (residual threats remain).
- Observed eliminations: civs who knew the victim existed learn of the
  strike after victim->observer delay, attacker identity unknown; their b
  toward every other civ is odds-multiplied by obs_lr.
- Malicious: strike nearest known-coords civ when weapon ready, never signal.
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass
from typing import Dict

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from book_dark_forest import (  # noqa: E402
    HIDE, SIGNAL, STRIKE, BookConfig, Ctx, action_eus, book_preset,
    choice_probs, odds_update, posterior, strike_prob,
)

LETH = 0.95  # book_preset leth_equal; tech fixed equal for all


@dataclass
class PopConfig:
    n_agents: int = 10
    spacing: float = 1.0            # 1 = near, 4 = far
    signal_mode: str = "broadcast"  # broadcast | pairwise
    prior: float = 0.10             # agents' prior P(other malicious)
    mal_count: int = 0              # exact malicious count if mal_frac < 0
    mal_frac: float = -1.0          # if >= 0, iid Bernoulli(mal_frac) instead
    horizon: int = 60
    seed: int = 1500000
    obs_lr: float = 3.0             # odds multiplier on observed elimination
    strike_cooldown: int = 10**9    # core default: one-shot
    silence_lr: float = 1.05        # book preset
    resource_gain: float = 0.1      # book/core default
    tau: float = 0.1                # quantal temperature (both roles)
    tau_q: float = -1.0             # <0 -> tau; modelled-other recursion
    tau_choice: float = -1.0        # <0 -> tau; actual agent draws
    boom_anticipation: float = 1.0  # alpha; 0 = pre-revision EU exactly
    p_boom: float = 0.02            # book_preset; anticipation only here


def _tau_q(cfg: PopConfig) -> float:
    return cfg.tau if cfg.tau_q < 0 else cfg.tau_q


def _tau_choice(cfg: PopConfig) -> float:
    return cfg.tau if cfg.tau_choice < 0 else cfg.tau_choice


def _base_cfg(cfg: PopConfig, delay: int) -> BookConfig:
    return book_preset(delay=int(delay), horizon=cfg.horizon,
                       p_hostile=cfg.prior, silence_lr=cfg.silence_lr,
                       strike_cooldown=cfg.strike_cooldown,
                       resource_gain=cfg.resource_gain, tau=_tau_q(cfg),
                       boom_anticipation=cfg.boom_anticipation,
                       p_boom=cfg.p_boom)


class _Consts:
    """Scalar constants from book_preset; strike-gain quadratic coefficients.

    With p = p_die (one-shot threat), EU_hide = A - L p and
    EU_strike - EU_hide = c0 + c1 p + c2 p^2 exactly (expanding action_eus:
    fail = alpha*EU_hide - beta, surv_flight = 1-p for delay >= 1).
    Coefficients below are that expansion, per-round (divided by A).
    """

    def __init__(self, cfg: PopConfig):
        base = _base_cfg(cfg, 1)
        self.base = base
        self.A = base.annuity()
        self.L = self.A + base.elim_loss
        self.tau = _tau_q(cfg)          # recursion temperature
        self.tau_choice = _tau_choice(cfg)
        self.alpha = cfg.boom_anticipation
        self.p_boom = cfg.p_boom
        self.discount = base.discount
        self.elim_loss = base.elim_loss
        self.retal_die = base.retaliation_certainty * LETH
        self.safe = self.A + cfg.resource_gain * self.A
        # delta_wait = delta_coef*q_fear*(delta_c0 + delta_c1*p_die)
        self.delta_c0 = (self.safe - (1 - self.retal_die) * self.A
                         + self.retal_die * self.elim_loss)
        self.delta_c1 = (1 - self.retal_die) * self.L
        alpha = 1 - base.retaliation_certainty * LETH
        beta = base.retaliation_certainty * LETH * base.elim_loss
        safe = self.A + cfg.resource_gain * self.A
        K = LETH * safe + (1 - LETH) * (-beta)  # const part inside surv*(...)
        # EU_strike = -cost + (1-p)(K + (1-LETH) alpha (A - L p)) - p*elim
        d = (1 - LETH) * alpha
        s0 = -base.strike_cost + K + d * self.A
        s1 = -(K + d * self.A) - d * self.L - base.elim_loss
        s2 = d * self.L
        # gain = EU_strike - (A - L p), per-round
        self.c0 = (s0 - self.A) / self.A
        self.c1 = (s1 + self.L) / self.A
        self.c2 = s2 / self.A
        self.premium_coef = (base.verify_prob_benevolent
                             * (base.peace_payoff - base.hide_payoff) * self.A)


def _boom_mats(delay_mat, K: _Consts):
    """Per-pair anticipated-boom terms at H=delay (core _boom_terms,
    equal tech): leth_eff = LETH + alpha*pb*(leth_adv-LETH),
    delta_coef = alpha*discount^H*(E[leth_mine_future]-LETH), so
    delta_wait = delta_coef * q_fear * (safe - fail_ref).  alpha=0 gives
    leth_eff=LETH, delta_coef=0 exactly (pre-revision)."""
    H = np.asarray(delay_mat, dtype=float)
    pb = 1.0 - (1.0 - K.p_boom) ** H
    leth_eff = LETH + K.alpha * pb * (0.99 - LETH)
    e_mine = ((1 - pb) ** 2 * LETH + pb * (1 - pb) * 0.99
              + (1 - pb) * pb * 0.5 + pb ** 2 * LETH)
    delta_coef = K.alpha * K.discount ** H * (e_mine - LETH)
    return leth_eff, delta_coef


def _gain(p_die, delta, K: _Consts):
    """Per-round EU_strike-EU_hide: original quadratic in p_die plus the
    delta_wait term (fail branch inherits repriced eu_hide):
    coeff = (1-p_die)(1-LETH)(1-retal_die) - 1."""
    return (K.c0 + p_die * (K.c1 + K.c2 * p_die)
            + (delta / K.A) * ((1 - p_die) * (1 - LETH)
                               * (1 - K.retal_die) - 1.0))


def _delta(delta_coef, q_fear, p_die, K: _Consts):
    return delta_coef * q_fear * (K.delta_c0 + K.delta_c1 * p_die)


def _pair_matrices(b, m, p_exp, disc_premium, leth_eff, delta_coef,
                   K: _Consts):
    """Replica of q_ij = strike_prob(1, [b, m, prior], ctx, cfg_ij) and
    pairwise strike gain G_ij = (EU_strike - EU_hide)/A from action_eus,
    revised core (alpha, p_boom, tau_q).  disc_premium_ij =
    premium_coef * discount**delay_ij (precomputed).  At alpha=0 this is
    algebraically (and, tested, episode-for-episode) the Track-5 replica."""
    p_o = p_exp * m * leth_eff                  # modelled other's p_die
    delta_o = delta_coef * m * (K.delta_c0 + K.delta_c1 * p_o)
    eu_hide_o = K.A - p_o * K.L + delta_o
    eu_sig_o = (K.A + disc_premium - m * (leth_eff * K.L + disc_premium)
                + delta_o)
    eu_strike_o = eu_hide_o + K.A * _gain(p_o, delta_o, K)
    if K.tau <= 1e-9:  # deterministic, first-max tie order H,S,X as core
        p_strike_o = ((eu_strike_o > eu_hide_o)
                      & (eu_strike_o > eu_sig_o)).astype(float)
    else:
        mx = np.maximum(np.maximum(eu_hide_o, eu_sig_o), eu_strike_o)
        inv = 1.0 / (K.A * K.tau)
        with np.errstate(under="ignore", over="ignore"):
            wh = np.exp((eu_hide_o - mx) * inv)
            ws = np.exp((eu_sig_o - mx) * inv)
            wx = np.exp((eu_strike_o - mx) * inv)
        p_strike_o = wx / (wh + ws + wx)
    q = b + (1 - b) * p_strike_o
    p_die = p_exp * q * leth_eff
    delta_ij = delta_coef * q * (K.delta_c0 + K.delta_c1 * p_die)
    gain = _gain(p_die, delta_ij, K)
    return q, gain


def validate_replica(alpha: float = 1.0, tau: float = 0.1,
                     tau_choice: float = -1.0,
                     p_boom: float = 0.02) -> Dict[str, float]:
    """Max |replica - primitive| over a grid: q, strike gain, aggregate
    Hide/Signal EU and choice probabilities, revised core.  Aggregate
    check: primitive action_eus at integer delay with
    q_hide=p_die_hide/leth_eff, q_signal=p_die_sig/leth_eff (the run uses
    float mean delay for premium/delta_agg; delta_agg is common to
    Hide/Signal and cancels in choices)."""
    cfg = PopConfig(prior=0.10, tau=tau, tau_choice=tau_choice,
                    boom_anticipation=alpha, p_boom=p_boom)
    K = _Consts(cfg)
    max_q = max_g = max_eu = max_p = 0.0
    for delay in (1, 4, 12, 40):
        base = _base_cfg(cfg, delay)
        disc_premium = K.premium_coef * K.discount ** delay
        for b in (0.0, 0.05, 0.1, 0.25, 0.6, 0.999):
            for m in (0.0, 0.1, 0.25, 0.6):
                for p_exp in (0.0, 0.3, 0.8, 1.0):
                    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1,
                              other_tech=1, rounds_left=cfg.horizon)
                    q_ref = strike_prob(1, [b, m, cfg.prior], ctx, base)
                    eus = action_eus([b, m], q_ref, ctx, base)
                    leth_eff, delta_coef = _boom_mats(
                        np.array([[float(delay)]]), K)
                    q_r, g_r = _pair_matrices(
                        np.array([[b]]), np.array([[m]]), np.array([[p_exp]]),
                        np.array([[disc_premium]]), leth_eff, delta_coef, K)
                    max_q = max(max_q, abs(float(q_r[0, 0]) - q_ref))
                    max_g = max(max_g, abs(float(g_r[0, 0])
                                           - (eus[STRIKE] - eus[HIDE])))
        # aggregate EU / choice-prob replica vs primitives
        for b_agg in (0.0, 0.1, 0.4):
            for p_die_hide, p_die_sig in ((0.0, 0.5), (0.2, 0.9), (0.8, 0.85)):
                ctx = Ctx(p_exp=1.0, knows_coords=False, my_tech=1,
                          other_tech=1, rounds_left=cfg.horizon)
                leth_eff_d, delta_coef_d = _boom_mats(
                    np.array([[float(delay)]]), K)
                leth_eff_d = float(leth_eff_d[0, 0])
                eus = action_eus(
                    [b_agg, b_agg], min(1.0, p_die_hide / leth_eff_d),
                    ctx, base,
                    q_signal=min(1.0, p_die_sig / leth_eff_d))
                q_agg = min(1.0, p_die_hide / leth_eff_d)
                delta_agg = float(_delta(
                    delta_coef_d, np.array([[q_agg]]),
                    np.array([[p_die_hide]]), K)[0, 0])
                eu_h = (K.A - p_die_hide * K.L + delta_agg) / K.A
                eu_s = (K.A + (1 - b_agg) * disc_premium
                        - p_die_sig * K.L + delta_agg) / K.A
                max_eu = max(max_eu, abs(eu_h - eus[HIDE]),
                             abs(eu_s - eus[SIGNAL]))
                eu_x = eu_h + 0.05
                probs_ref = choice_probs(
                    {HIDE: eu_h, SIGNAL: eu_s, STRIKE: eu_x}, K.tau_choice)
                arr = np.array([eu_h, eu_s, eu_x])
                if K.tau_choice <= 1e-9:
                    w = np.zeros(3); w[int(np.argmax(arr))] = 1.0
                else:
                    with np.errstate(under="ignore", over="ignore"):
                        w = np.exp((arr - arr.max()) / K.tau_choice)
                probs_r = w / w.sum()
                max_p = max(max_p, max(
                    abs(probs_r[0] - probs_ref[HIDE]),
                    abs(probs_r[1] - probs_ref[SIGNAL]),
                    abs(probs_r[2] - probs_ref[STRIKE])))
    return {"max_abs_q_diff": max_q, "max_abs_gain_diff": max_g,
            "max_abs_agg_eu_diff": max_eu, "max_abs_choice_prob_diff": max_p}


_GEOM_CACHE: Dict[tuple, dict] = {}


def _geometry(cfg: PopConfig, K: _Consts) -> dict:
    key = (cfg.n_agents, cfg.spacing, cfg.prior, cfg.horizon,
           cfg.resource_gain, cfg.boom_anticipation, cfg.p_boom)
    g = _GEOM_CACHE.get(key)
    if g is not None:
        return g
    N, T = cfg.n_agents, cfg.horizon
    idx = np.arange(N)
    ring = np.minimum(np.abs(idx[:, None] - idx[None, :]),
                      N - np.abs(idx[:, None] - idx[None, :])).astype(float)
    dist = ring * cfg.spacing
    np.fill_diagonal(dist, np.inf)
    delay_mat = np.maximum(1, np.round(
        np.where(np.isinf(dist), 1, dist))).astype(int)
    hazard = np.where(np.isinf(dist), 0.0, 0.06 / dist)
    # round p_exp_ij (absent signals) crosses 0.5 -> m_ij silence clock starts
    mstart_events: Dict[int, list] = {}
    with np.errstate(divide="ignore", invalid="ignore"):
        t_half = np.ceil(np.log(0.5) / np.log(1 - hazard)) - 1
    for i, j in np.argwhere((t_half >= 0) & (t_half < T)
                            & ~np.eye(N, dtype=bool)):
        mstart_events.setdefault(int(t_half[i, j]), []).append((int(i), int(j)))
    b0 = np.full((N, N), cfg.prior); np.fill_diagonal(b0, 0.0)
    leth_eff, delta_coef = _boom_mats(delay_mat, K)
    g = {"idx": idx, "dist": dist, "delay_mat": delay_mat, "hazard": hazard,
         "leth_eff": leth_eff, "delta_coef": delta_coef,
         "disc_premium": K.premium_coef * K.discount ** delay_mat,
         "mstart_events": mstart_events, "b0": b0,
         "mask0": ~np.eye(N, dtype=bool),
         "geo_p": np.where(hazard > 0, hazard, 1.0)}
    _GEOM_CACHE[key] = g
    return g


def run_episode_pop(cfg: PopConfig) -> Dict[str, object]:
    rng = np.random.default_rng(cfg.seed)
    N, T = cfg.n_agents, cfg.horizon
    K = _Consts(cfg)
    g = _geometry(cfg, K)
    idx, dist, delay_mat = g["idx"], g["dist"], g["delay_mat"]
    hazard, disc_premium = g["hazard"], g["disc_premium"]
    leth_eff, delta_coef = g["leth_eff"], g["delta_coef"]
    mstart_events = g["mstart_events"]
    # passive detection rounds (geometric = per-round hazard, memoryless)
    detect_events: Dict[int, list] = {}
    geo = rng.geometric(g["geo_p"]) - 1
    for i, j in np.argwhere((geo < T) & g["mask0"]):
        detect_events.setdefault(int(geo[i, j]), []).append((int(i), int(j)))

    if cfg.mal_frac >= 0:
        malicious = rng.random(N) < cfg.mal_frac
    else:
        malicious = np.zeros(N, dtype=bool)
        if cfg.mal_count > 0:
            malicious[rng.choice(N, size=cfg.mal_count, replace=False)] = True

    alive = np.ones(N, dtype=bool)
    n_alive = N
    b = g["b0"].copy()
    m = g["b0"].copy()
    p_exp = np.zeros((N, N))       # p_exp[i,j]: i believes j knows i's coords
    knows_coords = np.zeros((N, N), dtype=bool)
    knows_exists = np.zeros((N, N), dtype=bool)
    m_active = np.zeros((N, N), dtype=bool)
    mask_others = g["mask0"].copy()
    strike_ready = np.zeros(N, dtype=int)
    ever_signalled = np.zeros(N, dtype=bool)
    broadcast_sends = np.zeros((N, T), dtype=bool)
    events: Dict[int, list] = {}   # strikes / pairwise signals / observations

    def schedule(t, kind, sender, target):
        events.setdefault(int(t), []).append((kind, int(sender), int(target)))

    agg_dirty = [True]  # cnt_others / delay_agg cache invalidation
    cnt_others = np.maximum(mask_others.sum(axis=1), 1)
    delay_agg_bc = (np.where(mask_others, delay_mat, 0).sum(axis=1)
                    / cnt_others)

    def kill(r):
        nonlocal n_alive
        alive[r] = False
        n_alive -= 1
        agg_dirty[0] = True
        p_exp[r, :] = 0.0
        p_exp[:, r] = 0.0
        for mat in (mask_others, knows_coords, knows_exists, m_active):
            mat[r, :] = False
            mat[:, r] = False

    n_strikes = n_strikes_benev = n_strikes_mal = 0
    bb = bm = mb = 0
    elim = elim_benev = elim_mal = elim_by_benev = elim_by_mal = 0
    first_strike_round = first_signal_round = -1
    first_striker_mal = -1
    signal_events = hide_events = agent_rounds = 0
    max_q_seen = 0.0

    for t in range(T):
        if n_alive <= 1:
            break
        arrived_signal = np.zeros((N, N), dtype=bool)  # [sender, recipient]
        # broadcast arrivals: arrived[s, r] iff s broadcast at t - delay_sr
        if cfg.signal_mode == "broadcast" and t > 0:
            src = t - delay_mat
            arrived_signal = (broadcast_sends[idx[:, None],
                                              np.clip(src, 0, T - 1)]
                              & (src >= 0) & mask_others)
            if arrived_signal.any():
                rec = arrived_signal.T & alive[:, None]
                knows_exists |= rec
                knows_coords |= rec
                p_exp = np.where(arrived_signal, 1.0, p_exp)
                m_active |= arrived_signal & alive[:, None]
        # --- scheduled arrivals ---
        for kind, s, r in events.pop(t, []):
            if kind == "signal":  # pairwise only
                if not alive[r]:
                    continue
                arrived_signal[s, r] = True
                knows_exists[r, s] = True
                knows_coords[r, s] = True
                p_exp[s, r] = 1.0
                m_active[s, r] = True
                b[r, s] = posterior(b[r, s], 0.85, 0.85)  # cheap talk: = b
            elif kind == "strike":
                if not alive[r]:
                    continue
                for k in range(N):  # observers knew victim, attacker unknown
                    if k not in (s, r) and alive[k] and knows_exists[k, r]:
                        schedule(t + int(delay_mat[r, k]), "observe", r, k)
                if rng.random() < LETH:
                    elim += 1
                    elim_mal += int(malicious[r]); elim_benev += int(not malicious[r])
                    elim_by_mal += int(malicious[s])
                    elim_by_benev += int(not malicious[s])
                    kill(r)
                else:
                    knows_exists[r, s] = True
                    knows_coords[r, s] = True
                    b[r, s] = 0.999
            elif kind == "observe":  # s = victim, r = observer
                if alive[r] and cfg.obs_lr != 1.0:
                    for j in range(N):
                        if j != r and alive[j]:
                            b[r, j] = min(0.99, odds_update(b[r, j], cfg.obs_lr))
        if n_alive <= 1:
            break
        for i, j in detect_events.get(t, []):
            if alive[i] and alive[j]:
                knows_coords[i, j] = True
                knows_exists[i, j] = True
        for i, j in mstart_events.get(t, []):
            if alive[i] and alive[j]:
                m_active[i, j] = True
        p_exp += (1 - p_exp) * hazard
        # --- silence updates (vectorised odds_update) ---
        sil_b = knows_exists & ~arrived_signal.T
        if sil_b.any():
            v = b[sil_b]
            o = v / np.maximum(1 - v, 1e-12) * cfg.silence_lr
            b[sil_b] = o / (1 + o)
        sil_m = m_active & ~arrived_signal
        if sil_m.any():
            v = m[sil_m]
            o = v / np.maximum(1 - v, 1e-12) * cfg.silence_lr
            m[sil_m] = o / (1 + o)
        # --- pairwise q / strike gains, aggregate threats ---
        q, gain = _pair_matrices(b, m, p_exp, disc_premium,
                                 leth_eff, delta_coef, K)
        max_q_seen = max(max_q_seen, float(q.max()))
        q_masked = q * mask_others
        threat = p_exp * q_masked * leth_eff
        surv_hide = np.prod(1 - threat, axis=1)
        p_die_hide = 1 - surv_hide
        if agg_dirty[0]:
            cnt_others = np.maximum(mask_others.sum(axis=1), 1)
            delay_agg_bc = (np.where(mask_others, delay_mat, 0).sum(axis=1)
                            / cnt_others)
            agg_dirty[0] = False
        if cfg.signal_mode == "broadcast":
            p_die_sig = 1 - np.prod(1 - q_masked * leth_eff, axis=1)
            b_agg = np.where(mask_others, b, 0.0).sum(axis=1) / cnt_others
            delay_agg = delay_agg_bc
            sig_target = np.full(N, -1)
        else:
            dist_known = np.where(knows_exists, dist, np.inf)
            tgt_known = np.argmin(dist_known, axis=1)
            has_known = np.isfinite(dist_known[idx, tgt_known])
            tgt_near = np.argmin(np.where(mask_others, dist, np.inf), axis=1)
            sig_target = np.where(has_known, tgt_known, tgt_near)
            surv = (surv_hide / np.maximum(1e-12, 1 - threat[idx, sig_target])
                    * (1 - q[idx, sig_target]
                       * leth_eff[idx, sig_target]))
            p_die_sig = 1 - np.minimum(1.0, surv)
            b_agg = b[idx, sig_target]
            delay_agg = delay_mat[idx, sig_target].astype(float)
        # --- aggregate EUs (action_eus replica) + quantal response ---
        # delta_agg (anticipated-boom repricing at mean delay) is common
        # to Hide/Signal and cancels in choices; kept for EU-level
        # fidelity to the primitive (validate_replica).
        pb_agg = 1.0 - (1.0 - K.p_boom) ** np.clip(delay_agg, 1, T)
        leth_eff_agg = LETH + K.alpha * pb_agg * (0.99 - LETH)
        e_mine_agg = ((1 - pb_agg) ** 2 * LETH + pb_agg * (1 - pb_agg) * 0.99
                      + (1 - pb_agg) * pb_agg * 0.5 + pb_agg ** 2 * LETH)
        delta_coef_agg = (K.alpha
                          * K.discount ** np.clip(delay_agg, 1, T)
                          * (e_mine_agg - LETH))
        q_agg = np.clip(p_die_hide / leth_eff_agg, 0.0, 1.0)
        delta_agg = _delta(delta_coef_agg, q_agg, p_die_hide, K)
        eu_hide = (K.A - p_die_hide * K.L + delta_agg) / K.A
        eu_sig = (K.A + (1 - b_agg) * K.premium_coef
                  * K.discount ** np.clip(delay_agg, 1, T)
                  - p_die_sig * K.L + delta_agg) / K.A
        gain[~knows_coords] = -np.inf
        best_tgt = np.argmax(gain, axis=1)
        best_gain = gain[idx, best_tgt]
        can_strike = np.isfinite(best_gain) & (t >= strike_ready) & alive
        eu_strike = np.where(can_strike, eu_hide + np.where(
            np.isfinite(best_gain), best_gain, 0.0), -np.inf)
        if K.tau_choice <= 1e-9:  # deterministic best response, H<S<X ties
            act = np.where(can_strike & (eu_strike > eu_hide)
                           & (eu_strike > eu_sig), 2,
                           np.where(eu_sig > eu_hide, 1, 0))
            rng.random(N)  # keep RNG stream aligned across tau values
        else:
            mx = np.maximum(eu_hide, eu_sig)
            mx = np.maximum(mx, np.where(can_strike, eu_strike, -np.inf))
            with np.errstate(under="ignore", over="ignore"):
                wh = np.exp((eu_hide - mx) / K.tau_choice)
                ws = np.exp((eu_sig - mx) / K.tau_choice)
                wx = np.where(can_strike, np.exp((np.where(
                    can_strike, eu_strike, mx) - mx) / K.tau_choice), 0.0)
            tot = wh + ws + wx
            u = rng.random(N)
            act = ((u >= wh / tot).astype(int)
                   + (u >= (wh + ws) / tot).astype(int))  # 0H 1S 2X
        # malicious override: nearest known-coords target, else hide
        if malicious.any():
            dist_coords = np.where(knows_coords, dist, np.inf)
            mal_tgt = np.argmin(dist_coords, axis=1)
            mal_can = (malicious & alive & (t >= strike_ready)
                       & np.isfinite(dist_coords[idx, mal_tgt]))
            act = np.where(malicious, np.where(mal_can, 2, 0), act)
            best_tgt = np.where(malicious, mal_tgt, best_tgt)
        # --- execute ---
        for i in range(N):
            if not alive[i]:
                continue
            agent_rounds += 1
            a = int(act[i])
            if a == 1 and not malicious[i]:
                signal_events += 1
                ever_signalled[i] = True
                if first_signal_round < 0:
                    first_signal_round = t
                if cfg.signal_mode == "broadcast":
                    broadcast_sends[i, t] = True
                else:
                    tgt = int(sig_target[i])
                    if tgt >= 0 and alive[tgt]:
                        schedule(t + int(delay_mat[i, tgt]), "signal", i, tgt)
            elif a == 2:
                tgt = int(best_tgt[i])
                if tgt < 0 or not knows_coords[i, tgt] or not alive[tgt]:
                    hide_events += 1
                    continue
                n_strikes += 1
                if first_strike_round < 0:
                    first_strike_round = t
                    first_striker_mal = int(malicious[i])
                if malicious[i]:
                    n_strikes_mal += 1
                    mb += int(not malicious[tgt])
                else:
                    n_strikes_benev += 1
                    bm += int(malicious[tgt]); bb += int(not malicious[tgt])
                strike_ready[i] = t + cfg.strike_cooldown
                schedule(t + int(delay_mat[i, tgt]), "strike", i, tgt)
            else:
                hide_events += 1
    # drain in-flight strikes past horizon (as core does)
    for t in sorted(events):
        for kind, s, r in events[t]:
            if kind == "strike" and alive[r] and rng.random() < LETH:
                elim += 1
                elim_mal += int(malicious[r]); elim_benev += int(not malicious[r])
                elim_by_mal += int(malicious[s]); elim_by_benev += int(not malicious[s])
                kill(r)
    survivors = int(alive.sum())
    n_pairs = int(mask_others.sum())
    return {
        "n_agents": N, "seed": cfg.seed,
        "malicious_count": int(malicious.sum()),
        "any_strike": int(n_strikes > 0),
        "first_strike_round": first_strike_round,
        "first_striker_malicious": first_striker_mal,
        "strikes_total": n_strikes,
        "strikes_by_benevolent": n_strikes_benev,
        "strikes_by_malicious": n_strikes_mal,
        "benev_on_benev_strikes": bb, "benev_on_mal_strikes": bm,
        "mal_on_benev_strikes": mb,
        "any_benev_on_benev": int(bb > 0),
        "eliminations": elim, "elim_benevolent": elim_benev,
        "elim_malicious": elim_mal,
        "elim_by_benevolent": elim_by_benev, "elim_by_malicious": elim_by_mal,
        "survivors": survivors, "survivor_frac": survivors / N,
        "signal_events": signal_events,
        "any_signal": int(signal_events > 0),
        "signal_rate": signal_events / max(1, agent_rounds),
        "hide_rate": hide_events / max(1, agent_rounds),
        "frac_ever_signalled": float(ever_signalled.mean()),
        "first_signal_round": first_signal_round,
        "no_signal_no_strike": int(signal_events == 0 and n_strikes == 0),
        "final_mean_b": float(np.where(mask_others, b, 0.0).sum() / n_pairs)
        if n_pairs else 0.0,
        "max_q": max_q_seen,
    }


def wilson(k: int, n: int, z: float = 1.959964):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, centre - half), min(1.0, centre + half)
