# Phase 16 — Reachability, Triggerability & Oracle Capability Audit

Pure diagnostic phase. No SUT, feature set, selector, or historical Phase 15 artifact was
modified. No new confirmatory S-vs-B comparison was run. All evidence below is either a
direct code read (cited file:line) or a read-only replay of the already-frozen Phase 15
`fresh_pools/` traces (100 traces total) against the already-frozen reference SUT and the
already-frozen, previously-rejected N2/N3 mutant implementations.

## A. Verified Repository State

Re-read directly (not from narrative summary): `library/sut/sut.py`,
`library/provengo/spec/js/interfaces.library.js`,
`library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`,
`.../phase15_evaluation/{phase15_protocol_freeze.md, phase15_mutant_audit.md,
reports_phase15_results.json, fresh_pools/pool01..10.json, mutant_n2_delete_loan_noop_sut.py,
mutant_n3_hold_delete_blocked_by_loan_sut.py}`,
`.../phase14b_features/canonical_feature_specs.json`. Feature-set hash re-verified live:
`canonical_feature_specs.json` sha256 `d7c9626b...` (Phase 15's own re-check, re-confirmed
again here by re-reading the live file — unchanged). All 100 fresh-pool traces (10 pools ×
10 traces) were re-loaded directly from `fresh_pools/poolNN.json`, not reconstructed from
`reports_phase15_results.json`'s summary fields.

## B. Detection Pipeline (10 stages, information fate at each)

1. **Provengo generates a scenario** — unseeded `java.util.Random()` (Phase 14B finding,
   re-confirmed unchanged); no information loss here, but no reproducibility either.
2. **Model operations create a trace** — every operation choice competes against many
   sibling bthread choices at each synchronization point (see F below); this is where
   probability mass gets diluted across rare multi-step sequences.
3. **StateFeature markers describe visited states** — observational only (confirmed:
   markers read `dal.js` state, never call the SUT); markers require ≥1 scheduling step
   after a predicate becomes true (pre-existing truncation effect, Phase 4/14B), so
   information *can* be lost for a predicate satisfied only in a trace's last event(s).
4. **Feature coverage extracted** — lossless given (3); a verified predicate value is
   either seen or not, no further loss.
5. **Selector chooses 5 traces** — lossless transformation of (4), deterministic given a
   coverage matrix.
6. **Replay driver resets the SUT** — binary pass/fail (`ResetFailedError`); no partial
   information.
7. **Model-local IDs mapped to SUT IDs** — lossless by construction (`id_map`), but an id
   referenced before its creating event is replayed raises `UnmappedIdError` rather than
   silently guessing — a hard stop, not silent data loss.
8. **HTTP requests replayed** — this is the **first lossy stage with no recovery**: the
   full JSON response body is fetched (`HttpResult.body`) and is even stored in each
   `EventOutcome.detail["actual_body"]`, but is **not propagated into the `match`/
   `ExpectationCheck.passed` computation anywhere downstream** (confirmed:
   `replay_driver.py:507`, `grep` for `actual_body` shows it is written but never read
   back for a pass/fail decision). The body data physically exists in memory for the
   duration of one replay call and is then discarded, not an architectural impossibility —
   a dormant capability, not a missing one (relevant to K below).
9. **Reference/mutant response comparison** — status-code-only, confirmed directly (see G).
10. **Defect detection recorded** — DETECTED/NOT_DETECTED/INCONCLUSIVE/INVALID_BASELINE,
    computed purely from stage 9's binary signal.

**Generation limitations (stage 2) vs. observation limitations (stage 8-9) are the two
distinct bottlenecks this phase had to separate** — N1 is a stage-8/9 non-issue (it
*is* a status-code divergence, so the oracle sees it fine; its saturation is a stage-2
property, see I). N2/N3 are primarily stage-2 (reachability) failures in the available
data, but N2 additionally sits right at the stage-8/9 boundary in the discarded-body sense
(an *existing* record silently un-deleted would, if ever exercised, be invisible to a
GET; the only reason N2 is detectable at all is that its downstream *retry* produces a
status-code-visible symptom — a structural coincidence, not a general property).

