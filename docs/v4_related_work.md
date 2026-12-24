# v4 Related Work — verified citations (Track T8 scaffold, 2026-12-23)

Status: scaffolding for the v4 paper. Every entry below was verified by web
search on 2026-12-23 (authors / year / venue / title checked against the
source at the given URL). No citation is included from memory alone.
Relevance notes are 1–2 lines and state the *connection* to this project,
not a claim that the cited work studied our setting. Where our setting
differs materially, that is said explicitly — v4 must not borrow authority
the cited work does not lend.

How to use: §-groupings map to the v4 paper's Related Work section
(`temporal_dark_forest_paper_v4.tex` §3). BibTeX keys match the `.tex`
bibliography. Before submission, re-check each entry against the publisher
record; two entries are arXiv-only as verified here (Chen et al. 2020;
Heinrich & Silver 2016) and are cited as preprints, not as proceedings.

---

## A. Repeated games and the emergence / fragility of cooperation

### [axelrod1981] Axelrod, R., & Hamilton, W. D. (1981). The evolution of cooperation. *Science*, 211(4489), 1390–1396.
- Relevance: Foundational result that reciprocity (tit-for-tat) sustains cooperation in iterated Prisoner's Dilemma when the shadow of the future is long enough. Our agents are not reciprocity rules, but this is the baseline intuition v4 must position against: cooperation here is a property of belief-driven policy search, not of a fixed reciprocal strategy.
- Verified: https://websites.umich.edu/axe/research/ECCitationClassic.htm

### [fudenberg1986] Fudenberg, D., & Maskin, E. (1986). The folk theorem in repeated games with discounting or with incomplete information. *Econometrica*, 54(3), 533–554.
- Relevance: With sufficient patience, almost any individually rational payoff — including full cooperation and full defection — is an equilibrium of the repeated game. This multiplicity is why v4 cannot claim theory predicts our outcome; the contribution, if any, is which equilibrium *learning dynamics with delayed, possibly mis-conditioned beliefs* select.
- Verified: https://www.econometricsociety.org/publications/econometrica/1986/05/01/folk-theorem-repeated-games-discounting-or-incomplete

### [molander1985] Molander, P. (1985). The optimal level of generosity in a selfish, uncertain environment. *Journal of Conflict Resolution*, 29(4), 611–618.
- Relevance: Tit-for-tat collapses under arbitrarily small noise/disturbance; a calibrated amount of unconditional generosity (forgiveness) repairs it. Direct analogue for our noise/tremble and forgiveness-adjacent arms, and a warning that small observation errors — including stale-context errors — can have outsized effects on reciprocal dynamics.
- Verified: https://econpapers.repec.org/article/saejocore/v_3a29_3ay_3a1985_3ai_3a4_3ap_3a611-618.htm

### [nowak1993] Nowak, M. A., & Sigmund, K. (1993). A strategy of win-stay, lose-shift that outperforms tit-for-tat in the Prisoner's Dilemma game. *Nature*, 364(6432), 56–58.
- Relevance: Win-stay/lose-shift (Pavlov) corrects occasional mistakes that trap tit-for-tat in retaliation echoes. Relevant to our memory-1 strategy arms (WSLS/GTFT) and to the general point that *error-correction structure*, not raw responsiveness, determines robustness under imperfect feedback.
- Verified: https://pubmed.ncbi.nlm.nih.gov/8316296/

## B. Coordination, equilibrium selection, and the Stag Hunt

### [harsanyi1988] Harsanyi, J. C., & Selten, R. (1988). *A General Theory of Equilibrium Selection in Games*. MIT Press.
- Relevance: Formalises payoff dominance vs. risk dominance — exactly the tension in a Stag Hunt, where mutual cooperation is payoff-dominant but the safe equilibrium is risk-dominant. Gives v4 the correct vocabulary for why belief uncertainty (including stale beliefs) pushes agents toward the safe, uncooperative equilibrium.
- Verified: https://books.google.com/books?id=zjwkHAAACAAJ&source=gbs_ViewAPI

### [carlsson1993] Carlsson, H., & van Damme, E. (1993). Global games and equilibrium selection. *Econometrica*, 61(5), 989–1018.
- Relevance: Small private noise in observations of the game selects the risk-dominant equilibrium in 2×2 coordination games. This is the closest classical result to "imperfect information about the situation selects the safe outcome" and should frame — and bound — any v4 claim that delayed/misattributed information degrades coordination.
- Verified: https://econpapers.repec.org/article/ecmemetrp/v_3a61_3ay_3a1993_3ai_3a5_3ap_3a989-1018.htm

