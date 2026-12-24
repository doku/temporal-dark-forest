"""Paired contrasts + tables for track 5. Reads cells.csv/episodes.csv.gz,
writes contrasts.csv + analysis.txt."""
import csv, gzip, math, os
from collections import defaultdict

OUT = os.path.dirname(os.path.abspath(__file__))
cells = list(csv.DictReader(open(os.path.join(OUT, "cells.csv"))))
for c in cells:
    for k, v in list(c.items()):
        try:
            c[k] = float(v) if v not in ("", None) else None
        except ValueError:
            pass
by_label = {(c["section"], c["label"]): c for c in cells}

eps = defaultdict(dict)  # (section,label) -> seed -> any_strike
with gzip.open(os.path.join(OUT, "episodes.csv.gz"), "rt") as f:
    for r in csv.DictReader(f):
        eps[(r["section"], r["label"])][int(r["seed"])] = int(r["any_strike"])

def paired(sec, lab_hi, lab_lo):
    a, b = eps[(sec, lab_hi)], eps[(sec, lab_lo)]
    seeds = sorted(set(a) & set(b))
    d = [a[s] - b[s] for s in seeds]
    n = len(d); m = sum(d) / n
    var = sum((x - m) ** 2 for x in d) / (n - 1) if n > 1 else 0
    se = math.sqrt(var / n)
    return m, m - 1.96 * se, m + 1.96 * se, n, sum(x == 1 for x in d), sum(x == -1 for x in d)

contrasts = []
def contrast(kind, sec, hi, lo, note=""):
    m, lo_, hi_, n, up, dn = paired(sec, hi, lo)
    contrasts.append(dict(kind=kind, section=sec, hi=hi, lo=lo, diff=m,
                          ci_lo=lo_, ci_hi=hi_, n=n, discordant_up=up,
                          discordant_down=dn, note=note))
    return m, lo_, hi_

lines = []
def P(s=""):
    lines.append(s); print(s)

def rate(sec, lab):
    return by_label[(sec, lab)]["strike_rate"]