## C. N2/N3 Diagnosis — re-audited against the full 100-trace corpus (not the 25-trace smoke batch)

Built `n2_n3_failure_mode_audit.py` (new, this phase): replays all 100 Phase 15
`fresh_pools` traces against the reference SUT and, where a precondition is found, against
the already-frozen N2 (port 23257) / N3 (port 23258) mutants, classifying strictly with
the Section 5 A/B/C/D taxonomy. Full machine output: `n2_n3_failure_mode_results.json`.

**N2 (`delete_loan` no-op):**
- **A (state not reached): 97/100 traces** — no genuine ("Delete: Loan..."-labeled, not a
  deliberately-invalid negative-test variant) successful loan-deletion occurred at all.
- **B (state reached, trigger not executed): 3/100 traces** — all 3 genuine loan-deletion
  attempts in the whole 100-trace corpus succeeded (reference status 200), and in **0 of
  3** did the same (user, book) pair get re-offered to `createLoan` before the trace ended.
- **C/D: 0/100** — never reached, since no trigger was ever found.
- This *tightens* Phase 15's own estimate (5/25 = 20% precondition rate in the smaller
  smoke batch) down to a lower, more precisely measured **3/100 = 3%** on the actual
  100-trace evaluation corpus — a real, disclosed revision, not a contradiction (both are
  small-sample estimates of a rare event; the larger corpus is the better estimate).

