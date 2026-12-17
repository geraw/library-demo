# Stage 3.5, Task 3: C2 Reachability Investigation

## Conclusion: C2 now has a validated Oracle and PROVEN live activation -- but is proven, not
## assumed, unreachable by the Provengo model's own trace-generation mechanism, and cannot be
## fairly incorporated into Ranking-Function evaluation without changing that model. Decision
## requested: either approve a scoped model change, or exclude C2 from the Ranking comparison
## while keeping it as a standalone correctness check.

## 1. Which of the 5 "why" categories applies

The brief lists 5 candidate causes. Based on direct source reading (not re-confirming the prior
finding by assumption):

- NOT a Trace-generation limitation in the sampling/replay sense.
- NOT a bthread *scheduling* timing issue.
- **IS a limitation of the model's reachable state space, by DESIGN, not accident**: confirmed via
  `fault_oracles.py`'s own comment and `DOCTORAL_SUT_INTEGRATION_REPORT.md` Task 2 -- the Provengo
  model spawns exactly one `ctx.bthread` per `UserBook` entity (one-shot), so the model can never
  express "create a SECOND hold for an already-held identical (user,book) pair" as a possible
  action at all. It is not that such a trace is rare; the model's action space does not contain it.
- NOT a Replay Driver limitation.
- NOT a mismatch between the intended fault and the CURRENT model's business rules (the SUT layer
  permits the precondition freely -- see below); it is specifically a mismatch between the fault
  and the model's *action-generation* mechanism.

## 2. The SUT itself has no such restriction -- confirmed directly, not assumed

`library/mutants-v003/original.py`'s `add_hold` handler (`POST /holds`, lines 325-347) validates
only that the user and book exist -- **no uniqueness check on `(userId, bookId)` at all.** Any
number of holds for the same pair can be created via the REST API with no rejection.
`feature-mutants-v001/server.py`'s C2 mutation (`delete_hold_with_fault`, lines 32-40) scopes a
hold deletion to the `(userId,bookId)` pair instead of the specific id, operating on whatever rows
happen to exist in `original.holds` -- independent of how those rows got there.

This means a scripted trigger that bypasses the Provengo model entirely and calls the REST API
directly (exactly how `fault_oracles.py`'s own `check_B2`/`check_B3`/etc. already drive their
own multi-step preconditions) is a legitimate way to exercise this SUT.

## 3. A real scripted Oracle was built and run live -- genuine divergence confirmed

`scripts/c2_direct_api_oracle.py`: create 2 holds for the identical `(user,book)` pair, delete
one by id, check what remains.

| Arm | Hold1 deleted | Hold2 also gone | Correct behaviour |
|---|---|---|---|
| healthy | yes | **no (survives)** | only the targeted hold is removed |
| faulty (C2) | yes | **yes** | BOTH removed despite only one being named |

Raw output: `data/c2_direct_api_oracle_result.json`, `real_divergence_observed: true`. This is a
genuine, reproducible, live-SUT confirmation of the fault's documented mechanism -- not assumed
from the BUG_README description and not a forced result.

## 4. Empirical confirmation that this precondition never occurs in real generated traces

Rather than rely on the "one-shot bthread" argument alone, this was checked directly against
data: `scripts/c2_pool_scan.py` scans a trace for two successful (`expectedResponseCodes`
200-299 gated, never counting rejected negative tests -- an earlier draft of this script's FIRST
run counted ALL `POST /holds` attempts including rejected ones and found 182/620 false "hits";
fixed to require genuine simultaneous activity before re-running) `POST /holds` for the identical
pair, with the first not yet deleted when the second is created.

**Result across the same 620-trace, 119-file corpus Task 1 scanned: 0 hits.** This directly
corroborates the model-design argument with real data, not just code reading.

## 5. The fairness question (the brief's explicit methodological concern)

> "A separate scripted trigger is not automatically sufficient for Ranking evaluation... explain
> how any targeted trigger will be represented in the candidate pool and how the comparison
> remains fair."

It is not fair, and here is the specific mechanism why: every Ranking Function in this research
program scores candidate pools using State Features and CTD coverage dimensions, none of which
track "duplicate hold on an identical pair" (confirmed: none of the 5 retained/removed State
Features, nor the 26-unit CTD universe, encode this condition). If a single hand-crafted trace
containing C2's precondition were manually inserted into every candidate pool, its probability of
being *selected* by any given Ranking Function would be governed entirely by its score on OTHER,
unrelated dimensions -- which is incidental to C2, not a measure of that Ranking Function's
ability to find C2-triggering scenarios. A Ranking Function that happens to select the planted
trace would get credit it did not earn by actually targeting this fault; one that doesn't would
be blamed for missing something no amount of genuine optimization against its own scoring model
could ever have found, since the model structurally cannot generate this shape on its own. Any
resulting "detection rate" difference between Ranking Functions would be an artifact of
incidental trace composition, not a measurement of real fault-finding capability -- precisely the
failure mode Task 0's saturation/reachability distinction (referenced in
`DOCTORAL_SUT_INTEGRATION_REPORT.md`) was designed to prevent.

## Decision requested

Two honest paths, both consistent with "do not modify the original Provengo model without
explicit approval":

- **(A) Exclude C2 from the Ranking-Function comparison pipeline entirely**, keeping
  `c2_direct_api_oracle.py` as a standalone, documented correctness check (like a unit test) that
  confirms the SUT's C2 arm genuinely misbehaves -- useful for a different purpose (verifying the
  fault SUT itself is wired correctly) but never fed into any Ranking/State/CTD comparison.
- **(B) If the user wants C2 included in future Ranking comparisons**, the only methodologically
  sound path is changing the Provengo model's bthread-spawning restriction so a second `createHold`
  on an already-held identical pair becomes a genuinely generatable action -- a model change, which
  this task is explicitly not authorized to make unilaterally.

**No model file was modified in this investigation.** This document, plus the live-SUT evidence
above, is the "evidence and required decision" the brief asks to be presented rather than C2
being silently excluded.
