# Bug Detection Evaluation — Experiment Design (design only, nothing executed)

Branch `parameter-coverage-redesign` @ `5e637c6` (verified unchanged before and after this design
task). Read-only throughout: no production code, ranking formula, CTD/State definition, or
mutation-testing file was modified. No new mutant was generated or executed. Nothing staged,
committed, pushed, or merged. `master` unchanged at `44adbe9`; research backup unchanged at
`ece67d7`.

**This is the first time this research track has been authorized to read the mutation-testing
tree** (`mutation_pilot/`, `ranking_eval/`, `phase12_diagnostics/` through `phase22_final_experiment/`).
Everything in §2 below is a read-only inspection of another researcher's existing, historical work
- clearly marked as such throughout, never modified, never reused as if it were new evidence
produced by this track.

## 1. Research questions and hypotheses

**Primary question**: do ranking functions that select more balanced/diverse ensembles (the
"balance-seeking" cluster found in `ranking_eval_ensemble3/CROSS_EVALUATION.md`:
`mink3`, `mink5`, `hy2ProfileBLinear`, `hy3ProfileALog`) detect more real business-logic defects
than coverage-only functions (`combinedCoverageFunctionV3`, `mink2`)?

**H1 (primary)**: the balance-seeking cluster's selected ensembles achieve a higher mutation
detection rate than the coverage-only comparators, on a mutant set both groups are compared
against fairly (same mutants, same budget).

**H0**: no detectable difference - consistent with the ensemble-size-5 ranking campaign's own
finding that coverage saturates trivially at that scale (`ranking_eval_post_fuzzing/EXPERIMENT_RESULTS.md`),
it is equally plausible that mutation detection also saturates and shows no difference, exactly as
happened to the *other* researcher's own M1-M5/N1-N3/C1-C2 mutants historically (§2.3).

**Explicitly out of scope** (per the task's own integrity rule, carried over from both completed
ranking campaigns): no claim is made that a higher ranking *score* or more *diverse* ensemble
selection implies better bug detection - that is exactly the open question this design is for, not
an assumption baked into it.

## 2. Mutation-testing infrastructure — read-only inspection

### 2.1 What exists (complete inventory, verified by listing the filesystem, not by narrative)

**11 mutant SUT files exist**, across three historical lineages:

