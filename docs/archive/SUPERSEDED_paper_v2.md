# SUPERSEDED — paper v2 (historical, retracted headline)

> **Do not cite the findings in `temporal_dark_forest_paper_v2.pdf` /
> `.tex` in this folder as current results.** They are retained for
> provenance only.
>
> **Correction (v4, 2026-12-23):** the v2/v3 headline — faster search
> helps cooperation at zero delay but harms it under short lag (the
> "sign flip", critical delay `d*=1`, danger zone, and the
> burst-compute mitigation ranking) — is **retracted**. It was an
> artefact of a belief-update bug: under delay, agents conditioned
> the likelihood of a delayed observation on their own most recent
> action history (`hist_self[send_round-1]`) instead of the history
> the opponent was actually responding to
> (`hist_self[send_round-1-d]`). With beliefs conditioned on the
> correct history, faster search helps at every delay tested in the
> canonical design (Δ = +0.0247 / +0.0213 / +0.0214 at d = 0/1/2,
> interaction −0.0033, not significant; cooperative initialisations,
> fixed beliefs, delay-aware planner, n = 500 pairs/cell, seeds
> 550000–550499; source: `runs/v4_headline/headline_table.md`).
>
> Current documents: `../temporal_dark_forest_paper_v4.tex`,
> `../TEMPORAL_DARK_FOREST_BLOG_POST_V4.md`, and the repository
> `README.md` (correction notice at the top). Legacy run folders
> under `runs/` (non-`v4_` prefixes) are likewise historical /
> retracted unless a v4 document explicitly re-derives a number
> from a `runs/v4_*` folder.
