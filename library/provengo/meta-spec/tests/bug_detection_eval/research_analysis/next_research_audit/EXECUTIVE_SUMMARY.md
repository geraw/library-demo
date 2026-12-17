# Executive Summary — Ranking Function & Coverage Representation Audit

Read-only audit of the existing research state, independently re-verified against source code and
raw data rather than copied from prior reports' prose. Full detail in the companion files in this
directory. Branch `parameter-coverage-redesign` @ `b1bf56f` unchanged; nothing staged, committed,
or pushed; no experiment run; no protected file touched (see `FINAL_INTEGRITY_REPORT` section of
`FINAL_HANDOFF`-equivalent note at the end of this file).

## The 10 required answers

1. **Are the 7 existing ranking functions genuinely different?** At most 6 distinct behaviors, not
   7. **CONFIRMED**: `ws1BalancedRankingFunction` is mathematically identical to the production
   function `combinedCoverageFunctionV3` (proven from source, not just correlated on data —
   `RANKING_FUNCTION_AUDIT.md` §2). `iw2ProfileBRankingFunction` is a formula-distinct function
   that is empirically rank-identical to both on the existing corpus (**SUPPORTED BY EXISTING
   DATA**, a weaker and separate claim).

2. **Which functions appear redundant?** `ws1Balanced` (redundant with production by proof) and,
   on current evidence only, `iw2ProfileB` (redundant with both by correlation, not yet shown to
   generalize). **CONFIRMED** for `ws1Balanced`; **SUPPORTED BY EXISTING DATA** for `iw2ProfileB`.

3. **Which functions have the strongest empirical fault-detection support?** `mink5` and
   `hy2ProfileBLinear` (strongest Spearman ρ vs. detected-fault-count in 3 of 4 cells each in the
   best-powered existing experiment, `ranking_pilot_3fault`), with `hy3ProfileALog` close behind.
   **SUPPORTED BY EXISTING DATA** — n=33/cell, descriptive, not significance-tested, exactly as
   the source data's own report states.

4. **Does the production function deserve to remain the baseline?** Yes, provisionally. It is not
   shown to be worse than its mathematical twin `ws1Balanced`; its single-pool underperformance in
   the immediately-prior sprint is better explained by optimizer tie-breaking at a saturated score
   than by the formula (**PRELIMINARY mechanism, CONFIRMED that the saturation phenomenon itself
   is real and independently documented** in `ranking_eval_post_fuzzing`'s own corrected finding).
   The actionable change is not "replace production" but "resolve the tie-breaking question
   (Priority 1 in `NEXT_EXPERIMENT_PROTOCOL.md`) before trusting any further formula comparison."

5. **Are the 5 original State Features sufficient?** No — one fault (B1) has zero generic
   detectability regardless of state coverage, and 4 of the 5 features are 97.7-100% saturated on
   the best-available corpus, providing little discrimination (**CONFIRMED**, both figures
   directly verified). But **more features is not automatically better**: most of the 10 newly
   discovered candidates add no discrimination either; only `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`
   (31.8% occurrence) is genuinely non-saturated (**CONFIRMED**).

6. **Is the current CTD universe informative enough?** Not at the pool/ensemble sizes tested so
   far — the 26-unit nominal universe is routinely covered to 96-100% by small ensembles
   (**SUPPORTED BY EXISTING DATA**, consistent across two independently-run evaluations:
   `ranking_eval_post_fuzzing` and the immediately-prior `ranking_audit`'s own finding).

7. **Should we retain, modify, combine, or replace existing functions?** Retain all 8 for now
   (none found broken or mathematically wrong); explicitly stop treating `ws1Balanced` as an
   independent confirmation of anything production does; prioritize the tie-breaking experiment
   over any formula redesign. **PRELIMINARY** recommendation — appropriate given current evidence,
   not a final verdict.

8. **What are the most promising new ranking ideas?** (a) A tie-breaking-aware selection
   mechanism — addresses a concrete, newly-clarified mechanism, not a vague hunch
   (**HYPOTHESIS**). (b) An evidence-weighted importance profile replacing the currently-subjective
   `PROFILE_A`/`PROFILE_B` weights, using the phi-coefficient fault-association data that already
   exists for B1/F1/F6 (**HYPOTHESIS**, with an explicit overfitting risk disclosed since it would
   be tuned on only 3 of 15 faults).

9. **What is the smallest scientifically valid next experiment?** A repeated-run (≥3 repeats)
   check of whether the saturating functions' *selected ensemble identity* varies at constant
   score, using an existing or minimally-new pool — cheaper than any new SUT replay campaign, and
   it directly resolves the single most consequential open question this research program
   currently has (see `NEXT_EXPERIMENT_PROTOCOL.md`, Priority 1).

10. **What evidence is still missing before claiming an optimal ranking function?** (a) Any result
    that survives repetition (nothing in this program has been repeated under identical conditions
    yet, except the 3-pool/9-rep post-fuzzing evaluation, which found no differences to repeat).
    (b) Any dataset beyond development tier — every dataset audited here was used to form
    hypotheses, none was held out as independent confirmation. (c) Fault coverage beyond B1/F1/F6
    for generic candidates — 9 of 15 faults have validated oracles that have simply never been run
    against a generic candidate pool. (d) Evidence at ensemble size 10, never yet tested.

## One discrepancy actively checked and found to be correctly resolved already

The brief's own premise cites "132 candidates across 12 pools, 11 per pool" and "22 candidates [in]
an independent pool" as separate things to verify. Both numbers are **CONFIRMED exact**, but they
describe two different prior tasks with very different statistical power (12 independent pools
vs. 1), and the "22" is 22 *ensembles* derived from one 10-trace pool, not 22 independent traces —
see `CURRENT_RESEARCH_STATE.md` §3 for the full disambiguation. No prior report in this program
appears to have stated this incorrectly; the ambiguity existed only in how the two numbers could
be read together, and is resolved here.

## Integrity confirmation

`git status --short` line count unchanged (25) before and after this audit. `git diff --stat` on
`ensemble-code.js`, `interfaces.library.js`, `lib_stories.js`, `dal.js`,
`library/ess-experiment/src/StrictGuidedRun.java` is empty. No file under `doctoral_sut_copies/`,
`fault_oracles.py`, `sut_launcher.py`, or any historical report/dataset was opened for writing.
Branch remains `parameter-coverage-redesign` @ `b1bf56f`; master `44adbe9`; backup
`parameter-coverage-redesign-backup-ece67d7` — both unchanged. No experiment was launched; no new
trace pool or candidate was generated. Nothing staged, committed, pushed, or merged. All new files
are under `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/next_research_audit/`.
