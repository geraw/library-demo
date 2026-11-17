# Phase 19 -- Contract Oracle Completion and Final Feasibility Gate

No S-vs-B confirmatory comparison was run. No frozen feature set, selector objective,
SUT business rule, the historical `HISTORICAL_STATUS_ONLY` oracle, or any historical
Phase 11-18 artifact/dataset/mutant implementation was modified. No commits made
(`git status` shows only new, untracked files under `phase19_oracle_completion/`).

## A. Repository State

Re-verified fresh: `sut.py` (381 lines; `search_loans` at lines 296-320, `add_book`
at 183-196, `add_user` at 133-145 -- all unchanged), `phase17_sensitivity/
contract_aware_oracle.py` (unchanged, read-only, not imported by anything new this
phase), `phase17_sensitivity/feasibility_gate.py` (unchanged, imported read-only),
`phase17_sensitivity/defect_family_catalog.md` (C1/C2 definitions read directly from
here, not reconstructed from labels), `phase18_readiness/` (`c3_full_corpus_diagnosis_
results.json`, `mutant_c3_...sut.py` -- unchanged), `phase15_evaluation/fresh_pools/`
(10 pools x 10 traces, unchanged, real corpus used for this phase's measurements).

## B. Candidate Mutant Review

Full 10-point checklist for C1 and C2 in `candidate_mutant_review.md`. Both pass every
validity/independence/observability point. Neither candidate was rejected on validity
grounds -- the prior FEASIBILITY_GATE_FAILED blocker was specifically "no oracle
capability to observe these," which this phase resolved (Section C/E below).

## C. Mutant Validation

Both implemented as full `sut.py` copies with a single, minimal, localized change
each (diffs in `REPRODUCIBILITY.md`'s companion files; `mutant_c1_loan_filter_or_
semantics_sut.py` changes only the combined-filter branch of `search_loans`;
`mutant_c2_create_echo_normalized_sut.py` adds one `.strip()` call each to `add_book`/
`add_user`). Live-validated:
- **C1 smoke test**: reference returns `[]` for a combined filter matching no loan on
  both fields; mutant returns both partially-matching loans (a real, confirmed
  superset). Single-filter requests agree exactly between reference and mutant.
- **C2 smoke test**: reference echoes `" Padded Title"` unchanged; mutant returns
  `"Padded Title"` (stripped). Both return 201 -- confirmed, no status-code symptom
  exists for C2 at all, exactly as catalogued.
- **Reset/repeatability**: confirmed (3 consecutive resets, both mutants, all 200).
- **New oracle checks demonstrated catching the real divergence, live** (not just on
  synthetic fixtures): `check_combined_loan_filter_subset` flags 2 violations on the
  real C1 mutant response, 0 on the real reference response; `check_echo_consistency`
  flags 1 violation on the real C2 mutant response, 0 on the real reference response.

## D. Defect-Family Independence

Updated matrix: `defect_family_independence_matrix.md`. Six genuinely distinct
real-confirmatory mechanisms now exist in total across this research program (N1, N2,
N3, C1, C2, C3) -- no two represent the same underlying invariant.

## E. Oracle Validation

Full checklist: `oracle_verification.md`. `HISTORICAL_STATUS_ONLY` confirmed
byte-for-byte unchanged (the file implementing it was read, never edited). The two
new checks are additive, narrowly scoped (silent outside their own applicability
condition), never compare dynamically-generated ids, and are independently tested
both synthetically (21 unit tests) and live (both smoke-test classes, against real
server responses, not fixtures).

## F. Real Detection Frequency (Section 3's core requirement: actual detections, not
precondition proxies)

Live replay of the full, real, already-frozen 100-trace Phase 15 corpus against both
new mutants (not structural inference):

| Family | STATE_NOT_REACHED | TRIGGER_EXECUTED_NO_DIVERGENCE | DETECTED |
|---|---|---|---|
| C1 | 59 | 41 | **0** |
| C2 | 13 | 0 | **87** |

C1's trigger (a combined-filter GET) occurs often (41/100) but the genuinely
distinguishing precondition (a loan matching only one of the two filters) never
co-occurred with it in this real corpus -- 0 real detections, not merely "rare."
C2's trigger coincides with its precondition and is nearly universal (87/100) -- the
mutant is almost always exercised AND always diverges when it is (0 traces show
TRIGGER_EXECUTED_NO_DIVERGENCE for C2 -- whenever the padded-title create happens,
the mutant always strips it, deterministically).

## G. Feasibility Gate (real per-pool data, Phase 17's own thresholds, unmodified)

Full output: `phase19_feasibility_gate_output.txt`. Using `P(detect)=1-C(10-k,5)/
C(10,5)`, `<5%`=ALMOST_IMPOSSIBLE, `>95%`=ALMOST_GUARANTEED:

| Family | k per pool (10 pools) | Band (every pool) |
|---|---|---|
| N1 | 8,8,7,6,10,6,7,5,6,6 | ALMOST_GUARANTEED (10/10) |
| N2 | all 0 | ALMOST_IMPOSSIBLE (10/10) |
| N3 | all 0 | ALMOST_IMPOSSIBLE (10/10) |
| C3 | 3,4,3,6,4,2,6,3,3,3 | SENSITIVE in 6/10, ALMOST_GUARANTEED in 4/10 |
| **C1** | **all 0** | **ALMOST_IMPOSSIBLE (10/10)** |
| **C2** | **9,7,10,9,10,9,9,9,7,8** | **ALMOST_GUARANTEED (10/10)** |

**Only C3 reliably (>=6/10 real pools) reaches SENSITIVE_TO_SELECTION.** The gate
requires >=2 such families. It still fails.

### Evidence table (task's required format)

Re-verified directly from each family's own real results JSON this phase (not
recalled from narrative): `phase17_sensitivity/full_corpus_diagnosis_results.json`'s
`summary` is `{N1: {DETECTED: 69, STATE_NOT_REACHED: 31}, N2: {STATE_NOT_REACHED: 97,
STATE_REACHED_TRIGGER_NOT_EXECUTED: 3}, N3: {STATE_NOT_REACHED: 100}}` -- note N2's
precondition was reached 3 times but its separate trigger event never followed in any
of them (trigger count = 0, not 3), and N3's precondition was never reached at all by
this module's own scan (trigger count = 0). N1's precondition and trigger coincide
(like C2), and detection is deterministic once triggered (no
TRIGGER_EXECUTED_NO_DIVERGENCE cases), so trigger count = detection count = 69.

| Family | Validity | Independent family? | Trigger count /100 | Detection count /100 | Ensemble-level saturation | Gate eligibility |
|---|---|---|---|---|---|---|
| N1 | Valid | Yes | 69 | 69 | ALMOST_GUARANTEED, every pool | Not eligible (too common) |
| N2 | Valid | Yes | 0 | 0 | ALMOST_IMPOSSIBLE, every pool | Not eligible (too rare) |
| N3 | Valid | Yes | 0 | 0 | ALMOST_IMPOSSIBLE, every pool | Not eligible (too rare) |
| C3 | Valid | Yes | 37 | 37 | SENSITIVE in 6/10 pools | **Eligible** (the one usable family) |
| **C1** | Valid | Yes | 41 | **0** | ALMOST_IMPOSSIBLE, every pool | Not eligible (too rare) |
| **C2** | Valid | Yes | 87 | **87** | ALMOST_GUARANTEED, every pool | Not eligible (too common) |

## H. Frozen Protocol

**Not produced.** Per the task's own conditional, no protocol is frozen, since the
gate fails. The central new finding this phase adds: completing the missing oracle
capability (the blocker Phase 18 identified) was necessary but NOT sufficient --
both newly-observable candidates land squarely on the two non-discriminating
extremes, for structurally opposite reasons (C1 too rare, C2 too common), leaving the
gate exactly as blocked as before, now for a different, more fundamental reason
(defect-manifestation-rate supply, not oracle capability).

## I. Test Results

264/264 total, 0 failures: 229 pre-existing (unchanged, all re-run: 55 mutation_pilot +
40 ranking_eval + 18 phase12_diagnostics + 14 phase13_diagnostics + 38
phase14b_features + 14 phase15_evaluation + 6 phase16_diagnostics + 27
phase17_sensitivity + 17 phase18_readiness) + **35 new (phase19_oracle_completion)**.
No historical test file modified.

## J. Remaining Threats to Validity

- Only six real confirmatory defect families have ever been measured in this
  research program; all six are now accounted for, and exactly one (C3) is usable.
  Finding a second usable family requires either a different kind of defect
  entirely (not yet catalogued) or revisiting the SUT's own business-rule surface
  for more candidates -- a new Stage 15A-style search, out of this phase's scope.
- C2's determinism (0 traces show trigger-without-divergence) means pool-size
  changes cannot move it out of ALMOST_GUARANTEED -- unlike N2 (whose hoped-for
  rate increase with pool size turned out false in Phase 18), C2's divergence is not
  probabilistic at all once triggered, so there is no scenario under which more
  traces would help.
- C1's 0/100 real detection rate, by contrast, IS in principle improvable by a larger
  pool (more traces increase the chance SOME trace happens to create the
  distinguishing loan pair) -- but Phase 17/18 already showed pool-size increases
  alone are not a free lunch (computational cost grows combinatorially, and no other
  family benefits), and this phase did not re-run that specific projection for C1
  (out of scope -- Section 9 of this task limits generator-improvement evaluation to
  Phase 17/18's existing findings, not a fresh projection).
- The persistent 13-vs-5 feature-set-cardinality confound remains completely
  untouched, as always -- irrelevant to this phase's findings either way, since no
  comparative run occurred.

## K. Final Decision

**`FEASIBILITY_GATE_FAILED`.**

Minimum necessary remaining work: find or construct ONE more independent,
oracle-observable defect family whose real manifestation rate falls in the
SENSITIVE_TO_SELECTION band (roughly k=1-3 detections per 10-trace pool, per the
measured curve in `phase19_feasibility_gate_output.txt`) -- neither more oracle
capability (this phase's own contribution) nor more pool size (Phase 17/18's already
explored and limited lever) is known to resolve this on its own. This is the sharpest
statement of the blocker this research program has produced: of six real,
independently-validated, oracle-observable candidate families examined across Phases
15-19, exactly one (C3) has ever landed in the usable band. The next productive
step is a fresh search for defect-rate-moderate candidates specifically (not merely
valid-and-observable ones), which is a materially different design target than
anything Stage 15A originally screened for.
