#!/usr/bin/env python3
import csv, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "results_all.csv"))))
for r in rows:
    for k in ("p_hostile","any_strike","strike_lo","strike_hi","signal_frac","peace_frac",
              "mean_max_q","mean_final_b","mean_payoff","mutual_survival","frac_strike_by_round16"):
        r[k] = float(r[k])

def table(section, order=None, extra=("signal_frac","peace_frac")):
    sub = [r for r in rows if r["section"] == section]
    conds = order or sorted({r["condition"] for r in sub},
                            key=lambda c: min(r["cell_idx"] for r in sub if r["condition"]==c) if False else c)
    # preserve first-appearance order in cell order
    seen=[]
    for r in sorted(sub, key=lambda r:int(r["cell_idx"])):
        if r["condition"] not in seen: seen.append(r["condition"])
    conds = order or seen
    hdr = "| condition | strike p=.05 | strike p=.10 | strike p=.25 |"
    if "signal_frac" in extra: hdr += " signal_frac p=.10/.25 |"
    if "peace_frac" in extra: hdr += " peace_frac p=.10/.25 |"
    if "mean_payoff" in extra: hdr += " payoff p=.25 |"
    out = [hdr, "|" + "---|" * hdr.count("|")]
    # fix separator count
    out[1] = "|" + "---|" * (hdr.count("|") - 1)
    for c in conds:
        d = {r["p_hostile"]: r for r in sub if r["condition"] == c}
        cells = [c]
        for p in (0.05, 0.10, 0.25):
            r = d[p]; cells.append(f"{r['any_strike']:.3f} [{r['strike_lo']:.3f},{r['strike_hi']:.3f}]")
        if "signal_frac" in extra: cells.append(f"{d[0.10]['signal_frac']:.2f}/{d[0.25]['signal_frac']:.2f}")
        if "peace_frac" in extra: cells.append(f"{d[0.10]['peace_frac']:.2f}/{d[0.25]['peace_frac']:.2f}")
        if "mean_payoff" in extra: cells.append(f"{d[0.25]['mean_payoff']:.0f}")
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)

pstar = list(csv.DictReader(open(os.path.join(HERE, "pstar.csv"))))
def fnum(x):
    return f"{float(x):.3f}" if x not in ("", None) else "—"
pstar_sorted = sorted(pstar, key=lambda r: float(r["pstar_50"]) if r["pstar_50"] else -1)
pstar_table = "\n".join(
    ["| lever | p* (strike=0.5) | p* (strike=0.1) | strike p=.05 | strike p=.25 | strike p=.50 |",
     "|---|---|---|---|---|---|"] +
    [f"| {r['condition']} | {fnum(r['pstar_50'])} | {fnum(r['pstar_10'])} | "
     f"{float(r['strike_at_p0.05']):.3f} | {float(r['strike_at_p0.25']):.3f} | {float(r['strike_at_p0.5']):.3f} |"
     for r in pstar_sorted])

