"""Statistics helper for Temporal Dark Forest pair-level results.

Stdlib only.  The unit of analysis is one *paired* episode: an async episode
and its matched sync episode sharing (seed, init, role, delay, arm), with

    diff = mc_async - mc_sync          (mutual-cooperation-rate difference)

Canonical pair-level CSV schema (one row per pair, written by Tracks A-C):

    seed,init,role,delay,arm,mc_async,mc_sync,diff

  seed      episode seed (the clustering unit: rows sharing a seed also share
            RNG streams, init draws and, in the archived design, a duplicated
            sync baseline across roles -- they are NOT independent)
  init      initial policy pair label, e.g. "TFT_TFT"
  role      which agent is fast, e.g. "A" / "B"
  delay     extra message lag d (0, 1, 2, 8, ...)
  arm       treatment/variant label, e.g. "baseline", "belief_fix",
            "equal_compute"; use one arm per file or filter with arm=
  mc_async  mutual-cooperation rate of the async episode, in [0, 1]
  mc_sync   mutual-cooperation rate of the matched sync episode, in [0, 1]
  diff      mc_async - mc_sync (checked on load, tolerance 1e-6)

Extra columns are allowed and ignored.  Rows are plain dicts after loading.

Why clustered inference: in the archived design "n=200 pairs" is
25 seeds x 4 inits x 2 roles, with the sync baseline duplicated across roles
and the same seed base reused in every cell.  Treating those 200 diffs as
i.i.d. overstates the effective sample size.  The clustered bootstrap here
resamples *seeds* with replacement and keeps every row belonging to a drawn
seed, which preserves within-seed correlation (including the duplicated
baseline).  It still assumes seeds are independent of each other and that
the seed sample represents the population of seeds/inits of interest; with
few seeds (say < 20) any cluster method is approximate, and the number of
clusters is always reported alongside the interval.

The headline "sign flip" is an interaction, Delta(d=2) - Delta(d=0), and
must be tested as such: significance at one delay and non-significance (or
opposite sign) at another does not establish that the two deltas differ.
`interaction_test` forms the per-unit contrast g = diff(d_high) - diff(d_low)
for each (seed, init, role) unit, then runs a seed-clustered bootstrap CI and
a cluster sign-flip permutation p-value on g.

Sign-flip permutation: under the sharp null that the contrast distribution
is symmetric about 0, flipping the sign of a whole seed's contrasts (all
units with that seed jointly) is equally likely.  Flipping at seed level
preserves within-seed correlation; flipping units independently would not.
Note this tests symmetry about 0, which is stronger than "mean = 0" for a
skewed/bimodal contrast distribution -- read it together with the bootstrap
CI, not instead of it.  Exact enumeration is used when 2**n_clusters is
small enough, else seeded Monte Carlo with the (1 + extreme) / (B + 1)
correction so p is never reported as exactly 0.

Bootstrap CIs are percentile intervals.  All resampling takes an explicit
`seed` argument (default 20261223) so results are reproducible; use a
*different* seed per cell in a sweep, or accept correlated Monte Carlo error
across cells (the archived code reused one bootstrap seed everywhere).

Normal CI: mean +/- z_{1-alpha/2} * sd/sqrt(n), sample sd (ddof=1).  This is
the i.i.d. interval, kept for comparability with the archived numbers; it is
anti-conservative under clustering and at small n.  Prefer the clustered
bootstrap for headline claims.

Holm: `holm_adjust` implements Holm's step-down procedure over a *declared*
family.  The family must be declared before looking at which cells are
significant; see README_stats.md for the proposed headline family.
"""

from __future__ import annotations

import csv
import itertools
import math
import random
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Hashable, Iterable, Mapping, Optional, Sequence, Union

__all__ = [
    "Estimate",
    "InteractionResult",
    "load_pair_csv",
    "filter_rows",
    "mean_ci_normal",
    "bootstrap_ci",
    "clustered_bootstrap_ci",
    "cluster_robust_mean_ci",
    "paired_summary",
    "interaction_test",
    "sign_flip_p",
    "wilcoxon_signed_rank",
    "holm_adjust",
    "run_self_tests",
]

DEFAULT_BOOT_SEED = 20261223
PAIR_COLUMNS = ("seed", "init", "role", "delay", "arm", "mc_async", "mc_sync", "diff")


