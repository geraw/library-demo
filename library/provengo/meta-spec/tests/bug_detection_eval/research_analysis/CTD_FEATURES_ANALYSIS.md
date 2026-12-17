# CTD Parameter Coverage — Analysis of All 26 Units

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, unchanged. Offline
analysis only. The 26-unit universe below was read directly from `ensemble-code.js`'s
`CTD_FEASIBLE_COMBINATIONS_BY_ACTION`/`CTD_UNIVERSE` (lines 307-342) — confirmed by printing
`CTD_UNIVERSE` from the loaded, unmodified sandbox, length 26, matching exactly. Per-unit hit data
is computed for all 132 real pilot candidates via `ctdParameterCoverageDetails` (the file's own,
unmodified function), not re-derived by hand.

## Headline finding

**20 of the 26 CTD units (77%) are hit by every single one of the 132 candidates.** Only 6 units
ever vary at all:

| Unit | Frequency (of 132) |
|---|---|
| `createLoan:DELETED,VALID` | 131/132 |
| `createLoan:VALID,DELETED` | 131/132 |
| `createHold:DELETED,VALID` | 128/132 |
| `createHold:VALID,DELETED` | 131/132 |
| `deleteHold:DELETED` | 131/132 |
| `deleteLoan:DELETED` | 129/132 |

Every other unit — both `createBook`/`createUser` units, all four `VALID`/`VALID_NONEXISTENT`
`createLoan`/`createHold` combinations, and every `VALID`/`VALID_NONEXISTENT` unit for
`deleteBook`/`deleteUser`/`deleteHold`/`deleteLoan` — is **exactly 132/132**. **At the pool sizes
and ensemble sizes this pilot used, CTD Parameter Coverage carries almost no discriminating
information: a candidate's CTD score is overwhelmingly determined by whether it happens to touch
the 6 `DELETED`-class units, not by the other 20.**

## Why this happens (read from the model, not guessed)