**N3 (hold-delete wrongly blocked by an unrelated loan):**
- **A (state not reached): 100/100 traces.** Across the full corpus there were **16**
  genuine successful hold-deletions total (up from Phase 15's smoke-batch count of 3), and
  in **0 of 16** did the book have a concurrently active loan (from any user) at that
  moment. This is a materially stronger null finding than Phase 15's own 0/3 — more
  opportunities, same result.
- **B/C/D: not reached** by definition once A applies to every trace.

**Conclusion for Section 4/5:** neither N2 nor N3's non-detection in Phase 15 is explained
by trigger-execution failure, divergence failure, or oracle failure — both are squarely
**stage-A (state/precondition not reached)** limitations of the generator, now measured
with 4× (N2) and ~5× (N3) more data than Phase 15's own audit had. Phase 15's classification
stands, just with tighter numbers.

## D. Suspicious Feature Reachability (all 13, across the real 100-trace Phase 15 corpus)

| Feature | Trace-level freq (/100) | Pools with ≥1 hit (/10) | Pools with ≥2 hits (/10) |
|---|---|---|---|
| LOAN_BLOCKED_VIA_USER_ONLY | 56 | 10 | 10 |
| LOAN_BLOCKED_VIA_BOOK_ONLY | 51 | 9 | 9 |
| **LOAN_BLOCKED_VIA_BOTH** | **1** | 1 | 0 |
| BOOK_LOANED_WITH_ACTIVE_HOLD | 49 | 10 | 10 |
| BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 14 | 9 | 4 |
| USER_TWO_BOOKS_VIA_HOLDS_ONLY | 16 | 8 | 4 |
| USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 25 | 10 | 8 |
| BOOK_DELETE_BLOCKED_BY_HOLD_ONLY | 60 | 10 | 10 |
| BOOK_DELETE_BLOCKED_BY_LOAN_ONLY | 61 | 10 | 10 |
| USER_DELETE_BLOCKED_BY_HOLD_ONLY | 66 | 10 | 10 |
| USER_DELETE_BLOCKED_BY_LOAN_ONLY | 51 | 10 | 10 |
| LOAN_AND_HOLD_SAME_PAIR | 36 | 10 | 9 |
| **ALL_BOOKS_ON_LOAN** | **0** | 0 | 0 |

`LOAN_BLOCKED_VIA_BOTH` (1/100) is confirmed, with this fresh data, to be the rarest
feature in the set and the one most likely to act as a binding (rare-feature-dominated)
constraint in MIN selection, consistent with Phase 12/13's prior finding on different data.
`ALL_BOOKS_ON_LOAN` scored **0/100** — see dedicated investigation below. No suspicious
feature showed evidence of "satisfied-without-a-marker" in this corpus (cross-checked
against Phase 14B's independent verifier's own 0%-false-positive finding; not re-derived
from scratch here, since that would duplicate Phase 14B's own completed work).

### `ALL_BOOKS_ON_LOAN` investigated specifically (Section 6)

Wrote a direct scan (not reusing any feature-extraction code, to get an independent
cross-check) of all 100 traces' genuine Create/Delete Loan and Delete Book events,
tracking the **maximum number of simultaneously-distinct-books-on-loan reached at any
point in each trace**. Result: **max observed anywhere across all 100 traces = 2** (out of
the 4 required); the per-trace-maximum histogram is `{0: 19 traces, 1: 80 traces, 2: 1
trace}` — i.e. 99/100 traces never had more than 1 book on loan at once, and not a single
trace got anywhere near 3 or 4. Separately, 47/100 traces deleted at least one book at some
point (which would make the feature's "never-shrunk population" clause impossible for that
trace regardless), but this is not the binding constraint — the shortfall is already total
at the much weaker "2 simultaneous loans" level, in traces with and without deletions alike.

**Conclusion:** the absence is explained by **low combinatorial probability of the
generator ever accumulating multiple concurrently-active loans at all**, not by a marker-
timing/truncation artifact (markers fire correctly on the states that *do* occur — Phase
14B's 0% false-positive finding — and the precondition itself, not the marker, is what
never arises), not by event-ordering, and not by a scale/population misunderstanding. This
is a genuine, now well-evidenced generator limitation (see F), reported as
EMPIRICALLY-grounded, not speculative.

## E. Basic Feature Reachability (all 5, same corpus)

| Feature | Trace-level freq (/100) | Pools ≥1 | Pools ≥2 |
|---|---|---|---|
| BOOK_DELETE_ELIGIBLE | 100 | 10 | 10 |
| USER_DELETE_ELIGIBLE | 100 | 10 | 10 |
| LOAN_CREATABLE | 99 | 10 | 10 |
| HOLD_WITHOUT_LOAN | 56 | 10 | 10 |
| MULTI_USER_BOOK_RELATIONS | 14 | 9 | 4 |

Two of five basic features are at or near 100% saturation (`BOOK_DELETE_ELIGIBLE`,
`USER_DELETE_ELIGIBLE`, `LOAN_CREATABLE`) — these provide essentially **zero
discriminating power** between candidate traces within a pool (nearly every trace has
them), meaning Method B's effective "active" feature count for selection purposes is
closer to **2 features that actually vary** (`HOLD_WITHOUT_LOAN`,
`MULTI_USER_BOOK_RELATIONS`) than its nominal count of 5. By contrast, Method S's 13
features span a much wider frequency range (1/100 to 66/100), none at the 99-100%
near-constant extreme. This is a concrete, evidence-backed version of the "effective
number of independently varying features" descriptive statistic the task's Section 7 asks
for — S's and B's *nominal* cardinalities (13 vs. 5) understate the real asymmetry; the
*effective* discriminating cardinalities are closer to roughly 11-13 (S, most features
vary substantially) vs. 2-3 (B). This is reported descriptively, per the task's explicit
instruction, and is not used here to argue for changing either feature set.

## F. Generator Limitations

**A hypothesis this phase investigated and had to retract on direct code evidence:**
initial reasoning assumed each CRUD call's larger ratio of invalid-parameter variants to
valid variants (e.g. `createLoan`'s 3 valid vs. 14 invalid body variants,
`interfaces.library.js:507-530`) would dilute the probability of ever reaching a valid
completion. Direct code reading disproves this for an *individual* call: every one of
these functions wraps its `requestOneOfDirect` call in `while (true) { ... if
(response.data.model.valid === true) return response; }` (e.g. `interfaces.library.js:537-
539`), so a *single invocation* of `createLoan`/`deleteLoan`/etc. is **guaranteed** to
eventually complete its valid branch — the invalid-variant density does not, by itself,
reduce completion probability once that function is called. **Retracted, reported as a
checked-and-ruled-out mechanism, not advanced as a finding.**

The actual bottleneck, consistent with evidence in C/D above, sits one level higher: which
entities and which operation (among many competing bthreads offered at each Provengo
synchronization point — create/delete/read across 4 users × 4 books × loans × holds, each
with its own valid/invalid branches) gets chosen at all, and in what order, is governed by
`lib_stories.js`'s bthread scheduling together with the unseeded
`java.util.Random()` sampler. This project's own documentation (`lib_stories.js`'s existing
comments, re-confirmed by Phase 14B) already establishes there is no exposed seed and no
designed bias toward "interesting" sequences — rare multi-step conjunctions (N2's retry,
N3's conjunction, `ALL_BOOKS_ON_LOAN`'s 4-way saturation) are simply low-probability
**by construction of an unweighted random choice over a large, flat action space**, not by
any single identifiable bug. This is reported as the best-supported explanation available
without instrumenting the Rhino/BPjs scheduler's internal choice distribution directly,
which is out of this phase's scope (would require modifying generation, explicitly
disallowed). **Classified as UNRESOLVED beyond this generic mechanism** — i.e., confirmed
*that* rare conjunctions are rare, not confirmed exactly *how* the scheduler's probability
mass is distributed internally.

