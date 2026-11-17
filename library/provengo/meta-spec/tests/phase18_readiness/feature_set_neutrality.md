# Phase 18 Section 13 -- Feature-Set Neutrality Verification

Confirmed explicitly, by inspection of every new file this phase added:

- `mutant_c3_loan_filter_validation_removed_sut.py`, `c3_diagnostic_spec.py`,
  `run_c3_full_corpus_diagnosis.py`, `phase18_feasibility_gate_results.py`,
  `selector_scaling_benchmark.py`, `candidate_mutant_review.md`,
  `defect_family_independence_matrix.md` -- **none imports, reads, or references**
  `phase14b_features/` (the 13-suspicious / 5-basic feature sets) or
  `common_selection.py`'s `select_by_feature_set`/`generic_L_vector` for any
  *decision-making* purpose. `common_selection.py`'s `generic_L_vector` and
  `all_ensembles` ARE imported by `selector_scaling_benchmark.py`, but only to measure
  **raw runtime** against SYNTHETIC random feature data (seeded, unrelated to the real
  13/5 feature sets or any real trace) -- a pure computational-cost benchmark, not an
  evaluation of either feature set's quality.
- C3's acceptance (Section 3) was decided purely on oracle-observability grounds
  (point 9 of the checklist), identically applied to C1/C2 -- no feature set, Method S,
  or Method B was consulted or even computable, since this phase never scores any
  ensemble against real feature coverage.
- The feasibility-gate calculation (`phase18_feasibility_gate_results.py`) operates
  entirely on raw per-trace mutant-detection flags (DETECTED/STATE_NOT_REACHED), never
  on feature coverage. A future pool-size decision based on this analysis would apply
  identically to whichever candidate pool Method S and Method B are later asked to
  share -- per the standing Phase 15 requirement that both methods always see the same
  pool.
- Persistent, disclosed, unresolved confound (Phase 16, re-confirmed not addressed
  here): the 13-vs-5 feature-count asymmetry. Nothing in this phase changes, mitigates,
  or exploits it in either direction.
- One point carried forward from Phase 17, still open and still not evaluable without
  violating acceptance-before-outcomes: whether a future mutant's trigger condition
  could *happen* to correlate with one feature set's typical selections by chance.
  Unchanged by this phase.