### [schelling1960] Schelling, T. C. (1960). *The Strategy of Conflict*. Harvard University Press.
- Relevance: Credible commitment — binding oneself in advance can be a strategic asset — and focal points in tacit coordination. This is the game-theoretic ancestor of our commit-pacing/cooldown finding: restricting one's own future revision can change the other side's expectations. Note the difference: Schelling commitment works through the *opponent's knowledge* of the binding; our cooldown arms must state whether the pacing was observable, and not claim the Schelling mechanism if it was not.
- Verified: https://garfield.library.upenn.edu/classics1993/A1993KJ42800001.pdf

### [crawford1982] Crawford, V. P., & Sobel, J. (1982). Strategic information transmission. *Econometrica*, 50(6), 1431–1451.
- Relevance: Cheap-talk theory: how much information a costless, unverifiable message can credibly convey depends on preference alignment. Frames our disclosure/reveal arms — but note our reveal is (as coded) verifiable policy disclosure, not cheap talk, so Crawford–Sobel bounds a *different* channel and v4 should say so rather than cite it as support.
- Verified: https://www.econometricsociety.org/publications/econometrica/1982/11/01/strategic-information-transmission

## C. Learning dynamics and opponent modelling

### [brown1951] Brown, G. W. (1951). Iterative solution of games by fictitious play. In T. C. Koopmans (Ed.), *Activity Analysis of Production and Allocation* (pp. 374–376). Wiley.
- Relevance: The original belief-based learning rule: best-respond to the empirical distribution of the opponent's past play. Our agents are Bayesian policy-selectors rather than fictitious players, but fictitious play is the canonical reference for "act on a model of the opponent built from history" — and for how the *timing/context* of that history enters the update.
- Verified: https://en.wikipedia.org/wiki/Fictitious_play

### [albrecht2018] Albrecht, S. V., & Stone, P. (2018). Autonomous agents modelling other agents: A comprehensive survey and open problems. *Artificial Intelligence*, 258, 66–95.
- Relevance: Survey of opponent/agent modelling (policy reconstruction, type-based reasoning, recursive reasoning), including modelling under partial observability as an open problem. Positions our 25-policy Bayesian opponent model honestly: it is type-based reasoning over a small known policy class, a deliberately restricted corner of this literature.
- Verified: https://arxiv.org/abs/1709.08071

### [heinrich2016] Heinrich, J., & Silver, D. (2016). Deep reinforcement learning from self-play in imperfect-information games. arXiv:1603.01121. *(Cited as preprint; venue not asserted.)*
- Relevance: Neural fictitious self-play: stable learning in imperfect-information games requires averaging over one's own historical strategies, because naive best-response dynamics oscillate/diverge against a changing opponent. A modern MARL analogue of pacing/averaging as a stabiliser — relevant when interpreting commit freeze, with the caveat that their setting is zero-sum poker, not a coordination game.
- Verified: https://ar5iv.labs.arxiv.org/html/1603.01121

### [leibo2017] Leibo, J. Z., Zambaldi, V., Lanctot, M., Marecki, J., & Graepel, T. (2017). Multi-agent reinforcement learning in sequential social dilemmas. *Proceedings of the 16th International Conference on Autonomous Agents and Multiagent Systems (AAMAS 2017)*.
- Relevance: Independent deep RL learners in sequential (temporally extended) social dilemmas; cooperation/defection as properties of policies, sensitive to resource abundance and environment structure. The standard MARL reference point for "cooperation emerges or collapses in learned multi-agent systems" — and a contrast: their agents learn policies by RL, ours search a fixed policy grid by Bayesian model-based evaluation.
- Verified: https://arxiv.org/abs/1702.03037

### [foerster2016] Foerster, J. N., Assael, Y. M., de Freitas, N., & Whiteson, S. (2016). Learning to communicate with deep multi-agent reinforcement learning. *Advances in Neural Information Processing Systems 29 (NeurIPS 2016)*.
- Relevance: Agents learning communication protocols under partial observability with centralised training / decentralised execution. Relevant to the disclosure arms as the MARL communication baseline: there, messages are learned and costly to interpret; here, disclosure is an exogenous, perfectly interpreted channel — v4 should not conflate the two.
- Verified: https://papers.neurips.cc/paper/2016/file/c7635bfd99248a2cdef8249ef7bfbef4-Paper.pdf

## D. Belief updating, state estimation, and delay

### [kalman1960] Kalman, R. E. (1960). A new approach to linear filtering and prediction problems. *Journal of Basic Engineering*, 82(1), 35–45.
- Relevance: Recursive Bayesian state estimation: predict forward through the dynamics, then correct with the innovation in each new observation. The classical template for "what to do with a delayed observation" — propagate the belief to the observation's own time context, update there, then predict forward. Our legacy bug did the update in the wrong time context; Kalman filtering is the textbook statement of why context matters. (Linear-Gaussian; cited for the predict/update structure, not as our estimator.)
- Verified: https://cir.nii.ac.jp/crid/1360855570047666048

