# Stage 4.8 — Generalized C1 Oracle Proof of Concept

Experimental, black-box checker, kept entirely separate from `fault_oracles.py` (unchanged).
No SUT/mutant/generator/pool/State/CTD/ranking file modified. No new SUT launches — this stage
is static analysis, reusing Stage 4.7's already-completed real replay only as validation ground
truth. Checker script: scratchpad-only
(`stage4_8_checker.py`), not part of the repo. Full results:
`research/stage4_diagnosis/data/stage4_8_checker_results.json`.

## 1. Checker design [CODE / HYPOTHESIS]

Two parallel worlds per trace, **shared `users`/`books` sets** (C1 never touches these) and
**independent `loans` sets**:

- `healthy_loans`: exact `add_loan`/`delete_loan` precondition logic from `sut.py:243-294` —
  success iff user exists, book exists, neither already has an active loan — evaluated against
  `healthy_loans` itself.
- `faulty_loans`: the **same** precondition logic, but evaluated against `faulty_loans`'s own,
  possibly-already-corrupted contents — exactly what the real mutant does, since `add_loan`/
  `delete_loan` are unmodified by C1 and simply operate on whatever the shared list currently
  contains `[CODE: feature-mutants-v001/server.py:15-16, "search_loans"/"delete_hold" are the
  only two wrapped views; add_loan and delete_loan pass through untouched]`.
- A **trigger**: a filtered `GET /loans` where the faulty-world filtered result is a non-empty
  strict subset of the faulty world's full list → compaction, identical to Stage 4.6.
- After a trigger, every subsequent `GET`/`POST`/`DELETE /loans` is compared healthy-vs-faulty and
  classified:
  - **A** — filtered GET exposes a missing relationship.
  - **B** — unfiltered GET exposes a missing relationship.
  - **C** — DELETE on a genuinely-active relationship 404s in the faulty world.
  - **D** — POST that should be rejected (duplicate loan) wrongly succeeds in the faulty world.
  - **E** — none observed; not needed for this corpus.
- `users`/`books` membership uses the same `expectedResponseCodes`-trusted shortcut as Stage 4.6 —
  **now independently validated** by Stage 4.7's real replay (Task 2 there confirmed this
  shortcut was accurate for all 3 checked traces).
- Eligibility for analysis used **only** "does this trace contain a trigger" (from Stage 4.6),
  never any prior knowledge of whether C1 was "detected" by any existing pipeline — per the
  integrity instruction not to use fault-detection outcomes to pick candidates.

## 2/3. Results over the 26 Stage-4.6 trigger traces [TRACE-EVIDENCE]

- **26 raw (pool, slot) trigger entries → 20 distinct trace contents** (cross-pool duplicates:
  `c933cc78d1170d9d`×3, `83a99bd7e5314e8d`×3, `c646065cfd629b1f`×2, `df23fd41118de599`×2 — the
  same cross-pool sharing mechanism already established in Stages 4.1/4.7).
- **A trigger alone is not a detection, confirmed directly**: of the 20 distinct trigger-containing
  traces, **only 9 (45%) produce any observable manifestation** in categories A-D; the other 11
  have a real compaction event but nothing later in that trace touches the erased relationship
  again before the trace ends.

| Category | Distinct traces hit | Hashes |
|---|---|---|
| **A** (filtered→filtered GET) | 3 | `6c7312a71e1b1334`, `df23fd41118de599`, `c5dcd4ddb7327dd2` |
| **B** (filtered→unfiltered GET) | **0** | none — confirms Stage 4.7's Task-4 hypothesis empirically across the full trigger population, not just the 3 checked there |
| **C** (DELETE → unexpected 404) | 6 | `6c7312a71e1b1334`, `c5dcd4ddb7327dd2`, `3a433c19682c7db8`, `a4bbe8575c020ede`, `83a99bd7e5314e8d`, `b4692cba9521f418` |
| **D** (POST wrongly accepted) | 4 | `919b11d15b59e0d3`, `c5dcd4ddb7327dd2`, `08f1f941a19969fa`, `a4bbe8575c020ede` |
| **E** (other) | 0 | none needed |

(Counts are per distinct trace, not summed across categories, per the no-double-counting rule —
several traces hit more than one category, e.g. `c5dcd4ddb7327dd2` hits A, C, **and** D.)

### Natural vs. seeded, among the 9 manifesting traces

