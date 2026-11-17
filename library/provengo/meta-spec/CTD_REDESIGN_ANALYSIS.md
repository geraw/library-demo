# CTD Parameter Coverage Redesign — Analysis (not yet implemented)

Produced from a real `provengo sample --size 8 --max-length 80` run against a live `sut.py`,
on `parameter-coverage-redesign` @ `424c04c` (post single-event-actions merge). 8 traces, 622
events, saved at `library/provengo/products/run-source/samples.json`. No production code,
ranking function, or State Coverage logic was changed to produce this report — observations
below are read directly from that real trace file.

## 1. Real trace evidence

### 1.1 Endpoint/action inventory (observed counts, this sample)

| Method | Path | Count | Codes seen | `parameters` keys |
|---|---|---:|---|---|
| POST | /books | 32 | 201 | description, id |
| POST | /users | 31 | 201 | description, id |
| POST | /loans | 90 | 201, 400 | description, userId, bookId |
| POST | /holds | 76 | 201, 400 | description, id, userId, bookId |
| DELETE | /books/{id} | 58 | 200, 400, 404 | description, id |
| DELETE | /users/{id} | 55 | 200, 400, 404 | description, id |
| DELETE | /holds/{id} | 27 | 200, 404 | description, id, userId, bookId |
| DELETE | /loans/{userId}/{bookId} | 19 | 200, 404 | description, userId, bookId |
| GET | /books, /books/{id}, /users, /holds, /loans | 212 | 200, 404 | description, q or userId/bookId |

**Observed fact:** no event anywhere in the sample carries `data.model`. All 622 events carry
`data.parameters` with a `description` string. This matches, with real data, what the earlier
branch review inferred from reading the code.

### 1.2 How ids actually appear (real examples, verbatim from the trace)

```
DELETE /books/@{BOOK1}      params: {description:"Delete: Book 1", id:1}                                    -> 200 (VALID)
DELETE /books/@{BOOK2}      params: {description:"Verify: delete Book 2 is rejected because the book is on loan or on hold", id:2} -> 400 (business-blocked, NOT an id-class issue)
DELETE /books/@{BOOK1}      params: {description:"Verify: delete Book 1 is rejected because the book no longer exists", id:1}      -> 404 (DELETED)
DELETE /books/1000000001    params: {description:"Verify: delete Book 1000000001 is rejected because the book does not exist", id:1000000001.0} -> 404 (NEVER EXISTED)
POST /loans                 params: {description:"Create: Loan 2/2", userId:2, bookId:2}                    -> 201 (VALID,VALID)
POST /loans                 params: {description:"Verify: create Loan 1/1 is rejected because the book no longer exists", userId:1, bookId:1} -> 400 (VALID, DELETED)
POST /loans                 params: {description:"Verify: create Loan 1000000001/1000000002 is rejected because neither the reader nor the book exists", userId:1000000001.0, bookId:1000000002.0} -> 400 (VALID_NONEXISTENT, VALID_NONEXISTENT)
```

**Key observed fact (this is the finding the redesign hinges on):** `parameters.id`/`userId`/
`bookId` already carry the *logical* id as a plain number — small (1-4 range here) for anything
ever created, ≥ 1000000 for a deliberately-nonexistent reference (same threshold convention the
old design used). **But a deleted entity's id is numerically indistinguishable from a currently-
valid one** (both `id:1`) — the only signal that it's deleted is `parameters.description`'s text
("no longer exists" vs. no such phrase) together with the 404 code. This was true in the
branch-review round's code reading and is **now confirmed against real executed traces**, not
just source code.

### 1.3 Create vs. delete, and multi-parameter combinations

- `createBook`/`createUser`: one string param each (`title`/`name`). Every observed value is a
  normal non-empty string (`"Book title 2"`, `"User name 3"`, ...) — no malformed variant
  appears anywhere in 622 events, confirming fuzzing is gone in practice, not just in the source.
- `createLoan`/`createHold`: two **independent** id references (userId, bookId) — genuinely
  cross-productable, confirmed by real examples mixing classes per field (e.g. `userId:1`
  VALID with `bookId:1000000001.0` VALID_NONEXISTENT in the same event).
- `deleteLoan`: addressed by a `(userId, bookId)` **pair that stands for one relationship**, not
  two independently-classifiable fields — confirmed from `tryToDeleteNonexistingLoanAndExpectError`
  (both ids sent as plain/unresolved, pair never existed) and `tryToDeleteDeletedLoanAndExpectError`
  (both ids RTV-resolved, pair existed and was removed): there is no generator producing "user
  deleted, book fine" for a loan *delete* (that distinction only exists on the *create* side).
  So `deleteLoan` gets one joint class, like `deleteBook`/`deleteUser`/`deleteHold`, not a 3x3.

### 1.4 Old vs. new structure

