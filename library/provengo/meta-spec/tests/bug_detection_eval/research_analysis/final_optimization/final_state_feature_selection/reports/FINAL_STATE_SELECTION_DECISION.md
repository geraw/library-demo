# Final State Feature Selection Decision (Sections 10, 11, 16)

## Reassessment of the three historical findings this campaign was explicitly required to re-check
(Section 2), classified per the master campaign's own CONFIRMED/REPRODUCED/REVERSED/WEAKENED/
NOT_REPRODUCIBLE/STILL_INCONCLUSIVE/NOT_EVALUABLE vocabulary

| Historical finding | Classification | Basis |
|---|---|---|
| Phase 6's two-feature recommendation ({`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`} non-inferior to original 5, both individually necessary) | **CONFIRMED** | Uses the correctly-labeled research-layer fault-evaluation adapter (not the production ranking function's own state term — a labeling clarification, not an error, per the prior campaign's audit). This campaign's independent full-12-feature LOO replay reproduces the same qualitative result for `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (real loss when removed) in a completely different experimental context. |
| Phase 9's original null (5 advanced features add nothing to the 2-feature baseline) | **CONFIRMED**, with a more precise mechanism now understood | The prior campaign's correct re-integration reproduced 0/12 selection changes under the real ranking formula. This campaign's exhaustive 4096-subset sweep shows the SAME low-sensitivity pattern persists even at the full 12-feature scale, under 3 different architectures including one designed to avoid dilution — this is not a fragile, single-script finding, it is a structural property of this pool population under every integration tested so far. |
| Overnight campaign's reversal (5 advanced features DO help, 5W/5T/1L, p≈0.219) | **REVERSED** (already reversed by the prior campaign; this campaign's broader, independent analysis does not resurrect it) | Measured a custom, non-production scoring formula (prior campaign's `RANKING_INTEGRATION_AUDIT.md`). This campaign's own exhaustive, correctly-integrated sweep finds no comparable signal either. |

## Final classification table (Section 10, all 12 features)

See `FINAL_STATE_CLASSIFICATION.csv` for the complete table with full reasoning and evidence
citations. Condensed:

- **KEEP-CORE (2)**: `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`
- **KEEP-CONDITIONAL (1)**: `HOLD_CREATED_WHILE_BOOK_ON_LOAN` — real signal, needs a larger sample
  before acting on it; flagged as possibly working against the production formula's B3 detection,
  not simply inert
- **RETIRE-REDUNDANT (5)**: `LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`,
  `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`
- **UNRESOLVED-INSUFFICIENT-EVIDENCE (4)**: `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`,
  `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`, `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`,
  `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`

No feature was forced into KEEP or RETIRE where the evidence did not support it — 4 of 12 (a third)
are honestly UNRESOLVED, consistent with Section 10's explicit permission to leave genuine
uncertainty as uncertainty.

## Section 11: final minimal subset

**No reduced subset was found that clearly outperforms the current production baseline.** The
minimal defensible subset, by this campaign's evidence, remains the already-deployed
`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` — not because a smaller or
different set was disproven, but because no alternative accumulated enough real-replay evidence to
justify a change, and the one real candidate direction (removing `HOLD_CREATED_WHILE_BOOK_ON_LOAN`'s
interaction, which isn't even one of the currently-deployed 2 features) needs more data before it
can be proposed as a change at all. Per Section 11's own "do not assume the answer must contain two,
five, seven, or twelve" instruction: the answer that follows from the evidence here genuinely is
"two, unchanged" — not because two was assumed, but because nothing else survived scrutiny.

## Section 13: cleanup and registry

- `FINAL_RETAINED_STATE_FEATURES.json` / `RETIRED_STATE_FEATURES.json`: machine-readable registry
  reflecting the table above exactly.
- No historical code deleted. No feature physically removed from the Provengo model (nothing in
  this campaign ever had permission to touch it). The "active experimental configuration" this
  campaign recommends going forward is unchanged from the current production baseline — there is
  nothing new to retire FROM an active config, since no config change is being made.
- `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`, `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`,
  `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`, and
  `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` should **not**
  be reconsidered for elimination without new evidence (they are UNRESOLVED, not RETIRE) — but
  also should not be assumed valuable without it.

## Section 16: Final Answers

1. **How many State Features should remain active?** 2 (unchanged from current production), plus
   1 (`HOLD_CREATED_WHILE_BOOK_ON_LOAN`) flagged for further development-stage investigation before
   any change is proposed.
2. **Exact identifiers?** `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`.
3. **Which should be retired?** `LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`,
   `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` — all
   five already effectively inactive (never part of the deployed 2-feature set except the first
   three, which are already-excluded originals); this campaign adds confirmation, not a change.
4. **Which are logically redundant?** None found with a strict logical-implication proof among the
   12 (`STATE_SEMANTIC_ANALYSIS.md`) — `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` comes
   closest (implies `BOOK_LOANED_WITH_ACTIVE_HOLD`, one-directional). All other RETIRE
   classifications rest on empirical, real-replay redundancy, not logical proof.
5. **Which contribute unique fault detections?** `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (real,
   replay-confirmed, 2 independent contexts). `HOLD_CREATED_WHILE_BOOK_ON_LOAN`'s *removal*
   contributes a unique B3 detection in 1 of its 2 sensitive cases — an unusual "absence helps"
   pattern, not a standard "presence helps" one.
6. **Which only contribute in combination?** `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` — necessary in
   the 2-feature production context, inert alone in the full-12 context; a genuine combination
   effect, not a contradiction.
7. **What weights should the retained features receive?** Current production weighting (implicit
   equal treatment within the 2-feature evaluation adapter) — no evidence from this campaign or the
   immediately preceding overnight campaign's weight sweep (0/12, reused not rerun) justifies a
   change.
8. **Does the final subset preserve or improve actual fault detection?** Preserves — no evidence
   this campaign gathered supports a change from the current baseline either way.
9. **Has the result been independently validated?** No — deliberately deferred
   (`INDEPENDENT_VALIDATION_PROTOCOL.md`/`_RESULTS.md`), since there is no new configuration
   confident enough to warrant spending a fresh-pool population on.
10. **What limitations remain because of C2 or State observability?** C2 remains fully excluded
    from every fault-detection count in this campaign (confirmed `NOT_APPLICABLE` in all 10 new
    replay results) — every "faults detected" number in this campaign is out of 14, not 15, and
    this must be disclosed wherever these numbers are cited going forward. State observability:
    resolved for the original 5 (REST-reconstruction, validated); the 7 non-original features have
    no independent ground-truth cross-check beyond unit tests and one prior spot-check — a real,
    disclosed residual limitation, not a blocking one.

## What this campaign explicitly did not force

No feature was eliminated on frequency or correlation alone. No subset was adopted on a score
improvement without a real-replay confirmation. No positive result was manufactured where the
evidence was a null (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s single null is reported as
insufficient evidence, not as proof of uselessness). The one genuinely interesting new finding
(`HOLD_CREATED_WHILE_BOOK_ON_LOAN`'s B3-disadvantaging pattern) is reported with its real n=2 and
flagged for follow-up, not inflated into a recommendation.