# --- boom_main tables + slopes ---
P("== BOOM MAIN strike rate (n=500) ==")
for prior in (0.10, 0.25):
    for delay in (2, 8, 20):
        for alpha in (0.0, 1.0):
            row = [rate("boom_main", f"p{prior}_d{delay}_pb{pb}_a{alpha}")
                   for pb in (0.0, 0.005, 0.02, 0.05, 0.10, 0.20, 0.30)]
            P(f"p{prior} d{delay} a{alpha}: " + " ".join(f"{x:.3f}" for x in row))
        for pb in (0.02, 0.10, 0.20, 0.30):
            for alpha in (0.0, 1.0):
                m, lo, hi = contrast("boom_slope", "boom_main",
                    f"p{prior}_d{delay}_pb{pb}_a{alpha}",
                    f"p{prior}_d{delay}_pb0.0_a{alpha}")
                P(f"  slope pb{pb}-0 p{prior} d{delay} a{alpha}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
            m, lo, hi = contrast("alpha_effect", "boom_main",
                f"p{prior}_d{delay}_pb{pb}_a1.0", f"p{prior}_d{delay}_pb{pb}_a0.0")
            P(f"  alpha effect pb{pb} p{prior} d{delay}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
# alpha at pb=0 must be exactly 0 (paired sanity)
for prior in (0.10, 0.25):
    for delay in (2, 8, 20):
        m, lo, hi = contrast("alpha_at_pb0_sanity", "boom_main",
            f"p{prior}_d{delay}_pb0.0_a1.0", f"p{prior}_d{delay}_pb0.0_a0.0")
        P(f"sanity alpha@pb0 p{prior} d{delay}: {m:+.3f}")

# striker relation pooled boom_main pb>=0.02
for alpha in (0.0, 1.0):
    cs = [c for c in cells if c["section"] == "boom_main"
          and c["boom_anticipation"] == alpha and c["p_boom"] >= 0.02
          and c["striker_ahead_share"] is not None]
    k = sum(c["strike_rate"] * c["n"] for c in cs)
    for rel in ("ahead", "equal", "behind"):
        v = sum(c[f"striker_{rel}_share"] * c["strike_rate"] * c["n"] for c in cs) / k
        P(f"boom_main striker {rel} share a{alpha} (pb>=.02, pooled): {v:.3f} (k={k:.0f})")

# --- horizon / defence ---
P("\n== BOOM HORIZON (delay8, alpha1) strike ==")
for prior in (0.10, 0.25):
    for pb in (0.02, 0.10, 0.20):
        ref = rate("boom_horizon", f"p{prior}_pb{pb}_a0_ref")
        hs = [(H, rate("boom_horizon", f"p{prior}_pb{pb}_H{H}_lagT_a1"))
              for H in (1, 2, 4, 8, 20, 60)]
        lagf = [(H, rate("boom_horizon", f"p{prior}_pb{pb}_H{H}_lagF_a1"))
                for H in (8, 20)]
        P(f"p{prior} pb{pb} a0ref={ref:.3f} H:" +
          " ".join(f"{H}:{v:.3f}" for H, v in hs) +
          " lagF:" + " ".join(f"{H}:{v:.3f}" for H, v in lagf))
        for H in (1, 8, 20, 60):
            contrast("horizon_vs_alpha0", "boom_horizon",
                     f"p{prior}_pb{pb}_H{H}_lagT_a1", f"p{prior}_pb{pb}_a0_ref")
        for H in (8, 20):
            m, lo, hi = contrast("defence_lag_F_minus_T", "boom_horizon",
                f"p{prior}_pb{pb}_H{H}_lagF_a1", f"p{prior}_pb{pb}_H{H}_lagT_a1")
            P(f"  lagF-lagT p{prior} pb{pb} H{H}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")

# --- asym tech / trailer ---
P("\n== ASYM TECH strike / trailer-first / trailer-before-catchup ==")
for prior in (0.10, 0.25):
    for tech in ((1, 1), (2, 1), (1, 3)):
        for alpha in (0.0, 1.0):
            cells_ = [by_label[("asym_tech",
                      f"p{prior}_t{tech[0]}v{tech[1]}_pb{pb}_a{alpha}")]
                      for pb in (0.0, 0.02, 0.10, 0.20)]
            P(f"p{prior} t{tech} a{alpha}: strike " +
              " ".join(f"{c['strike_rate']:.3f}" for c in cells_) +
              " trailer1st " + " ".join(
                  f"{c['trailer_first_share']:.2f}" if c.get("trailer_first_share") is not None else "-"
                  for c in cells_) +
              " trailBeforeCatch " + " ".join(
                  f"{c['trailer_before_catchup_share']:.2f}" if c.get("trailer_before_catchup_share") is not None else "-"
                  for c in cells_) +
              " leaderBeforeCatch " + " ".join(
                  f"{c['leader_before_catchup_share']:.2f}" if c.get("leader_before_catchup_share") is not None else "-"
                  for c in cells_) +
              " catchup " + " ".join(
                  f"{c['catchup_ever']:.2f}" if c.get("catchup_ever") is not None else "-"
                  for c in cells_))
        for pb in (0.02, 0.10, 0.20):
            m, lo, hi = contrast("asym_alpha_effect", "asym_tech",
                f"p{prior}_t{tech[0]}v{tech[1]}_pb{pb}_a1.0",
                f"p{prior}_t{tech[0]}v{tech[1]}_pb{pb}_a0.0")
            P(f"  alpha eff p{prior} t{tech} pb{pb}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
            for alpha in (0.0, 1.0):
                contrast("asym_boom_slope", "asym_tech",
                    f"p{prior}_t{tech[0]}v{tech[1]}_pb{pb}_a{alpha}",
                    f"p{prior}_t{tech[0]}v{tech[1]}_pb0.0_a{alpha}")

# --- corners ---
P("\n== CORNERS strike pb 0/.05/.20/.30 and slope pb.30-0 ==")
corner_names = ["delay20", "delay40", "elim1000", "elim10000", "peace1.5",
                "peace1.0", "delay20_elim1000", "delay20_peace1.5",
                "elim1000_peace1.5", "delay20_elim1000_peace1.5",
                "leth_disadv0.1", "boom_jump"]
flip = []
for cn in corner_names:
    for prior in (0.10, 0.25):
        for alpha in (0.0, 1.0):
            row = [rate("corners", f"{cn}_p{prior}_pb{pb}_a{alpha}")
                   for pb in (0.0, 0.05, 0.20, 0.30)]
            m, lo, hi = contrast("corner_slope_pb30", "corners",
                f"{cn}_p{prior}_pb0.3_a{alpha}", f"{cn}_p{prior}_pb0.0_a{alpha}")
            for pb in (0.05, 0.20):
                contrast("corner_slope", "corners",
                    f"{cn}_p{prior}_pb{pb}_a{alpha}", f"{cn}_p{prior}_pb0.0_a{alpha}")
            P(f"{cn} p{prior} a{alpha}: " + " ".join(f"{x:.3f}" for x in row) +
              f" slope30 {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
            if alpha == 1.0 and m > 0:
                flip.append((cn, prior, m, lo, hi))
        for pb in (0.05, 0.20, 0.30):
            m, lo, hi = contrast("corner_alpha_effect", "corners",
                f"{cn}_p{prior}_pb{pb}_a1.0", f"{cn}_p{prior}_pb{pb}_a0.0")
            P(f"  alpha eff {cn} p{prior} pb{pb}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
P(f"corner cells with alpha1 slope(pb.3-0)>0: {flip}")

# --- MAD ---
P("\n== MAD p0.25 strike leth x ret ==")
for alpha in (0.0, 1.0):
    P(f"alpha{alpha} ret: 0 / 0.1 / 0.5 / 1")
    for leth in (0.35, 0.50, 0.80, 0.95, 0.99, 1.00):
        row = [rate("mad", f"leth{leth}_ret{ret}_a{alpha}")
               for ret in (0.0, 0.1, 0.5, 1.0)]
        P(f" leth{leth}: " + " ".join(f"{x:.3f}" for x in row) +
          f"  <0.10 cells: {sum(x < 0.10 for x in row)}/4")
    stable = [(c["leth_equal"], c["retaliation_certainty"]) for c in cells
              if c["section"] == "mad" and c["boom_anticipation"] == alpha
              and c["strike_rate"] < 0.10]
    P(f" alpha{alpha} strike<0.10 cells: {sorted(stable)}")
for leth in (0.35, 0.50, 0.80, 0.95, 0.99, 1.00):
    for ret in (0.0, 0.1, 0.5, 1.0):
        m, lo, hi = contrast("mad_alpha_effect", "mad",
            f"leth{leth}_ret{ret}_a1.0", f"leth{leth}_ret{ret}_a0.0")
        if abs(m) >= 0.03:
            P(f"  MAD alpha eff leth{leth} ret{ret}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")

# --- deception ---
P("\n== DECEPTION strike / mixed mal surv / mixed benev surv / mixed mal 1st share ==")
regimes = ["cheap", "credible", "cheap_obs_cost5_mult3",
           "credible_obs_cost5_mult3", "cheap_unobs_cost5"]
for prior in (0.10, 0.25):
    for reg in regimes:
        for alpha in (0.0, 1.0):
            cs = [by_label[("deception", f"p{prior}_{reg}_msp{msp}_a{alpha}")]
                  for msp in (0.0, 0.5, 1.0)]
            P(f"p{prior} {reg} a{alpha}: strike " +
              " ".join(f"{c['strike_rate']:.3f}" for c in cs) +
              " mixMalSurv " + " ".join(f"{c['mixed_mal_surv']:.3f}" for c in cs) +
              " mixBenSurv " + " ".join(f"{c['mixed_benev_surv']:.3f}" for c in cs) +
              " mixMal1st " + " ".join(f"{c['mixed_mal_first_share']:.3f}" for c in cs) +
              f" mixed_n~{cs[0]['mixed_n']:.0f} viol={sum(c['death_inference_violations'] for c in cs):.0f}")
        for msp in (0.0, 0.5, 1.0):
            m, lo, hi = contrast("deception_alpha_effect", "deception",
                f"p{prior}_{reg}_msp{msp}_a1.0", f"p{prior}_{reg}_msp{msp}_a0.0")
            if msp == 1.0:
                P(f"  alpha eff p{prior} {reg} msp1: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
        for alpha in (0.0, 1.0):
            contrast("deception_msp_slope", "deception",
                f"p{prior}_{reg}_msp1.0_a{alpha}", f"p{prior}_{reg}_msp0.0_a{alpha}")

# --- tremble ---
P("\n== TREMBLE strike ==")
for prior in (0.10, 0.25):
    for alpha in (0.0, 1.0):
        cs = [by_label[("tremble", f"p{prior}_trem{t}_a{alpha}")]
              for t in (0.0, 0.01, 0.05)]
        P(f"p{prior} a{alpha}: " + " ".join(f"{c['strike_rate']:.3f}" for c in cs) +
          " fsr_med " + " ".join(str(c["fsr_median"]) for c in cs) +
          " signal " + " ".join(f"{c['signal_frac']:.3f}" for c in cs))
    for t in (0.0, 0.01, 0.05):
        m, lo, hi = contrast("tremble_alpha_effect", "tremble",
            f"p{prior}_trem{t}_a1.0", f"p{prior}_trem{t}_a0.0")
        P(f"  alpha eff p{prior} trem{t}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")
    for alpha in (0.0, 1.0):
        for t in (0.01, 0.05):
            m, lo, hi = contrast("tremble_slope", "tremble",
                f"p{prior}_trem{t}_a{alpha}", f"p{prior}_trem0.0_a{alpha}")
            P(f"  tremble slope p{prior} a{alpha} t{t}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]")

with open(os.path.join(OUT, "contrasts.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(contrasts[0].keys()))
    w.writeheader(); w.writerows(contrasts)
with open(os.path.join(OUT, "analysis.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print(f"\n{len(contrasts)} contrasts written")
