# Stage 4.6 — C1 Observation Check (read-only, static trace simulation)

Scope: static analysis only, no SUT runs, no file edits to SUT/mutant/oracle/generator/pools/
States/CTD/ranking. Simulation script: `C:\Users\layan\AppData\Local\Temp\claude\s\096006397343\scratchpad\stage4_6_c1_sim.py`
(scratchpad, not part of the repo). Full machine-readable results:
`research/stage4_diagnosis/data/stage4_6_c1_sim_results.json`.

## Method [CODE / HYPOTHESIS]

Two parallel loan-state simulations were run per trace, over all 120 traces in
`overnight_research_campaign/data/pools/pool_0..11.json`:

- **healthy_loans**: a set of `(userId, bookId)` pairs, updated only by `POST /loans` (add, when
  `201` is in that event's own `expectedResponseCodes`) and `DELETE /loans/<u>/<b>` (remove, when
  `200` is expected) `[CODE: sut.py:243-294, the real add_loan/delete_loan preconditions these
  expected codes are designed to mirror]`. `GET /loans` never mutates this set — this is the
  healthy `search_loans` semantics at `sut.py:297-321`.
- **faulty_loans**: updated identically by every `POST`/`DELETE`, but on every `GET /loans` that
  carries `userId` and/or `bookId`, the filtered subset of the CURRENT `faulty_loans` is computed
  first; if that subset is non-empty and a strict subset of `faulty_loans`, `faulty_loans` is
  replaced by exactly that subset — reproducing `feature-mutants-v001/server.py:22-29`'s
  `original.loans[:] = selected` compaction exactly, including that it compacts the *already
  possibly-diverged* faulty list, not a fresh healthy copy, as the mutant's own code does (it reads
  and writes the one shared `original.loans`).
- **[HYPOTHESIS / METHOD NOTE]**: `POST`/`DELETE /loans` state transitions were taken directly from
  each event's own `expectedResponseCodes` rather than independently re-deriving full user/book
  precondition logic from scratch. This is a time-boxed simplification, not independently
  re-verified against `sut.py`'s full precondition chain (user exists, book exists, no existing
  loan on either side) in this pass — Stage 4.3/4.4 established that this corpus's own
  model-side verification logic tracks real relationship state accurately (zero discrepancies
  found against the reference oracle), which is why this shortcut was taken under the time box, but
  it is not re-proven here and should be flagged as such.
- Entity identity: `@{USER_N}`/`@{BOOK_N}` RTV placeholder tokens appearing in a `GET /loans`
  event's own `parameters` (unlike `POST`/`DELETE /loans`, whose `parameters` are already
  numerically normalized by the trace format) were resolved to the logical integer `N` directly —
  the same logical numbering already used everywhere else in the trace format `[TRACE-EVIDENCE:
  pool_0.json, slot_0, "Create: User 3"/"id":3 vs "Create: Loan 3/3"/"userId":3 use the same N]`.
- **Trigger**: a filtered `GET /loans` event where `0 < len(filtered faulty_loans) < len(faulty_loans)`
  at that point in the trace.
- **Observable divergence**: after at least one trigger has fired in a trace, any LATER `GET
  /loans` event (filtered or unfiltered) where the filter applied to `healthy_loans` at that point
  differs from the same filter applied to the (already-compacted) `faulty_loans` at that point.
  Since `healthy_loans` and `faulty_loans` are updated identically by every `POST`/`DELETE` and only
  diverge at a trigger's compaction, any such later difference is by construction attributable to
  an earlier trigger, not some unrelated effect.

## Results [TRACE-EVIDENCE]

- **120/120 traces processed**, all from `overnight_research_campaign/data/pools/pool_0..11.json`
  — **TIER2** pools (the verified, authoritative production pool source confirmed in Stage 4.1;
  not re-verified again in this pass).
- **Traces with ≥1 C1 trigger (a filtered `GET /loans` that would compact the backing list under
  C1): 26/120.**
- **Traces with ≥1 observable divergence after a trigger: 4/120.**

### First example [TRACE-EVIDENCE: pool_1, slot_2, hash 6c7312a71e1b1334]

