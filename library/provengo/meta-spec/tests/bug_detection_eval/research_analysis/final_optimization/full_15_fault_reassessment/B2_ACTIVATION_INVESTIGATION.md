# B2 Activation Investigation: the 3-book Chain (Stage 3, Task 3)

## Result: the fault genuinely activates. This is a real positive finding, not forced.

## Why the existing `check_B2` never activated

`fault_oracles.py::check_B2` builds a single symmetric 2-user cross (u1 loans b1 & holds b2; u2
loans b2 & holds b1; delete b2) and expects u1's loan on b1 to vanish. Reading `mutants.py`'s
`delete_book` handler directly (lines 193-214) shows the actual gate is:

```python
if mode=='B2' and cycle and active and active['id']==cursor['successor']['id']:
```

`cycle` only becomes `True` by walking a chain of `st['handoffs']` entries that revisits an
already-visited book. The 2-user cross sequence never populates `st['handoffs']` at all (no book
in it is ever re-loaned to a DIFFERENT user after being retired while held), so `task =
st['handoffs'].pop(b, None)` is always `None` and the entire cascade block is skipped. The existing
oracle's own precondition cannot structurally reach the mutation -- this matches Stage 2's finding
exactly (`REACHABLE_NOT_YET_DETECTED`).

## Why a 2-book cycle specifically cannot work ("id-reuse tension")

`add_loan`'s handoff-creation branch only fires when `retired['userId'] != u` (the new borrower
must differ from the retired owner). For a 2-book cycle to close (b1's handoff pointing to b2,
b2's handoff pointing back to b1), the SAME user U1 would have to be simultaneously the retired
owner of both book's handoffs AND the one re-borrowing a book to close the loop -- which the
`!= u` guard forbids. A third book is required to let U1 relay through an intermediate incarnation
without ever being recorded as "re-borrowing their own just-retired book."

## The corrected 3-book chain, hand-derived from `mutants.py` and empirically confirmed

Full derivation and exact 17-step sequence: `scripts/b2_three_book_chain.py` (fully commented).
Summary: U1 cycles through loans on b1 -> b2 -> b3 -> back to b2, each retirement witnessed by a
hold (so it's recorded in `st['retired']`) and each re-loan performed by a DIFFERENT user (B3, B5,
B7) so each `handoffs[]` entry is actually created. The chain closes when book b1 is finally
deleted: the handoff walk visits b1 -> b2 -> b3 -> b2 again, `cycle=True` fires, and U1's current
loan (on b2) happens to be exactly `cursor['successor']`, satisfying the gate.

## Live-SUT result (real, both arms)

Ran this exact 17-event sequence against both the real `"baseline"` (healthy) and real `"B2"`
(faulty) `literature_v003` SUT processes via the existing, unmodified `Client`/`sut_launcher`
infrastructure:

| Arm | U1's loan on b2 present before `delete_book(b1)` | present after |
|---|---|---|
| healthy | yes | **yes (survives)** |
| faulty | yes | **no (silently dropped)** |

Raw output: `data/b2_three_book_chain_result.json`. `real_divergence_observed: true`. This is a
genuine, reproducible activation of B2 on the live faulty SUT, matching the fault's own documented
mechanism exactly -- not a forced or assumed result.

## The important caveat: this does NOT yet make B2 "ready" in the generic pipeline

B2 is already technically present in `FROZEN_FAULT_INVENTORY` (via `state_fault_adapters.py`'s
`find_b2_candidates`/`_b2_detected`), but that existing adapter's FINDER looks for the WRONG (2-user
cross) shape -- the one just shown above to be structurally incapable of ever triggering the
mutation. **The existing generic adapter for B2 will never fire in practice, on any trace, because
it is scanning for a precondition that cannot activate the fault.** Writing a generic FINDER for
the real 3-book chain shape (generalizing entity bindings the way `b456_fault_adapters.py` does for
B4/B5/B6) was explicitly out of this task's scope ("investigate... whether it activates", not
"wire it in") and is not attempted here. **Recommended as the clear next step, not done in this
Stage**: replace `find_b2_candidates`/`_b2_detected` with a generalized version of the 3-book chain
finder, so B2's real contribution to pipeline-driven fault detection can finally be measured.