### [kaelbling1998] Kaelbling, L. P., Littman, M. L., & Cassandra, A. R. (1998). Planning and acting in partially observable stochastic domains. *Artificial Intelligence*, 101(1–2), 99–134.
- Relevance: POMDP belief states as sufficient statistics, updated by Bayes' rule conditioning on the action actually taken and the observation actually received. The formal grounding for our belief update — and for the correction: the likelihood must condition on the history the opponent was actually responding to, or the "belief" is not a belief state in this sense.
- Verified: https://www.mendeley.com/catalogue/594e92a5-f2c0-3291-9f05-7cbe5791a590/

### [walsh2009] Walsh, T. J., Nouri, A., Li, L., & Littman, M. L. (2009). Learning and planning in environments with delayed feedback. *Autonomous Agents and Multi-Agent Systems*, 18(1), 83–105.
- Relevance: Planning/learning under constant observation and reward delay; augmented-state formulations blow up exponentially, motivating model-based simulation of the unobserved interval. Directly relevant to our delay-aware planner question: correctly handling delay means reasoning about what happened during the lag, not treating stale feedback as current.
- Verified: http://thomasjwalsh.net/pub/jaamas09Delayed.pdf

### [bertsekas1991] Bertsekas, D. P., & Tsitsiklis, J. N. (1991). Some aspects of parallel and distributed iterative algorithms: A survey. *Automatica*, 27(1), 3–21.
- Relevance: Asynchronous iteration with outdated information: some algorithms that converge synchronously fail asynchronously, and convergence depends on how much asynchronism (bounded delay, update frequency) the iteration tolerates. The distributed-computation analogue of our setting — agents iterating at different speeds on stale views of each other — and a source of precise language (partial asynchronism, bounded delay) v4 can adopt.
- Verified: https://web.mit.edu/people/dimitrib/Some_Aspects_DB.pdf

### [chen2020] Chen, B., Xu, M., Liu, Z., Li, L., & Zhao, D. (2020). Delay-aware multi-agent reinforcement learning for cooperative and competitive environments. arXiv:2005.05441. *(Cited as preprint; venue not asserted.)*
- Relevance: Delay-Aware Markov Games: one agent's delay propagates to others through interaction; delay-aware training alleviates the resulting degradation. Closest MARL work to "delay as a first-class variable in multi-agent coordination," though their delays are action/observation delays in control tasks, not communication lag in a repeated coordination game.
- Verified: https://arxiv.org/pdf/2005.05441

### [yuan2023] Yuan, T., Chung, H.-M., Yuan, J., & Fu, X. (2023). DACOM: Learning delay-aware communication for multi-agent reinforcement learning. *Proceedings of the AAAI Conference on Artificial Intelligence*, 37(10), 11763–11771.
- Relevance: Ignoring communication delay harms MARL collaboration; learning *how long to wait* for messages trades communication benefit against waiting cost. A pacing analogue from the communication side — agents scheduling their own information intake — complementing our commit-side pacing (scheduling one's own strategy revision).
- Verified: https://arxiv.org/abs/2212.01619

## E. The Dark Forest framing

### [liu2008] Liu, C. (2008). *The Dark Forest* (Remembrance of Earth's Past, Book 2). Chongqing Publishing Group. English translation by J. Martinsen, Tor Books, 2015.
- Relevance: Source of the chain-of-suspicion / technological-explosion framing: under unverifiable intentions and long communication lags, hiding and pre-emption follow from the stated axioms. Fiction, cited as motivation and analogy only; it is not evidence for any empirical claim, and v4 must keep that boundary explicit (audit finding: earlier drafts occasionally blurred it).
- Verified: https://www.edgepedia.org/the-dark-forest

---

## Deliberately not cited (and why)

- **LLM-agent cooperation/alignment literature**: no LLM agents were run in
  this project (Q5 pilot deferred). Citing it as related work for results
  obtained with 25-policy Bayesian agents would repeat the v3 subtitle
  overclaim flagged in the audit. Add only if/when the LLM pilot runs.
- **General MARL surveys / CTDE canon** beyond the entries above: the
  project's agents do not learn by RL; a long MARL bibliography would imply
  a methodological kinship that does not exist. Leibo et al. and Foerster
  et al. suffice as positioning contrasts.
- Anything whose bibliographic details could not be verified by search in
  this pass. If a future editor wants a reference added, verify first,
  then add with its source URL in this file.

## Citation count

20 verified entries (19 scholarly + Liu 2008 fiction).