| Hash | Origin | Categories | Occurs at |
|---|---|---|---|
| `6c7312a71e1b1334` | seeded_B2 | A, C | pool_1/slot_2 |
| `919b11d15b59e0d3` | **natural** | D | pool_1/slot_8 |
| `df23fd41118de599` | seeded_B2 | A | pool_3/slot_8, pool_10/slot_9 (same trace) |
| `c5dcd4ddb7327dd2` | **natural** | A, C, D | pool_4/slot_1 |
| `08f1f941a19969fa` | **natural** | D | pool_7/slot_6 |
| `3a433c19682c7db8` | seeded_B2 | C | pool_8/slot_0 |
| `a4bbe8575c020ede` | **natural** | C, D | pool_9/slot_7 |
| `83a99bd7e5314e8d` | seeded_B3 | C | pool_9/slot_9, pool_10/slot_4, pool_11/slot_8 (same trace) |
| `b4692cba9521f418` | seeded_B2 | C | pool_10/slot_0 |

**4 natural, 4 seeded_B2, 1 seeded_B3** — manifestation is not an artifact of seeding; the
majority split is even, and the single most severe category (D, write-level corruption) is
dominated by **natural** traces (3 of 4 D-hitting traces are natural).

## 4. Validation

**Positive controls — the 3 Stage 4.7 real-replay-confirmed traces.** The checker's static
categories are compared against Stage 4.7's actual HTTP responses:

| Hash | Real replay found (Stage 4.7) | Checker found (Stage 4.8) | Match? |
|---|---|---|---|
| `6c7312a71e1b1334` | DELETE→404 (C), filtered GET exposure (A) | A, C | **exact match** |
| `df23fd41118de599` | filtered GET exposure only (A) | A | **exact match** |
| `c5dcd4ddb7327dd2` | filtered GET (A), POST wrongly accepted (D), DELETE→404 (C) | A, C, D | **exact match** |

**Zero false positives, zero false negatives, zero unresolved cases against real SUT execution
on all 3 positive controls.**

**Negative controls**: 5 traces with **zero triggers at all** (pool_0, slots 0-4, all natural) —
checker correctly reports `manifestation=False`, `triggered=False` for all 5. The 11 distinct
trigger-but-no-manifestation traces listed above serve as a second negative-control class
("trigger present, no later divergence") — all correctly report `manifestation=False`.
**Across all controls checked: 0 false positives, 0 unresolved cases.**

## 5. Generalizability

The checker reduces to three reusable REST-level properties, independent of the loans endpoint
specifically:
1. **Reads preserve underlying relationships** — categories A/B (a GET must not change what a
   later GET of the same ground truth returns).
2. **Reads do not alter later business-operation outcomes** — categories C/D (a GET must not
   change whether a later DELETE/POST succeeds or fails).
3. **Business constraints remain consistent after read operations** — the property unifying C/D:
   precondition evaluation must be invariant to whether an intervening read occurred.

This is a mechanical, endpoint-agnostic template: for any REST collection with a filterable `GET`
and related create/delete operations (`/holds`, `/books`, `/users`), the same three checks apply
by substituting that collection's own create/delete history as ground truth and its own business
constraints (e.g., for holds: would a later `DELETE /holds/<id>` 404 for a still-active hold? would
a later `POST /holds` bypass whatever uniqueness constraint holds have, if any?). No change to the
checking logic itself is required — only the resource type and its constraint predicates.

## Limitations and recommended next step

- This stage is **entirely static** (per "no new SUT launches without explicit approval") except
  for reusing Stage 4.7's already-completed real executions as ground truth for the 3 positive
  controls. The other **6 newly-identified** manifesting traces (natural: `919b11d15b59e0d3`,
  `08f1f941a19969fa`, `a4bbe8575c020ede`; seeded: `3a433c19682c7db8`, `83a99bd7e5314e8d`,
  `b4692cba9521f418`) are **static-candidate findings only, not yet real-SUT-confirmed** — they
  carry the same high confidence as the 3 that WERE confirmed (identical mechanism, identical
  precondition logic, validated checker), but this distinction must be kept explicit rather than
  claimed as confirmed.
- Recommended next step: with explicit approval, real-replay exactly these 6 additional candidates
  (small, bounded, same harness as Stage 4.7) to raise the confirmed-manifestation count from 3/9
  to 9/9, before considering any change to the production evaluator.