# --------------------------------------------------------------------------
# Result containers
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Estimate:
    """A point estimate with a confidence interval and its provenance."""

    estimate: float
    lo: float
    hi: float
    method: str
    n: int                       # number of pair-level rows / units
    n_clusters: Optional[int] = None
    alpha: float = 0.05
    se: Optional[float] = None   # bootstrap sd or normal-theory se, if known

    @property
    def width(self) -> float:
        return self.hi - self.lo

    @property
    def excludes_zero(self) -> bool:
        return self.lo > 0.0 or self.hi < 0.0

    def as_dict(self) -> dict:
        return {
            "estimate": self.estimate, "lo": self.lo, "hi": self.hi,
            "method": self.method, "n": self.n,
            "n_clusters": self.n_clusters, "alpha": self.alpha, "se": self.se,
        }

    def __str__(self) -> str:
        cl = f", {self.n_clusters} clusters" if self.n_clusters is not None else ""
        return (f"{self.estimate:+.4f} "
                f"[{self.lo:+.4f}, {self.hi:+.4f}] ({self.method}, n={self.n}{cl})")


@dataclass(frozen=True)
class InteractionResult:
    """Delta(delay_high) - Delta(delay_low), per-unit then clustered."""

    contrast: Estimate           # clustered-bootstrap CI for the interaction
    delta_low: Estimate          # clustered-bootstrap CI at delay_low
    delta_high: Estimate         # clustered-bootstrap CI at delay_high
    p_sign_flip: float           # cluster sign-flip permutation p (two-sided)
    p_sign_flip_method: str      # "exact" or "monte_carlo(B=...)"
    delay_low: float
    delay_high: float
    n_units: int
    n_clusters: int
    unit_contrasts: tuple = field(default=(), repr=False)  # per-unit g values
    contrast_cluster_t: Optional[Estimate] = None  # cluster-mean t sensitivity

    def as_dict(self) -> dict:
        return {
            "delay_low": self.delay_low, "delay_high": self.delay_high,
            "interaction": self.contrast.as_dict(),
            "interaction_cluster_mean_t": (self.contrast_cluster_t.as_dict()
                                           if self.contrast_cluster_t else None),
            "delta_low": self.delta_low.as_dict(),
            "delta_high": self.delta_high.as_dict(),
            "p_sign_flip": self.p_sign_flip,
            "p_sign_flip_method": self.p_sign_flip_method,
            "n_units": self.n_units, "n_clusters": self.n_clusters,
        }

    def __str__(self) -> str:
        return (f"Delta(d={self.delay_high:g}) - Delta(d={self.delay_low:g}) = "
                f"{self.contrast}, sign-flip p={self.p_sign_flip:.4g} "
                f"({self.p_sign_flip_method}); "
                f"Delta(d={self.delay_low:g}) {self.delta_low}; "
                f"Delta(d={self.delay_high:g}) {self.delta_high}")


# --------------------------------------------------------------------------
# Loading / filtering pair-level rows
# --------------------------------------------------------------------------

def load_pair_csv(path: Union[str, Path], *, check_diff: bool = True) -> list[dict]:
    """Load a pair-level CSV in the canonical schema (see module docstring).

    Returns a list of dicts with seed/init/role/arm as strings (seed kept
    verbatim so clustering keys match the file), delay/mc_async/mc_sync/diff
    as floats.  Raises ValueError on a missing column, a non-numeric value,
    or (if check_diff) a diff inconsistent with mc_async - mc_sync.
    """
    path = Path(path)
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in PAIR_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing required column(s) {missing}; "
                             f"schema is {','.join(PAIR_COLUMNS)}")
        rows = []
        for i, raw in enumerate(reader, start=2):
            try:
                row = {
                    "seed": raw["seed"].strip(),
                    "init": raw["init"].strip(),
                    "role": raw["role"].strip(),
                    "delay": float(raw["delay"]),
                    "arm": raw["arm"].strip(),
                    "mc_async": float(raw["mc_async"]),
                    "mc_sync": float(raw["mc_sync"]),
                    "diff": float(raw["diff"]),
                }
            except (TypeError, ValueError) as e:
                raise ValueError(f"{path}:{i}: unparseable row {raw!r}") from e
            if check_diff and abs(row["diff"] - (row["mc_async"] - row["mc_sync"])) > 1e-6:
                raise ValueError(
                    f"{path}:{i}: diff={row['diff']} != mc_async-mc_sync="
                    f"{row['mc_async'] - row['mc_sync']}")
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no data rows")
    return rows


def filter_rows(rows: Sequence[Mapping], *, arm: Optional[str] = None,
                delay: Optional[float] = None) -> list[dict]:
    """Rows matching arm and/or delay (exact match; delay compared as float)."""
    out = [dict(r) for r in rows
           if (arm is None or r["arm"] == arm)
           and (delay is None or float(r["delay"]) == float(delay))]
    if not out:
        raise ValueError(f"no rows match arm={arm!r} delay={delay!r}")
    return out