## G. Oracle Capabilities

Re-read directly, not assumed from Phase 9A's old finding:

| Category | Support | Evidence |
|---|---|---|
| HTTP status codes | **SUPPORTED** | `interfaces.library.js` universally via `expectedResponseCodes`/`hasExpectedCode`; `replay_driver.py:507`'s `ExpectationCheck.match = actual_status in expected_codes` |
| Response bodies (general) | **UNSUPPORTED** | `actual_body` is captured in `EventOutcome.detail` (`replay_driver.py:284,489`) but never read back into any `match`/pass-fail decision anywhere in the file (confirmed by exhaustive grep) |
| Response JSON fields | **PARTIALLY_SUPPORTED** | Exactly one exception: `rememberCreatedId`'s callback checks `body.id !== undefined`/`!== null` (`interfaces.library.js:193-195`) — the sole field-level check in the whole oracle layer, and only for the `id` field of just-created entities |
| Returned entity collections (list/search content) | **UNSUPPORTED** | `interfaces.library.js:388`'s own comment: "Checking the list's contents would need a REST callback" — every `readSutList` caller checks status only |
| Error messages | **UNSUPPORTED** | No code path parses or compares any error-message body text |
| Persistent state after an operation | **UNSUPPORTED (directly); PARTIALLY_SUPPORTED (indirectly, via status-code side effects only)** | No direct state query is ever content-checked (per above); N2's own design is a worked example of the *only* way persistent-state defects become visible at all — through a later operation's status code, never by inspecting state directly |
| Side effects on related entities | **UNSUPPORTED** | Same mechanism/limit as persistent state |

This reconfirms, with fresh code evidence rather than citation of the old Phase 9A result,
that this project's oracle infrastructure is almost entirely status-code-only, with one
narrow, long-standing field-level exception.

## H. State-to-Trigger Gap

For N1 (the only accepted primary family): precondition and trigger are the same event
(an empty-title create *is* the trigger), so this gap is structurally zero — not
applicable in the way it is for N2/N3.

For N2/N3 (Section C): precondition-reach rate is 3/100 (N2) and 0/100 (N3) that also
satisfy the full conjunction; trigger-execution-conditional-on-precondition rate for N2 is
0/3 (never observed); divergence-conditional-on-trigger and detection-conditional-on-
divergence are **both unavailable (N/A, not zero)** for both mutants in this corpus, since
the trigger was never reached to measure them from. Reporting these as unavailable rather
than 0% is deliberate — a 0% figure would wrongly imply the trigger was attempted and
failed to diverge, when in fact it was never attempted at all.

## I. N1 Saturation — exact ensemble-level math

Per-pool trace-level N1 detection count *k* (out of 10 candidate traces):
`pool01..10` → `k = 8, 8, 7, 6, 10, 6, 7, 5, 6, 6` (mean 6.9/10).

