# Stage 3.5, Task 1: Complete B2 Integration

## Summary: a correct generalized adapter now exists and is wired in, but finds zero real
## candidates in the entire current trace corpus.

## What was built

`scripts/b2_generalized_adapter.py`: a `TraceObserver`-based `find_b2_chain_candidates`/
`_b2_chain_detected` pair, generalizing Stage 3's hand-derived 17-step 3-book chain
(`b2_three_book_chain.py`) into a pattern matcher over ANY trace, implementing the EXACT handoff-
chain-cycle algorithm read directly from `mutants.py`'s `add_loan`/`delete_loan`/`delete_book`
handlers (lines 89-214) -- not a paraphrase of it.

## Validation history (two real bugs caught and fixed, not hidden)

1. **Unit test against known ground truth**: `scripts/test_b2_generalized.py` hand-builds the
   exact 17-event sequence Stage 3 proved activates B2 live, and asserts the finder recovers
   exactly 1 candidate with the correct owner/surviving-book/read-index. **First version found 0
   candidates** -- debugging traced this to a missing guard: `mutants.py`'s real `add_loan` only
   creates a handoff when `successor['bookId']!=b` (the retired owner's current loan must be on a
   DIFFERENT book than the one just handed off), which my first draft omitted. After adding the
   guard, the unit test passes cleanly.

2. **Empirical scan of the real corpus, same bug caught a second way**: scanning 620 real traces
   (`scripts/b2_chain_pool_scan.py`) with the UNFIXED finder found 42 "hits" -- but every single
   one had `surviving_book == deleted_book`, a degenerate shape the real handler's own guard
   explicitly forbids (confirmed by reading `mutants.py:108` directly: `if successor and
   successor['bookId']!=b:`). This is exactly the bug the unit test had already caught; the
   corpus scan independently corroborated it from a completely different angle (real data,
   not a hand-built trace) before the fix was applied.

## Real occurrence rate after the fix: 0 / 620 (0%)

Re-running the corrected finder across the same 620-trace, 119-file corpus
(`research_analysis/`, the same universe Phase 8 scanned for its own predicates) found **zero**
naturally-occurring instances of the real 3-book-chain shape. This is a genuine, disclosed
negative result, not a failure to search hard enough: the finder is independently validated
correct (step 1 above), and the search covered every pool file in this research program's
history. B2's real precondition is evidently reachable in principle (proven live by Stage 3's
hand-crafted script) but apparently too rare/specific a choreography for natural Provengo
`bthread` sampling to produce in the ~620 traces generated so far.

## Controls

- **Positive control**: Stage 3's own live-SUT run (`data/b2_three_book_chain_result.json`,
  `real_divergence_observed: true`) -- the corrected finder recovers this exact scenario
  (`test_b2_generalized.py`, passing).
- **Negative control**: implicit in the same run -- the healthy arm's loan survives
  (`l4_present_after: true` for healthy, `false` for faulty).
- **Applicability control**: the 620-trace scan itself is the applicability evidence -- a trace
  with any other shape (including the old wrong 2-user-cross shape) correctly returns zero
  candidates from the new finder, confirmed by the corpus-wide 0/620 result not accidentally
  matching anything else.

## Integration

Wired into `scripts/evaluate_selected_ensemble_v3.py` (`STAGE_3_5_UNIFIED_PIPELINE.md`),
replacing `state_fault_adapters.py`'s `find_b2_candidates`/`_b2_detected` in a **copy** of its
`FINDERS`/`DETECTORS` dicts -- the original module is never mutated, confirmed byte-identical by
`git diff`.

## Regression (see `STAGE_3_5_REGRESSION_RESULTS.md` for full detail)

Re-ran the two real ensembles Stage 3 used for its own regression check. All 12 non-B2 faults
matched Stage 3's saved results exactly (0 unexpected mismatches, including non-trivial
`F3: REPLAY_ERROR` and `C3: DETECTED` outcomes). B2 itself changed in exactly 1 of 2 ensembles:
`v5_pool_6` flips from `NOT_DETECTED` (the OLD adapter's false-positive candidate under the wrong
2-user-cross shape) to `NOT_APPLICABLE` (correct -- the real shape genuinely isn't present in that
ensemble). This is the intended fix, not a regression.

## Status: B2 moves from D (activation proven, integration broken) to **A (oracle validated,
finder correct, generically integrated)** -- with the important caveat that "integrated" and
"ever actually fires on existing data" are different claims. B2 will report `NOT_APPLICABLE` on
every currently-generated pool until a pool happens to contain the rare 3-book choreography (or
until pools are deliberately generated with it in mind, which this task was not authorized to do
-- "do not generate large fresh pools").