# --------------------------------------------------------------------------
# Basic intervals on a sequence of diffs
# --------------------------------------------------------------------------

def _check_diffs(diffs: Sequence[float]) -> list[float]:
    vals = [float(x) for x in diffs]
    if len(vals) < 2:
        raise ValueError("need at least 2 diffs")
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("diffs contain non-finite values")
    return vals


def _quantile(sorted_vals: Sequence[float], q: float) -> float:
    """Linear-interpolation quantile of an already-sorted sequence."""
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (pos - lo) * (sorted_vals[hi] - sorted_vals[lo])


def mean_ci_normal(diffs: Sequence[float], *, alpha: float = 0.05) -> Estimate:
    """Paired mean diff with a normal-approximation CI (i.i.d. assumption).

    Kept for comparability with the archived copy-pasted z-intervals; it does
    not account for seed clustering.  Prefer clustered_bootstrap_ci.
    """
    vals = _check_diffs(diffs)
    n = len(vals)
    mean = statistics.fmean(vals)
    sd = statistics.stdev(vals)
    se = sd / math.sqrt(n)
    z = statistics.NormalDist().inv_cdf(1.0 - alpha / 2.0)
    return Estimate(mean, mean - z * se, mean + z * se,
                    method="normal (iid)", n=n, alpha=alpha, se=se)


def bootstrap_ci(diffs: Sequence[float], *, n_boot: int = 10000,
                 seed: int = DEFAULT_BOOT_SEED, alpha: float = 0.05) -> Estimate:
    """Percentile bootstrap CI for the mean, resampling diffs i.i.d.

    Seeded via `seed` (a dedicated random.Random, never the global RNG), so
    the same inputs + seed give bit-identical output.  This is the i.i.d.
    bootstrap: correct only if diffs are independent.  Under seed clustering
    use clustered_bootstrap_ci instead.
    """
    vals = _check_diffs(diffs)
    n = len(vals)
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(vals, k=n)) for _ in range(n_boot))
    return Estimate(statistics.fmean(vals),
                    _quantile(means, alpha / 2.0),
                    _quantile(means, 1.0 - alpha / 2.0),
                    method=f"percentile bootstrap (iid, B={n_boot}, seed={seed})",
                    n=n, alpha=alpha, se=statistics.pstdev(means))


def _cluster_groups(rows: Sequence[Mapping], value: str,
                    cluster: str) -> dict[Hashable, list[float]]:
    groups: dict[Hashable, list[float]] = {}
    for r in rows:
        groups.setdefault(r[cluster], []).append(float(r[value]))
    if len(groups) < 2:
        raise ValueError(f"need at least 2 clusters on {cluster!r}, got {len(groups)}")
    return groups


def clustered_bootstrap_ci(rows: Sequence[Mapping], *, value: str = "diff",
                           cluster: str = "seed", n_boot: int = 10000,
                           seed: int = DEFAULT_BOOT_SEED,
                           alpha: float = 0.05) -> Estimate:
    """Percentile bootstrap CI for the mean of `value`, clustered by `cluster`.

    Resamples cluster ids (default: seeds) with replacement and keeps *all*
    rows of each drawn cluster, duplicates included.  The statistic is the
    row-weighted mean over the resampled rows, i.e. the same estimand as the
    plain mean of `value`; with balanced clusters this equals the mean of
    cluster means.  Seeded and reproducible (see bootstrap_ci).
    """
    if not rows:
        raise ValueError("no rows")
    groups = _cluster_groups(rows, value, cluster)
    keys = list(groups)
    # Precompute per-cluster (sum, count) so a replicate is O(n_clusters).
    sums = {k: math.fsum(groups[k]) for k in keys}
    counts = {k: len(groups[k]) for k in keys}
    estimate = math.fsum(sums.values()) / sum(counts.values())
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        drawn = rng.choices(keys, k=len(keys))
        means.append(math.fsum(sums[k] for k in drawn)
                      / sum(counts[k] for k in drawn))
    means.sort()
    return Estimate(estimate,
                    _quantile(means, alpha / 2.0),
                    _quantile(means, 1.0 - alpha / 2.0),
                    method=(f"percentile bootstrap clustered by {cluster} "
                            f"(B={n_boot}, seed={seed})"),
                    n=sum(counts.values()), n_clusters=len(keys),
                    alpha=alpha, se=statistics.pstdev(means))


