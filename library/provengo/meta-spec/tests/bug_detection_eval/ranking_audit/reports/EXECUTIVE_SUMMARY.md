# Executive Summary — Ranking Function Audit

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`. Read-only investigation; no code, no new
experiment, no git mutation. Full detail in the other 6 reports in this directory.

## 1. Are our seven existing ranking functions genuinely different?

**Partially — at most 6 distinct behaviors, not 7.** `ws1BalancedRankingFunction` is the exact
same formula as the production default `combinedCoverageFunctionV3` (**CONFIRMED** — code
identity + 0 mismatches over 1.4e-14 across 132 real candidates). `iw2ProfileBRankingFunction` is
rank-identical (ρ=1.000) to that pair in every defined cell of the 3-fault pilot corpus
(**CONFIRMED on this corpus**). `mink2/3/5` and `hy2/hy3` each form a highly-but-not-perfectly
correlated sub-family (**CONFIRMED**).

## 2. Which functions appear redundant?

`ws1BalancedRankingFunction` (exact duplicate of production) and `iw2ProfileBRankingFunction`
(rank-identical in this corpus) are the two most redundant. `NL2_harmonic`, already excluded from
the production 7 per the robustness study, remains correctly excluded (**CONFIRMED**, pre-existing
finding, re-confirmed by cross-reading, not re-run).

## 3. Which functions have the strongest empirical evidence?

`mink5`, `hy2ProfileBLinear`, `hy3ProfileALog` — the three frequency-sensitive functions — show
the highest score diversity (29-67 distinct values of 132) and the strongest (still modest,
0.30-0.56) correlation with actual B1/F1/F6 detection in the 3-fault pilot, and all 3 were among
the 7 functions that beat the production default in the real sprint's fresh-pool test.
**Label: SUPPORTED BY EXISTING DATA** (two independent corpora, consistent direction; neither
reaches statistical significance at its sample size).

## 4. Does the production function deserve to remain the baseline?

**Not without caveats, and the caveat is specific, not vague.** `combinedCoverageFunctionV3` is
mathematically identical to `ws1Balanced`, one of the "7 research candidates" — so demoting it is
not really about the formula being wrong. The concrete problem (**CONFIRMED**, `RANKING_IMPLEMENTATION_AUDIT.md`
Finding 1): because its score saturates almost immediately, many ensembles tie for the top score,
and which one gets returned is decided by the genetic optimizer's own tie-breaking — in the one
real sprint run available, this cost it a real, detected fault (F6) that its mathematical twin
caught by landing on a different tied ensemble. **Recommendation: keep it as the default for
compatibility, but treat its real-world performance as unreliable until a tie-breaking fix
(`NEW_RANKING_RESEARCH_PROPOSALS.md` G1) or a frequency-sensitive alternative is adopted.**
**Label: PRELIMINARY** (n=1 real sprint pool for the tie-breaking consequence; the formula-identity
finding itself is CONFIRMED and corpus-independent).

## 5. Are the five original State Features sufficient?

**No, demonstrably not for every fault** (B1 has zero correlated state signal in 132 candidates,
because no existing feature tracks the multi-step hand-off state B1's precondition depends on —
**CONFIRMED**, not a guess), **but adding more features is not automatically the fix**: 3 of 10
newly-discovered candidates added zero measured information (**CONFIRMED**). The 2 candidates with
real signal (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, φ=0.463; `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`,
φ=0.293) are both genuinely novel categories (multi-entity interaction; state transition), not
incremental variants of the existing 5. **Label: SUPPORTED BY EXISTING DATA.**

## 6. Is the current CTD universe informative enough?

**No** — 20 of 26 units (77%) are saturated at every pool/ensemble size tested; the 6 that vary
collapse further under redundancy to roughly 4-5 independent units (**CONFIRMED**). CTD coverage
"behaves like a 4-5-unit metric wearing a 26-unit label" at these scales.

## 7. Should we retain, modify, combine, or replace existing functions?

- **Retain**: `mink5`, `hy2ProfileBLinear`, `hy3ProfileALog` (strongest evidence), and `mink2`/
  `mink3` (distinct enough, per-cell ρ as low as 0.51 against each other).
- **Retire or clearly relabel**: `ws1BalancedRankingFunction` as "identical to production, not an
  independent candidate" rather than one of 7 — comparing it separately in future studies
  double-counts one formula.
- **Flag, don't drop yet**: `iw2ProfileBRankingFunction` — no better Importance-Weighted
  alternative exists, but its practical redundancy with the baseline is now confirmed exactly, not
  just suspected.
- **Modify**: the production default's tie-breaking behavior (G1 proposal) is the single highest-
  leverage, lowest-risk improvement identified in this entire audit — it changes nothing about the
  formula, only how ties among equally-scored ensembles are resolved.
- **Label: PRELIMINARY** for all retain/retire recommendations (based on 2-3 corpora, no
  confirmatory-tier data per `NEXT_EXPERIMENT_PROTOCOL.md`'s tier definitions).

## 8. What are the most promising new ranking ideas?

`B1 repetitionSumStateRankingFunction` (ρ=0.557 on same-data re-analysis — the single highest
correlation number found anywhere in this program, but explicitly same-data, not independent) and
the new `G1 tieBreakingDiversityRankingFunction` proposed in this audit (directly targets the
confirmed tie-breaking problem, mechanically low-risk since it only resolves exact ties).
**Label: PRELIMINARY (B1) / HYPOTHESIS (G1, G2, G3) — none scored on held-out data.**

## 9. What is the smallest scientifically valid next experiment?

Per `NEXT_EXPERIMENT_PROTOCOL.md`: ≥3 repeated optimizer runs per (method, pool, size) cell, on at
least one genuinely fresh validation pool never used for formula/feature development, specifically
measuring whether tie-breaking (not formula choice) explains the production default's observed
underperformance — this is smaller and more targeted than a full 10-method, multi-pool
confirmatory study, and directly tests this audit's single highest-confidence actionable finding
before investing in a larger campaign.

## 10. What evidence is still missing before claiming an optimal ranking function?

- Repeated-run data distinguishing formula quality from optimizer tie-breaking (currently n=1 run
  per method per pool everywhere in this codebase's history).
- Any validation-tier or confirmatory-tier data at all, per the three-tier discipline in
  `NEXT_EXPERIMENT_PROTOCOL.md` — every number in this program so far is development-tier.
- Evidence at pool/ensemble sizes beyond 3-10 traces — saturation has never been tested beyond
  this range.
- Fault-detection evidence for any of the 9 validated faults beyond B1/F1/F6 on natural (non-hand-
  built) candidates — currently `NOT_EVALUATED` by construction, every time, everywhere.

## Final integrity statement

Branch `parameter-coverage-redesign` @ `b1bf56f` throughout; master @ `44adbe9`, unchanged; backup
branch `parameter-coverage-redesign-backup-ece67d7`, unchanged (not checked out, not merged, not
compared further — out of scope). `git status`/`git diff` confirm zero changes to any tracked
protected file (`ensemble-code.js` diff-stat empty) and zero changes to any pre-existing untracked
file; this audit's only filesystem effect is new files under
`tests/bug_detection_eval/ranking_audit/` (`scripts/`, `data/`, `reports/`). Nothing staged,
committed, pushed, or merged. No new fault-detection experiment was launched — every fault number
cited above is either read from `ranking_pilot_3fault/raw_results/pilot3fault_raw.csv` (3-fault
pilot, pre-existing) or from `real_fault_detection_sprint/reports/` (this session's earlier,
separate, already-completed sprint — not re-run).
