# Write-Read Observation Mechanism (brief §2.1)

## Why this was needed

Phase 2 handled F2/F5 by comparing one response field at one index between a healthy and faulty
replay of the SAME trace — sufficient because the bug is visible in the write's OWN response. The
remaining faults are different: `fault_oracles.py`'s own docstrings classify them as STATE
("Assertion type: STATE (follow-up read)") or BODY+STATE — the bug is only visible in a LATER
read event that should, or shouldn't, still reflect an earlier write's effect. No shared
infrastructure existed to relate a write at index *i* to a read at index *j > i* by entity
identity.

## What was built: `src/trace_observer.py`

`TraceObserver(rest_events)` does two things, both read-only (no replay, no SUT):

1. **Entity lifecycle tracking.** Scans every POST create (`/users`, `/books`, `/holds`) and every
   DELETE, building `{entity_key: EntityLifecycle(created_at, deleted_at[], recreated_at[])}`.
   `alive_at(key, idx)` and `deleted_before(key, idx)` answer lifecycle questions a fault's
   precondition finder needs (e.g. "was this book already deleted before this point").

2. **Dual-encoding entity-key extraction**, confirmed from real trace data, not assumed:
   - **Writes** (POST/DELETE): `data.parameters.<field>` is a **plain number** (Phase 2's finding
     for F2/F5, re-confirmed here for every other write-type field).
   - **Reads** (GET): `data.parameters.<field>` is an **`"@{TYPE<n>}"` RTV placeholder string**
     when used as a query filter, and the same placeholder is embedded directly in `data.url` for
     resource-specific reads (`/books/@{BOOK3}`). This is genuinely different from the write
     encoding — confirmed by printing real GET events from `fresh_pool.json` directly (20 GET
     events, every query-string entity reference uses `"@{...}"`, never a plain number).

   Two separate functions (`entity_key_from_plain_number`, `entity_key_from_placeholder`) are kept
   deliberately apart rather than merged into one "smart" parser — merging them would risk
   silently matching a write against a read (or vice versa) that doesn't actually share the
   encoding, which is exactly the kind of error Phase 2's own earlier draft made for a different
   reason (assuming the placeholder format where the plain-number format was actually used).

## A bug this design caught before any real-SUT use

`TraceObserver.find(method, path_suffix)` matches `url.endswith(path_suffix)`. This is correct for
collection-level creates (`POST /loans`, ends with `/loans`) but **silently matches nothing** for
any resource-specific path with extra segments after the collection name: `DELETE /loans/{u}/{b}`,
`DELETE /holds/{id}`, `GET /books/{id}` all have additional path segments and never
`endswith("/loans")`/`endswith("/holds")`/`endswith("/books")`. This was caught as 3 failing unit
tests the moment `state_fault_adapters.py`'s finders were written against synthetic fixtures
(`test_f3_positive_unfiltered_read`, `test_f4_positive`, `test_c3_positive` all failed on first
run) — not discovered later against real data, where it would have produced a quiet
"0 candidates found, fault NOT_APPLICABLE everywhere" rather than a loud error. Fixed by matching
`find(method, "")` (vacuously true suffix) wherever the real path has extra segments, combined
with an explicit `path_keys()` check for the specific entity needed — each call site documents
why, inline.

## What this module deliberately does NOT do

Per the brief's own instruction ("do not assume every fault can be evaluated using exactly the
same mechanism"), `TraceObserver` provides primitives only — entity-key extraction, lifecycle
queries, bounded event search. Each fault's actual precondition SHAPE (which entities, what
order, what else may or may not happen in between) stays in its own small finder function in
`state_fault_adapters.py`. This kept F3's "loan + 2 holds + return + delete-one-hold + later read"
shape, F4's "return + reassign + filtered-read-of-the-old-pair" shape, C1's "filtered-then-
unfiltered read" shape, C3's "delete + create + read-back" shape, and B2's "crossed loan/hold +
delete + filtered read" shape each independently testable and independently wrong-or-right,
rather than forcing them through one generalized (and likely incorrect for at least one of them)
template.

## Validation

7/7 unit tests in `tests/test_trace_observer.py` (pure logic — entity-key parsing in both
encodings, lifecycle create/delete/recreate, bounded `find()`, and an explicit test that a write-
encoded and read-encoded value for the SAME field do NOT cross-match). Used successfully by all 5
fault adapters built this phase (see `ORACLE_VALIDATION_RESULTS.md`).