def _betainc_reg(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b), continued-fraction evaluation."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log1p(-x))
    def contfrac(aa: float, bb: float, xx: float) -> float:
        qab, qap, qam = aa + bb, aa + 1.0, aa - 1.0
        c, d = 1.0, 1.0 - qab * xx / qap
        if abs(d) < 1e-300:
            d = 1e-300
        d = 1.0 / d
        h = d
        for m in range(1, 201):
            m2 = 2 * m
            for num in (m * (bb - m) * xx / ((qam + m2) * (aa + m2)),
                        -(aa + m) * (qab + m) * xx / ((aa + m2) * (qap + m2))):
                d = 1.0 + num * d
                if abs(d) < 1e-300:
                    d = 1e-300
                c = 1.0 + num / c
                if abs(c) < 1e-300:
                    c = 1e-300
                d = 1.0 / d
                h *= d * c
            if abs(d * c - 1.0) < 3e-12:
                break
        return h
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * contfrac(a, b, x) / a
    return 1.0 - bt * contfrac(b, a, 1.0 - x) / b


def _t_ppf(p: float, df: float) -> float:
    """Student-t quantile by bisection on the CDF (via incomplete beta)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must lie in (0, 1)")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -_t_ppf(1.0 - p, df)
    def cdf(t: float) -> float:
        x = df / (df + t * t)
        return 1.0 - 0.5 * _betainc_reg(df / 2.0, 0.5, x)
    lo, hi = 0.0, 1.0
    while cdf(hi) < p:
        hi *= 2.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def cluster_robust_mean_ci(rows: Sequence[Mapping], *, value: str = "diff",
                           cluster: str = "seed",
                           alpha: float = 0.05) -> Estimate:
    """Cluster-robust t interval from cluster means (sensitivity check).

    Averages `value` within each cluster, then mean +/- t_{k-1} * sd/sqrt(k)
    over the k cluster means.  With balanced clusters the point estimate
    equals the row-weighted mean; with unbalanced clusters it is the
    equal-cluster-weight mean, a slightly different estimand -- the archived
    design is balanced, so the two coincide there.  Transparent and often
    a little wider than the percentile cluster bootstrap when cluster means
    are skewed; report both for headline cells.
    """
    if not rows:
        raise ValueError("no rows")
    groups = _cluster_groups(rows, value, cluster)
    means = [statistics.fmean(v) for v in groups.values()]
    k = len(means)
    estimate = statistics.fmean(means)
    se = statistics.stdev(means) / math.sqrt(k)
    t = _t_ppf(1.0 - alpha / 2.0, k - 1)
    return Estimate(estimate, estimate - t * se, estimate + t * se,
                    method=f"cluster-mean t (df={k - 1}) clustered by {cluster}",
                    n=sum(len(v) for v in groups.values()), n_clusters=k,
                    alpha=alpha, se=se)


# --------------------------------------------------------------------------
# Permutation / rank tests
# --------------------------------------------------------------------------

def sign_flip_p(diffs: Sequence[float], *,
                clusters: Optional[Sequence[Hashable]] = None,
                n_perm: int = 20000, seed: int = DEFAULT_BOOT_SEED,
                exact_limit: int = 1 << 20) -> tuple[float, str]:
    """Two-sided sign-flip permutation p-value for mean(diffs) = 0.

    If `clusters` is given (one label per diff), signs are flipped jointly
    within each cluster -- the right null randomisation when diffs sharing a
    seed are correlated.  Without clusters each diff flips independently.
    Exact enumeration over all 2**k sign assignments when that is
    <= exact_limit, else seeded Monte Carlo with p = (1+extreme)/(B+1).
    Tests symmetry about 0, not merely mean 0 (see module docstring).
    Returns (p, method_description).
    """
    vals = [float(x) for x in diffs]
    if not vals:
        raise ValueError("no diffs")
    if clusters is None:
        units = [[v] for v in vals]          # each diff its own flip unit
    else:
        if len(clusters) != len(vals):
            raise ValueError("clusters must have one label per diff")
        grouped: dict[Hashable, list[float]] = {}
        for c, v in zip(clusters, vals):
            grouped.setdefault(c, []).append(v)
        units = list(grouped.values())
    unit_sums = [math.fsum(u) for u in units]
    total_n = len(vals)
    observed = abs(math.fsum(vals) / total_n)
    k = len(unit_sums)
    if (1 << k) <= exact_limit:
        extreme = 0
        for signs in itertools.product((1.0, -1.0), repeat=k):
            stat = abs(math.fsum(s * u for s, u in zip(signs, unit_sums)) / total_n)
            if stat >= observed - 1e-12:
                extreme += 1
        return extreme / (1 << k), f"exact sign-flip over {k} flip units"
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_perm):
        stat = abs(math.fsum(u if rng.random() < 0.5 else -u
                             for u in unit_sums) / total_n)
        if stat >= observed - 1e-12:
            extreme += 1
    return (1 + extreme) / (n_perm + 1), \
        f"Monte Carlo sign-flip over {k} flip units (B={n_perm}, seed={seed})"


def wilcoxon_signed_rank(diffs: Sequence[float]) -> dict:
    """Wilcoxon signed-rank test (two-sided), zeros dropped ('wilcox' style).

    Exact p via subset-sum DP over doubled (tie-averaged) ranks for
    n_nonzero <= 60; otherwise normal approximation with tie and continuity
    corrections.  Note: like the i.i.d. bootstrap, this treats diffs as
    independent -- under seed clustering it is a secondary/sensitivity check,
    not the headline test.  Returns dict(statistic=W+, p, n_nonzero, method).
    """
    vals = [float(x) for x in diffs if float(x) != 0.0]
    n = len(vals)
    if n == 0:
        return {"statistic": 0.0, "p": 1.0, "n_nonzero": 0,
                "method": "all diffs zero"}
    order = sorted(range(n), key=lambda i: abs(vals[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:  # average ranks within tie groups of |diff|
        j = i
        while j + 1 < n and abs(vals[order[j + 1]]) == abs(vals[order[i]]):
            j += 1
        avg = (i + 1 + j + 1) / 2.0
        for t in range(i, j + 1):
            ranks[order[t]] = avg
        i = j + 1
    w_plus = math.fsum(r for r, v in zip(ranks, vals) if v > 0)
    total = math.fsum(ranks)
    if n <= 60:
        doubled = [int(round(2 * r)) for r in ranks]
        counts = {0: 1}
        for d in doubled:
            for s, c in list(counts.items())[::-1]:
                counts[s + d] = counts.get(s + d, 0) + c
        w2 = int(round(2 * w_plus))
        centre = sum(doubled) / 2.0
        extreme = sum(c for s, c in counts.items()
                      if abs(s - centre) >= abs(w2 - centre) - 1e-9)
        p = extreme / (2 ** n)
        method = "exact (subset-sum DP)"
    else:
        mean_w = total / 2.0
        # Var(W+) under H0 with tie-averaged ranks: sum(r_i^2)/4.
        var_w = math.fsum(r * r for r in ranks) / 4.0
        z = (abs(w_plus - mean_w) - 0.5) / math.sqrt(var_w)
        p = math.erfc(max(z, 0.0) / math.sqrt(2.0))
        method = "normal approx. (tie + continuity corrected)"
    return {"statistic": w_plus, "p": min(p, 1.0), "n_nonzero": n, "method": method}


# --------------------------------------------------------------------------
# Holm correction over a declared family
# --------------------------------------------------------------------------

def holm_adjust(pvalues: Union[Sequence[float], Mapping[str, float]],
                *, alpha: float = 0.05):
    """Holm step-down adjusted p-values over one declared family.

    Accepts a sequence (returns a list in the original order) or a mapping
    name -> p (returns a dict name -> {"p_raw", "p_holm", "reject"}).
    The family is whatever you pass in: declare it in advance and pass *all*
    of it, not the subset that looked significant.
    """
    if isinstance(pvalues, Mapping):
        names = list(pvalues)
        raw = [float(pvalues[k]) for k in names]
        adj = holm_adjust(raw, alpha=alpha)
        return {k: {"p_raw": r, "p_holm": a, "reject": a < alpha}
                for k, r, a in zip(names, raw, adj)}
    raw = [float(p) for p in pvalues]
    if any(not (0.0 <= p <= 1.0) for p in raw):
        raise ValueError("p-values must lie in [0, 1]")
    m = len(raw)
    order = sorted(range(m), key=lambda i: raw[i])
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):        # rank 0 = smallest p
        running_max = max(running_max, (m - rank) * raw[idx])
        adj[idx] = min(running_max, 1.0)
    return adj


# --------------------------------------------------------------------------
# Summaries and the interaction test
# --------------------------------------------------------------------------

def paired_summary(rows: Sequence[Mapping], *, n_boot: int = 10000,
                   seed: int = DEFAULT_BOOT_SEED, alpha: float = 0.05) -> dict:
    """Full summary of one cell (one arm x delay slice of pair-level rows).

    Reports the mean diff with normal (iid), iid-bootstrap and
    seed-clustered-bootstrap CIs side by side, plus Wilcoxon and cluster
    sign-flip p-values, so the cost of the iid assumption is visible.
    Rows must already be filtered to a single arm/delay cell.
    """
    diffs = [float(r["diff"]) for r in rows]
    clusters = [r["seed"] for r in rows]
    p_flip, flip_method = sign_flip_p(diffs, clusters=clusters, seed=seed)
    return {
        "n_pairs": len(diffs),
        "n_seeds": len(set(clusters)),
        "mean_diff": statistics.fmean(diffs),
        "median_diff": statistics.median(diffs),
        "sd_diff": statistics.stdev(diffs) if len(diffs) > 1 else 0.0,
        "normal_iid": mean_ci_normal(diffs, alpha=alpha).as_dict(),
        "bootstrap_iid": bootstrap_ci(diffs, n_boot=n_boot, seed=seed,
                                      alpha=alpha).as_dict(),
        "bootstrap_clustered_by_seed": clustered_bootstrap_ci(
            rows, n_boot=n_boot, seed=seed, alpha=alpha).as_dict(),
        "cluster_mean_t_by_seed": cluster_robust_mean_ci(rows, alpha=alpha).as_dict(),
        "wilcoxon": wilcoxon_signed_rank(diffs),
        "sign_flip_clustered": {"p": p_flip, "method": flip_method},
    }


def interaction_test(rows: Sequence[Mapping], *, delay_low: float = 0,
                     delay_high: float = 2, arm: Optional[str] = None,
                     unit_keys: Sequence[str] = ("seed", "init", "role"),
                     cluster_key: str = "seed",
                     n_boot: int = 10000, n_perm: int = 20000,
                     seed: int = DEFAULT_BOOT_SEED,
                     alpha: float = 0.05) -> InteractionResult:
    """Test Delta(delay_high) - Delta(delay_low) -- the sign-flip interaction.

    Forms g = diff(delay_high) - diff(delay_low) for every unit identified by
    `unit_keys` (default seed x init x role) that has exactly one row at each
    delay, then: seed-clustered percentile bootstrap CI for mean(g), and a
    cluster sign-flip permutation p-value (signs flipped jointly per seed).
    Also returns the clustered CI for each delay's Delta on the same units.

    Raises ValueError if a unit has duplicate rows at a delay (filter `arm`
    first) or if no unit has both delays.  Units missing one delay are
    dropped and counted in the error message only if none remain; check
    n_units against expectation.
    """
    sel = [r for r in rows
           if (arm is None or r["arm"] == arm)
           and float(r["delay"]) in (float(delay_low), float(delay_high))]
    by_unit: dict[tuple, dict[float, Mapping]] = {}
    for r in sel:
        unit = tuple(r[k] for k in unit_keys)
        d = float(r["delay"])
        slot = by_unit.setdefault(unit, {})
        if d in slot:
            raise ValueError(
                f"duplicate row for unit {unit} at delay {d:g} "
                f"(arms {slot[d]['arm']!r} and {r['arm']!r}); pass arm= to filter")
        slot[d] = r
    units = {u: s for u, s in by_unit.items()
             if float(delay_low) in s and float(delay_high) in s}
    if not units:
        raise ValueError(f"no unit has both delay {delay_low:g} and {delay_high:g}")
    g_rows, low_rows, high_rows = [], [], []
    for unit, slot in sorted(units.items(), key=lambda kv: tuple(map(str, kv[0]))):
        lo, hi = slot[float(delay_low)], slot[float(delay_high)]
        base = {k: lo[k] for k in unit_keys}
        g_rows.append({**base, "diff": float(hi["diff"]) - float(lo["diff"])})
        low_rows.append({**base, "diff": float(lo["diff"])})
        high_rows.append({**base, "diff": float(hi["diff"])})
    contrast = clustered_bootstrap_ci(g_rows, cluster=cluster_key,
                                      n_boot=n_boot, seed=seed, alpha=alpha)
    p_flip, flip_method = sign_flip_p(
        [r["diff"] for r in g_rows],
        clusters=[r[cluster_key] for r in g_rows],
        n_perm=n_perm, seed=seed)
    return InteractionResult(
        contrast=contrast,
        delta_low=clustered_bootstrap_ci(low_rows, cluster=cluster_key,
                                         n_boot=n_boot, seed=seed, alpha=alpha),
        delta_high=clustered_bootstrap_ci(high_rows, cluster=cluster_key,
                                          n_boot=n_boot, seed=seed, alpha=alpha),
        p_sign_flip=p_flip, p_sign_flip_method=flip_method,
        delay_low=float(delay_low), delay_high=float(delay_high),
        n_units=len(g_rows),
        n_clusters=len({r[cluster_key] for r in g_rows}),
        unit_contrasts=tuple(r["diff"] for r in g_rows),
        contrast_cluster_t=cluster_robust_mean_ci(g_rows, cluster=cluster_key,
                                                  alpha=alpha),
    )


# --------------------------------------------------------------------------
# Self-tests (synthetic data with known ground truth)
# --------------------------------------------------------------------------

def _synthetic_rows(rng: random.Random, *, n_seeds: int, delta_by_delay: dict,
                    seed_sd: float, noise_sd: float, arm: str = "synthetic"):
    rows = []
    for s in range(n_seeds):
        seed_effect = rng.gauss(0.0, seed_sd)
        for init in ("I1", "I2", "I3", "I4"):
            for role in ("A", "B"):
                for delay, delta in delta_by_delay.items():
                    diff = delta + seed_effect + rng.gauss(0.0, noise_sd)
                    rows.append({"seed": str(s), "init": init, "role": role,
                                 "delay": float(delay), "arm": arm,
                                 "mc_async": 0.5 + diff / 2, "mc_sync": 0.5 - diff / 2,
                                 "diff": diff})
    return rows


def run_self_tests() -> list[str]:
    """Deterministic self-tests; returns a list of passed test names."""
    passed = []
    rng = random.Random(42)

    # 1. Known constant effect: every method recovers it.
    diffs = [0.05] * 50
    est = mean_ci_normal(diffs)
    assert abs(est.estimate - 0.05) < 1e-12 and est.width < 1e-12
    passed.append("constant effect recovered (normal CI)")

    # 2. Known mean with noise: normal CI covers truth, excludes 0.
    diffs = [0.05 + rng.gauss(0, 0.02) for _ in range(400)]
    est = mean_ci_normal(diffs)
    assert est.lo < 0.05 < est.hi and est.excludes_zero, est
    passed.append("known mean covered, 0 excluded (normal CI)")

    # 3. Bootstrap is seeded/reproducible and sane.
    b1 = bootstrap_ci(diffs, n_boot=2000, seed=7)
    b2 = bootstrap_ci(diffs, n_boot=2000, seed=7)
    assert (b1.lo, b1.hi) == (b2.lo, b2.hi) and b1.lo < 0.05 < b1.hi
    passed.append("iid bootstrap reproducible under fixed seed")

    # 4. Strong within-seed correlation => clustered CI much wider than iid.
    rows = _synthetic_rows(random.Random(1), n_seeds=25,
                           delta_by_delay={0: 0.0}, seed_sd=0.20, noise_sd=0.01)
    iid = bootstrap_ci([r["diff"] for r in rows], n_boot=4000, seed=3)
    clu = clustered_bootstrap_ci(rows, n_boot=4000, seed=3)
    assert clu.width > 2.0 * iid.width, (iid, clu)
    assert clu.n == 200 and clu.n_clusters == 25
    passed.append("clustered CI >> iid CI under strong seed correlation")

    # 5. No seed effect => clustered and iid widths comparable.
    rows = _synthetic_rows(random.Random(2), n_seeds=25,
                           delta_by_delay={0: 0.03}, seed_sd=0.0, noise_sd=0.05)
    iid = bootstrap_ci([r["diff"] for r in rows], n_boot=4000, seed=3)
    clu = clustered_bootstrap_ci(rows, n_boot=4000, seed=3)
    assert 0.6 < clu.width / iid.width < 1.7, (iid, clu)
    passed.append("clustered ~= iid CI with no seed correlation")

    # 6. Interaction with known ground truth: Delta(0)=+0.02, Delta(2)=-0.04
    #    => interaction -0.06, CI excludes 0, sign-flip p tiny.
    rows = _synthetic_rows(random.Random(4), n_seeds=40,
                           delta_by_delay={0: 0.02, 2: -0.04},
                           seed_sd=0.01, noise_sd=0.03)
    res = interaction_test(rows, n_boot=4000, seed=5)
    assert abs(res.contrast.estimate - (-0.06)) < 0.02, res
    assert res.contrast.excludes_zero and res.p_sign_flip < 0.01, res
    assert res.n_units == 40 * 8 and res.n_clusters == 40
    passed.append("interaction recovers known -0.06 sign flip")

    # 7. Null interaction: same delta at both delays => CI covers 0, p large.
    rows = _synthetic_rows(random.Random(6), n_seeds=40,
                           delta_by_delay={0: 0.02, 2: 0.02},
                           seed_sd=0.01, noise_sd=0.03)
    res = interaction_test(rows, n_boot=4000, seed=5)
    assert not res.contrast.excludes_zero and res.p_sign_flip > 0.05, res
    passed.append("null interaction not rejected")

    # 8. Holm: hand-checked example + monotonicity + dict form.
    adj = holm_adjust([0.01, 0.04, 0.03, 0.005])
    assert adj == [0.03, 0.06, 0.06, 0.02], adj
    named = holm_adjust({"a": 0.001, "b": 0.5})
    assert named["a"]["reject"] and not named["b"]["reject"]
    assert holm_adjust([0.9, 0.95]) == [1.0, 1.0]
    passed.append("Holm adjustment matches hand calculation")

    # 9. Wilcoxon: all-positive diffs => p = 2/2^n; symmetric => p = 1.
    w = wilcoxon_signed_rank([0.1, 0.2, 0.3, 0.4, 0.5])
    assert abs(w["p"] - 2 / 32) < 1e-12 and w["n_nonzero"] == 5, w
    w = wilcoxon_signed_rank([0.1, -0.1, 0.2, -0.2])
    assert w["p"] == 1.0, w
    passed.append("Wilcoxon exact p on known cases")

    # 10. Sign-flip: exact enumeration, clustered flips.
    p, _ = sign_flip_p([1.0] * 10)
    assert abs(p - 2 / 1024) < 1e-12, p
    # 4 clusters of 2 identical values: only 2^4 assignments, p = 2/16.
    p, method = sign_flip_p([1.0] * 8, clusters=[0, 0, 1, 1, 2, 2, 3, 3])
    assert abs(p - 2 / 16) < 1e-12 and "4 flip units" in method, (p, method)
    passed.append("sign-flip exact p, iid and clustered")

    # 11. Loader validation: inconsistent diff is rejected.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "bad.csv"
        bad.write_text("seed,init,role,delay,arm,mc_async,mc_sync,diff\n"
                       "0,TFT_TFT,A,0,base,0.9,0.5,0.1\n")
        try:
            load_pair_csv(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("inconsistent diff not rejected")
        good = Path(td) / "good.csv"
        good.write_text("seed,init,role,delay,arm,mc_async,mc_sync,diff,extra\n"
                        "0,TFT_TFT,A,0,base,0.9,0.5,0.4,x\n"
                        "0,TFT_TFT,A,2,base,0.4,0.5,-0.1,x\n"
                        "1,TFT_TFT,A,0,base,0.8,0.5,0.3,x\n"
                        "1,TFT_TFT,A,2,base,0.45,0.5,-0.05,x\n")
        loaded = load_pair_csv(good)
        assert len(loaded) == 4 and loaded[0]["diff"] == 0.4
    passed.append("pair CSV loader validates schema and diff")

    # 12. t quantiles against table values; cluster-mean t on balanced data
    #     has the row-mean as point estimate.
    assert abs(_t_ppf(0.975, 24) - 2.0639) < 1e-3
    assert abs(_t_ppf(0.975, 10) - 2.2281) < 1e-3
    assert abs(_t_ppf(0.975, 1) - 12.7062) < 1e-3
    rows = _synthetic_rows(random.Random(8), n_seeds=25,
                           delta_by_delay={0: 0.04}, seed_sd=0.05, noise_sd=0.02)
    est = cluster_robust_mean_ci(rows)
    assert abs(est.estimate - statistics.fmean(r["diff"] for r in rows)) < 1e-12
    assert est.n_clusters == 25 and est.lo < 0.04 < est.hi, est
    passed.append("cluster-mean t interval (t quantiles vs table)")

    return passed


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?", help="pair-level CSV to summarise")
    ap.add_argument("--arm", default=None, help="restrict to this arm")
    ap.add_argument("--delays", default="0,2",
                    help="comma-separated delays for per-cell summaries and "
                         "the interaction (first vs last); default 0,2")
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=DEFAULT_BOOT_SEED,
                    help="bootstrap/permutation seed (vary per cell in sweeps)")
    ap.add_argument("--self-test", action="store_true", help="run self-tests")
    args = ap.parse_args()

    if args.self_test:
        for name in run_self_tests():
            print(f"PASS  {name}")
        print("all self-tests passed")
    elif args.csv:
        rows = load_pair_csv(args.csv)
        if args.arm is not None:
            rows = filter_rows(rows, arm=args.arm)
        delays = [float(x) for x in args.delays.split(",")]
        out = {"file": args.csv, "arm": args.arm, "cells": {}}
        for d in delays:
            cell = filter_rows(rows, delay=d)
            out["cells"][f"delay={d:g}"] = paired_summary(
                cell, n_boot=args.n_boot, seed=args.seed)
        if len(delays) >= 2:
            out["interaction"] = interaction_test(
                rows, delay_low=delays[0], delay_high=delays[-1],
                n_boot=args.n_boot, seed=args.seed).as_dict()
        print(json.dumps(out, indent=2))
    else:
        ap.error("give a pair-level CSV or --self-test")
