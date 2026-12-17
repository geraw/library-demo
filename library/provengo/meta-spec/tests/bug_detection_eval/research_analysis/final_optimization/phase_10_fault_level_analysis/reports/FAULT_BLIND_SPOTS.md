# Fault Blind Spots — Phase 10

## 1. Faults never detected by any configuration (structural blind spots)

### `B1` — 0/88, consistently `NOT_DETECTED`, never `NOT_APPLICABLE`

Not a new finding, but independently re-confirmed a **fifth** time this campaign: Phase 1's
baseline (0/22 sprint, 0/24 Phase 5), Phase 2 (0/48), Phase 3 (0/31), Phase 4 (0/40 across all 4
ranking methods, all 10 pools), and now Phase 9/10 (0/88). Every single occurrence across the
entire campaign is `NOT_DETECTED`, never `NOT_APPLICABLE` — the oracle considers it reachable on
every pool, it just never fires.

**Evidence-based hypothesis (grounded directly in `fault_oracles.py:170-188`, read this phase, not
inferred from the identifier):** `B1` requires an exact hold-queue ownership hand-off sequence —
3-4 users, 2 books, a specific interleaving of `loan`/`hold`/`deleteLoan`/`deleteHold` that forms a
hold-queue "ticket," hands it off once, then triggers a *second* hand-off on the *last* hold
removal while the ticket is in the `handed` state. The oracle's own docstring spells out a
precise ≥10-event choreography. This is a far more specific and deeper compound sequence than any
of the 7 state features examined in Phase 7-9 (including the 2 retained and 5 new candidates)
are designed to detect — none of them models hold-queue hand-off at all, only simpler hold/loan
co-occurrence conditions. **Classification: evidence points to a trace-generation/feature-coverage
gap (the exact sequence is apparently never or almost never produced under current natural
sampling), not an oracle defect** — the oracle correctly returns a computed result every time, and
the precondition logic in the oracle is independently legible and self-consistent. This is a
hypothesis, not a proven cause — no instrumentation exists yet to directly confirm the exact
sequence never occurs in generated traces; see the proposed minimal follow-up below.

### `B2` — 0/44 applicable, `NOT_DETECTED` or `REPLAY_ERROR`, never `DETECTED`