| Mutant | Location | Mechanism (read from the file's own header/diff against `sut.py`) |
|---|---|---|
| M1 | `mutation_pilot/mutant_m1_loan_overflow_sut.py` | `add_loan()`: missing user-side check for a second loan on a *different* book (loan exclusivity bypass) |
| M2 | `mutation_pilot/mutant_m2_delete_user_hold_sut.py` | `delete_user()`: hold-side disjunct of the compound-OR delete guard removed (deletes a user with an active hold but no loan) |
| M3 | `mutation_pilot/mutant_m3_delete_book_hold_sut.py` | `delete_book()`: same pattern as M2, for books |
| M4 | `mutation_pilot/mutant_m4_hold_cap_sut.py` | `add_hold()`: adds an *unjustified* restriction (rejects a legitimate second hold on the same book) - opposite mutation direction from M1-M3 |
| M5 | `mutation_pilot/mutant_m5_loan_nonexistent_book_sut.py` | `add_loan()`: missing existence check for the referenced user/book |
| N1 | `phase15_evaluation/mutant_n1_empty_title_accepted_sut.py` | accepts an empty book/user title that should be rejected |
| N2 | `phase15_evaluation/mutant_n2_delete_loan_noop_sut.py` | `delete_loan()` becomes a no-op (returns success but doesn't actually delete) |
| N3 | `phase15_evaluation/mutant_n3_hold_delete_blocked_by_loan_sut.py` | `delete_hold()` incorrectly blocked when an unrelated loan exists |
| C1 | `phase19_oracle_completion/mutant_c1_loan_filter_or_semantics_sut.py` | `GET /loans?userId=&bookId=` combined-filter AND-vs-OR semantics |
| C2 | `phase19_oracle_completion/mutant_c2_create_echo_normalized_sut.py` | create-title/name echo normalization (strips whitespace that the reference preserves byte-for-byte) |
| C3 | `phase18_readiness/mutant_c3_loan_filter_validation_removed_sut.py` | `GET /loans` `userId`/`bookId` query-parameter validation (`parse_positive_int`) removed |

M1-M5 were used by the earlier `ranking_eval/` Phase 10B/11A/11B track (`PROTOCOL_PHASE11B.md`
confirms this mapping directly: "M1 (loan exclusivity)... M2 (delete-user drops hold check)...
M5 (loan created referencing a nonexistent book)"). N1-N3/C1-C3 were used by the later, more
rigorously vetted Phase 14B-22 track, culminating in `phase22_final_experiment/phase22_report.md`
- **this is the authoritative historical verdict**, and it is a *null result for the other
researcher's own question*, not a resource for picking good mutants, which is why §2.3 below
re-derives usability from scratch for *this* track's purposes rather than inheriting that verdict
wholesale.

None of `sut.py` itself has changed since these mutants were written (the single-event-actions
migration only touched the Provengo client side - `interfaces.library.js`, `dal.js`,
`lib_stories.js`, `ensemble-code.js` - never `library/sut/sut.py`), so **every mutant SUT file is
still a byte-for-byte-meaningful mutation of the current reference `sut.py`** on the SUT side.
The open question is entirely whether the *Provengo-side generator* can still produce a request
that reaches/triggers each mutant - checked directly below, not assumed.

### 2.2 Compatibility with the single-event-actions architecture — checked per mutant, not generally

Verified by direct inspection of the current `spec/js/interfaces.library.js` and `lib_stories.js`
(both already read-only elsewhere in this session; re-confirmed fresh for this task):

| Mutant | Trigger mechanism required | Still generated today? | Evidence |
|---|---|---|---|
| M1 | A second `createLoan` for a user who already has a different book on loan, expecting 400 | **Yes** | `tryToCreateLoanAndExpectError(userId, bookId)` (interfaces.library.js:466) still exists, with the exact rejection reason "the book or the reader already has a loan" |
| M2 | `deleteUser` on a user with an active hold but no loan, expecting 400 | **Yes** | `tryToDeleteUserAndExpectError(id)` exists; `deleteUser`'s rejection path still covers the hold-blocks-delete business rule |
| M3 | `deleteBook` on a book with an active hold but no loan, expecting 400 | **Yes** | `tryToDeleteBookAndExpectError(id)` (interfaces.library.js:341) still exists, rejection reason literally "the book is on loan or on hold" |
| M4 | A second, legitimate `createHold` on a book that already has one active hold, expecting success (201) | **Likely, unconfirmed** | `createHold` is a normal positive-path operation and nothing in the migration specifically restricts holds-per-book generation, but this needs a direct trace check (no `tryToCreateHold...` negative-test variant exists for this case *by design* - it's a positive-path scenario) before being relied on |
| M5 | `createLoan` referencing a nonexistent user or book, expecting 400 | **Yes** | `tryToCreateLoanWithNonexistentUserAndExpectError`/`...WithNonexistentBookAndExpectError` (interfaces.library.js:470/474) still exist |
| N1 | A `createBook`/`createUser` call with an **empty** title/name | **No - confirmed obsolete** | `bookTitle(id)` / `userName(id)` (`lib_stories.js:29-30`) now return a single fixed, always-non-empty string (`"Book title " + id`); no call site anywhere passes any other value. The old fuzzing/variant layer that generated an empty-title edge case is gone. |
| N2 | A normal, successful `deleteLoan`, then a state check expecting the loan to be gone | **Yes** | `deleteLoan`/`verifyLoanAbsent` are both still normal, always-generated operations |
| N3 | A normal, successful `deleteHold` while an unrelated loan exists | **Yes** | `deleteHold` is still a normal, always-generated operation; no fuzzing dependency |
| C1 | A combined `GET /loans?userId=X&bookId=Y` where neither single-field filter set is a subset of the other | **Yes** | `verifyLoanExists`/`verifyLoanAbsent` (interfaces.library.js:500-518) still send combined `userId`+`bookId` GET requests on every invocation, using well-formed ids - exactly the catalog's own cited reachability evidence, independently re-confirmed here |
| C2 | A `createBook`/`createUser` call with a deliberately space-padded, valid title/name | **No - confirmed obsolete** | Same evidence as N1: `bookTitle`/`userName` produce one fixed string, no space-padded variant exists anywhere |
| C3 | `GET /loans?userId=<non-numeric\|0\|negative>` | **No - confirmed obsolete** | Exhaustively grepped every `readSutList`/GET-/loans call site: all use `sutUserIdRef`/`sutBookIdRef`, which only ever produce well-formed numeric id references (real or deliberately-nonexistent-but-numeric), never a malformed string/zero/negative value. The old "invalid-id fuzzing calls" the catalog cited as this mutant's reachability evidence no longer exist. |

**Bottom line: 7 of 11 mutants are confirmed still reachable under the new architecture (M1, M2,
M3, M5, N2, N3, C1); 3 are confirmed obsolete (N1, C2, C3) - all three sharing the identical root
cause of depending on the removed fuzzing/variant-generation layer's deliberate edge-case value
generation; 1 (M4) is probably reachable but unconfirmed, needing a direct trace check before
being relied on.**

### 2.3 Are the mutations meaningful business-logic faults, or obsolete fuzzing artifacts?

All 11, by construction, mutate genuine business-logic code paths in `sut.py` (delete guards,
existence checks, hold-cap logic, filter semantics, echo/validation behavior) - none of them is
itself "a fuzzing mutant" in the sense of mutating request-generation code. The obsolescence found
in §2.2 is about *reachability* (can the current generator still produce the triggering request),
not about whether the *mutation itself* represents a real fault - N1/C2/C3 would still be real
bugs if triggered, they are simply no longer triggerable by this generator as it exists today.

### 2.4 Can existing mutation *results* be reused, or is new evaluation required?

**New evaluation is required; the existing results cannot be reused directly**, for two
independent reasons, found by inspecting the actual historical numbers, not assumed:

1. **Different research question.** The historical results (`phase22_final_experiment/phase22_report.md`
   §F-I) measure Method S (13 suspicious state features) vs. Method B (5 basic state features)
   under one frozen symmetric lexicographic-MIN selector - not any of this track's 6 candidate
   *ranking functions* (`mink2/3/5`, `hy2`/`hy3`, `combinedCoverageFunctionV3`), which were never
   evaluated for mutation detection by the other researcher at all.
2. **Saturation, independent of architecture.** Phase 19's own saturation table
   (`phase19_oracle_completion/phase19_report.md`) found, under the *old* architecture already:
   N1 and C2 "ALMOST_GUARANTEED" (too common - detected regardless of ensemble choice), N2/N3
   "ALMOST_IMPOSSIBLE" (too rare - essentially never reached), C1 similarly non-eligible in
   practice, and **only C3 was judged "eligible"/usable** ("SENSITIVE in 6/10 pools") - and C3 is
   now confirmed obsolete (§2.2). **Every mutant the other researcher's own rigorous methodology
   found usable is now unreachable; every mutant still reachable today was already found too
   saturated or too rare to be discriminating, under the old architecture, at ensemble size 5.**

This is the single most important finding of this design task, and it converges with this track's
own, independently-obtained result: **ensemble size 5 was already shown (in
`ranking_eval_post_fuzzing/HARDER_EXPERIMENT_DESIGN.md`) to be too easy to separate ranking
functions on coverage; this section now shows, from a completely independent methodology and
researcher, that ensemble size 5 was also too easy (or too hard, for the rare-trigger mutants) to
separate *anything* on mutation detection.** This is exactly why §5 below proposes running the
bug-detection comparison at ensemble size 3 (already validated as feasible and meaningfully
harder, `ranking_eval_ensemble3/`), not size 5 - both research threads now point at the same fix.

M1-M5 were never run through this same rigorous saturation methodology at all (they predate
Phase 17's saturation framework; `PROTOCOL_PHASE11B.md`'s own comparison is about feature-set
selection, not mutant saturation). **Their saturation status is genuinely unknown**, not
confirmed-bad - re-measuring it (cheaply, as a Task 0 step, before any 6-function comparison) is
part of the protocol below, not assumed either way.

### 2.5 Replay/execution infrastructure compatibility

`mutation_pilot/replay_driver.py`'s core event-handling logic reads `method`, `url`, `body`,
`data.get("parameters")` and `lib` - **these are exactly the current single-event-actions field
names**, already confirmed throughout this whole research program. The only reference to the old
`data.model.name` field (line 270) is inside a *logging-only* detail dict for out-of-scope events,
guarded by `(data.get("model") or {}).get("name")` - it degrades gracefully to `None` under the
new shape rather than crashing. **The replay driver itself needs little to no modification** to
run against single-event-actions traces; what needed re-assessment was reachability of each
mutant's *trigger*, not the replay mechanism, which this inspection separates clearly.

### 2.6 Ownership/ambiguity flags

Nothing found during this read-only inspection was ambiguous or appeared to be mid-edit by someone
else - every file inspected has a stable mtime from the `ece67d7` research-backup commit and
reads as complete, finished work (each phase report ends with a clear "FINAL_EXPERIMENT_COMPLETED"
or equivalent closing marker). No file was modified, moved, deleted, or reorganized by this task.

## 3. Candidate ranking functions and rationale (grounded in this track's own completed evidence)

| Function | Role | Why selected (cite the specific finding, not just an assertion) |
|---|---|---|
| `mink3RankingFunction` | Balance-seeking | `ranking_eval_ensemble3/CROSS_EVALUATION.md` Finding 1: as a selector, imposes ~0% regret on every other function (including the coverage-only ones) on all 3 pools - its optimum is a superset-compatible choice, not an orthogonal one |
| `mink5RankingFunction` | Balance-seeking | Same evidence; additionally, selects the **identical** physical ensemble to `mink3` in every one of the 3 pools (`CROSS_EVALUATION.md` Finding 2) - included as a near-duplicate check: does genuinely identical ensemble selection also mean identical detection, or does it still differ? |
| `hy2ProfileBLinearRankingFunction` | Balance-seeking | Same ~0% mutual-regret cluster; the one function in this cluster whose own selection sometimes (pools 2-3) diverges slightly from `mink3`/`mink5`'s literal ensemble (`CROSS_EVALUATION.md` Finding 2) - tests whether that small divergence matters for detection |
| `hy3ProfileALogRankingFunction` | Balance-seeking | Same cluster; `FINAL_RECOMMENDATIONS.md` (ensemble-size-5 campaign) independently flagged `hy3` as showing real, non-saturated score variance worth further evaluation |
| `combinedCoverageFunctionV3` | Production baseline | The function actually shipped/used by default - any bug-detection recommendation must be stated relative to this baseline, not in a vacuum |
| `mink2RankingFunction` | Coverage-oriented comparator | `ranking_eval_post_fuzzing/FINAL_RECOMMENDATIONS.md` identified `mink2` as "the most behaviorally distinct, best-behaved alternative" among the coverage-saturating functions at ensemble size 5; `ranking_eval_ensemble3/RESULTS.md` §2 confirms it is the one coverage-only-block function that correlates strongly (r=0.87-0.90) with the balance-seeking cluster rather than with `ws1`/`iw2`/production - a useful "bridge" comparator, distinct from simply re-running the near-identical `ws1Balanced`/`iw2ProfileB`/production trio again |

`ws1BalancedRankingFunction` and `iw2ProfileBRankingFunction` are deliberately excluded from this
6-function set: both campaigns found them statistically indistinguishable from
`combinedCoverageFunctionV3` (r≈1.0 at ensemble size 3; always tied at the exhaustive optimum at
both ensemble sizes) - including them would not add a materially different comparison point.

## 4. Fair-comparison design

- **Same mutant set, same pools, same budget for every function** - no function sees a mutant or
  pool another doesn't.
- **Reuse the three already-verified 10-trace pools** (`ranking_eval_post_fuzzing/pools/pool{1,2,3}.json`,
  read-only) for continuity with both completed ranking campaigns, plus run at **both ensemble
  size 5 and size 3** - size 5 to directly extend the existing ranking evidence, size 3 because
  §2.4 shows it is likely necessary to avoid repeating the other researcher's own saturation
  problem.
- **Mutant selection is fixed before any ranking function is run against it** (see §7 bias
  section) - never chosen or filtered based on which function detects it.
- **Budget**: each function gets the same number of ensemble-selection repetitions (3, matching
  both completed campaigns) and is evaluated against the identical mutant replay for its own
  selected ensemble - no function gets extra replay attempts or a different oracle.

## 5. Proposed experimental protocol

**Task 0 (prerequisite, before the 6-function comparison, not yet run):** re-measure saturation
for the 7 confirmed-reachable mutants (M1, M2, M3, M5, N2, N3, C1) plus M4 (pending its
reachability confirmation) under the *current* architecture, at *both* ensemble size 5 and 3, on
the 3 existing pools - mirroring Phase 17-19's own `TRIGGER`/`DETECTED`/ensemble-saturation
methodology exactly, so results are comparable to that historical baseline rather than a new,
incommensurable metric. This determines which of these 7-8 mutants are actually discriminating
*now*, before spending any budget comparing ranking functions against mutants that turn out to
still be saturated.

**Main comparison** (pending Task 0's outcome and separate approval, consistent with "do not
generate or execute new mutations yet"): for each of the 6 candidate functions, for each
non-saturated mutant surviving Task 0, for each pool, for each ensemble size (5 and 3), 3
repetitions: select the ensemble via the real CLI (exactly as both completed campaigns did),
replay it against both the reference SUT and the mutant SUT via `replay_driver.py` (lightly
re-verified per §2.5, not rewritten), record the oracle outcome per trace and per ensemble.

## 6. Metrics and statistical analysis

- **Mutation detection rate**: fraction of (pool x repetition) cells where the selected ensemble
  detects a given mutant, per function.
- **Unique mutants detected**: count of distinct mutants a function's ensembles ever detect,
  across all pools/reps - distinguishes breadth from depth.
- **Mutants detected per ensemble**: mean count per single selected ensemble - a within-ensemble
  density measure the per-mutant rate alone doesn't capture.
- **Detection consistency across repetitions**: same construction as
  `ranking_eval_ensemble3/selection_stability.csv` (nUniqueEnsembles, nUniqueScores) extended with
  a detection-outcome column - already-built, reusable machinery.
- **Cost/execution budget**: real CLI invocations + real replay executions per function, tracked
  explicitly (both completed ranking campaigns already log this via their `experiment_driver.log`
  pattern - reused as-is).
- **Statistical analysis**: given n=3 pools x 3 reps = 9 samples per function per mutant (matching
  both completed campaigns' own acknowledged power limits), this follows the same established
  practice: descriptive statistics only (mean/std, paired per-pool comparison where applicable),
  no significance testing claimed, explicit non-equivalence-claims on null results - exactly
  `phase22_final_experiment/phase22_report.md` §G's own documented handling of a degenerate/tied
  result, reused deliberately rather than reinvented.

## 7. Threats to validity

- **Mutant scarcity**: even after Task 0, at most 7-8 mutants are available, all pre-existing and
  all concentrated on a small, specific set of business rules (loan/hold delete guards, existence
  checks, filter semantics) - this cannot support a claim about "bug detection" broadly, only
  about these specific defect classes, exactly as `phase22_final_experiment/phase22_report.md`
  §K already disclosed for its own narrower study.
- **Single small SUT**: inherited from the entire prior research program; the other researcher's
  own final recommendation (`phase22_report.md` §M) was to move to a second, richer CRUD system
  if continuing to mine this question, which this design does not do (out of scope here).
- **No verified seed control** (carried from both ranking campaigns): repeated CLI invocations on
  the same pool are not guaranteed identical in which specific ensemble they return, even when
  the score ties.
- **Saturation risk persists even at ensemble size 3**: `ranking_eval_ensemble3`'s own exhaustive
  analysis showed size 3 roughly halves coverage saturation, not eliminates it - Task 0's
  re-measurement, not an assumption, determines whether this is enough for these specific mutants.

## 8. Avoiding bias in mutant selection

1. **Fixed set, decided before any function-vs-mutant result exists** - the 7-8 candidate mutants
   in §2.2/§2.4 were selected purely by *reachability under the current architecture*, verified by
   direct code inspection, with zero reference to which ranking function would detect which
   mutant. This document was written before any mutant was re-run against any of the 6 functions.
2. **No mutant is added, dropped, or re-weighted after seeing partial results** - Task 0's
   saturation re-measurement decides inclusion *before* the main comparison begins, using the
   same pre-registered saturation thresholds the other researcher's Phase 19 methodology already
   established (not a new, ad hoc threshold invented to favor an outcome).
3. **Every function is evaluated against the full surviving mutant set, never a subset** (§4) -
   no function is ever compared against an easier or harder slice of mutants than another.
4. **The "balance-seeking vs. coverage-only" framing itself is stated as the hypothesis under
   test, not the conclusion** - `combinedCoverageFunctionV3` (production) and `mink2` (the
   coverage-only comparator) are included specifically so a finding of "no difference" is a live,
   reportable possible outcome, not a result the design silently forecloses.

## 9. Expected computational cost

- **Task 0** (saturation re-measurement, 7-8 mutants x 2 ensemble sizes x 3 pools x a small
  number of replay-only runs, no new real-CLI ensemble selection needed beyond what both completed
  campaigns already produced - `ranking_eval_post_fuzzing/raw_ensembles/` and
  `ranking_eval_ensemble3/raw_ensembles/` already hold the real selected ensembles for 2 of the
  6 candidate functions at both sizes): primarily replay-execution cost (fast, HTTP-only, no
  genetic search), on the order of minutes, not hours.
- **Main comparison** (pending Task 0 + separate approval): 6 functions x 3 pools x 2 ensemble
  sizes x 3 reps = up to 108 real CLI ensemble-selection executions (36 of which - the
  `combinedCoverageFunctionV3`/`mink2`/`mink3`/`mink5`/`hy2`/`hy3` size-5 and size-3 runs already
  completed in the two prior campaigns - **can be reused directly**, since this design's ensembles
  are the same functions/pools/sizes already run; only the mutant *replay* against those
  already-selected ensembles is new work). Estimated new real-CLI cost: potentially as low as 0
  additional CLI executions if Task 0 confirms the existing selected ensembles are sufficient;
  the replay/oracle-checking step itself is cheap (HTTP-only, no genetic search) regardless.

## 10. Required infrastructure changes

- **None required for the replay mechanism itself** (§2.5) - `replay_driver.py` already speaks
  the current event shape.
- **A small adapter is needed** to run `replay_driver.py` against this track's own
  `raw_ensembles/*.json` files (currently shaped for the ranking campaigns' own analysis, not
  for mutation_pilot's existing harness) - a translation/wrapper script, not a rewrite of either
  side.
- **Task 0's saturation measurement** needs a small new script mirroring
  `phase19_oracle_completion`'s own methodology, parameterized for ensemble size (5 or 3) and this
  track's pools - new code, but a close adaptation of already-proven, read-only-inspected logic,
  not a new design.

## Summary: does the existing evidence measure ranking-function effectiveness, or only validate correctness?

Restated from `ranking_eval_post_fuzzing/HARDER_EXPERIMENT_DESIGN.md`, now reinforced by this
task's mutation-infrastructure inspection: **the existing ranking-function evidence (both
completed campaigns) primarily validates implementation correctness, not bug-detection
effectiveness** - and this task's finding that the other researcher's own historical
mutation-testing results are likewise dominated by saturation (at the one mutant they found
usable, which is now obsolete anyway) means **no existing evidence, from either research track,
yet measures bug-detection effectiveness for any of these 6 ranking functions.** That measurement
is exactly what Task 0 + the main comparison above are designed to produce - not yet run, pending
approval.