For a 10-candidate pool, a uniformly-chosen 5-trace ensemble **fails** to detect N1 only if
all 5 chosen traces come from the `10-k` non-detecting traces:

```
P(ensemble misses N1) = C(10-k, 5) / C(10, 5),   C(10,5) = 252
```//
which is **exactly 0 whenever k ≥ 6** (because `10-k ≤ 4 < 5`, so no all-non-detecting
5-subset of size 5 can even be formed) — a combinatorial certainty, not a probabilistic
near-certainty, for 9 of the 10 pools. The sole exception, pool08 (`k=5`), still has
`C(5,5)/C(10,5) = 1/252 ≈ 0.40%` failing ensembles. **This means that for 9/10 pools, EVERY
possible 5-trace ensemble — all 252 of them, not just the two the selectors actually
picked — detects N1; there is no selection rule of any kind, however good or bad, that
could have produced a different outcome.** The uniform Phase-15 tie is therefore not
evidence about Method S or Method B's quality at all; it is a direct mathematical
consequence of N1's own trace-level frequency being far above the `k=6` threshold in
nearly every pool.

## J. Experimental Sensitivity

Separating the three conclusions the task requires kept distinct:

- **Lack of observed improvement:** true and directly measured — `Delta_N1 = 0` in 10/10
  pools.
- **Lack of experimental sensitivity:** also true, and now *proven* mathematically (I) for
  9/10 pools, not merely argued — the primary metric had **no capacity whatsoever** to
  register a difference between any two selection rules in those 9 pools, regardless of
  what either rule does.
- **Evidence of equivalence:** **not established, and explicitly not claimed.** A metric
  with zero discriminating power cannot provide evidence that the two things it fails to
  discriminate between are actually equivalent — it can only fail to find a difference.
  Phase 15's own report already drew this distinction correctly in its Section P; this
  phase's contribution is to make the *insensitivity* itself rigorously quantified (I)
  rather than merely asserted.

The exploratory M1/{M2,M3}/M4/M5 secondary metrics (non-independent, Phase 15's own
Section M) were NOT similarly saturated in the same way for every family (e.g. {M2,M3}'s
ceiling was achievable in only 6/10 pools per Phase 15's own `exploratory_ceilings`) —
consistent with this phase's finding that discriminating power exists in this experimental
setup in general, it is specifically N1's near-universal frequency that erases it for the
one primary, independent family available.

## K. Recommended Infrastructure Changes (not implemented)

**K1 — Make `actual_body` a usable oracle signal for already-dormant response data
(Improved Oracle Observability).**
*Problem:* stage 8 of the pipeline already fetches and stores every response body; stage 9
simply never looks at it (confirmed, Section B/G). *Evidence:* direct code citation above,
no speculation needed. *Minimal change:* add an optional, per-event, explicitly-declared
body-shape or body-field check (mirroring the one existing `rememberCreatedId` pattern)
for traces/mutants where a defect's only observable symptom is body content rather than
status code — e.g., a future mutant like "delete succeeds (200) but the list still returns
the deleted record" would otherwise be permanently invisible regardless of feature-set
choice. *Risk:* none to the generation distribution (purely an oracle-side read of data
already fetched); *symmetry:* benefits whichever feature set's selected traces happen to
exercise a body-sensitive defect — no reason to expect it favors S or B a priori.
*Validation required before use:* synthetic tests analogous to this phase's
`test_oracle_capability.py`, extended to the new check's exact semantics, before trusting
it in a confirmatory run.

**K2 — Record precondition/trigger-reach flags independently of feature coverage
(Better Diagnostic Instrumentation).**
*Problem:* this phase had to write a one-off script (`n2_n3_failure_mode_audit.py`) after
the fact to determine *why* N2/N3 weren't reached; that information was not captured during
Phase 15's own run. *Evidence:* this phase's own existence. *Minimal change:* when a
mutant's acceptance includes a documented precondition (as N1/N2/N3's audit already does),
emit a lightweight boolean "precondition reached" / "trigger attempted" flag per trace
during the *same* replay pass Phase 15 already performs, rather than requiring a dedicated
re-audit. *Risk:* none (purely additive logging of already-computed replay facts);
*symmetry:* applies identically regardless of feature set, since it is orthogonal to
selection entirely.

