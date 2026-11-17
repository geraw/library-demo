# Phase 17 — Experimental Sensitivity Recovery

Infrastructure-development and feasibility phase. **No new S-vs-B confirmatory
comparison was run.** No frozen feature set, selector, SUT business rule, or historical
Phase 11-16 result was modified. All claims below are either a direct code citation or
the output of a script in this directory, re-runnable against the already-frozen Phase
15 artifacts.

## A. Repository Verification

Re-read directly this phase: `library/sut/sut.py` (full CRUD contract, cited by line
throughout `contract_aware_oracle.py`'s docstring), `library/provengo/spec/js/
interfaces.library.js` (oracle/contract evidence, `verifyLoanExists`'s existing
combined-filter variants), `mutation_pilot/replay_driver.py` (confirmed
`ExpectationCheck.match` is status-only), `phase14b_features/canonical_feature_specs.json`
(hash re-verified live: `d7c9626bde9940844898e0cdb3a7ebdffd1252ee43afcbee2522a787c1619e23`,
unchanged), `phase15_evaluation/{phase15_mutant_audit.md, reports_phase15_results.json,
mutant_n{1,2,3}_*.py}`, `phase15_evaluation/phase16_diagnostics/phase16_report.md`. See
`phase17_baseline_reproduction.md` for the exact independently-recomputed figures.

## B. Baseline Reproduction

Confirmed, independently re-derived, exact match to Phase 16: feature-spec hash
identical; N1 per-pool k-values `8,8,7,6,10,6,7,5,6,6` recomputed directly from
`reports_phase15_results.json`'s raw `per_trace_rows` (not its summary fields) giving
the identical saturation table (9/10 pools with `P(miss)=0` exactly, pool08 the sole
`1/252≈0.40%` exception); oracle status-code-only finding reconfirmed from a fresh
read of `interfaces.library.js`/`replay_driver.py`. No discrepancy found — see
`phase17_baseline_reproduction.md` for the full recomputation.

## C. Diagnostic Instrumentation

Built `precondition_trigger_instrumentation.py`: a generic, mutant-agnostic
`diagnose_one_trace()` producing all 7 of the task's Section-5 categories
(`STATE_NOT_REACHED` / `STATE_REACHED_TRIGGER_NOT_EXECUTED` /
`TRIGGER_EXECUTED_NO_DIVERGENCE` / `DIVERGENCE_NOT_OBSERVED_BY_ORACLE` / `DETECTED` /
`INVALID_BASELINE` / `INCONCLUSIVE`) from a `MutantDiagnosticSpec` callback pair the
caller supplies — never imports or reads `phase14b_features/`, so it cannot be
influenced by feature coverage by construction (Section 5's explicit requirement).

Applied it, via `n1_n2_n3_diagnostic_specs.py` + `run_full_corpus_diagnosis.py`, to the
**entire real 100-trace Phase 15 `fresh_pools` corpus**, replaying each trace live
against the reference SUT (port 23250) and, where triggered, the N1/N2/N3 mutant
instances (23256/23257/23258):

```
N1: DETECTED=69, STATE_NOT_REACHED=31
N2: STATE_NOT_REACHED=97, STATE_REACHED_TRIGGER_NOT_EXECUTED=3
N3: STATE_NOT_REACHED=100
```

This **exactly reproduces** Phase 16's one-off script's counts (N1's 69 detections sum
precisely to the k-values in B; N2's 97/3 split and N3's 100/0 split match Phase 16's
`n2_n3_failure_mode_results.json` exactly) — via an independently-written, reusable
module rather than the original per-mutant script, closing Phase 16's own K2
recommendation ("record precondition/trigger flags... rather than requiring a dedicated
re-audit").

## D. Contract-Aware Oracle

Built `contract_aware_oracle.py` with two explicit, selectable modes:
`HISTORICAL_STATUS_ONLY` (byte-for-byte reproduces `replay_driver.ExpectationCheck
.match`'s status-only comparison — verified by a dedicated regression test,
`TestContractAwareOracleHistoricalEquivalence`) and `CONTRACT_AWARE` (adds, for 2xx
responses only, a shape/type check against the real API contract read from `sut.py` —
required fields and their types for books/users/loans/holds, singular and list
responses). The historical oracle file (`mutation_pilot/replay_driver.py`) was **not
modified** — this is a new, additive module layered on top of its already-captured
`actual_body` data (Phase 16's "dormant capability," K1).

13 synthetic tests in `test_contract_aware_oracle.py` (10+ required by Section 7, plus
3 extra edge cases), none touching a live SUT: same-status/identical-body (pass in both
modes), same-status/wrong-field-type (CONTRACT_AWARE catches, HISTORICAL misses —
demonstrated explicitly in the same test), missing required field, malformed/`None`
body, unrelated path (e.g. `/reset`) never contract-checked, error-status body never
contract-checked. **One real implementation bug was caught and fixed while writing
these tests**: the first draft silently passed a `None` 2xx body because neither the
dict nor list branch matched it — fixed by adding an explicit catch-all for
singular GET/POST bodies that are neither — a genuine, if cosmetically small, defect in
this phase's own new code, caught by its own test suite rather than shipped silently.

**Honest limitation, stated directly in both the code and `TestContractAwareModeCatchesBodyDefects.test_7`**: a per-item shape check cannot detect a list silently *omitting*
a record it should contain (the exact invariant N2's underlying defect would violate if
ever exercised through a list read) — every present item is still individually
well-shaped. `CONTRACT_AWARE` closes the "wrong/missing field" gap, not the
"missing record" or "wrong count" gap; those require trace-level context (see G/C1).

## E. N2/N3 Reachability

Using the task's Section 8 six-level taxonomy:

| | N2 | N3 |
|---|---|---|
| LOGICALLY_REACHABLE | Yes — direct smoke test (Phase 15) proved reference accepts the full sequence and the mutant diverges | Yes — same, via direct smoke test |
| REACHABLE_WITHIN_MODEL | Yes — ordinary create/delete/create actions, all already in `lib_stories.js`'s repertoire | Yes — ordinary create-loan/create-hold/delete-hold actions |
| REACHABLE_WITHIN_BUDGET (80-event trace limit) | Yes — the full sequence needs ~5 events, far under 80 | Yes — ~4 events needed |
| EMPIRICALLY_OBSERVED (full precondition+trigger conjunction) | **No** — precondition (successful delete) observed 3/100; trigger (retry) observed 0/3 | **No** — 0/100, even the weaker precondition alone |
| NOT_OBSERVED_WITHIN_BUDGET | **Yes** — this is the correct, binding classification for both | **Yes** |
| PROVEN_UNREACHABLE | No — explicitly not claimed; finite sampling cannot prove this, and the direct smoke test already demonstrates constructibility | No — same reasoning |

Both mutants are **valid, logically well-formed, reachable-in-principle defects whose
specific empirical conjunction is simply rare under the current unweighted random
generator** — not unreachable, not oracle-invisible, not trigger-execution failures.
This is the same conclusion Phase 16 reached; Section E's contribution is expressing it
in the task's own required 6-level vocabulary and cross-checking it against the fresh
100-trace replay in C above (independently reproduced, not re-asserted).

## F. Generator Analysis

Investigated and **retracted one hypothesis mid-phase, reported rather than hidden**:
an initial hand-computed guess (written into `generator_saturation_analysis.py`'s first
draft) assumed a rare family like N2 (trace-level rate 3%) could never enter a
"meaningfully discriminating" detection-probability band even at a much larger pool
size. Running the actual formula (`p_ensemble_detects`, the task's own Section 12
formula generalized to arbitrary `n`) showed this guess was **wrong**: at pool size
n=30 (k≈1), N2's ensemble-level detection probability is already ≈16.7%, converging to
an asymptotic ceiling of ≈14.1% (`1-(1-0.03)^5`) by n≈100-300 — comfortably inside the
predeclared `[0.05, 0.95]` "sensitive to selection" band. The script's printed
conclusion was corrected to reflect the actual computed numbers, not the discarded
first guess (see `generator_saturation_analysis_output.txt` for the full, re-run
output).

For N1 (measured rate 69%), the opposite and *correctly* predicted result holds: even
at n=10 the ensemble-level detection probability is already at its practical ceiling
(≈99.97% asymptotically, exactly 1.0 at the actual frozen n=10); raising pool size
cannot meaningfully un-saturate an already-common family — **quantitatively confirming**,
not just asserting, the task's own warning in Section 9 for this specific case.

**Net finding:** pool-size increase is a real, quantified, and asymmetric lever — it
helps rare families (N2-like) approach a non-trivial discriminating band, and does
essentially nothing for already-common families (N1-like), which is exactly why "do not
assume longer traces/larger pools improve sensitivity" (Section 9) must be evaluated
per-family rather than applied as a blanket rule. The underlying mechanism for WHY
certain conjunctions are rare in the first place remains **UNRESOLVED beyond "a flat,
unweighted random choice over a large action space"** — re-confirmed, not newly
re-derived, from Phase 16's own retracted-and-ruled-out "invalid-variant density"
hypothesis; this phase did not re-open that investigation.

## G. Independent Defect-Family Candidates

Catalogued (NOT implemented as mutant SUTs) in `defect_family_catalog.md`: **C1**
(`GET /loans` combined-filter AND-vs-OR semantics — content-only, needs a new
subset-invariant oracle check this phase did not build), **C2** (create-echo
exactness for `title`/`name` — content-only, needs a new echo-consistency check this
phase did not build), **C3** (GET filter parameter validation removal — status-only,
**usable immediately** with the existing status-only oracle, no new machinery needed).
All three are grounded in direct `sut.py`/`interfaces.library.js` citations and
confirmed reachable without any new generator behavior (C1/C3 both reuse
`interfaces.library.js:605-621`'s already-existing combined/invalid-filter variants).
None reference either feature set.

## H. Saturation and Feasibility

`feasibility_gate.py` applies the task's exact formula with predeclared bands
(`<5%`=ALMOST_IMPOSSIBLE, `>95%`=ALMOST_GUARANTEED, between=SENSITIVE_TO_SELECTION,
fixed before any family was classified). At the **actual, currently-frozen** Phase 15
configuration (n=10, m=5): N1=ALMOST_GUARANTEED (p=1.0), N2=ALMOST_IMPOSSIBLE (p=0.0),
N3=ALMOST_IMPOSSIBLE (p=0.0). **The feasibility gate (≥2 families in
SENSITIVE_TO_SELECTION) currently FAILS — 0 of 3 qualify.** This is a hard, predeclared,
non-post-hoc verdict, locked in as a regression test
(`test_current_n1_n2_n3_state_fails_the_gate`).

Per F above, this is not a dead end: raising the candidate-pool size specifically for
N2 (and, by the same mechanism, any future C1/C3-style rare-but-valid family) would
plausibly bring at least one additional family into the SENSITIVE_TO_SELECTION band —
a concrete, quantified, pre-committed path to passing the gate, not merely a hope.

## I. Feature-Set Neutrality

Verified explicitly in `feature_set_neutrality.md`: none of this phase's new code
(diagnostic instrumentation, contract-aware oracle, feasibility gate, defect catalog)
imports, reads, or references either the 13-suspicious or 5-basic feature set, or
`common_selection.py` (not opened this phase). A future pool-size increase would apply
identically to both methods' shared candidate pool, per the standing Phase 15
requirement. One open, disclosed (not resolved) methodological question: whether a
future mutant's trigger condition could *happen* to correlate with one feature set's
typical selections by chance — not evaluable without looking at comparative outcomes,
which would violate Section 6/16's acceptance-before-outcomes rule; left for whoever
runs the next confirmatory phase.

## J. Regression Tests

All suites re-run this phase, exact commands `python -m unittest discover -s <dir> -p
"test_*.py"` from `library/provengo/meta-spec/tests/`:

| Suite | Result |
|---|---|
| `mutation_pilot` | 55/55 |
| `ranking_eval` | 40/40 |
| `ranking_eval/phase12_diagnostics` | 18/18 |
| `ranking_eval/phase13_diagnostics` | 14/14 |
| `phase14b_features` | 38/38 |
| `phase15_evaluation` | 14/14 |
| `phase15_evaluation/phase16_diagnostics` | 6/6 |
| **`phase17_sensitivity` (new)** | **27/27** |
| **Total** | **212/212, 0 failures** |

No historical test file was modified. `git status` confirms zero changes to any
historical file this phase touched (`sut.py`, `interfaces.library.js`,
`replay_driver.py`, `canonical_feature_specs.json`, `common_selection.py`, any
`phase15_evaluation`/`phase16_diagnostics` file) — only new files added under the new
`phase17_sensitivity/` directory.

## K. Remaining Threats to Validity

- The oracle-capability gap (D) is only closed for field-presence/type defects; count/
  membership (C1) and echo-exactness (C2) defect classes remain structurally invisible
  to both oracle modes built here — a real, disclosed limitation, not solved by this
  phase.
- F's mechanism for *why* rare conjunctions are rare remains unresolved beyond "flat
  random choice over a large space" — this phase did not instrument the Rhino/BPjs
  scheduler internals (explicitly out of scope, would require touching generation).
- The persistent 13-vs-5 feature-count asymmetry (Phase 16) is untouched and
  unresolved by anything in this phase.
- A pool-size increase's benefit for N2-like families (F/H) is a probabilistic
  improvement, not a guarantee — a future single run at n=30-100 could still land a
  pool where neither method detects the family at all; this is disclosed explicitly in
  `generator_saturation_analysis.py`'s own corrected conclusion, not glossed over.
- C1/C2's independence-from-feature-sets was checked; their independence from *each
  other or from N1-N3 by some subtler shared mechanism* was reviewed by code reading
  only, not by an exhaustive formal proof.

## L. Next Phase Decision

**MORE_INFRASTRUCTURE_WORK_REQUIRED.**

Justification, by elimination of the other two options:
- Not `READY_FOR_NEW_CONFIRMATORY_EXPERIMENT`: the feasibility gate (H) currently fails
  — 0 of 3 measured families are in the discriminating band at the frozen n=10
  configuration. Running another confirmatory comparison today would reproduce Phase
  15's own forced, non-informative tie, for the same mathematically-proven reason (B).
- Not `INSUFFICIENT_INDEPENDENT_DEFECT_FAMILIES`: this would be the verdict only if no
  evidence-backed path to a passing gate existed. It does: F's quantified pool-size
  analysis shows N2 alone would plausibly enter SENSITIVE_TO_SELECTION at n≈30, and G's
  catalog has a third, immediately-usable, no-new-oracle-needed candidate (C3) that has
  not yet even been implemented or measured — the supply problem is evidenced to be
  fixable with concrete, already-designed next steps, not exhausted.
- Hence `MORE_INFRASTRUCTURE_WORK_REQUIRED`, specifically and narrowly: (1) a
  pre-frozen, cost-justified pool-size increase (building on K3/F, targeting n≈30-100),
  (2) implementing and validating C3 (no new oracle work needed) as a second usable
  family, and optionally (3) implementing the subset-invariant/echo-consistency oracle
  checks C1/C2 would need, before any future Phase 18-style confirmatory run. None of
  this favors Method S or Method B (I) — it only raises the odds that *some* future
  confirmatory experiment has the statistical power to tell them apart at all.