| | Old (fuzzing-era) assumption | New (observed) reality |
|---|---|---|
| Action identity | `data.model.name` ("`action (label): id`") | verb + URL path (no `data.model` exists at all) |
| Id location | JSON body (create) / URL path tail (delete) | `data.parameters.<field>` uniformly, for create **and** delete |
| Id classes | VALID, VALID_NONEXISTENT, MISSING, NULL, WRONG_TYPE, OUT_OF_RANGE | VALID, VALID_NONEXISTENT, **DELETED** (new) — the other four are unreachable, confirmed by 0 occurrences in 622 real events |
| String classes | VALID, MISSING, NULL, WRONG_TYPE, EMPTY | VALID only, confirmed (all 63 create-string events are well-formed) |

## 2. Proposed CTD universe

Equivalence classes (ids): **VALID** (references something currently existing), **VALID_NONEXISTENT**
(well-formed reference, ≥ the missing-id threshold, never created), **DELETED** (references
something that existed and was removed — recoverable only from `description` + 404, not from the
id value). Equivalence classes (strings): **VALID** only — the others are not proposed for removal
from the generic classifier, just not currently feasible for this Library (see §3).

| Action | Params | Feasible combinations | Count |
|---|---|---|---:|
| createBook | title | VALID | 1 |
| createUser | name | VALID | 1 |
| createLoan | userId, bookId | VALID,VALID / VALID,VALID_NONEXISTENT / VALID_NONEXISTENT,VALID / VALID_NONEXISTENT,VALID_NONEXISTENT / DELETED,VALID / VALID,DELETED | 6 |
| createHold | userId, bookId | same structure as createLoan | 6 |
| deleteBook | id | VALID / VALID_NONEXISTENT / DELETED | 3 |
| deleteUser | id | VALID / VALID_NONEXISTENT / DELETED | 3 |
| deleteHold | id | VALID / VALID_NONEXISTENT / DELETED | 3 |
| deleteLoan | (userId,bookId) joint | VALID / VALID_NONEXISTENT / DELETED | 3 |

**Proposed universe size: 26** (1+1+6+6+3+3+3+3). This is derived, not assumed — it is not 18,
not 72; it falls out of the classes actually observed plus the actual generator functions in
`interfaces.library.js` (`tryTo*WithNonexistent*`/`tryTo*WithDeleted*` pairs), not a cross-product
of theoretical possibilities. `DELETED,DELETED`/`DELETED,VALID_NONEXISTENT`/etc. for
createLoan/createHold are **not** in the universe — no generator function produces them (no
`tryToCreateLoanWithDeletedUserAndBookAndExpectError` exists), same "feasible, not theoretical"
philosophy the old design used.

Business-rule rejections (e.g. "already has a loan," "is on loan or on hold") are **not a
separate CTD class** — they share the same (VALID,VALID) parameter-class pair as a successful
create; CTD measures which parameter *classes* were attempted, not the outcome, consistent with
the old design's own stated philosophy.

## 3. Generic vs. Library-specific

**Generic, reusable, no change needed:** the value-classifier *functions* themselves —
`classifyCtdIdValue`'s VALID/VALID_NONEXISTENT-by-magnitude-threshold logic, and
`classifyCtdStringValue`'s VALID/EMPTY logic — are not Library-specific and already follow this
split in the current code. The **new** `DELETED` class is also generic in concept (any system
with soft-reference-after-delete semantics needs it), but its *detection rule* (description-text
pattern + response code) is action-shape-specific, not purely value-based like the other two.

**Library-specific, needs a new mapping, is the actual redesign work:** (a) action identification
(verb + path, replacing `data.model.name`); (b) where to read each field from (`parameters.<key>`
uniformly, replacing the old per-action body/path-tail spec); (c) the feasible-combination tables
in §2; (d) the DELETED-detection rule's exact description regex per action.

**For future OpenAPI automation:** (a)-(b) above are exactly what an OpenAPI spec's
`parameters`/`requestBody` schema already encodes per operation — a generator could derive the
per-action field list mechanically. (c)/(d) cannot come from OpenAPI alone (OpenAPI has no notion
of "soft-deleted" or "which combinations this test suite's generators actually produce") and
would still need the same manual, generator-grounded derivation done here.

## 4. Open questions / limitations

- Only 8 traces/622 events sampled — `deleteHold`'s DELETED/VALID_NONEXISTENT paths and some
  createHold id-class pairs were not necessarily all observed directly in *this* sample (the
  universe above is derived from the generator **functions**, which is more reliable than from
  one small sample, but a larger confirming sample is recommended before treating §2 as final).
- Whether `DELETED` should also apply to `deleteBook`/`deleteUser`'s *relation-blocked* 400 case
  is not applicable — that's a business-rule rejection (§2's closing note), not an id-class issue.
- This report proposes classes and a universe; it does not redesign `classifyCtdCombination`/
  `ctdExtractRawValues`/`CTD_ACTION_SPEC` itself — those remain untouched, exactly as the merge
  commit documented, pending explicit approval of this proposal.

---
*No production code, ranking function, or State Coverage logic was modified to produce this
report. Nothing staged or committed. Saved at
`library/provengo/meta-spec/CTD_REDESIGN_ANALYSIS.md`, alongside `PILOT_RANKING_INTEGRATION_GUIDE.md`.*