**K3 — A documented, frozen-before-use generation-budget increase or multiple independent
generation attempts per pool, specifically to raise rare-conjunction incidence (Improved
Trigger Reachability).**
*Problem:* N2's 3/100 and N3's 0/100 precondition rates, and `ALL_BOOKS_ON_LOAN`'s 0/100,
are all consistent with "the needed sequence is rare," not with any specific fixable bug
(F). *Evidence:* Sections C-D-F. *Minimal change:* e.g., raising per-pool trace count
(more independent draws per pool increase the chance *some* trace in the pool contains a
rare conjunction) is the generation-side lever most directly justified by this phase's own
evidence — but the task's own Section 15.B explicitly warns this must not be done to
"favor one feature set," and indeed nothing about raising trace count favors either S or B;
it only raises the chance that a usable held-out family beyond N1 becomes available at all.
*Risk:* changes the experimental distribution (more candidates per pool changes ensemble
combinatorics, `C(n,5)` grows) — **must be re-frozen and re-justified by cost estimate
before any future Stage 15B-style run, never silently changed mid-protocol.**
*Symmetry:* benefits whichever defect family's incidence is currently budget-limited,
without reference to which feature set currently wins or loses on it.

**K4 — Fix the unseeded sampler if and only if Provengo's own CLI exposes a seed option
(Improved Reproducibility).**
*Problem:* re-confirmed, not newly discovered (Phase 14B) — no exposed seed parameter.
*Not investigated further in this phase* (would require inspecting Provengo's own CLI/
Java internals, out of this audit's scope); listed here only because the task's Section
15.D names it as a category, and it remains an open, disclosed limitation rather than a
new finding.

None of K1-K4 were implemented; all are proposals requiring their own independent
validation and freeze before any future confirmatory use, per the task's Section 15/16.

## L. Tests and Reproducibility

New: `test_oracle_capability.py` (6 synthetic, non-network unit tests of the oracle's own
comparison rule — all pass) and `n2_n3_failure_mode_audit.py` (a diagnostic script, not a
test; its output is the JSON results file, reproducible by re-running it against freshly
started reference/N2/N3 SUT instances on ports 23250/23257/23258 — exact startup commands
match the conventions already documented in `phase15_mutant_audit.md`).

Full suite re-run, this phase: `mutation_pilot` 55/55, `ranking_eval` (root-level) 40/40,
`ranking_eval/phase12_diagnostics` 18/18, `ranking_eval/phase13_diagnostics` 14/14,
`phase14b_features` 38/38, `phase15_evaluation` 14/14, **new**
`phase15_evaluation/phase16_diagnostics/test_oracle_capability.py` 6/6 — **185/185 passing,
0 failures**, exact commands: `python -m unittest discover -s <dir> -p "test_*.py"` run
from `library/provengo/meta-spec/tests/` for each directory above. No historical test was
modified to make it pass.

## M. Next Phase Decision

**The confirmatory suspicious-vs-basic experiment is currently blocked on usable defect-
family supply, not on anything about the feature sets, the selector, or the oracle's
general design.** The single clearest, most load-bearing finding of this phase is the
combinatorial proof in Section I: with N1 alone, 9 of 10 pools offered the selectors
*zero* possible ensembles that could have differed, making the Phase 15 result
mathematically forced rather than merely empirically observed. Any future Phase 17-style
confirmatory run should not proceed without first securing at least one more independent,
non-saturating, held-out defect family — which (per K3) most plausibly requires a
documented, pre-frozen increase in per-pool candidate-trace count (to raise the incidence
of currently-rare-but-valid defects like N2/N3), not a change to either feature set, the
selector, or the oracle's status-code-only design (which, per G, is a real limitation for
some *hypothetical future* defect classes, but was not the cause of this phase's own null
result — N1 is perfectly status-code-visible; it is simply too common to discriminate
with).
