# New State Feature Candidates — Organized by Requested Category

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. Full field-by-field definitions
(business meaning, exact logic, entities, model evidence, example sequence, prior representation,
measured discrimination, limitations) are in `STATE_FEATURE_CATALOG.md`; this document maps each
candidate to the requested category, states which categories yielded nothing new-and-justified,
and ranks the 10 candidates by measured evidence strength.

## A. Multi-entity interactions

- **P5 `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`** — 2 users × 2 books, mutual cross-relationship.
  **Strongest candidate found in this entire discovery pass** (phi=0.463 vs. total detections,
  31.8% frequency — genuinely non-saturated).
- **P2 `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK`** — a stricter version of the existing
  `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`; measured near-identical to it (97.7% vs. 97.7%) because of
  the independently-confirmed structural unreachability of same-user duplicate holds (C2) — **not
  a meaningful addition**, reported for completeness.
- **P3 `USER_HOLDS_TWO_DIFFERENT_BOOKS`** — genuinely distinct from any existing feature (hold-hold,
  not loan-hold); 93.9% frequency, real modest association (0.14-0.20).

## B. Lifecycle interactions

- **P6 `ENTITY_ID_REUSED_AFTER_DELETE`** — create→delete→recreate on the same id slot. **0/132,
  never observed** — the clearest *gap* finding in this category, independently corroborated by
  `CANDIDATE_GENERATION_DESIGN.md`'s separate measurement on different (raw sample) data. A real
  gap in both the candidate-generation process and the existing feature set, not yet a usable
  *feature* until the condition is ever observed to occur at all.
- **P7 `SAME_PAIR_LOAN_REPEATED`** — loan→return→reloan on the same pair; 90.2% frequency, real
  association (0.16-0.24).
- **P8 `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`** — re-eligibility after a relationship ends;
  96.2% frequency, the **second-strongest F1 association found** (0.337).

## C. Relationship consistency

Covered by P2/P3 (multiple relationships involving the same user/book) and P4
(`BOOK_WITH_LOAN_AND_TWO_HOLDS`, loan+hold combination on one book across different pairs). No
additional candidate in this category was found to be both non-duplicative of P2-P4 and supported
by direct model evidence — not every category needed to produce a distinct candidate, and
forcing one here would have meant exactly the kind of unjustified invention the task warns
against.

## D. Eligibility transitions

- **P8** (above) is this category's primary candidate — it directly tracks a *transition*
  (ineligible → eligible again after a relationship ends), not merely a static condition, and is
  the category this task's instructions most directly call for ("changes in eligibility following
  relationship creation or deletion"). The sub-split proposals (P1,
  `LOAN_BLOCKED_BY_USER_ONLY/BOOK_ONLY/BOTH`) also belong here conceptually (which eligibility
  condition specifically blocked the attempt) but were **measured and found not to add
  discrimination** (100% saturated, identically to the parent feature) — an honest negative
  result for this category's most "obvious" candidate.

## E. Complex business scenarios

P5 (`CROSSED_LOAN_HOLD`) is also this category's entry — a combination of 4 independent
relationship facts (2 loans + 2 holds, specifically cross-wired) that no single existing feature,
or simpler proposed feature, captures. Its strength (phi=0.463) is consistent with the premise
that complex, multi-constraint scenarios carry more discriminating information than simple
presence conditions — exactly the pattern the existing-feature saturation analysis already
predicted (`RANKING_FUNCTION_COMPARISON.md`: the three saturated functions ride almost-constant
signals; a less-saturated, more complex condition is where real variance remains).

## F. Historical interaction patterns

P7 and P8 (above) are this category's entries — both are explicitly about *repeated* transitions
on the same logical entity across time within a trace, not a single snapshot condition.

## Categories that did not yield a new, independently-justified candidate

No candidate was added purely to fill category C, confirming the task's own warning that "a
feature must not be considered useful merely because it is rare" cuts both ways — a category
existing in the request does not obligate a feature to exist for it without real model evidence.

## Ranking by measured evidence strength (φ vs. total detections, where measurable)

| Rank | Feature | φ vs. total detected | Frequency | Status |
|---|---|---|---|---|
| 1 | `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | **0.463** | 31.8% | Strong, novel, uneven distribution flagged |
| 2 | `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 0.293 | 96.2% | Real but near-saturated |
| 3 | `SAME_PAIR_LOAN_REPEATED` | 0.241 | 90.2% | Real, moderate headroom |
| 4 | `USER_HOLDS_TWO_DIFFERENT_BOOKS` | 0.203 | 93.9% | Real, modest |
| 5 | `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` | 0.167 | 97.7% | Near-duplicate of existing feature |
| 6 | `BOOK_WITH_LOAN_AND_TWO_HOLDS` | 0.141 | 87.1% | Real, modest, most headroom of the compound conditions |
| 7 | `ENTITY_ID_REUSED_AFTER_DELETE` | undefined (0% — no variance) | 0% | Gap, not yet a usable feature |
| 8 | `LOAN_BLOCKED_BY_USER_ONLY`/`BOOK_ONLY`/`BOTH` | undefined (100% — no variance) | 100% each | Negative result |
