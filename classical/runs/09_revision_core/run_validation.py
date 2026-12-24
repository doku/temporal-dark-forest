"""Phase A core-revision validation (2026-12-24). Small runs only:
mechanism direction + threshold/shipped-null validation. Full reruns are
Phase B. Fresh seed block 700000+ throughout (per-cell seed0 offsets
documented in config.json)."""
import csv
import hashlib
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import book_dark_forest as B
from dataclasses import asdict, replace

OUT = os.path.dirname(os.path.abspath(__file__))
N = 300


def wilson(k, n):
    if n == 0:
        return (0.0, 0.0)
    p, z = k / n, 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def write_csv(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), "rows")


def batch_row(label, cfg, seed0, **extra):
    rows = B.run_batch(cfg, N, seed0)
    k = sum(r["any_strike"] for r in rows)
    lo, hi = wilson(k, N)
    row = {"cell": label, "n": N, "seed0": seed0, "strike_rate": k / N,
           "wilson_lo": lo, "wilson_hi": hi,
           "mutual_survival": sum(r["mutual_survival"] for r in rows) / N,
           "peace_frac": sum(r["peace_frac"] for r in rows) / N,
           "max_q_a": sum(r["max_q_a"] for r in rows) / N}
    row.update(extra)
    print(label, "strike", round(k / N, 3))
    return row


# --- 1. headline prior sweep, anticipation on/off (seeds 700000+) ---
rows, seed = [], 700000
for prior in (0.05, 0.08, 0.10, 0.12, 0.15, 0.25, 0.35):
    for alpha in (0.0, 1.0):
        cfg = B.book_preset(p_hostile=prior, boom_anticipation=alpha,
                            force_both_benevolent=True)
        rows.append(batch_row(f"prior{prior}_alpha{alpha}", cfg, seed,
                              prior=prior, boom_anticipation=alpha, p_boom=0.02))
    seed += 1000  # paired: alpha on/off share seed0
write_csv("headline_prior_sweep.csv", rows)

# --- 2. p_boom sweep, anticipation on/off (seeds 720000+) ---
rows, seed = [], 720000
for prior in (0.10, 0.25):
    for p_boom in (0.0, 0.02, 0.05, 0.10, 0.20):
        for alpha in (0.0, 1.0):
            cfg = B.book_preset(p_hostile=prior, p_boom=p_boom,
                                boom_anticipation=alpha,
                                force_both_benevolent=True)
            rows.append(batch_row(f"prior{prior}_pboom{p_boom}_alpha{alpha}",
                                  cfg, seed, prior=prior, p_boom=p_boom,
                                  boom_anticipation=alpha))
        seed += 1000  # paired: alpha on/off share seed0
write_csv("pboom_sweep.csv", rows)

# --- 3. threshold validation: prior x exposure x tau ---
# Analytic P(strike|coords) vs decision-level Monte Carlo (sampling the
# quantal choice), plus belief_threshold vs brute-force scan.
rng = random.Random(730000)
rows = []
for tau in (0.01, 0.1, 0.5):
    for p_exp in (0.0, 0.1, 0.5, 1.0):
        cfg = B.book_preset(tau=tau)
        b_star = B.belief_threshold(cfg, p_exp=p_exp)
        brute = next((i / 1000 for i in range(1001)
                      if B.benevolent_strike_choice_prob(i / 1000, cfg, p_exp=p_exp) >= 0.5),
                     float("inf"))
        for prior in (0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.40):
            p_an = B.benevolent_strike_choice_prob(prior, cfg, p_exp=p_exp)
            # independent MC: recompute q/EUs and sample the softmax choice
            cfg_b = replace(cfg, p_hostile=prior)
            ctx = B.Ctx(p_exp=p_exp, knows_coords=True, my_tech=1, other_tech=1)
            beliefs = [prior] * 8
            q = B.strike_prob(2, beliefs, ctx, cfg_b)
            b2 = list(beliefs); b2[1] = B.signal_posterior(b2[1], cfg_b)
            q_sig = B.strike_prob(2, b2, ctx, cfg_b)
            probs = B.choice_probs(B.action_eus(beliefs, q, ctx, cfg_b,
                                                q_signal=q_sig), tau)
            n_mc = 4000
            k = sum(1 for _ in range(n_mc) if rng.random() < probs[B.STRIKE])
            rows.append({"tau": tau, "p_exp": p_exp, "prior": prior,
                         "p_strike_analytic": p_an, "p_strike_mc": k / n_mc,
                         "n_mc": n_mc, "belief_threshold": b_star,
                         "belief_threshold_brute": brute,
                         "eu_gap_threshold": B.eu_gap_threshold(cfg, p_exp=p_exp),
                         "closed_form_level0": B.threshold_closed_form_level0(cfg, p_exp=p_exp)})
