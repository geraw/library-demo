# Resolution of ranking/configuration names used in the Stage 4 brief

Read-only investigation. Nothing here was inferred beyond what the cited files show; where a
name could not be pinned down, that is stated plainly rather than guessed.

---

## "Original production ranking" — **RESOLVED, with one genuine ambiguity to flag**

Two different, both-legitimate candidates exist in this repo, and the brief's "original production
ranking" could mean either:

1. **`combinedCoverageFunctionV3`** (`library/provengo/meta-spec/ensemble-code.js:470`) — the
   literal `active default` export in the real, unmodified ranking-function file. Confirmed by
   `phase_1_baseline/reports/RANKING_FUNCTION_INVENTORY.md` ("## Production baseline
   ... active default") and confirmed there to be **mathematically identical** to
   `ws1BalancedRankingFunction` (`100*(0.5*state_union_frac + 0.5*ctd_frac)`), re-derived from
   source in that same phase.
2. **`hy3ProfileALogRankingFunction`** — repeatedly called "the frozen winner" / "the frozen
   baseline" and used as THE standing comparison point for every later phase (5 through 10) of
   this specific bug-detection research track. `overnight_research_campaign/reports/
   COMBINED_CONFIGURATION_SHORTLIST.md` states explicitly: "the frozen baseline (`hy3ProfileALog`,
   50/50 State/CTD, `PILOT_PROFILE_A` intra-state weighting, size 5, deterministic tie-break) is
   retained, unchanged," and `phase_6_final_state_validation/reports/
   FROZEN_INDEPENDENT_VALIDATION_PROTOCOL.md` calls the 5-original-feature configuration this
   function uses "**Baseline A**" — the exact word "Baseline" that pairs with that report's own
   "**Challenger**" (see below).

**These are not the same function.** `combinedCoverageFunctionV3` is the literal code default;
`hy3ProfileALogRankingFunction` is a specific *research candidate* that this track's own phases
5-10 have been treating as their de facto comparison baseline (its formula is log-damped,
per-trace-frequency-weighted — materially different from `combinedCoverageFunctionV3`'s plain
binary union).

**Best-supported reading for Stage 4's "original production ranking": `hy3ProfileALogRankingFunction`**,
because every "Baseline vs. Challenger" comparison already run in this exact research track (phase
6 onward) uses that function as "Baseline A," and the brief's own item 4 pairs "Original production
ranking" against an "existing challenger" using the same Baseline/Challenger vocabulary this track
already uses. Confidence: **moderate-high**, not certain — flag this ambiguity explicitly if
precision matters before computing comparisons.

---

## "R50 Log {4,5,9}" and "existing challenger {4,5,6,7,8,9,10,13}" — **NOT RESOLVABLE AS LITERAL NAMES; closest real referent found and reported as an inference, not a confirmed match**

A literal string search for "R50" anywhere in `bug_detection_eval` (`.md`/`.py`/`.js`) returns
**zero matches**. It is not a name, flag, config id, or file-name fragement that exists anywhere
in this tree. Likewise, the literal bracket sequences `{4,5,9}` / `{4,5,6,7,8,9,10,13}` do not
appear verbatim in any report read in this pass.

However, a real, numbered catalog that **can** produce integer sets like `{4,5,9}` and
`{4,5,6,7,8,9,10,13}` does exist, and it lines up suspiciously well:

- `phase_7_state_feature_discovery` produced an **18-candidate discovery catalog** of new
  state-feature ideas, numbered #1-#18 (see `final_state_feature_selection/reports/
  COMPLETE_STATE_FEATURE_INVENTORY.md`'s "Previously investigated but never implemented" table,
  which lists catalog numbers #2, #6, #7, #8, #10, #11, #12, #13, #14, #15, #16, #17, #18 as the 13
  that were never built, and states separately: "Of Phase 7's 18 candidates, exactly 5 became the
  Phase-9 advanced set ... its **#1, #3, #4, #5, #9** by the catalog's own numbering."
- That means **catalog #4, #5, #9 are three of the only five Phase-7 candidates that were ever
  actually implemented** (they became features #10 `HOLD_CREATED_WHILE_BOOK_ON_LOAN`, #11
  `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`, and #12
  `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` in the
  12-feature master inventory). `{4,5,9}` as a literal Phase-7-catalog index set is therefore a
  real, identifiable, and non-arbitrary 3-element subset of that catalog.
- `{4,5,6,7,8,9,10,13}` is an 8-element superset of `{4,5,9}` drawn from the **same** Phase-7
  catalog, adding #6 `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR`, #7
  `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR`, #8 `USER_RELOANS_SAME_BOOK_AFTER_RETURN`, #10
  `USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS`, and #13
  `BOOK_RELOANED_TO_DIFFERENT_USER_AFTER_RETURN` — **every one of which is in the "never
  implemented" list above.** If this reading is correct, the "expanded challenger" the brief names
  is, concretely, a state-feature set that is **majority not-yet-built**: 5 of its 8 members exist
  only as a discovery-catalog idea, never as code, never replay-evaluated, never even unit-tested.

**This is reported as an inference, not a confirmed match.** No document anywhere calls this
specific 3-set or 8-set "R50," "Log," or "challenger" by that literal name — the numeric overlap is
structurally suggestive (an exact, non-coincidental 3-of-3 and then 8-of-8 correspondence to real
catalog entries, in a repo that otherwise has no other numbered-feature catalog reaching as high
as 13) but it is **not proven** this is what the brief's author meant. "Log" is separately
consistent with `hy3ProfileALogRankingFunction`'s own log-damped frequency weighting
(`pilotLogFreq`), which is the only "Log"-named scoring mechanism anywhere in this track — so "R50
Log" could plausibly denote "`hy3ProfileALog`-style scoring applied to catalog features {4,5,9}
specifically," but "R50" itself (the "R" and the "50") has no identified referent at all in this
repo. It was not found to mean a generation count, population size, round number, or run id
anywhere in `bug_detection_eval`.

**Recommendation: ask the user directly where "R50" and these two literal numbered sets come from**
(an external note, a verbal shorthand from an advisor meeting, a different document not in this
repo) before treating any computed "R50 Log {4,5,9}" or "{4,5,6,7,8,9,10,13}" result as
scientifically meaningful — if the inference above is wrong, a computed comparison under that
label would be reporting a number for a configuration the brief's author didn't actually intend.

---

## "Existing challenger" (singular, item 4) vs. "expanded challenger" (item 5)

If "original production ranking" = `hy3ProfileALogRankingFunction` per above, then the **literal,
confirmed** "challenger" already used against it in this exact track is the 2-feature set from
`phase_6_final_state_validation/reports/FROZEN_INDEPENDENT_VALIDATION_PROTOCOL.md`:
`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` (mask 24) — confirmed
"preserved, and nominally improved" vs. Baseline A on 15 independent pools (not statistically
significant, p=1.0), and this exact 2-feature set is also the one
`final_state_feature_selection/reports/FINAL_STATE_SELECTION_DECISION.md` reconfirms as the current
production-equivalent minimal set ("KEEP-CORE (2)"). **This is a strong, confirmed candidate for
"existing challenger"** — distinct from, and much better-evidenced than, the `{4,5,6,7,8,9,10,13}`
reading above. The brief names BOTH an "R50 Log {4,5,9}" AND an "existing challenger
{4,5,6,7,8,9,10,13}" as two separate items (3 and 4), so if the catalog-index reading is right for
one, it may need to be right for both, or the brief may be mixing a confirmed real challenger
(the 2-feature KEEP-CORE set) with an external numbering this repo doesn't contain. Both
possibilities are presented here rather than silently picked.

"Expanded challenger" (item 5, "where compatible evidence exists") has no dedicated named artifact
in this repo beyond the `{4,5,6,7,8,9,10,13}`-as-catalog-superset reading above, which is itself
unconfirmed.

---

## Bottom line for whoever computes the Stage 4 comparisons

- Random, oracle-optimal, and "original production ranking" (with the two-candidate caveat above)
  can all be computed/discussed with real, cited artifacts.
- The 2-feature `{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` challenger
  is real, confirmed, and well-evidenced — safe to use as "existing challenger" if a literal
  numeric-set reading can't be confirmed with the user.
- "R50 Log {4,5,9}" and the literal "{4,5,6,7,8,9,10,13}" expanded challenger should be treated as
  **unconfirmed** until the user clarifies — do not silently substitute the inferred Phase-7-catalog
  reading into a results table as if it were the verbatim requested configuration.