The 20 saturated units are exactly the ones whose generator (per `interfaces.library.js`) needs
**no special precondition**: plain creates, plain deletes, and the `VALID_NONEXISTENT`
(deliberately-missing-id) negative tests, which `lib_stories.js` spawns essentially
unconditionally and repeatedly throughout any sufficiently long trace. The 6 non-saturated units
all require a `DELETED` classification specifically — i.e., a request that references an entity
**by its old id, after that entity has already been deleted** (`"...no longer exists"` wording,
per `CTD_ACTION_SPEC`'s `deletedPattern` entries) — which requires a *specific prior delete* to
have already happened earlier in the *same* trace before the reference event. That is a strictly
harder, sequencing-dependent condition than every other unit in the universe, and it is the only
part of the 26-unit universe this pilot's data shows actually discriminates between candidates.

## Redundancy among the 6 non-saturated units

| Pair | phi |
|---|---|
| `createLoan:VALID,DELETED` ↔ `createHold:VALID,DELETED` | **1.00 — perfectly redundant** |
| `createLoan:DELETED,VALID` ↔ `createHold:DELETED,VALID` | 0.49 — moderate |
| every other pair among the 6 | −0.03 to 0.00 — essentially uncorrelated |

**`createLoan:VALID,DELETED` and `createHold:VALID,DELETED` are perfectly redundant in this
data** — both require "a request whose *second* field (bookId) refers to a deleted book," and in
every one of the 132 candidates, whenever one fires so does the other. This matches the model
directly: both conditions are driven by the same underlying generator pattern (a deleted-book
reference), just issued through two different action types.

## Per-unit table (full 26)

| CTD unit | Frequency | Saturated | Business meaning |
|---|---|---|---|
| `createBook:VALID` | 132/132 | Yes | Any book creation |
| `createUser:VALID` | 132/132 | Yes | Any user creation |
| `createLoan:VALID,VALID` | 132/132 | Yes | A normal, well-formed loan |
| `createLoan:VALID,VALID_NONEXISTENT` | 132/132 | Yes | Loan referencing a real user + a deliberately nonexistent book |
| `createLoan:VALID_NONEXISTENT,VALID` | 132/132 | Yes | Loan referencing a deliberately nonexistent user + a real book |
| `createLoan:VALID_NONEXISTENT,VALID_NONEXISTENT` | 132/132 | Yes | Loan with both ids deliberately nonexistent |
| `createLoan:DELETED,VALID` | **131/132** | Nearly | Loan referencing a user id that *was* real but has since been deleted |
| `createLoan:VALID,DELETED` | **131/132** | Nearly | Loan referencing a book id that *was* real but has since been deleted |
| `createHold:VALID,VALID` | 132/132 | Yes | A normal, well-formed hold |
| `createHold:VALID,VALID_NONEXISTENT` | 132/132 | Yes | Hold with a nonexistent book |
| `createHold:VALID_NONEXISTENT,VALID` | 132/132 | Yes | Hold with a nonexistent user |
| `createHold:VALID_NONEXISTENT,VALID_NONEXISTENT` | 132/132 | Yes | Hold with both nonexistent |
| `createHold:DELETED,VALID` | **128/132** | Nearly (lowest of the 26) | Hold referencing a deleted user id |
| `createHold:VALID,DELETED` | **131/132** | Nearly | Hold referencing a deleted book id |
| `deleteBook:VALID` | 132/132 | Yes | Deleting a book that exists |
| `deleteBook:VALID_NONEXISTENT` | 132/132 | Yes | Deleting a book id that was never created |
| `deleteBook:DELETED` | 132/132 | Yes | Deleting a book id a second time |
| `deleteUser:VALID` | 132/132 | Yes | Deleting a user that exists |
| `deleteUser:VALID_NONEXISTENT` | 132/132 | Yes | Deleting a user id never created |
| `deleteUser:DELETED` | 132/132 | Yes | Deleting a user id a second time |
| `deleteHold:VALID` | 132/132 | Yes | Deleting a hold that exists |
| `deleteHold:VALID_NONEXISTENT` | 132/132 | Yes | Deleting a hold id never created |
| `deleteHold:DELETED` | **131/132** | Nearly | Deleting a hold id a second time |
| `deleteLoan:VALID` | 132/132 | Yes | Deleting a loan that exists |
| `deleteLoan:VALID_NONEXISTENT` | 132/132 | Yes | Deleting a loan-pair id never created |
| `deleteLoan:DELETED` | **129/132** | Nearly | Deleting a loan-pair id a second time |

## Should all 26 units retain equal weight?

**No, not on the evidence here — but "equal weight" is not quite the right framing either.**
`ctdParameterCoverageFunction` already treats all 26 as a flat Set-membership fraction (each unit
contributes `1/26` once hit, regardless of how often). The actual problem this data reveals is not
weighting but **range compression**: 20 of the 26 contribute a (nearly) constant `20/26 ≈ 76.9`
points to every candidate's CTD score, so the *entire* discriminating range of CTD Parameter
Coverage in this pilot comes from the remaining 6 units — i.e., **CTD coverage behaves like a
6-unit metric wearing a 26-unit label**, at these pool/ensemble sizes. Up-weighting the 6
non-saturated units specifically (not just any arbitrary subset) would be evidence-supported;
up-weighting an arbitrary different subset would not be.

## Does the CTD universe miss important interaction categories?

**Likely yes, with an explicit, model-grounded candidate, not a speculative one.** The
`DELETED`-class units are already the universe's *only* sequencing-dependent category (a request
must follow a specific prior delete), and they are exactly the units that still discriminate. This
suggests the universe under-represents **multi-step id-reuse/relifecycle sequences** generally —
consistent with `CANDIDATE_GENERATION_DESIGN.md`'s independent finding (from the Track-2
structural-metrics work) that **`lifecycle_recreate_cycles` was 0 across 22 naturally-sampled
traces** in two separate samples: the CTD universe's `DELETED` classes test "reference something
already deleted," but there is **no CTD unit at all for "an id was deleted and then reused by a
new create"** (C3's precondition family) — a real, named gap, visible from both the CTD-unit data
here and the independent structural-metrics finding in the candidate-generation work, not derived
from only one source.

**Proposed missing category** (documented for future design, not implemented — Task restriction:
do not change the CTD universe): an **id-recycling** unit per creatable entity type
(`createBook:ID_REUSED_AFTER_DELETE`, analogous for `createUser`), classified from whether the
newly-created entity's id matches a *previously deleted* entity's id — directly addressing the
gap just identified, and directly motivated by a real validated fault (C3), disclosed as such.

## Evidence gaps

- This analysis is based on the 3-fault pilot's 132 candidates only (10-trace pools, sizes 3/5).
  Whether CTD saturation is this severe at larger pool/ensemble sizes was not tested here (offline
  recomputation against the already-saved 15-trace raw samples at larger synthetic ensemble sizes
  is a cheap, SUT-free follow-up, not performed in this pass).
- `createHold:DELETED,VALID` (128/132, the single least-saturated unit in the universe) was not
  individually traced back to specific candidates to confirm *why* those 4 candidates miss it —
  flagged as a gap, not filled with a guess.
