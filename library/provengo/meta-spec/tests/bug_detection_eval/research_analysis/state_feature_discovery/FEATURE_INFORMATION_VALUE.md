# Feature Information Value — Consolidated Measurement

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. All "Measured" entries below are
computed from the 132 real 3-fault-pilot candidates via the cross-validated offline simulator
(0 mismatches against real `Ctrl` markers, one real counting bug found and fixed during this
task). "Logical" entries are facts derived from reading `dal.js`/`lib_stories.js` directly, true
by construction. "Hypothesis" entries are explicitly unverified and labeled as such — per the
task's own instruction to keep these three categories distinct.

## Consolidated table — existing (5) + proposed (10) features

| Feature | Frequency (measured) | Saturation | Variance (measured) | Assoc. w/ num_detected (measured φ) | Assoc. w/ F1 | Assoc. w/ F6 | Assoc. w/ B1 |
|---|---|---|---|---|---|---|---|
| `LOAN_BLOCKED` | 132/132 | Full | None | undefined (constant) | undefined | undefined | undefined (B1 itself constant) |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 131/132 | Near-full | Minimal | n/a* | 0.148 | 0.130 | undefined |
| `LOAN_AND_HOLD_SAME_PAIR` | 131/132 | Near-full | Minimal | n/a* | 0.148 | 0.130 | undefined |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 129/132 | Near-full | Minimal | n/a* | 0.026 | 0.227 | undefined |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 130/132 | Near-full | Minimal | n/a* | 0.211 | 0.185 | undefined |
| `LOAN_BLOCKED_BY_USER_ONLY` | 132/132 | Full | None | undefined | undefined | undefined | undefined |
| `LOAN_BLOCKED_BY_BOOK_ONLY` | 132/132 | Full | None | undefined | undefined | undefined | undefined |
| `LOAN_BLOCKED_BY_BOTH` | 132/132 | Full | None | undefined | undefined | undefined | undefined |
| `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` | 129/132 | Near-full | Minimal | 0.167 | 0.026 | 0.227 | undefined |
| `USER_HOLDS_TWO_DIFFERENT_BOOKS` | 124/132 | High | Low | 0.203 | 0.141 | 0.173 | undefined |
| `BOOK_WITH_LOAN_AND_TWO_HOLDS` | 115/132 | High | Moderate | 0.141 | 0.187 | 0.035 | undefined |
| **`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`** | **42/132** | **Low (31.8%)** | **High** | **0.463** | 0.365 | 0.353 | undefined |
| `ENTITY_ID_REUSED_AFTER_DELETE` | 0/132 | N/A (never) | None | undefined | undefined | undefined | undefined |
| `SAME_PAIR_LOAN_REPEATED` | 119/132 | High | Low | 0.241 | 0.212 | 0.163 | undefined |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 127/132 | Near-full | Low | 0.293 | 0.337 | 0.124 | undefined |

(*n/a: the existing-feature-vs-`num_detected` correlation was not separately recomputed in this
pass since `STATE_FEATURES_ANALYSIS.md` already reports it per-fault; not repeated to avoid a
spurious appearance of a second, slightly different measurement of the same quantity.)

**Every `undefined` entry above is undefined because the relevant vector is constant (B1 is 0 in
all 132 candidates; the 100%-saturated features are 1 in all 132) — never forced to a numeric
value, per the explicit instruction not to treat a rare/absent feature as automatically useless or
a constant feature's correlation as zero.**

## Distribution across independent pools (measured)

Per-pool rates for the existing 5 features are in `../scripts/feature_analysis_output.json`
(`per_pool_rate`), already computed in the prior task and not recomputed here to avoid
duplicating work. For the new candidates, the one pool-level finding substantial enough to
report on its own:

**`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` by (track, size) cell (measured):**

| Cell | Rate |
|---|---|
| Natural, size 3 | 12/33 = 36.4% |
| Natural, size 5 | 15/33 = 45.5% |
| Fault-Relevant, size 3 | **0/33 = 0.0%** |
| Fault-Relevant, size 5 | 15/33 = 45.5% |

**Measured fact**: the Fault-Relevant track at size 3 shows zero occurrences, while every other
cell shows 36-46%. **Hypothesis, not yet verified**: this may reflect Track 2's structural
selection criteria (entity revisit depth, fanout, concurrent holds — all computed *per trace*,
`CANDIDATE_GENERATION_DESIGN.md`) favoring traces that are individually complex rather than
traces that *combine* well with others in a small ensemble to form a cross-user relationship,
which only has three traces to work with at size 3. This has not been tested directly (would
require generating a new small ensemble and checking — out of scope for this offline-only pass)
and should not be treated as established.

## Redundancy (measured + logical, consolidated from
## `EXISTING_FEATURE_REDUNDANCY_ANALYSIS.md`/`STATE_FEATURE_CATALOG.md`)

- **Logical** (true by construction, 0 counterexamples possible): `LOAN_AND_HOLD_SAME_PAIR →
  BOOK_LOANED_WITH_ACTIVE_HOLD`.
- **Measured, not logical**: the reverse direction is also empirically total (0/132
  counterexamples) in this corpus, but is not a logical theorem — confirmed by reading
  `dal.js`'s unconditional `CanCreateHold` rule, which permits the counterexample case in
  principle even though it was never observed here.
- **Measured, new finding this task**: `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` (proposed) is
  near-identical to the existing `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (129/132 both, same φ against
  F6) — explained by a **logical** fact (the one-shot `ctx.bthread` spawn limitation,
  `ALL_FAULTS_REACHABILITY_REPORT.md`, makes a same-user duplicate-pair hold structurally
  unreachable), not a coincidence.

## Does a feature need to be common to be useful? — explicit answer per the task's warning

**No — demonstrated by two features at opposite ends of the frequency spectrum**:
`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is rare-ish (31.8%) and the single most informative
feature measured in this entire analysis (φ=0.463). `LOAN_BLOCKED_BY_USER_ONLY` etc. are maximally
common (100%) and carry zero measured information. Frequency and information value are
empirically close to *inversely* related in this dataset, consistent with the general principle
(and the task's own instruction) that rarity alone is not disqualifying, and — the less obvious
converse, also demonstrated here — commonality alone is not qualifying either.

## What is measured vs. what remains hypothesis (explicit summary)

**Measured, high confidence** (direct replay-simulation on real data, cross-validated): all
frequency, saturation, and φ-correlation numbers in the table above.

**Logical, high confidence** (derived from reading the unmodified model code directly): the one
proven implication; the C2 unreachability explanation for P2's near-duplication.

**Hypothesis, explicitly unverified**: the mechanism behind `BOOK_LOANED_WITH_ACTIVE_HOLD`'s
reverse-direction empirical redundancy; the mechanism behind `CROSSED_LOAN_HOLD`'s size-3
Fault-Relevant anomaly; whether any of the 10 proposed features would improve actual ranking
performance if implemented and used by a real ranking function (no such function was built or
tested with these features in this task).
