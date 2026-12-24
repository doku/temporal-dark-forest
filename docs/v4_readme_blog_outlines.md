# v4 README + Blog Outlines (Track T8 scaffold, 2026-12-23)

Outlines only. **No final numbers**: every quantitative slot is
`[PHASE1: ...]` and must be filled from a `verified` row of
`v4_claim_source_table.md`, never from v2/v3 prose. Correction-first
ordering in both documents: a reader who stops after the first screen
must already know the sign flip is retracted.

---

## README v4 outline

1. **Title + one-line scope.** Scoped title (no "AI chooses", no
   "alignment" until an LLM pilot exists). One line: what was
   simulated (25-policy Bayesian agents, balanced-pie Stag Hunt,
   delayed feedback), link to v4 paper.
2. **Correction notice (top, before Key Finding).** 4–6 lines:
   v2/v3 sign flip / d=2 harm / d*=1 / burst ranking retracted;
   cause (wrong-context belief update under delay) in one sentence;
   link to paper §2 correction note and audit/settling reports.
   State that v2/v3 documents are retained, bannered historical.
3. **Key finding (corrected).** Thesis sentence (scoped): faster
   search helps at every delay tested when beliefs are conditioned
   on the right history; misattribution under delay is the documented
   risk. Then H1/H2/H3 numbers with conditions attached
   `[PHASE1: H1–H3]`. No spliced conditions; ρ stated wherever a
   ρ-specific number appears.
4. **Canonical conditions box.** Same box as paper §Methods,
   verbatim. Every other number flags its deviation inline.
5. **What pacing/disclosure do now.** `[PHASE1: S2/S3]` — or the
   explicit null: under corrected beliefs there may be nothing to
   mitigate; say so plainly if so. "Burst compute" name retired;
   commit pacing/cooldown with period + evaluation budget.
6. **Simulation-count accounting.** Per-experiment table, units
   named, no summed aggregate.
7. **Quick start.** Python version (one version, consistent with
   paper), install, tests `[PHASE1: count]`, one-command runner
   `[PHASE1: command + expected runtime]`, warning that reruns
   overwrite `runs/` outputs.
8. **Repository layout.** Scripts → run folders; docs (v4 paper,
   related work, claim table, changelog); historical docs labelled
   historical in the listing itself.
9. **How to verify a number.** Pointer to claim→source table +
   pair-level data + config.json convention. One worked example.
10. **Limitations (short form).** Agent class, one game family, no
    LLM run, planner mismatch labelled. Link to paper §Limitations.
11. **Licence + citation.** MIT code / CC-BY-4.0 paper & data,
    clause naming the v4 manuscript explicitly; CITATION.cff version
    bumped to match (define what the version number versions).

Explicitly removed from v3 README: sign-flip headline, d* line,
burst-wins line, "speed alone never causes conflict" absolute,
any number without game+baseline+ρ attached.

---

## Blog v4 outline (single current post; v1/v2 bannered historical)

Working title options (author's call; all scoped, correction-forward):
- "We were wrong about the sign flip: a belief-update bug, and what
  survives it"
- "The Temporal Dark Forest was a misattribution bug"

1. **Correction lede (first 3 paragraphs).** What we claimed
   (faster thinking + short lag → cooperation crash), that it is
   retracted, and why in one plain sentence: our agents judged the
   opponent's delayed moves as responses to things the opponent
   hadn't seen yet. Link paper §2. No burying this below a hook.
2. **The analogy, labelled.** Dark Forest / chain of suspicion as
   motivation; fiction, not evidence; classical baseline in one
   paragraph + one chart, exact condition stated, "constructed
   payoffs" caveat in the caption. (Fixes v1's 91%→0.2% conflation
   by construction: never compare across ablations as if across
   delay.)
3. **The setup in plain language.** 25-policy Bayesian agents
   explained without anthropomorphism ("searches a small menu of
   strategies more often", not "thinks harder / gets twitchy").
   Canonical conditions in a sidebar; ρ, d defined with the timeline.
4. **What the bug did.** Legacy vs fixed beliefs, mechanism
   (sync cooperation collapse under legacy beliefs), chart
   `[PHASE1: legacy-vs-fixed figure from pair-level data]`.
   Numbers only from verified claim rows.
5. **What survives.** d=0 benefit; corrected d>0 results
   `[PHASE1: H1–H3 in rounded form, conditions attached]`;
   equal-compute answer `[PHASE1: S1]` (intensity vs asymmetry).
6. **Pacing, honestly.** Commit pacing/cooldown story: what
   "burst compute" actually was, and whether pacing still helps
   under corrected beliefs `[PHASE1: S2]` — including if the answer
   is "no longer needed here". Disclosure `[PHASE1: S3]`.
7. **Boundary map, one table.** Only rerun arms; "not rerun yet"
   listed explicitly rather than silently dropped.
8. **What this does not prove.** Agent-class limits, one game, no
   LLM agents, analogy limits. At least as prominent as v1 §6;
   do not repeat v2 blog's "dark forest clears right up" advice to
   deployed systems.
9. **How we caught it / how to check us.** Audit + settling checks,
   claim→source table, pair-level data, one-command rerun.
   Invite replication; state runtime.
10. **What's next.** Delay-aware planner, rerun queue remainder,
    LLM pilot as a question, not a promised result.

Production checklist: every chart generated from archived data and
committed with the post (v2 blog shipped broken image links); alt
text with conditions; rounded numbers traceable to claim rows;
HTML and MD generated from one source so they cannot drift.