This trace is a **seeded_B2** trace, not a natural one `[CODE: pool_provenance.json, pool_1.origins[2]
== "seeded_B2"]` — consistent with its filler-style event description ("Verify: User 7 loan state
(filler)") and its use of user id 7, outside the natural generator's fixed 4-user universe
established in Stage 4.4's Task 3 finding (`NUMBER_OF_USERS = 4`). This does not disqualify it as a
real C1 observation opportunity — the simulation only depends on real request/response semantics,
not on which generator produced the trace — but it is worth flagging since C1 has no seeding
mechanism of its own (only B2/B3 do); this opportunity arose incidentally from the filler reads a
B2-seeded trace happened to contain.

- **Trigger** (event index 24): `GET /loans?userId=7` (description: "Verify: User 7 loan state
  (filler)"). At that point `faulty_loans = {(1,2), (3,1), (7,3)}`; the filter selects `{(7,3)}`,
  a non-empty strict subset → compaction: `faulty_loans` becomes exactly `{(7,3)}`, silently
  dropping `(1,2)` and `(3,1)`.
- **Divergence #1** (event index 27): `GET /loans?userId=1&bookId=2` (description: "Verify: Loan
  1/2 state (before)"). Healthy result: `[(1,2)]` (the loan is still genuinely active). Faulty
  result: `[]` — the exact loan this specific filtered query is asking about has already been
  silently erased by the unrelated trigger three events earlier.
- **Divergence #2** (event index 29): the same filter repeated later in the trace ("Verify: Loan
  1/2 state (after)") — same healthy-vs-faulty mismatch, confirming the loss is permanent for the
  rest of the trace, not a one-off read artifact.

The two calls that matter most: the trigger (`GET /loans?userId=7`) and the first divergent read
(`GET /loans?userId=1&bookId=2`) three events later — i.e. the C1 fault is observable here via a
**second filtered read on an unrelated pair**, not only via an unfiltered read-back as the current
oracle checks (see Task 3 below).

## Task 3 — what the current C1 oracle actually checks [CODE: fault_oracles.py:377-401]

**The current oracle checks only the single hard-coded unfiltered read-back scenario — it does
not implement the general invariant.**

```python
c.get_loans(userId=dana)        # fault_oracles.py:390 — the one filtered trigger read
status, after = c.get_loans()   # fault_oracles.py:391 — the one later read, and it is ALWAYS unfiltered
...
lost_unrelated_loan = isinstance(after, list) and len(after) < 2   # fault_oracles.py:393
r.detected = lost_unrelated_loan                                    # fault_oracles.py:396
```

This is a fixed 4-step script (2 creates, 1 filtered trigger, 1 *unfiltered* read-back), evaluated
by the oracle's own dedicated `Client` calls, not a property checked against an arbitrary trace's
existing event sequence. It would **not** detect this stage's own first example (pool_1/slot_2):
that trace's second divergent read (event 29) is itself filtered (`userId=1&bookId=2`), and the
oracle never performs or checks a filtered-after-filtered comparison — only
"filtered-trigger-then-unfiltered-readback." The general invariant ("no read may ever cause a
later read — filtered or unfiltered — to omit a loan that genuinely still exists") is broader than
what lines 390-396 implement.

## Task 4 — proposed general invariant-based check (text only, not implemented)

For a trace with an independently-tracked ground-truth loan set (from its own `POST`/`DELETE`
events), flag C1 as DETECTED if **any** `GET /loans` event (filtered or unfiltered) returns a
result that omits a `(userId, bookId)` pair the ground truth says is still active at that point —
regardless of whether an earlier read used a filter, and regardless of whether the detecting read
itself is filtered. This subsumes the current oracle's single unfiltered-read-back case as one
instance and would raise C1's observable-opportunity population from 1 hand-built scenario to the
26-trigger / 4-divergence population measured directly above.

## Summary of verified vs. hypothesis

- `[TRACE-EVIDENCE]`: 26/120 traces contain a C1 trigger; 4/120 contain a provable later
  divergence under this simulation, over the TIER2 production pools.
- `[CODE]`: the oracle's detection logic (`fault_oracles.py:390-396`) is a fixed scenario, strictly
  narrower than the general "no read removes a still-active loan" invariant.
- `[HYPOTHESIS / METHOD NOTE]`: healthy loan-state transitions were derived from each event's own
  `expectedResponseCodes` rather than fully re-implemented preconditions — a time-boxed
  simplification, not independently re-verified in this pass.