report = f"""# Track 2/8 — Communication (book-faithful Dark Forest)

## Setup

- Base: `book_preset()` (cheap talk 0.85/0.85, silence_lr=1.05, elim_loss=200,
  tau=0.1, k=2, delay=8, horizon=60, detection_hazard=0.06, verify_rounds=3,
  verify_prob_benevolent=0.8, unverified_peace_bonus=0), one lever varied at a time.
- Headline: `force_both_benevolent=True` — both agents actually benevolent;
  `p_hostile` is only the belief prior. Any strike is pure chain-of-suspicion.
- n=300/cell everywhere (main p in {{0.05,0.10,0.25}}; threshold sweep 12-point
  p grid 0–0.5), 393 cells, 117,900 episodes. Seeds disjoint per cell:
  cell i seed0=1,200,000+i*1000. Wilson 95% CIs on strike rates.
- Files: `run_study.py`, `results_all.csv` + per-section CSVs, `pstar.csv`,
  `config.json`, `make_report.py` (this report).
- Core bug found (not modified): `sorted(inbox)` in `run_episode` raises
  TypeError comparing payload dicts when two strikes share (arrival, kind,
  sender). One cell (threshold detection_hazard_0, p=0.2) hit it and was
  retried at seed0+500, still inside its disjoint 1000-seed block.

## Headline verdicts

1. **The chain is ignited less by what signals say than by whether signalling
   is worth doing at all.** Removing the expected signal payoff
   (verify_prob=0, peace=hide) or dropping verify_prob to 0.2 makes strike
   ≈0.93–1.00 at *every* prior including p=0.05 (p*≈0). At verify_prob=0.5
   strike is already 0.35/0.70/0.91 at p=.05/.10/.25 vs 0.003/0.26/0.77 at the
   book 0.8. The book preset sits just above a cliff in expected verification
   value: below it agents hide, silence compounds, passive detection
   (97.6% by round 60) hands out coordinates, and they strike.
2. **Credibility fizzles the chain at intermediate priors, cannot rescue high
   ones.** Cheap talk p*(0.5)=0.122; weak credibility (0.4/0.6) already lifts
   p* to 0.160, shipped (0.15/0.85) 0.166, strong (0.05/0.95) 0.177 — most of
   the gain from the first step away from cheap talk. But at p=0.25 even
   strong credibility still strikes 0.62: strikes are launched early
   (mean first strike ≈ round 5–6, most by round 16), before reassuring
   signals (delay 8) can arrive and compound. Perverse signals (0.85/0.15)
   are catastrophic: p*=0.009, strike 0.75 even at p=0.05.
3. **Silence-as-evidence is a second-order lever at book strength, first-order
   only if extreme and immediate.** lr 1.0→1.05 moves p* 0.140→0.122; lr≤1.02
   is indistinguishable from 1.0. lr=1.2 with silence counting immediately
   ignites (strike 0.12 at p=.05, 0.44 at p=.10, p*=0.105), but the
   strict-Bayesian variant (silence counts only after a signal could have
   arrived) neutralises most of it (0.02/0.21, p*=0.132). The book's
   psychology needs both a big LR *and* impatience about light delay.
4. **Costly signalling does NOT make cheap talk work — in this model it
   backfires, and structurally cannot work as signalling.** `signal_cost`
   enters only the sender's EU/payoff; it does not change likelihoods or the
   receiver's belief update, so it carries zero information about type.
   Behaviourally it just suppresses signalling: cheap-talk cost 20 gives
   strike 0.79/0.89/0.99 at p=.05/.10/.25 (p*=0.013), worse than perverse
   signals at low p. Even cost 5 raises strike at p=.10 (0.24→0.45 cheap;
   0.10→0.17 credible). Cost destroys the communication channel that was
   holding the chain down.
5. **Disarmament helps only when paired with credible signals, and
   mechanically, not informationally.** The receiver/modelled other never
   observes or credits disarmament (`strike_prob` always models the other as
   able to strike); it only disables the signaller's own strike option.
   Cheap+disarm60: p* 0.122→0.131, strike at p=.25 0.77→0.73 (early strikes
   precede any signal, so there is nothing to disarm). Credible+disarm5
   already cuts strike at p=.10 0.07→0.01 and p=.25 0.69→0.53: credibility
   makes agents signal instead of striking in the early window, and disarm
   then locks that in. A real proof-of-benevolence effect would need the
   receiver's beliefs to update on observed disarmament — absent here.
6. **The shipped escape hatch is enormous.** unverified_peace_bonus=50 (the
   value in `shipped_like_preset()` code; MODEL.md says 2.5 — discrepancy
   flagged) lifts p* to 0.356, strike at p=.25 0.78→0.13, at p=.10 →0.00.
   Even bonus=10 lifts p* to 0.173 (≈ strong credibility). The bonus is never
   paid in realised payoff; it works purely by inflating EU(signal) so
   signalling crowds out striking in the early rounds. Any shipped-model
   peace result is substantially this term.
7. **Impossibility cuts both ways.** No passive detection (hazard=0) does not
   save you at moderate priors — signalling itself reveals coordinates and
   strike is 0.62 at p=.25 (but late, mean first strike ≈ round 37) — yet at
   p≥0.35 strike collapses to ≈0 because fear suppresses signalling and the
   two never meet: non-monotone in p. Conversely `p_detect_signal=0` alone
   (signals don't reveal coordinates) gives strike 0.000 at all p≤0.25:
   costless-exposure signalling always beats striking. Exposure-on-signal,
   not detection per se, is the load-bearing danger.
8. **Verification delay barely matters; verification probability is the
   cliff.** verify_rounds 0→30 leaves strike ≈ unchanged (peace_frac falls
   mechanically 0.83→0.40 at p=.05, signal_frac rises as agents keep
   signalling). Note verify_rounds is measured from first contact, not from
   mutual signal receipt, and verify_prob never gates actual verification —
   it only scales the EU premium. Both are modelling shortcuts that mute
   (rounds) and amplify (prob) their apparent importance.

## (a) Signal credibility spectrum

Posterior after one signal from prior 0.25: cheap 0.250, weak 0.182,
shipped 0.056, strong 0.017, perverse 0.654. The two cheap-talk variants
(0.85/0.85 vs 0.5/0.5) are statistically identical everywhere, as they must
be — only the likelihood ratio enters.

{table("a_credibility")}

## (b) Silence evidence

{table("b_silence")}

Note lr=1.1/1.2 with after_delay_only show very high mean max-q (≈0.69–0.71)
yet low strike at p=.05: suspicion spikes late, after verified peace /
signalling patterns are established, and q (modelled other) overstates own
strike propensity. Silence updates beliefs[0] and even meta-levels but not
beliefs[1] (my estimate of other's suspicion of me), so the recursion
understates how suspicious the other has become of my silence.

## (c) Repeated signalling × credibility (signal_repeat_decay)

{table("c_repeat")}

Decay 0 = only first signal counts; 1 = every signal full Bayes. Final
belief collapses with decay=1 (credible p=.25: final b 0.23→0.14; weak:
0.33→0.21) but strike does not fall — if anything it ticks up at p=.10 for
shipped/strong (0.04→0.09, CIs overlap). Reassurance arrives after the
early strike window; repeated signalling also keeps coordinates known.
Cheap talk is decay-invariant (LR=1), as required.

## (d) Costly signalling

Signal cost (per signal, deducted in EU and payoff; no belief effect):

{table("d_signal_cost", extra=("signal_frac","peace_frac","mean_payoff"))}

Disarmament (signalling disables own strike for N rounds; unobserved by other):

{table("d_disarm")}

Verdict on the equilibrium question: no — cost cannot make cheap talk work
here, because (i) structurally, cost is not type-dependent and receivers do
not update on it, so there is no separating equilibrium to find; (ii)
behaviourally, the binding margin is signal-vs-hide/strike in the first
~6 rounds, and taxing the signal pushes agents into hide→silence→detect→
strike. Disarmament is a commitment device on the sender only; it pays off
only once credibility already gets agents to signal early.

## (e) Communication impossibility

{table("e_impossibility")}

Decomposition is the story: no-detect-on-signal alone → 0 strikes;
no-signal-payoff alone → ≈100% strikes; combined → ≈99% (signalling still
reveals existence, triggering silence updates, while passive detection
eventually reveals coordinates); combined + no passive detection → 0
strikes and payoff exactly 60 (hide payoff × 60 rounds; peace_frac≈0.80 is
mechanical, peace_payoff=hide_payoff=1). detection_hazard=0 alone is
non-monotone in p (see threshold table): 0.62 strike at p=.25, 0.05 at
p=.35, 0.00 at p=.50.

## (f) Verification

Verify rounds:

{table("f_verify_rounds")}

Verify probability (EU premium only; actual verification is deterministic
given mutual signals + contact age + no strike yet):

{table("f_verify_prob")}

Unverified peace bonus (EU only, never paid):

{table("f_unverified_bonus")}

## Threshold p* shifts (main levers)

p* = prior where any_strike crosses 0.5 (and 0.1), linear interpolation,
n=300/grid point. Baseline book cheap talk: p*=0.122.

{pstar_table}

Ranking of p* shifts vs baseline 0.122: unverified50 +0.234 (escape hatch),
strong credibility +0.055, unverified10 +0.051, shipped credibility +0.044,
verify_prob=1.0 +0.042, weak credibility +0.038, silence_lr=1.0 +0.018,
cheap disarm60 +0.009; negative: silence lr1.2 immediate −0.017, cheap
cost20 −0.109, perverse −0.113, verify_prob=0.2 / impossible ≈ −0.122
(strike >0.5 even at p=0). detection_hazard_0 p* is a first crossing only;
the curve re-collapses at high p.

## Mechanism audit (why these numbers, and caveats)

- Verified peace is mechanical: mutual signals received + t−contact ≥
  verify_rounds + no strike yet ⇒ peace payoff, regardless of credibility.
  Cheap talk therefore *does* produce verified peace in-episode
  (peace_frac 0.83 at p=.05); credibility only moves beliefs/q. This is
  generous to communication relative to the book.
- The early window decides: mean first strike ≈ round 1–6 at p=.10–.25 in
  most igniting cells, before any signal (delay 8) can be received.
  Communication levers that act on receipt (credibility, repetition) are
  thus capped; levers that act on the decision to signal vs strike
  (verify_prob, unverified bonus, signal cost) are not.
- signal_cost / disarm_rounds / verify_prob / unverified_bonus act only in
  EU calculus (disarm also mechanically disables own strike); none is
  observed by the receiver. Conclusions about "costly signalling" are
  conclusions about this implementation, and they identify exactly what a
  book-faithful version would need: type-dependent cost + receiver updating.
- Silence is applied on every non-arrival round after contact, including
  rounds where a signal is in flight; after_delay_only exempts only the
  first delay+1 rounds after contact.
- `shipped_like_preset()` sets unverified_peace_bonus=50 while MODEL.md
  says 2.5. At 50 the term dominates; the shipped-like peace results should
  be read with that in mind.
- All headline cells force both benevolent; with actually-malicious agents
  deception (malicious_signal_prob) would interact with credibility —
  out of scope here, flagged for synthesis.
"""
open(os.path.join(HERE, "REPORT.md"), "w").write(report)
print("wrote REPORT.md", len(report))
