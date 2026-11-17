# Phase 18 — Final Experimental Readiness and Protocol Freeze

No S-vs-B confirmatory comparison was run. No frozen feature set, selector objective,
SUT business rule, or historical Phase 11-17 artifact was modified. No commits made
(`git status` shows only new files under this phase's own directory).

## A. Repository State

Re-verified fresh this phase (not trusted from narrative alone): `sut.py` (381 lines,
`search_loans` guards at `sut.py:302-314`, confirmed unchanged), `phase14b_features/
canonical_feature_specs.json` (untouched), `common_selection.py` (untouched, imported
read-only for a synthetic benchmark), `phase15_evaluation/` (10 pools of 10 traces
each under `fresh_pools/`, mutants N1-N3 unchanged), `phase15_evaluation/
phase16_diagnostics/`, and `phase17_sensitivity/` (`feasibility_gate.py`,
`contract_aware_oracle.py`, `defect_family_catalog.md`, `full_corpus_diagnosis_results.json`,
`phase17_report.md` — all read fresh, all unchanged).

## B. Candidate Mutant Review

Reviewed C1/C2/C3 from the actual `phase17_sensitivity/defect_family_catalog.md`
(not reconstructed from labels) against the task's 10-point checklist — see
`candidate_mutant_review.md` for the full per-point walkthrough. **C1** (GET-filter
AND/OR semantics) and **C2** (create-echo exactness) both fail point 9
(oracle-detectability): both are genuine, reachable, well-grounded business-rule
violations, but neither the historical status-only oracle nor Phase 17's
`CONTRACT_AWARE` shape/type checker can observe them — they need, respectively, a
trace-level subset-invariant check and an echo-consistency check that were never built
or frozen. **C3** (GET `/loans` filter-validation removal) passes every point —
status-only divergence, zero new oracle machinery needed.

## C. Mutant Validation

C3 implemented as `mutant_c3_loan_filter_validation_removed_sut.py` (full `sut.py`
copy; `search_loans()`'s two `parse_positive_int` guards removed; reference `sut.py`
never touched). Live-validated:
- **Smoke test**: reference returns 400 for `userId=0/-1/bad-user-id` and the `bookId`
  twins; mutant returns 200 `[]` for every one of them; both agree exactly on the
  ordinary valid-filter case (no false-positive risk).
- **Reset/repeatability**: confirmed (3 consecutive resets, all 200).
- **Real-corpus replay** (not structural inference alone): live reference-vs-mutant
  replay of the full, already-frozen 100-trace Phase 15 corpus —
  **DETECTED=37, STATE_NOT_REACHED=63** — matching an independent structural JSON scan
  exactly. C1/C2 were **not** implemented, per Section 3's own instruction not to build
  candidates already rejected on oracle-observability grounds.

## D. Defect-Family Independence

Full matrix in `defect_family_independence_matrix.md`. Four distinct, non-overlapping
mechanisms among the real confirmatory candidates: N1 (CREATE field validation), N2
(DELETE state-consistency), N3 (DELETE cross-entity guard), C3 (GET parameter
validation). M1-M5 remain historical/exploratory, kept separate as always. C1/C2
remain catalogued-only.

## E. Oracle Validation

Full checklist in `oracle_verification.md`. All 13 Phase 17 oracle tests re-run and
pass; the one real bug Phase 17 caught (`None` 2xx body silently passing) remains
fixed and regression-tested. One honest gap found on re-inspection: the oracle module
itself has no dedicated id-normalization test (id mapping happens upstream in
`replay_driver.py`, before the oracle ever runs) — a minor test-coverage note, not a
defect. No body-aware detection is claimed in this phase's own new work, since C3 never
exercises `CONTRACT_AWARE` mode at all.

## F. Pool-Size Analysis (10, 30, 50, 100)

Rather than a hypothetical rate-based projection alone, this phase **regrouped the
real, already-generated 100-trace Phase 15 corpus** into real n=30 (3 groups of 3
pools), n=50 (2 groups of 5 pools), and n=100 (all 10 pools combined) candidate-pool
sizes, and measured REAL per-trace detection for N1/N2/N3 (via Phase 17's own
instrumentation, re-run) and C3 (via this phase's live replay) at each size — see
`phase18_feasibility_gate_output.txt`. Result, using Phase 17's own predeclared bands
(`<5%`=ALMOST_IMPOSSIBLE, `>95%`=ALMOST_GUARANTEED):

| Family | n=10 | n=30 | n=50 | n=100 |
|---|---|---|---|---|
| N1 | ALMOST_GUARANTEED (every pool) | ALMOST_GUARANTEED | ALMOST_GUARANTEED | ALMOST_GUARANTEED |
| N2 | ALMOST_IMPOSSIBLE (k=0, every grouping) | ALMOST_IMPOSSIBLE | ALMOST_IMPOSSIBLE | ALMOST_IMPOSSIBLE |
| N3 | ALMOST_IMPOSSIBLE (k=0, every grouping) | ALMOST_IMPOSSIBLE | ALMOST_IMPOSSIBLE | ALMOST_IMPOSSIBLE |
| C3 | mostly SENSITIVE (7/10 real pools), 3/10 ALMOST_GUARANTEED; ALMOST_GUARANTEED under Phase 17's representative-mean convention | SENSITIVE (all 3 groups) | SENSITIVE (both groups) | SENSITIVE |

**Important correction to Phase 17's own prior reasoning** (full writeup:
`n2_rate_correction.md`): Phase 17's generator analysis used N2's **precondition-reach
rate** (3/100) as a stand-in for its detection rate, projecting it would enter
`SENSITIVE_TO_SELECTION` around n~=30. Re-examining the same underlying data this phase
shows the real **DETECTED** rate is 0/100 — in all 3 cases the precondition was
reached, the documented automatic retry trigger never actually fired within budget.
Using the real detection rate (not the precondition-reach rate), N2 is
`ALMOST_IMPOSSIBLE` at every measurable pool size, not a usable second family. This is
reported as a correction to this research program's own reasoning, not a new flaw
introduced this phase — Phase 17 had already flagged the projection as "a probabilistic
improvement, not a guarantee" (Section K); this phase replaces that hedge with the
harder, now-measured fact.

No pool-size decision was made by looking at any Method S/Method B outcome — none was
computed anywhere in this phase (Section 9 neutrality; see `feature_set_neutrality.md`).

## G. Computational Feasibility

`selector_scaling_benchmark.py` measured the frozen exhaustive
`common_selection.select_by_feature_set` objective's real runtime against synthetic
data (seeded, unrelated to real features or outcomes): n=10 → 0.004s (C(10,5)=252),
n=20 → 0.24s (15,504), n=30 → 2.11s (142,506), **n=50 measured for real → 35.3s**
(2,118,760; the pre-measurement estimate from n=30's per-combination cost was 31.4s,
confirming the extrapolation is reliable), n=100 → **estimated, not executed**,
~18.6 minutes (75,287,520). No faster *exact* algorithm for this specific
sorted-tuple-maximization objective was found or validated within this phase's time
budget — an earlier draft claimed a "branch-and-bound" variant but on inspection
performed no actual pruning and has been removed from the deliverables rather than
reported as a validated speedup that doesn't exist. **Practical conclusion**: exhaustive
search remains tractable through at least n=50 (real, measured, <1 minute); n=100
would need either tolerating an ~18-minute run or a compiled/vectorized
reimplementation of the identical objective — neither built nor required by anything
else in this phase's findings, since the gate doesn't pass at any of these sizes
anyway (see H).

## H. Feasibility Gate

Requirement: ≥2 independent families in `SENSITIVE_TO_SELECTION`, using real measured
detection data, thresholds predeclared by Phase 17 before this phase ever measured C3.

**Result: FAILS at n=10, n=30, n=50, and n=100 alike** — in every real grouping tested,
exactly **one** family (C3) reaches `SENSITIVE_TO_SELECTION`; N1 is always saturated;
N2 and N3 both have a real, measured zero detection rate at every size tested (not
merely "rare" — literally zero detections in 100 real traces for either). One family
is never enough to satisfy the ≥2 requirement regardless of pool size. Full output:
`phase18_feasibility_gate_output.txt`, locked in by `test_phase18_readiness.py`'s
`TestC3RealMeasuredFeasibility` as a regression test.

## I. Frozen Protocol

**Not produced.** Per Section 12's own conditional ("If the feasibility gate passes,
create a machine-readable protocol..."), no protocol is frozen, since the gate fails.

## J. Test Results

229/229 total, 0 failures, exact commands in `REPRODUCIBILITY.md`:
55 (mutation_pilot) + 40 (ranking_eval) + 18 (phase12_diagnostics) + 14
(phase13_diagnostics) + 38 (phase14b_features) + 14 (phase15_evaluation) + 6
(phase16_diagnostics) + 27 (phase17_sensitivity) + **17 (phase18_readiness, new)**.
All historical suites re-run and confirmed unaffected; no historical test file
modified.

## K. Remaining Threats to Validity

- C3 alone is not sufficient to run a meaningful two-family confirmatory comparison —
  the central, now sharply-defined blocker.
- C1/C2 remain the most concrete path forward, but require building and
  independently validating new oracle capability (a trace-level subset-invariant check
  for C1, an echo-consistency check for C2) that this phase deliberately did not build,
  per Section 3's own rule against implementing a candidate in the same phase that
  decides its acceptance.
- The mechanism behind *why* N2/N3's triggers are so rare (not just their
  preconditions) remains unexplained — this phase measured the real rate more
  carefully but did not investigate the scheduler internals behind it (same scope
  boundary Phase 17 already drew).
- The persistent 13-vs-5 feature-set-cardinality confound is untouched, as always.
- C3's own real per-pool behavior is not perfectly uniform (7/10 real n=10 pools
  sensitive, 3/10 already saturated) — a real, disclosed source of between-pool
  variance for any future experiment using it, not a defect in the family itself.
- n=100's computational-feasibility figure is an estimate, not an executed
  measurement (cross-validated against n=50's real/estimated agreement, but not
  itself run).

## L. Next Phase Decision

**`FEASIBILITY_GATE_FAILED`.**

Minimum necessary remaining work, now narrower and more concrete than Phase 17 could
state: implement and independently validate ONE new oracle capability — either C1's
trace-level subset-invariant check or C2's echo-consistency check — then re-run this
same feasibility analysis with that family added alongside C3. Pool-size increases
alone, the path Phase 17 believed was open via N2, are **not** a viable route on their
own given this phase's corrected, real-data finding that N2's actual detection rate is
zero, not merely rare. This is a strictly narrower, more falsifiable blocker than
Phase 17 left behind (one new oracle check, not an open-ended "more infrastructure
work"), consistent with the task's own closing instruction to identify the precise
blocker without inventing a favorable result.
