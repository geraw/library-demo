# Phase 11B Frozen Experimental Protocol

Written and committed to disk BEFORE any fresh trace was generated or any detection
outcome was observed. If anything below is later found to need correction, the
correction will be documented explicitly in the final report, with affected results
clearly distinguished -- this file itself is not edited retroactively.

## Ranking (frozen, unchanged from Phase 11A -- NOT redesigned this phase)

CORE features (7): MULTI_USER_BOOK_RELATIONS, USER_WITH_TWO_BOOKS, HOLD_WITHOUT_LOAN,
LOAN_BLOCKED_VIA_USER_ONLY, LOAN_BLOCKED_VIA_BOOK_ONLY, BOOK_LOANED_WITH_ACTIVE_HOLD,
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS. DELETE_BLOCKED_BY_HOLD_ONLY excluded (proven implied
by HOLD_WITHOUT_LOAN). LOAN_BLOCKED_VIA_BOTH is the secondary tiebreaker B(E), not part
of the primary tuple.

c_i(E) = number of E's 5 traces whose independently-reconstructed ground-truth feature
set contains feature i. L(E) = ascending-sorted 7-tuple of c_i(E) over CORE.
B(E) = c_LOAN_BLOCKED_VIA_BOTH(E). R(E) = (L(E), B(E)), compared lexicographically,
larger preferred.

## Methods (identical to Phase 11A)

- A: R(E) (frozen MIN ranking above).
- B: breadth(E) = count of CORE features with c_i(E) >= 1.
- C: sum_i c_i(E) over CORE (total repeated coverage).
- D: uniform random 5-trace ensemble, seed=42, 2000 draws per pool, report mean+spread.
- E: production ranking, reimplemented exactly as ensemble-code.js's
  distinctStateFeaturesHit/STATE_FEATURES.length*100, read from ACTUAL EMITTED MARKERS
  (not ground truth) over the real 6-feature STATE_FEATURES list -- included only if
  faithfully computable from available data (it is: markers are captured during replay
  exactly as in Phase 11A).

## Tie-break (frozen, identical to Phase 11A)

Primary: prefer the ensemble with the LOWEST sum of trace_index (deterministic,
mutation-blind, fixed before any detection outcome is observed). Ensemble selection is
computed from score_fn + tiebreak_fn ALONE; detection outcomes are looked up only after
selection, enforced in code and covered by a regression test (mirrors Phase 11A's
`test_select_by_ignores_mutant_field_entirely`).

## Mutant set (frozen for this phase, see Stage 11B.1 audit in the final report)

M1 (loan exclusivity, port 23251) -- UNCHANGED from Phase 10B. Historically circular
with the loanCap feature-design lineage; reported separately per Phase 11A's finding.
M2 (delete-user drops hold check, port 23252) -- UNCHANGED.
M3 (delete-book drops hold check, port 23253) -- UNCHANGED, same family as M2.
M4 (hold-cap addition, port 23254) -- UNCHANGED.
M5 (loan created referencing a nonexistent book, port 23255) -- NEW this phase. Removes
sut.py:259-260's book-existence check in add_loan. Verified reachable: 74/90 existing
traces contain a real-user + fake-nonexistent-book loan POST expecting 400. Smoke-tested
against the live reference (400) and mutant (201) before acceptance.

Defect families (M2+M3 count as ONE family, per Phase 7/8/10B/11A):
  F1_loan_exclusivity: [M1]  (historically non-independent, reported separately)
  F2_deletion_guard: [M2, M3]
  F3_hold_multiplicity: [M4]
  F4_referential_integrity: [M5]  (NEW)

## Candidate pools

Ensemble size: 5. Candidate pool size: 10 traces per pool (C(10,5)=252, exhaustive).
Max trace length: 80 (matches all prior phases).

**Predeclared fresh-pool count: 5 independent pools.** Reasoning, recorded before any
generation: each pool requires 10 fresh traces, each replayed against the reference AND
5 mutants (6 targets total) = 60 full-trace replays per pool, 300 for 5 pools, plus
ranking enumeration (5 x 252 = 1260 ensemble scores per method, cheap/offline). This is
judged a realistic, honestly-completable target in this session while still being a
materially larger independent check than a single pool. If execution has to stop short
of 5 completed pools due to real time/resource limits, the planned (5) and actually-
completed count will be reported separately in the final report, per the task's
explicit instruction -- a partial run will not be presented as the full planned
experiment.

Output paths: `library/provengo/products/coverage-experiments/phase11b_fresh_pool{1..5}.json`
(new, non-colliding with any existing file -- verified before generation).

## Oracle

Identical to Phase 10A/10B: per-event actual HTTP status vs. the trace's own recorded
`expectedResponseCodes`. Applied identically to reference and every mutant, including M5
(a pure status-code flip, 400 vs 201 -- no new oracle machinery required).

## Classification

DETECTED / NOT_DETECTED / INCONCLUSIVE / INVALID_BASELINE, exactly as defined in
`run_phase10b_batch.py`'s `classify()` (reused unmodified).

## Metrics

D_mutant(E) in [0,5] (union of mutants detected by E's 5 traces -- range widened from
Phase 11A's [0,4] because of M5). D_family(E) in [0,4] (M2/M3 collapsed to one family).
Primary scientific interpretation: D_family. Per-mutant and per-family detection also
reported individually. M1 reported both included and excluded (Stage/Section I).

## Statistics

Independent pools (not enumerated ensembles) are the unit of replication. With n=5 (or
fewer, if execution falls short), no p-value will be computed or implied -- descriptive
paired per-pool comparisons, means, and explicit uncertainty only, exactly as Phase 11A.

## Random seed

Method D: Python `random.seed(42)`, 2000 draws per pool, sampling without replacement
within each draw (5 distinct trace indices from that pool's 10).

## Exclusion / failure handling

A trace with INVALID_BASELINE for any target is retained in the record (never silently
dropped) and excluded only from that specific target's detection computation, consistent
with Phase 10B. If this occurs for 0 traces (the Phase 10B precedent), it will be
reported as 0, not omitted.