**Evidence-based hypothesis (grounded in `fault_oracles.py:445-465`):** `B2`'s precondition is an
exact symmetric cross — user 1 loans book 1 and holds book 2; user 2 loans book 2 and holds book
1 — followed by deleting book 2 and checking that user 1's unrelated loan on book 1 survives.
**This precondition is structurally identical to the business scenario the previously-developed
`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` candidate feature was built to detect** (see Phase 7's
catalog and this campaign's earlier corrected occurrence-rate finding: 0%-6.7%, i.e. rare). Two
compounding factors plausibly explain `B2`'s complete non-detection: (a) the triggering scenario
itself is rare under natural sampling (consistent with that feature's low occurrence rate), and
(b) even when a *similar-looking* crossed-hold state occurs, there is no guarantee it is the exact
symmetric cross *and* that the specific book deleted is the one whose removal triggers the
cascade — the oracle's precondition is narrower than the feature's detection predicate. **This is
the strongest concrete, source-grounded hypothesis this phase can offer** without running new
trace-generation experiments; it directly connects `B2`'s blind-spot status to a feature this
same campaign already evaluated and found to add zero incremental value (Phase 6) — suggesting
that feature's "zero value" finding may itself be a symptom of the scenario's rarity rather than
proof the feature's conceptual target is irrelevant.

## 2. Faults with high applicability but low detection

- `F2`: 0.300 detection rate among applicable cells (24/80), but also 20/88 `REPLAY_ERROR` — see
  Section 3, a meaningful fraction of its apparent "low detection" is actually error-masked.
- `F3`: 0.205 (8/39), the lowest nonzero rate, with the *least* applicability of any fault (39/88 —
  `NOT_APPLICABLE` 49/88 times) and 19/88 `REPLAY_ERROR`. Both low applicability and a high error
  rate compound to make `F3` the hardest fault in this inventory to get real signal from.
- `F4`: 0.381 (32/84) — no replay errors, so this is a genuine, uncontaminated moderate-difficulty
  rate, not an artifact.
- `C3`: 0.364 (32/88) — same, uncontaminated, genuinely moderate.

## 3. Faults all configurations appear unable to expose cleanly: `F2`/`F3` replay-error contamination extends well beyond the originally diagnosed instance

Phase 3 of this campaign root-caused a `REPLAY_ERROR` class as a reproducible `UnmappedIdError`:
an RTV placeholder (e.g. `@{BOOK3}`) referenced before the event that creates it, confirmed in
exactly `v4_pool_2` trace 0. Phase 4 built a general detector for this class
(`phase_4_final_validation/src/trace_validity_filter.py`) but explicitly **declined** to use it as
an automatic exclusion rule, because — in Phase 4's own documented words — it "also flag[s]
additional HOLD-type references that cannot be confidently distinguished from legitimate behavior
without more schema verification" (`FROZEN_FINAL_CONFIGURATION.md:14-16`).

This phase re-ran that existing, unmodified detector (read-only; no new traces, no protected files
touched) against the raw pool definitions for every pool in this experiment, to check whether the
broader `REPLAY_ERROR` pattern observed in Phase 9/10's data (beyond the single known
`v4_pool_2` instance) correlates with it:

| Pool | Traces flagged / 10 | Violation types found |
|---|---:|---|
| `v4_pool_2` (known positive control) | 5 | BOOK (trace 0, the confirmed bug), HOLD (traces 2,3,6,9) |
| `v5_pool_3` | 5 | BOOK (trace 5), HOLD (traces 1,2,4,9) |
| `v5_pool_4` | 7 | BOOK (trace 2), HOLD (traces 3,5,6,7,8), USER (trace 1) |
| `v5_pool_6` | 7 | HOLD (traces 0,3,4,8,9), USER (traces 1,7) — **no BOOK-type flag in this pool** |
| `v5_pool_7` | 6 | BOOK (trace 0), HOLD (traces 2,5,7,9), USER (trace 8) |

**Direct correlation check** (every `(pool, config)` cell where `F2`, `F3`, or `B2` shows
`REPLAY_ERROR`, cross-referenced against that cell's actual selected ensemble indices): in
**every single one of the 43 such cells**, the selected ensemble contains at least one
filter-flagged trace. In 4 of the 5 pools (`v4_pool_2`, `v5_pool_3`, `v5_pool_4`, `v5_pool_7`), the
flagged trace carries the **confirmed** `BOOK`-type violation — the same bug class Phase 3
root-caused, now shown to recur in 3 additional pools beyond the one originally diagnosed. In
`v5_pool_6`, only `HOLD`/`USER`-type flags are present among the selected traces — **this pool's
`F3` `REPLAY_ERROR` instances cannot yet be attributed with confidence to the confirmed bug class**
and are classified `REQUIRES_FURTHER_SEMANTIC_ANALYSIS`, consistent with Phase 4's own disclosed
reservation about this heuristic's `HOLD`/`USER` flags.

**Classification for this blind-spot cause**: for the `BOOK`-type instances, `CONFIRMED` — same
bug, wider footprint than previously documented (Phase 3 examined only `v4_pool_2`; this is the
first phase to check the other 10 development pools against the same detector). For the
`HOLD`/`USER`-type instances, `REQUIRES_FURTHER_SEMANTIC_ANALYSIS` — correctly not escalated to
"confirmed defect," per Phase 4's own caution and this phase's brief's "do not guess the cause
without evidence" instruction. Either way, this is evidence that **trace-generation irregularities
are more widespread across the development pool set than previously documented**, and a nontrivial
share of this campaign's apparent `F2`/`F3`/`B2` detection difficulty is an artifact of generation
defects, not solely a property of the ranking/selection/feature mechanism.

### Follow-up: full 11-pool scan (completed this phase, beyond the brief's minimum)

Having found this in 5 pools via the `REPLAY_ERROR` trail, this phase ran the same existing,
unmodified detector against **all 11** development pools' raw definitions for completeness
(`data/full_validity_scan_all_11_pools.json`):

| Pool | Flagged/10 | BOOK | HOLD | USER |
|---|---:|---:|---:|---:|
| `v4_pool_0` | 4 | 0 | 4 | 0 |
| `v4_pool_1` | 3 | 1 | 3 | 0 |
| `v4_pool_2` | 5 | 1 | 5 | 0 |
| `v5_pool_0` | 5 | 0 | 4 | 1 |
| `v5_pool_1` | 4 | 1 | 4 | 0 |
| `v5_pool_2` | 7 | 3 | 7 | 0 |
| `v5_pool_3` | 5 | 1 | 5 | 0 |
| `v5_pool_4` | 7 | 1 | 6 | 1 |
| `v5_pool_5` | 7 | 0 | 6 | 1 |
| `v5_pool_6` | 7 | 0 | 5 | 2 |
| `v5_pool_7` | 6 | 1 | 5 | 1 |

**Every one of the 11 development pools has at least 3 of 10 traces flagged (correction made
during Phase 10 recovery: directly recounted from `data/full_validity_scan_all_11_pools.json`),
and the confirmed `BOOK`-type violation appears in 7 of 11 pools** — `v4_pool_1`, `v4_pool_2`,
`v5_pool_1`, `v5_pool_2`, `v5_pool_3`, `v5_pool_4`, `v5_pool_7` (not just the 4 this phase
originally traced through `REPLAY_ERROR` cells: `v4_pool_2`, `v5_pool_3`, `v5_pool_4`,
`v5_pool_7`). `v4_pool_0`, `v5_pool_0`, `v5_pool_5`, and `v5_pool_6` show zero `BOOK`-type flags
despite heavy `HOLD`/`USER` flagging, meaning their irregularities (if genuine) are entirely of
the unconfirmed class. Some pools with confirmed `BOOK`-type violations (`v4_pool_1`, `v5_pool_1`,
`v5_pool_2`) never showed a `REPLAY_ERROR` for the 9 primary faults in Phase 9's data — the
flagged trace evidently wasn't selected into any of the 8 configurations' ensembles, or the
violating placeholder reference was never exercised by a primary-fault oracle check at replay
time. **This means the defect's prevalence (30-70% of traces per pool, all 11 pools) is
substantially larger than its visible impact via `REPLAY_ERROR` in this specific experiment** —
the latter is a lower bound, not the full extent, of affected traces in this development pool set.

## Proposed minimal follow-up experiments (not run this phase)

1. **For `B1`**: instrument trace generation (or scan a larger existing trace corpus, e.g. the 955
   traces Phase 8 already scanned for its own purposes) for the exact hold-queue hand-off
   sub-sequence the oracle requires, to determine empirically whether it has ever occurred in any
   generated trace, independent of whether it was ever selected into a 5-trace ensemble. This is a
   read-only scan of already-existing data and would not require new trace generation.
2. **For `B2`**: similarly scan existing traces for the exact symmetric 2-user/2-book cross
   precondition (not just the looser `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` feature predicate) to
   separate "scenario never occurs" from "scenario occurs but the feature's broader predicate
   doesn't guarantee the oracle's narrower one."
3. **For the `v5_pool_6` `HOLD`/`USER`-type flags**: manually hand-trace one flagged `HOLD`-type
   violation (the same method Phase 8 used for its own correctness spot-check) to determine whether
   it reflects a genuine out-of-order reference or a legitimate hold-id reuse pattern this simple
   heuristic cannot distinguish — directly resolving the ambiguity Phase 4 left open.
