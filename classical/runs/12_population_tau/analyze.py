"""Tables + paired contrasts from summary.csv / episodes.csv -> tables.md,
paired_contrasts.csv.  Paired = same episode seed within a config."""
import csv
import math
import os
import statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(HERE, name)) as f:
        return list(csv.DictReader(f))


def f(r, k):
    return float(r[k])


def mean_ci(vals):
    n = len(vals)
    mu = sum(vals) / n
    if n < 2:
        return mu, mu, mu
    se = statistics.stdev(vals) / math.sqrt(n)
    return mu, mu - 1.959964 * se, mu + 1.959964 * se


def main():
    summary = load("summary.csv")
    episodes = load("episodes.csv")
    out = []

    def headline(prior, mode):
        out.append(f"\n### Revised (alpha=1, tau=0.1), prior {prior}, {mode}\n")
        out.append("| N | mal | delay | n | any-strike [Wilson] | elim frac "
                   "[CI] | survivor frac | signal rate | any benev-on-benev |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        rows = [r for r in summary if r["sweep"] == "headline_revised"
                and f(r, "prior") == prior and r["signal_mode"] == mode]
        rows.sort(key=lambda r: (int(f(r, "n_agents")), int(f(r, "mal_count")),
                                 0 if r["delay_scale"]=="near" else 1))
        for r in rows:
            out.append(
                f"| {int(f(r,'n_agents'))} | {int(f(r,'mal_count'))} | "
                f"{r['delay_scale']} | {int(f(r,'n'))} | "
                f"{f(r,'any_strike'):.3f} [{f(r,'any_strike_lo'):.3f},"
                f"{f(r,'any_strike_hi'):.3f}] | "
                f"{f(r,'elim_frac_mean'):.3f} [{max(0.0,f(r,'elim_frac_lo')):.3f},"
                f"{f(r,'elim_frac_hi'):.3f}] | "
                f"{f(r,'survivor_frac_mean'):.3f} | "
                f"{f(r,'signal_rate_mean'):.3f} | "
                f"{f(r,'any_benev_on_benev'):.3f} |")

    for prior in (0.10, 0.25):
        for mode in ("broadcast", "pairwise"):
            headline(prior, mode)

    # --- tau ablation table (mal 0, prior 0.10, alpha=1) ---
    out.append("\n### Tau ablation (alpha=1, prior 0.10, zero malicious, "
               "n=300/cell)\n")
    out.append("| mode | delay | N | tau | any-strike [Wilson] | elim frac "
               "[CI] | survivor frac | signal rate |")
    out.append("|---|---|---|---|---|---|---|---|")
    rows = []
    for r in summary:
        if r["sweep"] == "tau_ablation":
            rows.append((r, f(r, "tau")))
        elif r["sweep"] == "headline_revised" and f(r, "prior") == 0.10 \
                and int(f(r, "mal_count")) == 0 \
                and int(f(r, "n_agents")) in (5, 10, 25):
            rows.append((r, 0.1))
    rows.sort(key=lambda x: (x[0]["signal_mode"], 0 if x[0]["delay_scale"]=="near" else 1,
                             int(f(x[0], "n_agents")), x[1]))
    for r, tau in rows:
        out.append(
            f"| {r['signal_mode']} | {r['delay_scale']} | "
            f"{int(f(r,'n_agents'))} | {tau:g} | "
            f"{f(r,'any_strike'):.3f} [{f(r,'any_strike_lo'):.3f},"
            f"{f(r,'any_strike_hi'):.3f}] | "
            f"{f(r,'elim_frac_mean'):.3f} [{max(0.0,f(r,'elim_frac_lo')):.3f},"
            f"{f(r,'elim_frac_hi'):.3f}] | "
            f"{f(r,'survivor_frac_mean'):.3f} | "
            f"{f(r,'signal_rate_mean'):.3f} |")

    # --- variants table ---
    out.append("\n### Noise-scaling / split variants (alpha=1, prior 0.10, "
               "zero malicious, n=300; book tau=0.1 for reference)\n")
    out.append("| mode | delay | N | variant | tau_q | tau_choice | "
               "any-strike | elim frac [CI] | signal rate |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    vrows = [r for r in summary if r["sweep"] == "variant"]
    vrows.sort(key=lambda r: (r["signal_mode"], 0 if r["delay_scale"]=="near" else 1,
                              int(f(r, "n_agents")), r["variant"]))
    for r in vrows:
        out.append(
            f"| {r['signal_mode']} | {r['delay_scale']} | "
            f"{int(f(r,'n_agents'))} | {r['variant']} | {f(r,'tau_q'):.4f} | "
            f"{f(r,'tau_choice'):.4f} | {f(r,'any_strike'):.3f} | "
            f"{f(r,'elim_frac_mean'):.3f} [{max(0.0,f(r,'elim_frac_lo')):.3f},"
            f"{f(r,'elim_frac_hi'):.3f}] | {f(r,'signal_rate_mean'):.3f} |")

    # --- paired contrasts from episodes ---
    # index: (config_idx, sweep/variant key) -> {seed: row}
    def key_of(r):
        if r["sweep"] == "headline_revised":
            return "rev_tau0.1"
        if r["sweep"] == "headline_old":
            return "old_tau0.1"
        return r["variant"]

    by = defaultdict(dict)
    cfgmeta = {}
    for r in episodes:
        ci = int(f(r, "config_idx"))
        by[(ci, key_of(r))][int(f(r, "seed"))] = r
        cfgmeta[ci] = r

    contrasts = []

    def paired(ci, a, b, label):
        """a minus b, paired by seed."""
        ra, rb = by.get((ci, a), {}), by.get((ci, b), {})
        seeds = sorted(set(ra) & set(rb))
        if not seeds:
            return None
        m = cfgmeta[ci]
        rec = {"contrast": label, "config_idx": ci,
               "n_agents": int(f(m, "n_agents")),
               "signal_mode": m["signal_mode"],
               "delay_scale": m["delay_scale"],
               "mal_count": int(f(m, "mal_count")),
               "prior": f(m, "prior"), "n_paired": len(seeds)}
        for metric in ("any_strike", "elim_frac", "signal_rate",
                       "survivor_frac"):
            diffs = [f(ra[s], metric) - f(rb[s], metric) for s in seeds]
            mu, lo, hi = mean_ci(diffs)
            rec[metric + "_diff"] = mu
            rec[metric + "_diff_lo"] = lo
            rec[metric + "_diff_hi"] = hi
            rec[metric + "_a"] = sum(f(ra[s], metric) for s in seeds) / len(seeds)
            rec[metric + "_b"] = sum(f(rb[s], metric) for s in seeds) / len(seeds)
        contrasts.append(rec)
        return rec

    tau_cfgs = [ci for ci, m in cfgmeta.items()
                if int(f(m, "n_agents")) in (5, 10, 25)
                and int(f(m, "mal_count")) == 0 and f(m, "prior") == 0.10]
    for ci in sorted(tau_cfgs):
        paired(ci, "rev_tau0.1", "tau_0.001", "tau0.1_minus_tau0.001")
        paired(ci, "rev_tau0.1", "tau_0.0", "tau0.1_minus_tau0")
        paired(ci, "tau_0.001", "tau_0.0", "tau0.001_minus_tau0")
        for var in ("tau_scaled_sqrtN", "split_choice_low", "split_q_low",
                    "tau_0.01", "tau_0.03", "tau_0.3"):
            paired(ci, var, "rev_tau0.1", f"{var}_minus_tau0.1")
    for ci in sorted(cfgmeta):
        if f(cfgmeta[ci], "prior") == 0.10:
            paired(ci, "rev_tau0.1", "old_tau0.1", "revised_minus_old")

    with open(os.path.join(HERE, "paired_contrasts.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(contrasts[0].keys()))
        w.writeheader(); w.writerows(contrasts)

    # cascade share table
    out.append("\n### Cascade share attributable to tau tail "
               "(paired, zero malicious, prior 0.10)\n")
    out.append("share = (elim_frac[tau=0.1] - elim_frac[tau=0.001]) / "
               "elim_frac[tau=0.1]; diff CI is paired normal 95%.\n")
    out.append("| mode | delay | N | elim frac tau=0.1 | tau=0.001 | tau=0 | "
               "paired diff 0.1-0.001 [CI] | share | any-strike 0.1 -> 0.001 |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for c in contrasts:
        if c["contrast"] != "tau0.1_minus_tau0.001":
            continue
        c0 = next(x for x in contrasts
                  if x["contrast"] == "tau0.1_minus_tau0"
                  and x["config_idx"] == c["config_idx"])
        share = (c["elim_frac_diff"] / c["elim_frac_a"]
                 if c["elim_frac_a"] > 0 else float("nan"))
        out.append(
            f"| {c['signal_mode']} | {c['delay_scale']} | {c['n_agents']} | "
            f"{c['elim_frac_a']:.3f} | {c['elim_frac_b']:.3f} | "
            f"{c0['elim_frac_b']:.3f} | {c['elim_frac_diff']:+.3f} "
            f"[{c['elim_frac_diff_lo']:+.3f},{c['elim_frac_diff_hi']:+.3f}] | "
            f"{share:.2f} | {c['any_strike_a']:.3f} -> "
            f"{c['any_strike_b']:.3f} |")

    # old vs revised compact
    out.append("\n### Revised minus old (alpha 1-0, tau=0.1, prior 0.10, "
               "paired n=200/config)\n")
    out.append("| mode | delay | N | mal | elim frac old | revised | paired "
               "diff [CI] | any-strike old -> revised | signal old -> revised |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for c in contrasts:
        if c["contrast"] != "revised_minus_old":
            continue
        out.append(
            f"| {c['signal_mode']} | {c['delay_scale']} | {c['n_agents']} | "
            f"{c['mal_count']} | {c['elim_frac_b']:.3f} | "
            f"{c['elim_frac_a']:.3f} | {c['elim_frac_diff']:+.3f} "
            f"[{c['elim_frac_diff_lo']:+.3f},{c['elim_frac_diff_hi']:+.3f}] | "
            f"{c['any_strike_b']:.3f} -> {c['any_strike_a']:.3f} | "
            f"{c['signal_rate_b']:.3f} -> {c['signal_rate_a']:.3f} |")

    # pooled alpha diff
    rev_old = [c for c in contrasts if c["contrast"] == "revised_minus_old"]
    out.append("\nPooled revised-minus-old elim_frac diff (mean of config "
               f"diffs, {len(rev_old)} configs): "
               f"{statistics.mean(c['elim_frac_diff'] for c in rev_old):+.4f}; "
               "max |config diff| = "
               f"{max(abs(c['elim_frac_diff']) for c in rev_old):.3f}")

    with open(os.path.join(HERE, "tables.md"), "w") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"wrote tables.md, paired_contrasts.csv ({len(contrasts)} contrasts)")


if __name__ == "__main__":
    main()
