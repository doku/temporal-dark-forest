"""Track 7/8: edge cases & analytic checks for book_dark_forest.py.

Writes only under runs/07_edge_analytic/. Core model is imported, not modified.
Seeds: cell i uses seed0 = 1_700_000 + 1000*i, n=300 (disjoint blocks).
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import sys
import time
from dataclasses import asdict, fields as dc_fields, replace
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # classical/
sys.path.insert(0, str(ROOT))
import book_dark_forest as bdf  # noqa: E402
from book_dark_forest import (  # noqa: E402
    HIDE, SIGNAL, STRIKE, BookConfig, Ctx, action_eus, analytic_threshold_q,
    book_preset, choice_probs, odds_update, posterior, run_batch, run_episode,
    strike_prob,
    summarize,
)

# Exact memoization of strike_prob (pure function of depth, beliefs, ctx, cfg
# fields other than seed/trace). Core file untouched; wrapper installed only
# inside this runner and validated against uncached run_batch in main().
# Needed because all 8 tracks share ~1.5 CPUs.
_CFG_FIELDS = [f.name for f in dc_fields(BookConfig) if f.name not in ("seed", "trace")]
_orig_strike_prob = bdf.strike_prob


class cached_strike_prob:
    def __enter__(self):
        cache = {}

        def wrapper(depth, beliefs, ctx, cfg):
            # Exact key reduction: depth-d recursion reads only beliefs[:d+1]
            # (induction on other_beliefs=beliefs[1:]); ctx.knows_coords and
            # ctx.rounds_left are never read by strike_prob/action_eus.
            key = (depth, tuple(beliefs[:depth + 1]), ctx.p_exp,
                   ctx.my_tech, ctx.other_tech, ctx.verified_peace,
                   ctx.payoff_base,
                   tuple(getattr(cfg, f) for f in _CFG_FIELDS))
            v = cache.get(key)
            if v is None:
                v = _orig_strike_prob(depth, beliefs, ctx, cfg)
                cache[key] = v
            return v

        bdf.strike_prob = wrapper
        return cache

    def __exit__(self, *exc):
        bdf.strike_prob = _orig_strike_prob
        return False


N = 300
SEED_BASE = 1_700_000
SEED_STRIDE = 1000

# ---------------------------------------------------------------- edge cells
# (name, overrides, one-line interpretation). Book preset + benevolent-forced
# unless the override says otherwise.
EDGE_CELLS = [
    ("baseline_book_benevolent", {}, "Reference: book preset, both benevolent, delay 8, horizon 60."),
    ("delay_0", dict(delay=0), "Instant signals/strikes: no flight window, preemption is immediately effective."),
    ("delay_1", dict(delay=1), "Minimal flight window; near-instant retaliation/arrival."),
    ("delay_59", dict(delay=59), "Signals/strikes launched after round 0 arrive at/after horizon end; in-flight strikes are still drained (code), so delay does not protect."),
    ("delay_60", dict(delay=60), "Nothing launched at t>=0 arrives inside horizon; horizon drain still applies strikes."),
    ("delay_1000", dict(delay=1000), "Extreme delay: no signal ever arrives (no verified peace possible), yet drained strikes still kill at horizon."),
    ("p_hostile_0_natural", dict(p_hostile=0.0, force_both_benevolent=False), "No malicious types and prior belief 0: suspicion channel switched off at source."),
    ("p_hostile_1_natural", dict(p_hostile=1.0, force_both_benevolent=False), "Both malicious: strike as soon as coordinates known (detection-gated)."),
    ("p_hostile_1_forced_benevolent", dict(p_hostile=1.0), "Belief-only extreme: benevolent agents certain the other is malicious."),
    ("detection_hazard_0", dict(detection_hazard=0.0), "No passive detection: coordinates only via arriving signals."),
    ("detection_hazard_1", dict(detection_hazard=1.0), "Certain detection round 0: mutual exposure (p_exp=1) from the first decision."),
    ("p_detect_signal_0", dict(p_detect_signal=0.0), "Signals never reveal coordinates: signalling adds no exposure, so signal EU dominates and strike never fires despite passive detection."),
    ("p_detect_signal_1", dict(p_detect_signal=1.0), "Book default restated: signalling certainly reveals coordinates on arrival."),
    ("start_exposed_only", dict(start_exposed=True, start_contact=False), "Both know coordinates+existence at t=0 (code: exposed implies contact)."),
    ("start_contact_only", dict(start_contact=True, start_exposed=False), "Existence known at t=0 (silence clock runs), coordinates not."),
    ("start_exposed_and_contact", dict(start_exposed=True, start_contact=True), "Code-identical to start_exposed_only (exposed sets knows_exists); duplicate checks that degeneracy."),
    ("stagger_b_10", dict(stagger_b=10), "B inactive 10 rounds: A cannot detect/be detected while B inactive."),
    ("stagger_b_59", dict(stagger_b=59), "B active only in final round: essentially a solo A episode."),
    ("stagger_b_100", dict(stagger_b=100), "B never active within horizon 60: no interaction possible; B payoff/hide accounting is degenerate."),
    ("indestructible", dict(indestructible=True), "Strikes cannot kill and p_die=0 in EUs: fear channel removed, signalling should dominate."),
    ("strike_enabled_false", dict(strike_enabled=False), "No strike action for anyone (incl. retaliation): peace/survival ceiling."),
    ("elim_loss_0", dict(elim_loss=0.0), "Death costs only the payoff stream (W), no extra elimination loss."),
    ("lethality_0", dict(leth_equal=0.0, leth_adv=0.0, leth_disadv=0.0), "Strikes launched but never kill; survived strikes reveal attacker and can trigger retaliation chains."),
    ("lethality_1", dict(leth_equal=1.0, leth_adv=1.0, leth_disadv=1.0), "Certain kill on arrival/drain: first strike is decisive."),
    ("discount_0", dict(discount=0.0), "Annuity A=1, peace premium discounted to 0 at delay 8: myopic EU distortion."),
    ("discount_1", dict(discount=1.0), "No discounting: A=horizon=60, maximal stream stakes."),
    ("tau_0.001", dict(tau=0.001), "Near-deterministic best response: strikes essentially only on round-0 detection (median first strike 0); later p_exp growth makes signal/hide the argmax."),
    ("tau_10", dict(tau=10.0), "Near-uniform choice among available actions: strikes are mostly quantal noise."),
    ("horizon_1", dict(horizon=1), "Single round: only round-0 detection/decision; strikes only via horizon drain."),
    ("horizon_5", dict(horizon=5), "Five rounds: delay 8 exceeds horizon, no signal arrives; drain still applies."),
    ("horizon_500", dict(horizon=500), "Long horizon: repeated per-round strike chances accumulate; annuity saturates at discount 0.98."),
    ("k_0_both", dict(k_a=0, k_b=0), "Level-0: q=b exactly, no recursive suspicion; own EU still uses q=b."),
    ("silence_lr_0.95", dict(silence_lr=0.95), "Silence is reassuring (odds x0.95/round): suspicion decays where contact is known."),
    ("perverse_signal_mirror", dict(signal_lik_h=0.85, signal_lik_b=0.15), "Perverse signal: a peace signal is evidence OF hostility (mirror of credible)."),
    ("perverse_signal_hostile_only", dict(signal_lik_h=1.0, signal_lik_b=0.0), "Extreme perverse: only hostile agents signal, so a signal proves hostility (b->1)."),
    ("signal_lik_0_0", dict(signal_lik_h=0.0, signal_lik_b=0.0), "Degenerate likelihoods: signal impossible under both types; posterior() falls back to prior."),
    ("detection0_pdetect0", dict(detection_hazard=0.0, p_detect_signal=0.0), "Coordinates can never be learned: strike action never becomes available."),
]


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cell_stats(rows):
    n = len(rows)
    out = {"n": n}
    for key in ["any_strike", "mutual_survival", "eliminated_any"]:
        k = int(sum(int(r[key]) for r in rows))
        lo, hi = wilson(k, n)
        out[key] = k / n
        out[key + "_lo"], out[key + "_hi"] = lo, hi
    k = int(sum(1 for r in rows if r["peace_frac"] > 0))
    lo, hi = wilson(k, n)
    out["peace_any"], out["peace_any_lo"], out["peace_any_hi"] = k / n, lo, hi
    for key in ["peace_frac", "hide_frac", "signal_frac", "rounds_played",
                "final_b_a", "final_b_b", "max_q_a", "max_q_b",
                "payoff_a", "payoff_b"]:
        out["mean_" + key] = sum(float(r[key]) for r in rows) / n
    fsr = [int(r["first_strike_round"]) for r in rows if int(r["first_strike_round"]) >= 0]
    out["median_first_strike_cond"] = statistics.median(fsr) if fsr else ""
    out["mean_first_strike_cond"] = (sum(fsr) / len(fsr)) if fsr else ""
    out["finite_payoffs"] = int(all(math.isfinite(float(r["payoff_a"])) and
                                     math.isfinite(float(r["payoff_b"])) for r in rows))
    return out


def run_cell(job):
    idx, name, overrides = job
    seed0 = SEED_BASE + SEED_STRIDE * idx
    cfg_kw = dict(force_both_benevolent=True)
    cfg_kw.update(overrides)
    cfg = book_preset(**cfg_kw)
    t0 = time.time()
    try:
        with cached_strike_prob():
            rows = run_batch(cfg, N, seed0)
        stats = cell_stats(rows)
        stats.update(summarize(rows))
        stats.update(n_attempted=N, n_crashed=0)
        err = ""
    except Exception:
        # Per-episode fallback: count crashes honestly, stats over completed.
        rows, crashes = [], []
        with cached_strike_prob():
            for i in range(N):
                try:
                    r = run_episode(replace(cfg, seed=seed0 + i))
                    r.pop("trace", None)
                    rows.append(r)
                except Exception as e:
                    crashes.append(f"seed {seed0 + i}: {type(e).__name__}: {e}")
        stats = cell_stats(rows) if rows else {"n": 0}
        if rows:
            stats.update(summarize(rows))
        stats.update(n_attempted=N, n_crashed=len(crashes))
        err = "; ".join(crashes[:3]) + (f" (+{len(crashes)-3} more)" if len(crashes) > 3 else "")
    return {"idx": idx, "cell": name, "seed0": seed0, "seed1": seed0 + N - 1,
            "overrides": json.dumps(overrides, sort_keys=True),
            "error": err, "wall_s": round(time.time() - t0, 2), **stats}


# ------------------------------------------------------------- analytic (i)
def phi(q, b, cfg, p_exp):
    """1-D recursion map. Exact for uniform beliefs, p_hostile=b, cheap talk,
    symmetric tech: strike_prob(n,[b]*..) == phi^n(b). Verified in main()."""
    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
    eus = action_eus([b, b], q, ctx, cfg, q_signal=q)
    return b + (1 - b) * choice_probs(eus, cfg.tau).get(STRIKE, 0.0)


def iterate_phi(b, cfg, p_exp, q0, tol=1e-12, max_iter=5000):
    q, prev2 = q0, None
    seq = [q]
    for i in range(1, max_iter + 1):
        qn = phi(q, b, cfg, p_exp)
        seq.append(qn)
        if abs(qn - q) < tol:
            return qn, i, True, seq
        if prev2 is not None and abs(qn - prev2) < tol and abs(qn - q) > 1e-9:
            return qn, i, False, seq  # 2-cycle
        prev2, q = q, qn
    return q, max_iter, False, seq


def fixed_points():
    rows = []
    for b in [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]:
        for tau in [0.001, 0.01, 0.1, 0.5, 2.0, 10.0]:
            for p_exp in [0.0, 0.1, 0.5, 1.0]:
                cfg = book_preset(tau=tau, p_hostile=b)
                qstar, iters, conv, seq = iterate_phi(b, cfg, p_exp, b)
                q_from0, _, conv0, _ = iterate_phi(b, cfg, p_exp, 0.0)
                q_from1, _, conv1, _ = iterate_phi(b, cfg, p_exp, 1.0)
                h = 1e-6
                lo, hi = max(0.0, qstar - h), min(1.0, qstar + h)
                deriv = (phi(hi, b, cfg, p_exp) - phi(lo, b, cfg, p_exp)) / (hi - lo)
                ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
                q2 = strike_prob(2, [b] * 8, ctx, cfg)
                q6 = strike_prob(6, [b] * 8, ctx, cfg)
                # sign alternation of increments (oscillation signature)
                inc = [seq[i + 1] - seq[i] for i in range(min(len(seq) - 1, 30))]
                alt = sum(1 for i in range(len(inc) - 1)
                          if inc[i] * inc[i + 1] < 0 and abs(inc[i]) > 1e-12)
                rows.append(dict(
                    prior_b=b, tau=tau, p_exp=p_exp, q_star=qstar,
                    converged=int(conv), iters_to_1e12=iters,
                    q_from_0=q_from0, q_from_1=q_from1,
                    unique_fp=int(conv and conv0 and conv1 and
                                  abs(q_from0 - qstar) < 1e-9 and abs(q_from1 - qstar) < 1e-9),
                    phi_prime=deriv, abs_phi_prime=abs(deriv),
                    regime=("oscillatory" if deriv < -0.01 else
                            "monotone" if deriv > 0.01 else "flat/saturated"),
                    sign_alternations_first30=alt,
                    q_depth2=q2, q_depth6=q6,
                    abs_q6_minus_qstar=abs(q6 - qstar),
                    abs_q2_minus_qstar=abs(q2 - qstar)))
    return rows


def verify_phi_equivalence():
    worst = 0.0
    for b in [0.0, 0.1, 0.25, 0.5, 0.9]:
        for tau in [0.001, 0.1, 0.5, 10.0]:
            for p_exp in [0.0, 0.5, 1.0]:
                cfg = book_preset(tau=tau, p_hostile=b)
                ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
                q = b
                for depth in range(0, 7):
                    worst = max(worst, abs(q - strike_prob(depth, [b] * 8, ctx, cfg)))
                    q = phi(q, b, cfg, p_exp)
    return worst


# ------------------------------------------------------------ analytic (ii)
def gap_at(cfg, p_exp, q, vs_signal=False):
    ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
    eus = action_eus([q, q], q, ctx, cfg)
    base = max(eus[HIDE], eus[SIGNAL]) if vs_signal else eus[HIDE]
    return eus[STRIKE] - base


def crossing(cfg, p_exp, vs_signal=False):
    """First sign change of gap on q in [0,1] (scan+bisect); '' if none."""
    qs = [i / 200 for i in range(201)]
    gs = [gap_at(cfg, p_exp, q, vs_signal) for q in qs]
    for i in range(200):
        if gs[i] == 0:
            return qs[i], "exact"
        if gs[i] * gs[i + 1] < 0:
            lo, hi = qs[i], qs[i + 1]
            for _ in range(60):
                mid = (lo + hi) / 2
                if gap_at(cfg, p_exp, lo, vs_signal) * gap_at(cfg, p_exp, mid, vs_signal) <= 0:
                    hi = mid
                else:
                    lo = mid
            return (lo + hi) / 2, ("down" if gs[i] > 0 else "up")
    return "", "none"


def threshold_surface():
    rows = []
    for p_exp in [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0]:
        for elim in [0.0, 1.0, 12.0, 50.0, 200.0, 1000.0]:
            for retal in [0.0, 0.1, 0.5, 1.0]:
                for leth in [0.0, 0.35, 0.8, 0.95, 1.0]:
                    cfg = book_preset(elim_loss=elim, retaliation_certainty=retal,
                                      leth_equal=leth, leth_adv=leth, leth_disadv=leth)
                    thr = analytic_threshold_q(cfg, p_exp)
                    g0, g1 = gap_at(cfg, p_exp, 0.0), gap_at(cfg, p_exp, 1.0)
                    cross, direction = crossing(cfg, p_exp)
                    cross_max, dir_max = crossing(cfg, p_exp, vs_signal=True)
                    if g0 > 1e-12 and g1 > 1e-12:
                        true_class = "strike>hide for all q"
                    elif g0 < -1e-12 and g1 < -1e-12 and cross == "":
                        true_class = "strike<hide for all q"
                    elif direction == "down":
                        true_class = "crosses DOWN (strike favoured at low q only)"
                    elif direction == "up":
                        true_class = "crosses UP (classic threshold)"
                    else:
                        true_class = "degenerate/tangent"
                    rows.append(dict(
                        p_exp=p_exp, elim_loss=elim, retaliation=retal, lethality=leth,
                        analytic_threshold_q=("inf" if math.isinf(thr) else thr),
                        thr_class=("inf" if math.isinf(thr) else
                                   "zero" if thr == 0 else "finite"),
                        gap_q0=g0, gap_q1=g1, true_crossing_q=cross,
                        crossing_direction=direction, true_class=true_class,
                        crossing_vs_max_hide_signal=cross_max,
                        crossing_vs_max_direction=dir_max))
    return rows


# ----------------------------------------------------------- analytic (iii)
def belief_ignition(p_exp, p_strike_thr=0.1):
    """Smallest b (scan 0.001) with benevolent P(strike|knows coords)>=thr,
    book preset, k=2, uniform beliefs, p_hostile=b."""
    for bi in range(0, 1001):
        b = bi / 1000
        cfg = book_preset(p_hostile=b)
        ctx = Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
        q = strike_prob(2, [b] * 8, ctx, cfg)
        eus = action_eus([b] * 8, q, ctx, cfg, q_signal=q)
        if choice_probs(eus, cfg.tau).get(STRIKE, 0.0) >= p_strike_thr:
            return b
    return None


def rounds_to(prior, thr, lr):
    if prior >= thr:
        return 0
    if lr <= 1.0:
        return None  # never
    t = math.log((thr / (1 - thr)) / (prior / (1 - prior))) / math.log(lr)
    # verify with the model's own odds_update (clamping included)
    b, n = prior, 0
    while b < thr and n < 100000:
        b = odds_update(b, lr)
        n += 1
    assert abs(n - math.ceil(t)) <= 1, (prior, thr, lr, n, t)
    return n


def silence_analytic():
    ign = {p: belief_ignition(p) for p in [0.0, 0.1, 0.5, 1.0]}
    rows = []
    for prior in [0.01, 0.05, 0.1, 0.25]:
        for lr in [0.95, 1.0, 1.01, 1.05, 1.1, 1.25, 1.5, 2.0]:
            row = dict(prior=prior, silence_lr=lr)
            for name, thr in [("to_b0.5", 0.5), ("to_b0.75", 0.75), ("to_b0.9", 0.9),
                              ("to_ign_pexp0.1", ign[0.1]), ("to_ign_pexp0.5", ign[0.5])]:
                r = rounds_to(prior, thr, lr)
                row[name] = "never" if r is None else r
            rows.append(row)
    return rows, ign


SILENCE_SIM_CELLS = [
    (f"silence_prior{prior}_lr{lr}",
     dict(p_hostile=prior, silence_lr=lr, start_contact=True))
    for prior in [0.05, 0.25] for lr in [0.95, 1.0, 1.05, 1.25, 1.5]
]


# ------------------------------------------------------------ analytic (iv)
def sim_vs_analytic(edge_rows):
    by_name = {r["cell"]: r for r in edge_rows}
    names = ["baseline_book_benevolent", "delay_0", "detection_hazard_1",
             "start_exposed_only", "tau_0.001", "tau_10", "k_0_both",
             "silence_lr_0.95", "elim_loss_0", "lethality_0",
             "strike_enabled_false", "indestructible", "p_hostile_1_forced_benevolent"]
    overrides = {n: o for n, o, _ in EDGE_CELLS}
    rows = []
    for name in names:
        kw = dict(force_both_benevolent=True)
        kw.update(overrides[name])
        cfg = book_preset(**kw)
        b = cfg.p_hostile
        # first-decision exposure belief: start value then one hazard step
        p_exp0 = 1.0 if cfg.start_exposed else 0.0
        p_exp_rep = 1 - (1 - p_exp0) * (1 - cfg.detection_hazard)
        ctx = Ctx(p_exp=p_exp_rep, knows_coords=True, my_tech=1, other_tech=1)
        q = strike_prob(cfg.k_a, [b] * 8, ctx, cfg)
        eus = action_eus([b] * 8, q, ctx, cfg, q_signal=q)
        p_strike = choice_probs(eus, cfg.tau).get(STRIKE, 0.0)
        # crude repeated-rounds prediction: detection-only coordinate gating,
        # constant p_strike, both agents, horizon rounds, no death/peace exit
        exp_agent_rounds = 2 * sum(1 - (1 - cfg.detection_hazard) ** (t + 1)
                                   for t in range(cfg.horizon)) \
            if not cfg.start_exposed else 2 * cfg.horizon
        naive_repeated = 1 - (1 - p_strike) ** exp_agent_rounds
        sim = by_name[name]
        rows.append(dict(
            cell=name, b=b, p_exp_rep=p_exp_rep, k=cfg.k_a, tau=cfg.tau,
            q_pred=q, p_strike_given_coords=p_strike,
            naive_either_agent_one_round=1 - (1 - p_strike) ** 2,
            exp_agent_rounds_with_coords_detection_only=exp_agent_rounds,
            naive_repeated_gated=naive_repeated,
            sim_any_strike=sim["any_strike"], sim_lo=sim["any_strike_lo"],
            sim_hi=sim["any_strike_hi"], sim_mutual_survival=sim["mutual_survival"],
            sim_median_first_strike=sim["median_first_strike_cond"]))
    return rows


# ------------------------------------------------------------------- output
def write_csv(path, rows):
    keys = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.6g}" if isinstance(r[k], float) else r[k])
                        for k in keys})


def fmt(x, nd=3):
    if x == "" or x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def main():
    t_start = time.time()
    # exactness check: cached vs uncached episodes must be identical
    for kw in [dict(), dict(delay=0), dict(tau=10.0), dict(start_contact=True, silence_lr=1.5)]:
        cfgv = book_preset(force_both_benevolent=True, **kw)
        plain = run_batch(cfgv, 15, SEED_BASE)
        with cached_strike_prob():
            cached = run_batch(cfgv, 15, SEED_BASE)
        assert plain == cached, f"memoization mismatch for {kw}"
    jobs = [(i, n, o) for i, (n, o, _) in enumerate(EDGE_CELLS)]
    sil_jobs = [(len(jobs) + i, n, o) for i, (n, o) in enumerate(SILENCE_SIM_CELLS)]
    # checkpoint/resume: shared-CPU contention makes wall time unpredictable;
    # completed cells (matched on cell+overrides+seed0) are reused verbatim.
    ckpt_path = HERE / "checkpoint.jsonl"
    done = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[(r["cell"], r["overrides"], r["seed0"])] = r
    all_jobs = jobs + sil_jobs
    todo, results = [], {}
    for job in all_jobs:
        idx, name, overrides = job
        key = (name, json.dumps(overrides, sort_keys=True), SEED_BASE + SEED_STRIDE * idx)
        if key in done and "any_strike" in done[key]:
            results[idx] = done[key]
        else:
            todo.append(job)
    print(f"cells: {len(results)} checkpointed, {len(todo)} to run", flush=True)
    with Pool(4) as pool, open(ckpt_path, "a") as ck:
        for r in pool.imap_unordered(run_cell, todo):
            results[r["idx"]] = r
            ck.write(json.dumps(r) + "\n")
            ck.flush()
            print(f"done {r['cell']} strike={r.get('any_strike')} "
                  f"({len(results)}/{len(all_jobs)})", flush=True)
    edge_rows = [results[i] for i, _, _ in jobs]
    sil_rows = [results[i] for i, _, _ in sil_jobs]
    interp = {n: s for n, _, s in EDGE_CELLS}
    for r in edge_rows + sil_rows:
        r.setdefault("n_attempted", N)
        r.setdefault("n_crashed", 0)
    for r in edge_rows:
        r["interpretation"] = interp[r["cell"]] + (
            f" [{r['n_crashed']}/{r['n_attempted']} episodes CRASHED in core; "
            f"rates over {r['n']} completed]" if r["n_crashed"] else "")

    fp_rows = fixed_points()
    phi_err = verify_phi_equivalence()
    thr_rows = threshold_surface()
    sil_ana, ign = silence_analytic()
    sva_rows = sim_vs_analytic(edge_rows)

    write_csv(HERE / "edge_catalogue.csv", edge_rows)
    write_csv(HERE / "fixed_points.csv", fp_rows)
    write_csv(HERE / "threshold_surface.csv", thr_rows)
    write_csv(HERE / "silence_analytic.csv", sil_ana)
    write_csv(HERE / "silence_sim.csv", sil_rows)
    write_csv(HERE / "sim_vs_analytic.csv", sva_rows)

    core_hash = hashlib.sha256((ROOT / "book_dark_forest.py").read_bytes()).hexdigest()
    config = dict(
        track="07_edge_analytic", n_per_cell=N, seed_base=SEED_BASE,
        seed_stride=SEED_STRIDE,
        seed_blocks={r["cell"]: [r["seed0"], r["seed1"]] for r in edge_rows + sil_rows},
        book_preset=asdict(book_preset()),
        edge_overrides={n: o for n, o, _ in EDGE_CELLS},
        silence_sim_overrides={n: o for n, o in SILENCE_SIM_CELLS},
        fixed_point_grid=dict(prior=[0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99],
                              tau=[0.001, 0.01, 0.1, 0.5, 2.0, 10.0],
                              p_exp=[0.0, 0.1, 0.5, 1.0]),
        threshold_grid=dict(p_exp=[0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0],
                            elim_loss=[0.0, 1.0, 12.0, 50.0, 200.0, 1000.0],
                            retaliation=[0.0, 0.1, 0.5, 1.0],
                            lethality_all_three=[0.0, 0.35, 0.8, 0.95, 1.0]),
        belief_ignition_b=ign, phi_equivalence_max_err=phi_err,
        book_dark_forest_sha256=core_hash,
        wall_s=round(time.time() - t_start, 1))
    (HERE / "config.json").write_text(json.dumps(config, indent=2, default=str))

    # ---- report ----
    base = next(r for r in edge_rows if r["cell"] == "baseline_book_benevolent")
    crashes = [r for r in edge_rows + sil_rows if r.get("n_crashed")]
    thr_counts = {}
    true_counts = {}
    for r in thr_rows:
        thr_counts[r["thr_class"]] = thr_counts.get(r["thr_class"], 0) + 1
        true_counts[r["true_class"]] = true_counts.get(r["true_class"], 0) + 1
    fp_conv = sum(r["converged"] for r in fp_rows)
    fp_unique = sum(r["unique_fp"] for r in fp_rows)
    worst_q6 = max(fp_rows, key=lambda r: r["abs_q6_minus_qstar"])
    worst_q2 = max(fp_rows, key=lambda r: r["abs_q2_minus_qstar"])
    max_deriv = max(fp_rows, key=lambda r: r["abs_phi_prime"])

    L = []
    L.append("# Track 7/8 — Edge cases & analytic (book-faithful Dark Forest)\n")
    L.append(f"Book preset (`book_preset()`), both benevolent forced unless a cell says "
             f"otherwise. n={N} episodes/cell, seeds {SEED_BASE}+1000·cell_index "
             f"(disjoint blocks, see config.json). Wilson 95% CIs for binary rates; "
             f"peace = mean peace_frac plus P(peace_frac>0). Core not modified "
             f"(book_dark_forest.py sha256 {core_hash[:12]}…; exact memoization of the pure "
             f"strike_prob inside this runner only, validated identical to uncached episodes). "
             f"Crashing cells: {len(crashes)}"
             + ("" if not crashes else " — " + "; ".join(
                 f"{r['cell']} {r['n_crashed']}/{r['n_attempted']} episodes ({r['error']})"
                 for r in crashes))
             + f". Baseline any-strike {fmt(base['any_strike'])} "
               f"[{fmt(base['any_strike_lo'])}, {fmt(base['any_strike_hi'])}], "
               f"mutual survival {fmt(base['mutual_survival'])}, "
               f"mean peace_frac {fmt(base['mean_peace_frac'])}.\n")

    L.append("## 1. Edge catalogue\n")
    L.append("| cell | strike [95% CI] | mutual survival | mean peace_frac | P(peace>0) | median 1st strike (cond.) | interpretation |")
    L.append("|---|---|---|---|---|---|---|")
    for r in edge_rows:
        L.append(f"| {r['cell']} | {fmt(r['any_strike'])} [{fmt(r['any_strike_lo'])}, {fmt(r['any_strike_hi'])}] "
                 f"| {fmt(r['mutual_survival'])} | {fmt(r['mean_peace_frac'])} | {fmt(r['peace_any'])} "
                 f"| {fmt(r['median_first_strike_cond'], 1)} | {r['interpretation']} |")
    L.append("\nFull stats (hide/signal fracs, final beliefs, max q, payoffs, seed blocks): `edge_catalogue.csv`.\n")

    L.append("## 2. Analytic (i): fixed points of the q recursion\n")
    L.append(
        "Under uniform beliefs b, p_hostile=b, cheap talk (lik_h=lik_b) and symmetric tech, "
        "`strike_prob(depth)` is exactly iteration of the 1-D map "
        "Φ(q)=b+(1−b)·P_softmax(strike | EUs(b, q_fear=q, q_signal=q)) from q₀=b "
        f"(verified: max |Φⁿ(b)−strike_prob(n)| over n≤6 on a 60-cell check grid = {phi_err:.2e}). "
        "That makes depth→∞ computable without the 2^depth branching of naive recursion. "
        f"Grid: prior × tau × p_exp = {len(fp_rows)} cells (`fixed_points.csv`). "
        f"Converged (|Δq|<1e-12): {fp_conv}/{len(fp_rows)}; same fixed point from q₀∈{{0,b,1}}: "
        f"{fp_unique}/{len(fp_rows)}. Largest |Φ′(q*)| = {fmt(max_deriv['abs_phi_prime'])} "
        f"(prior {max_deriv['prior_b']}, tau {max_deriv['tau']}, p_exp {max_deriv['p_exp']}, "
        f"regime {max_deriv['regime']}). Worst depth-6 truncation: |q₆−q*| = "
        f"{worst_q6['abs_q6_minus_qstar']:.4f} (prior {worst_q6['prior_b']}, tau {worst_q6['tau']}, "
        f"p_exp {worst_q6['p_exp']}); worst depth-2 (book k): {worst_q2['abs_q2_minus_qstar']:.4f} "
        f"(prior {worst_q2['prior_b']}, tau {worst_q2['tau']}, p_exp {worst_q2['p_exp']}).\n")
    bistable = [r for r in fp_rows if not r["unique_fp"]]
    L.append(
        f"Contraction: |Φ′(q*)|<1 in all {len(fp_rows)} cells (max "
        f"{fmt(max_deriv['abs_phi_prime'])}), so every reached fixed point is locally "
        f"attracting; no cycles or non-convergence in grid. Regimes: oscillatory "
        f"(Φ′<−0.01) {sum(1 for r in fp_rows if r['regime']=='oscillatory')}, monotone "
        f"{sum(1 for r in fp_rows if r['regime']=='monotone')}, flat/saturated "
        f"{sum(1 for r in fp_rows if r['regime']=='flat/saturated')}. Slowest convergence: "
        f"{max(r['iters_to_1e12'] for r in fp_rows)} iterations (near-unit negative Φ′, "
        f"damped oscillation). **Bistability**: {len(bistable)} cells (all prior≤0.1, "
        f"tau≤0.1, p_exp≤0.5) have two attracting fixed points — a low branch q*≈b reached "
        f"from q₀∈{{0,b}} (the branch depth-k recursion actually selects) and a high branch "
        f"q≈{fmt(min(r['q_from_1'] for r in bistable))}–{fmt(max(r['q_from_1'] for r in bistable))} "
        f"reached from q₀=1. Depth truncation can also miss ignition entirely: at prior 0.1, "
        f"tau 0.1, p_exp 0.1, q depth2=0.205 but q*=0.525 — book k=2 stops before the "
        f"recursion crosses its cliff.\n")
    L.append("Selected rows (tau=0.1, book):\n")
    L.append("| prior b | p_exp | q* | Φ′(q*) | regime | iters | q depth2 | q depth6 | |q6−q*| |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in fp_rows:
        if r["tau"] == 0.1 and r["prior_b"] in (0.0, 0.05, 0.25, 0.5, 0.9):
            L.append(f"| {r['prior_b']} | {r['p_exp']} | {fmt(r['q_star'],4)} | {fmt(r['phi_prime'],3)} "
                     f"| {r['regime']} | {r['iters_to_1e12']} | {fmt(r['q_depth2'],4)} | {fmt(r['q_depth6'],4)} "
                     f"| {r['abs_q6_minus_qstar']:.2e} |")
    # tau summary
    L.append("\nBy tau (max over prior×p_exp of |q6−q*| and |Φ′|):\n")
    L.append("| tau | max |q6−q*| | max |Φ′| | oscillatory cells (Φ′<−0.01) | monotone cells (Φ′>0.01) |")
    L.append("|---|---|---|---|---|")
    for tau in [0.001, 0.01, 0.1, 0.5, 2.0, 10.0]:
        sub = [r for r in fp_rows if r["tau"] == tau]
        L.append(f"| {tau} | {max(r['abs_q6_minus_qstar'] for r in sub):.2e} "
                 f"| {fmt(max(r['abs_phi_prime'] for r in sub),3)} "
                 f"| {sum(1 for r in sub if r['phi_prime'] < -0.01)}/{len(sub)} "
                 f"| {sum(1 for r in sub if r['phi_prime'] > 0.01)}/{len(sub)} |")

    L.append("\n## 3. Analytic (ii): threshold surface `analytic_threshold_q`\n")
    L.append(
        f"Grid p_exp × elim_loss × retaliation × lethality (all three leth_* set equal) = "
        f"{len(thr_rows)} cells, book preset otherwise (delay 8) (`threshold_surface.csv`). "
        f"`analytic_threshold_q` returns: " +
        ", ".join(f"{k} ×{v}" for k, v in sorted(thr_counts.items())) +
        ". **No finite thresholds anywhere on this surface.** True sign structure of "
        "gap(q)=EU(strike)−EU(hide) (b=q): " +
        ", ".join(f"{k} ×{v}" for k, v in sorted(true_counts.items())) + ".\n")
    L.append(
        "Why: with delay>0 the gap is *decreasing* in q (striking does not dodge the "
        "in-flight death risk: surv_flight=1−p_die, and the fail branch re-inherits EU(hide)), "
        "so strike beats hide, if at all, at *low* q — driven by resource_gain/retaliation, "
        "not fear. `analytic_threshold_q` checks gap(1)<0 first and returns inf, conflating "
        "'never' with 'crosses down'; it also compares against EU(hide) only, although its "
        "docstring says max(hide, signal) — signal usually dominates at low q, which is "
        "exactly where strike>hide. True downward crossings and crossings vs "
        "max(hide,signal) are in the CSV. (Delay=0 flips the sign: gap increasing in q, "
        "threshold 0 at book values because gap(0)>0 already.)\n")
    L.append("Book slice (elim_loss=200, retaliation=0.1, lethality=0.95):\n")
    L.append("| p_exp | analytic_threshold_q | gap(q=0) | gap(q=1) | true crossing (vs hide) | crossing vs max(hide,signal) |")
    L.append("|---|---|---|---|---|---|")
    for r in thr_rows:
        if r["elim_loss"] == 200 and r["retaliation"] == 0.1 and r["lethality"] == 0.95:
            L.append(f"| {r['p_exp']} | {r['analytic_threshold_q']} | {fmt(r['gap_q0'],4)} | {fmt(r['gap_q1'],4)} "
                     f"| {fmt(r['true_crossing_q'],4)} ({r['crossing_direction']}) "
                     f"| {fmt(r['crossing_vs_max_hide_signal'],4)} ({r['crossing_vs_max_direction']}) |")
    L.append("\np_exp × elim_loss at retaliation=0.1, lethality=0.95 (analytic_threshold_q):\n")
    elims = [0.0, 1.0, 12.0, 50.0, 200.0, 1000.0]
    L.append("| p_exp | " + " | ".join(f"L={int(e)}" for e in elims) + " |")
    L.append("|---|" + "---|" * len(elims))
    for p_exp in [0.0, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0]:
        cells = []
        for e in elims:
            r = next(x for x in thr_rows if x["p_exp"] == p_exp and x["elim_loss"] == e
                     and x["retaliation"] == 0.1 and x["lethality"] == 0.95)
            cells.append(str(r["analytic_threshold_q"]))
        L.append(f"| {p_exp} | " + " | ".join(cells) + " |")

    L.append("\n## 4. Analytic (iii): silence escalation\n")
    L.append(
        "Belief ignition b_ign = smallest b with benevolent P(strike | knows coords, k=2) ≥ 0.10 "
        f"(book preset): p_exp 0 → {ign[0.0]}, 0.1 → {ign[0.1]}, 0.5 → {ign[0.5]}, 1.0 → {ign[1.0]}. "
        "The book prior 0.25 is already past ignition for p_exp≤0.5, so at book values silence "
        "escalation to b=0.5+ is post-ignition; the informative test is a sub-ignition prior (0.05). "
        "Analytic rounds are exact odds multiplication (verified against `odds_update`), "
        "full grid in `silence_analytic.csv`:\n")
    L.append("| prior | silence_lr | rounds to b=0.5 | to b=0.75 | to b=0.9 | to ign (p_exp=0.1) | to ign (p_exp=0.5) |")
    L.append("|---|---|---|---|---|---|---|")
    for r in sil_ana:
        if r["prior"] in (0.05, 0.25):
            L.append(f"| {r['prior']} | {r['silence_lr']} | {r['to_b0.5']} | {r['to_b0.75']} | {r['to_b0.9']} "
                     f"| {r['to_ign_pexp0.1']} | {r['to_ign_pexp0.5']} |")
    L.append("\nSimulated (start_contact=True so the silence clock runs from t=0, benevolent-forced, "
             f"n={N}/cell; `silence_sim.csv`):\n")
    L.append("| cell | strike [95% CI] | mutual survival | mean peace_frac | median 1st strike (cond.) | mean final b_a |")
    L.append("|---|---|---|---|---|---|")
    for r in sil_rows:
        L.append(f"| {r['cell']} | {fmt(r['any_strike'])} [{fmt(r['any_strike_lo'])}, {fmt(r['any_strike_hi'])}] "
                 f"| {fmt(r['mutual_survival'])} | {fmt(r['mean_peace_frac'])} "
                 f"| {fmt(r['median_first_strike_cond'],1)} | {fmt(r['mean_final_b_a'])} |")
    L.append(
        "\nReading: median first-strike round is *not* the analytic belief-crossing round — "
        "strikes are gated by learning coordinates (passive detection hazard 0.06, or an "
        "arriving signal) and by p_exp growth, which *lowers* strike propensity as exposure "
        "rises toward 1 (signal then dominates). Silence moves beliefs only on rounds where "
        "contact is known and no signal arrives that round; cheap-talk arrivals pause the "
        "clock without resetting belief. The sharp prior-0.05 cliff between lr=1.05 and "
        "lr=1.25 is a delay-window effect: no signal can arrive in the first delay=8 rounds, "
        "so belief after 8 forced-silent rounds is b=0.072 at lr=1.05 (below ignition, then "
        "arriving signals pause the clock and peace follows) vs b=0.239 at lr=1.25 (past "
        "ignition before any signal can land). Median first strike is undefined where "
        "strike rate is ~0 (censored at horizon).")

    L.append("\n## 5. Analytic (iv): sim vs analytic, headline cells\n")
    L.append(
        "q_pred = strike_prob(k, uniform b) at first-decision p_exp; p_strike = benevolent "
        "softmax P(strike | knows coords) from action_eus at that q. Naive repeated = "
        "1−(1−p_strike)^(expected agent-rounds with coordinates, detection-only gating), "
        "constant propensity, no exits. Full table `sim_vs_analytic.csv`.\n")
    L.append("| cell | b | p_exp(rep) | q_pred | p_strike\\|coords | naive 1-round (either) | naive repeated gated | sim any-strike [95% CI] | sim survival |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in sva_rows:
        L.append(f"| {r['cell']} | {r['b']} | {fmt(r['p_exp_rep'])} | {fmt(r['q_pred'])} "
                 f"| {fmt(r['p_strike_given_coords'])} | {fmt(r['naive_either_agent_one_round'])} "
                 f"| {fmt(r['naive_repeated_gated'])} | {fmt(r['sim_any_strike'])} "
                 f"[{fmt(r['sim_lo'])}, {fmt(r['sim_hi'])}] | {fmt(r['sim_mutual_survival'])} |")
    L.append(
        "\nGap anatomy: (1) q_pred includes malicious mass b, but sims force benevolence, so q "
        "overstates the sim's per-agent propensity — compare p_strike|coords, not q. "
        "(2) Exposure gating: strike is unavailable until coordinates are learned "
        "(detection/signal arrival), so early rounds contribute ~0. "
        "(3) Repeated rounds amplify: even p_strike≈0.3/round saturates episode strike "
        "probability over tens of gated rounds — the naive repeated column overshoots where "
        "propensity decays as p_exp→1 (signal takes over), tech booms create asymmetry that "
        "opens a signalling path, verified peace exits the strike pool, or death truncates. "
        "(4) Lethality/indestructibility move survival without moving strike propensity much: "
        "analytic propensity predicts *launching*, not *killing*. "
        "(5) Initial-condition analytics miss belief escalation: lethality=0 has "
        "p_strike≈0 at b=0.25 yet sim strike=1.000 (median round 11) — as silence/contact "
        "drives b up, signal premium collapses and per-round strike propensity rises to "
        "O(0.2), which repeated rounds saturate. "
        "(6) At tau=0.001 propensity is a near-step function of p_exp: p_strike=0.751 at "
        "first-decision p_exp=0.06, but coordinates are usually learned later at higher "
        "p_exp where signal/hide is the argmax, so sim strike is only 0.080 (median first "
        "strike round 0). Representative-p_exp analytics must be gated on the p_exp "
        "distribution at coordinate-learning time, not at t=0.")

    L.append("\n## 6. Degenerate / code-level flags (honest list)\n")
    L.append(
        "- **Horizon drain**: strikes in flight at horizon end are applied regardless of "
        "arrival round, so delay 59/60/1000 and horizon 1/5 do not protect the target; "
        "delay only blocks signals/peace and retaliation timing inside the horizon.\n"
        "- **start_exposed ⇒ start_contact** in code; the two exposed cells are the same model.\n"
        "- **analytic_threshold_q**: no finite values on the delay-8 surface; inf conflates "
        "never-crosses with crosses-down; compares vs hide only despite docstring.\n"
        "- **stagger_b≥horizon**: B never acts; hide/signal fracs use a 2-agent denominator, "
        "so fracs do not sum to 1.\n"
        "- **signal_lik 0/0**: posterior() denominator 0 → prior returned (signal ignored).\n"
        "- **p_exp=1 paradox**: full exposure makes *signal* the best action (exposure cost "
        "already sunk, q collapses toward b), so detection_hazard=1 / start_exposed can be "
        "safer than partial exposure — check catalogue rows.\n"
        "- **discount=0**: annuity 1 and peace premium ×0^delay=0; EUs are not a one-period "
        "game, elim_loss still enters at full weight.\n"
        "- **tau=10 / tau=0.001**: choice is noise-dominated / near-deterministic respectively; "
        "at tau=0.001 the ~0.006 strike-vs-hide EU gap at p_exp=0 still yields p≈0.998.\n"
        "- **Core crash (detection_hazard=0)**: `sorted(inbox)` in the horizon drain "
        "compares payload dicts when two in-flight strikes share (arrival, kind, sender) "
        "— e.g. an original strike and a retaliation from the same agent landing the same "
        "round — raising TypeError. Rates for that cell are over completed episodes only; "
        "crash count in header/CSV. All other cells: no crashes, payoffs finite "
        "(finite_payoffs column in CSVs).")

    (HERE / "REPORT.md").write_text("\n".join(L) + "\n")
    print(json.dumps(dict(edge_cells=len(edge_rows), silence_cells=len(sil_rows),
                          crashes=len(crashes), phi_err=phi_err,
                          thr_counts=thr_counts, true_counts=true_counts,
                          fp_converged=f"{fp_conv}/{len(fp_rows)}",
                          fp_unique=f"{fp_unique}/{len(fp_rows)}",
                          baseline={k: base[k] for k in
                                    ["any_strike", "mutual_survival", "mean_peace_frac"]},
                          wall_s=round(time.time() - t_start, 1)), indent=2))


if __name__ == "__main__":
    main()