write_csv("threshold_validation.csv", rows)

# --- 4. shipped null vs deprecated proxy (seeds 740000+) ---
rows, seed = [], 740000
for prior in (0.05, 0.10, 0.25, 0.35, 0.40, 0.44, 0.48, 0.50, 0.55, 0.60):
    sh = B.run_shipped_null(prior, n=N, seed0=seed)
    lo, hi = wilson(round(sh["any_strike"] * N), N)
    rows.append({"cell": f"shipped_prior{prior}", "model": "shipped_fixed",
                 "prior": prior, "n": N, "seed0": seed,
                 "strike_rate": sh["any_strike"], "wilson_lo": lo, "wilson_hi": hi})
    print("shipped", prior, sh["any_strike"])
    bk = batch_row(f"shipped_like_prior{prior}",
                   B.shipped_like_preset(p_hostile=prior,
                                         force_both_benevolent=True), seed)
    rows.append({"cell": bk["cell"], "model": "shipped_like_deprecated",
                 "prior": prior, "n": N, "seed0": seed,
                 "strike_rate": bk["strike_rate"],
                 "wilson_lo": bk["wilson_lo"], "wilson_hi": bk["wilson_hi"]})
    seed += 1000
write_csv("shipped_null_comparison.csv", rows)

# --- 5. costly signalling smoke check (seeds 760000+) ---
rows, seed = [], 760000
for prior in (0.10, 0.25):
    for label, kw in (("cheap", {}),
                      ("costly_mult3", dict(observed_signal_cost=5.0,
                                            hostile_mimicry_cost_mult=3.0)),
                      ("unobserved_cost5", dict(signal_cost=5.0))):
        cfg = B.book_preset(p_hostile=prior, force_both_benevolent=True, **kw)
        rows.append(batch_row(f"prior{prior}_{label}", cfg, seed,
                              prior=prior, variant=label))
    seed += 1000  # paired across variants
write_csv("costly_signalling.csv", rows)

# --- config ---
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

core = os.path.join(OUT, "..", "..", "book_dark_forest.py")
config = {
    "date": "2026-12-24", "phase": "A core revision validation (small runs only)",
    "n_per_cell": N,
    "seed_blocks": {"headline_prior_sweep": "700000+1000/cell",
                    "pboom_sweep": "720000+1000/cell",
                    "threshold_mc_rng": 730000,
                    "shipped_null_comparison": "740000+1000/cell",
                    "costly_signalling": "760000+1000/cell"},
    "book_preset": asdict(B.book_preset()),
    "book_dark_forest_sha256": sha(core),
    "pre_revision_core_sha256": "40207fd834d935b870f99b625edaf3221c57ef6b990c956ceb62042255d315e9",
    "notes": "force_both_benevolent=True headline cells; Wilson 95% CIs; alpha on/off and costly variants paired on seed0; "
             "threshold MC is decision-level (softmax sampling), not episodes",
}
with open(os.path.join(OUT, "config.json"), "w") as f:
    json.dump(config, f, indent=2, default=str)
print("config.json written")
