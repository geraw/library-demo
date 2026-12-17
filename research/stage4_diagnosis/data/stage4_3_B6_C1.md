# Stage 4.3 — B6 and C1 deep reverse-engineering

Read-only. Labels: `[CODE: file:line]`, `[ORACLE: ...]`, `[TRACE-EVIDENCE: pool/slot or hash]`, `[HYPOTHESIS: ...]`.
Scope: B6 and C1 only (B4/B5 covered by a sibling fork). Tasks 4 (cross-fault patterns) and 5 (LLM
reasoning) explicitly out of scope for this file per the time-boxed brief. No SUT was launched;
the finder functions below were called as pure Python against already-existing trace JSON only
(read-only analysis script, not a modification of any adapter file).

---

## B6

### Task 1 — code-level mechanism

**Healthy implementation**: `library/mutants-v003/mutants.py`, inside the `delete_hold` branch's
snapshot-restoration loop
`[CODE: library/mutants-v003/mutants.py:186-191]`:
```python
for snapshot in list(st['snapshots']):
    snapshot['leases'].discard(h['id'])
    if not snapshot['leases']:
        for bid,row in snapshot['rows'].items():
            if mode=='B6' or bid not in st['deleted']:st['catalog'][bid]=deepcopy(row)
        st['snapshots'].remove(snapshot)
```
**Faulty modification**: the guard `bid not in st['deleted']` is short-circuited by `mode=='B6' or`
`[CODE: library/mutants-v003/mutants.py:190]` — for arm `B6` the write-back is **unconditional**,
regardless of whether the book was deleted in the meantime.

**What changed in plain language**: there is a deferred "catalog snapshot" mechanism, created as a
side effect of a `GET /books` call `[CODE: library/mutants-v003/mutants.py:215-223]`: whenever a
single user ("holder") currently holds (via `POST /holds`) on **two or more books that are each
simultaneously on loan to someone**, that `GET /books` call snapshots the current catalog rows for
those books, tagged with a "lease" set = that holder's relevant hold ids. Each `DELETE /holds/{id}`
discards its id from every snapshot's lease set `[CODE: library/mutants-v003/mutants.py:186-187]`;
once a snapshot's lease set is fully drained (all those holds deleted), the snapshotted rows are
written back into the live catalog — intended, per the healthy guard, only to **restore** rows for
books that are *still* legitimately in the catalog, explicitly excluding any book that was deleted
in the interim. B6 removes that exclusion, so a book that was validly deleted (`DELETE /books/{id}`,
which does `st['deleted'].add(b); st['catalog'].pop(b,None)` `[CODE: library/mutants-v003/mutants.py:194]`)
**reappears** in the catalog once the unrelated snapshot-release condition fires.

**Affected entities/relationships**: one holder (user), two distinct books, two distinct loaning
users (confirmed separate from the holder — see below), two holds, one deleted book.
**Violated business invariant**: "a deleted book must never again appear in `GET /books` results"
`[ORACLE: fault_oracles.py:371-373, check_B6's r.violated_invariant string]`.
**Observable when**: only once the *last* lease on a snapshot containing the deleted book's row is
released — i.e. the deletion and the final hold-release must be correctly interleaved; deleting
the book before any hold exists, or only ever having the snapshot's lease never reach zero, never
exposes anything (healthy and faulty behave identically in those cases) `[HYPOTHESIS, following
directly from the code path above — not independently replay-tested here, no SUT was launched]`.

**Code location vs. business operation vs. activation condition vs. external manifestation**:
- Code location: the `delete_hold` handler's snapshot-restoration loop `[CODE: mutants.py:186-191]`.
- Business operation affected: `GET /books` (catalog listing/search).
- State condition to activate: a holder with 2 simultaneous book-holds, each on a book that was
  loaned by someone else at `GET /books` time, one of those books later deleted, then both holds
  eventually released.
- External manifestation an oracle can see: the deleted book's row reappears in a later
  `GET /books?q=<id>` result `[ORACLE: fault_oracles.py:333-347, 365-369]`.

**Cross-check against doctoral docs**: `b456_fault_adapters.py`'s claim that `_b6_detected` "mirrors
`check_B6` exactly" `[CODE: full_15_fault_reassessment/scripts/b456_fault_adapters.py:206-218]` is
**confirmed correct** on inspection — both check the same `final_read_idx`/`get_books(q=b1)` body
for a non-empty/resurrected row. `check_B6`'s own docstring records an important, directly relevant
correction: "an initial version gave every user two simultaneous loans, which the SUT itself
rejects (400)" `[ORACLE: fault_oracles.py:334-347]` — i.e. **one user cannot hold two simultaneous
loans** (confirmed business rule), which is why the scenario needs 2 *separate* loaning users plus
a 3rd, separate holder.

### Task 2 — required business scenario

- **Required entities**: 3 distinct users (2 loaners + 1 holder) `[ORACLE: fault_oracles.py:350-352]`,
  2 distinct books.
- **Required relationships**: holder has an active hold on each book; each book is, at hold- and
  snapshot-creation time, on loan to a *different* one of the other 2 users; the two holds must
  coexist (both created before the qualifying `GET /books` call).
- **Required initial conditions**: none beyond empty state; this is buildable from `reset`.
- **Minimal triggering sequence** `[ORACLE: fault_oracles.py:349-365, check_B6, verbatim sequence]`:

| # | Operation | Entity | Relationship | Healthy expectation | Potential faulty behavior |
|---|---|---|---|---|---|
| 1 | `POST /loans` | borrower_a, b1 | loan(A,b1) | loan created | same |
| 2 | `POST /loans` | borrower_b, b2 | loan(B,b2) | loan created | same |
| 3 | `POST /holds` | holder U, b1 | hold(U,b1) | hold created | same |
| 4 | `POST /holds` | holder U, b2 | hold(U,b2) | hold created | same |
| 5 | `GET /books?q=b1` | b1 | — | creates the snapshot (lease = {h1,h2}) | same (invisible side effect) |
| 6 | `DELETE /loans/A/b1` | A, b1 | ends loan(A,b1) | b1 now loanable/deletable | same |
| 7 | `DELETE /holds/{h1}` | U | — | drains 1 of 2 leases; not yet empty | same |
| 8 | `DELETE /books/{b1}` | b1 | — | b1 marked deleted, removed from catalog | same |
| 9 | `DELETE /loans/B/b2` | B, b2 | ends loan(B,b2) | — | same |
| 10 | `DELETE /holds/{h2}` | U | — | drains last lease → restoration fires | **healthy**: skips b1 (deleted); **faulty (B6)**: restores b1 anyway |
| 11 | `GET /books?q=b1` | b1 | — | **healthy**: `[]`; **faulty**: b1 reappears | oracle observation point |

- **Required observation**: `GET /books?q=<deleted id>` specifically (a *filtered* catalog query by
  the deleted book's id) after step 10 `[ORACLE: fault_oracles.py:365-368]`. A simpler observation
  (e.g. an unfiltered `GET /books`, or checking right after `DELETE /books` at step 8) would miss
  it: the resurrection only happens at step 10, and `_b6_detected`'s own structural-match logic
  explicitly needs a `q=`-filtered read to unambiguously attribute a non-empty row to the one
  specific deleted book, rather than the whole catalog `[CODE: b456_fault_adapters.py:211-215]`.

### Task 3 — why existing traces miss it

Ran `find_b6_candidates` as pure Python against all 120 real traces in
`overnight_research_campaign/data/pools/pool_0..11.json` (no SUT) `[TRACE-EVIDENCE: full scan,
120/120 traces]`:

- **0/120 traces produce any candidate at all.**
- The core multi-entity shape ("some holder has holds on two different books, each loaned by a
  *different* user than the holder") **does occur**, in 32/120 traces (27%)
  `[TRACE-EVIDENCE: stage4_3_b6_c1_finder_scan_results.json, holder_two_book_hold_shape_hits>0]` —
  so entities/relationships are not the bottleneck.
- `GET /books` calls occur in 92/120 traces (77%) `[TRACE-EVIDENCE: same file]` — so the read
  endpoint itself is exercised reasonably often.
- But **the finder never finds a single `GET /books` call carrying `q=<the relevant book's id>`,
  positioned strictly after both qualifying holds exist, in any of the 120 traces**
  `[TRACE-EVIDENCE: snap_reads condition never satisfied for any of the 32 shape-matching traces,
  derived from candidates_found=0 for all of them]`. The closest partial matches — e.g.
  `[TRACE-EVIDENCE: pool_7/slot_6 (hash 08f1f941a19969fa…), 13 loans, 9 holds, 10 distinct pairs,
  142 holder-shape hits, 1 GET /books call]` and `[TRACE-EVIDENCE: pool_9/slot_7 (hash
  a4bbe8575c020ede…), 178 holder-shape hits, 3 GET /books calls]` — have the richest relationship
  structure in the whole corpus, yet still 0 candidates.

**First missing condition, categorized**: category **(6) missing post-operation observation** —
specifically, the *parameterization* of an otherwise-common read (a `GET /books?q=` filtered by the
exact book id that is about to become relevant) never aligns with the right trace position. This
is not category (1)/(2)/(3) (entities and the multi-book-hold relationship shape are present in
over a quarter of traces) and not strongly category (5) (the write-side ordering in
check_B6's sequence is itself plausible/common); it is specifically the read's shape+timing that
never naturally occurs `[HYPOTHESIS: inferred from the 27%-shape-match vs. 0%-candidate gap; the
finder's exact code path confirms this quantitatively, but no natural-language trace-generator
specification was inspected to confirm *why* this read is never produced]`.

### Task 6 — ranked missing conditions (B6)

- **Essential precondition** (present 27% of the time): holder-holds-two-loaned-books shape.
- **Necessary-but-insufficient** (present, ~77% of traces have *some* `GET /books` call, but never
  the right one): a `GET /books` call at all.
- **Triggering operation** (ordering of deletes: loan-return → hold-delete → book-delete →
  loan-return → hold-delete): not independently measured here — not reached because the finder
  never gets past the snapshot-read gate; `UNKNOWN` whether natural traces that *do* have the shape
  also have a plausible delete-ordering, since the scan stops at the missing `q=`-filtered read.
- **Required observation** (a correctly `q=`-filtered `GET /books` after both holds): **absent in
  100% of the corpus** — this is the single most responsible missing condition. Even the
  richest-relationship traces in the whole 120-trace corpus never produce it, so this is not a
  volume/scale problem (more random traces of the same kind would not obviously help) but a
  **shape problem**: natural/fuzzed trace generation evidently does not parameterize `GET /books`
  calls by a just-relevant book id at the right narrative moment `[HYPOTHESIS]`.

---

## C1

### Task 1 — code-level mechanism

C1 belongs to the **featurefuzz** family, launched via `start_featurefuzz()`
`[CODE: bug_detection_eval/sut_launcher.py:175-195]`, which runs
`doctoral_sut_copies/library_sut_featurefuzz.py` (a thin fault-selecting wrapper) whose real logic
delegates to `feature-mutants-v001/server.py`. The exact mutation
`[CODE: feature-mutants-v001/server.py:22-29]`:
```python
def search_loans_with_fault():
    response = app.make_response(search_loans())
    if response.status_code == 200 and {"userId", "bookId"}.intersection(request.args):
        selected = response.get_json()
        if 0 < len(selected) < len(original.loans):
            # The nonempty filtered result mistakenly compacts the shared backing list.
            original.loans[:] = selected
    return response
```
**What changed**: the healthy `search_loans` is a pure read. The faulty version, *only* when the
request is filtered by `userId` or `bookId` **and** the filtered result is non-empty but a strict
subset of the full loans list, **overwrites the entire shared `original.loans` list in place** with
just the filtered subset. This is not a display bug — it is a **permanent deletion of the
unmatched loan(s) from the real backing store**, triggered as a side effect of an ordinary read.
**Affected entities/relationships**: any loan that doesn't match the filter, at the moment a
qualifying filtered read happens. **Violated business invariant**: "a read must never mutate
unrelated state" / "a loan must persist until explicitly deleted"
`[ORACLE: fault_oracles.py:397-399]`. **Observable when**: any subsequent `GET /loans` (filtered or
not) after the qualifying filtered read — the loss is permanent and SUT-wide, not read-local
`[CODE: feature-mutants-v001/server.py:28]`.

**Cross-check**: `check_C1`'s docstring, "a filtered GET /loans read silently COMPACTS the shared
backing list, losing an unrelated loan from later reads... Adapted directly from
feature-mutants-v001/verify.py's own c1() witness" `[ORACLE: fault_oracles.py:377-382]`, matches the
server.py code exactly — **confirmed, no discrepancy found**. This also means the earlier Stage-4
summary describing C1's precondition as merely "two independent concurrent loans; unfiltered
GET /loans must return >=2" was correct as far as it went, but incomplete: the *mechanism* is a
read-triggered in-place mutation, not a passive miscount, which matters for Task 3 below.

### Task 2 — required business scenario

- **Required entities**: 2 distinct users, 2 distinct books (the production finder also accepts
  the same user borrowing different books, or different users borrowing the same book, as long as
  the (user,book) pairs differ `[CODE: state_fault_adapters.py:187-190]`; `check_C1`'s own scripted
  control uses 2 distinct users and 2 distinct books `[ORACLE: fault_oracles.py:385-388]`).
- **Required relationships**: both loans must be active simultaneously (both created, neither
  returned) at the time of the filtered read.
- **Required initial conditions**: none beyond empty state.
- **Minimal triggering sequence** `[ORACLE: fault_oracles.py:383-396]`:

| # | Operation | Entity | Relationship | Healthy expectation | Potential faulty behavior |
|---|---|---|---|---|---|
| 1 | `POST /loans` | Dana, book_a | loan(Dana,A) | created | same |
| 2 | `POST /loans` | Yossi, book_b | loan(Yossi,B) | created | same |
| 3 | `GET /loans?userId=Dana` | Dana | — | returns `[loan1]`, **no state change** | **faulty**: silently sets `original.loans = [loan1]`, discarding loan2 |
| 4 | `GET /loans` (unfiltered) | — | — | **healthy**: `[loan1, loan2]` | **faulty**: `[loan1]` only |

- **Required observation**: an **unfiltered** `GET /loans` *after* the filtered one
  `[ORACLE: fault_oracles.py:391-393]`, checking its length. A simpler observation — e.g. just
  checking the filtered read's own result — would miss it entirely, since the filtered read's own
  response is correct in both arms (`[loan1]` either way); the bug is only visible in what happens
  to *other* data afterward `[CODE: feature-mutants-v001/server.py:23 returns the correct filtered
  response regardless; the corruption is a side effect, not a wrong return value]`.

### Task 3 — why existing traces miss it

Ran `find_c1_candidates` as pure Python against all 120 traces `[TRACE-EVIDENCE: full scan,
120/120 traces]`:

- **0/120 traces produce any candidate.**
- **106/120 traces (88%) already have ≥2 distinct (user,book) loan pairs**
  `[TRACE-EVIDENCE: stage4_3_b6_c1_finder_scan_results.json, distinct_loan_pairs>=2]` — entities and
  the required relationship are abundant, not scarce.
- **103 of those 106 also have ≥1 filtered `GET /loans` call after both pairs exist**
  `[TRACE-EVIDENCE: same file]` — 589 filtered `GET /loans` calls exist in total across the whole
  corpus `[TRACE-EVIDENCE: aggregate count]`.
- **But 0 of 120 traces contain a single unfiltered `GET /loans` call anywhere in the entire trace**
  `[TRACE-EVIDENCE: unfiltered_get_loans_count==0 for all 120 traces, confirmed by direct aggregate
  — total unfiltered calls across the whole 120-trace corpus = 0]`. This is the headline finding
  for C1: the required final observation step simply **never occurs**, not even once, in the
  entire existing trace population.

**This directly resolves the earlier Stage-4 "C1 mystery"** (why a "structurally common"
precondition was never once detected in 110 historical cells): **the precondition genuinely is
common** (88% of traces qualify on the write side), but the specific *read* the oracle needs
(`GET /loans` with no filter at all) is **completely absent from the natural trace generation
process as currently configured** `[HYPOTHESIS: the generator's "search loans" action apparently
always attaches a filter parameter; the trace data is fully consistent with this, but the
generator's own source code was not inspected in this pass to confirm the root cause — flagged as
the single most promising, cheaply-checkable next step]`. This is **not** a case of "structural
match found but something else explains zero detections" in the sense of a confound in the
oracle — it is a clean, 100%-consistent absence of one specific read shape.

**First missing condition, categorized**: category **(6) missing post-operation observation** —
unambiguously, given the 0/120-unfiltered-reads finding. Not (1)/(2)/(3) (entities/relationships
are present in 88-96% of traces) and not (5) (ordering is irrelevant if the needed read never
appears at all).

### Task 6 — ranked missing conditions (C1)

- **Essential preconditions** (present ~88-96% of the time): 2 concurrent loans on different
  (user,book) pairs.
- **Necessary-but-insufficient** (present ~86% of the time): a filtered `GET /loans` call after
  both exist.
- **Triggering operation**: the filtered read *is* the trigger (it's what corrupts the state) —
  already present in the vast majority of qualifying traces.
- **Required observation**: an unfiltered `GET /loans` call, **anywhere, ever, in any trace** —
  absent in 100% of the corpus. **This is unambiguously the single most important missing
  condition** — every other ingredient is already abundant; this one is categorically zero.

---

## Summary of what's verified vs. hypothesis (both faults)

- **Verified by direct code reading** `[CODE]`: both mutants' exact mechanisms, both oracles'
  exact detection logic, the business-rule constraint that one user cannot hold two simultaneous
  loans (relevant to B6's required entity count).
- **Verified by direct, reproducible static scan of all 120 real traces** `[TRACE-EVIDENCE]`: 0/120
  candidates for both faults; B6's relationship-shape occurs in 27% of traces but its required read
  never aligns; C1's write-side precondition occurs in ~88-96% of traces but its required
  unfiltered-read observation occurs in literally 0% of traces.
- **Hypothesis, not independently confirmed this pass**: *why* the generator never produces an
  unfiltered `/loans` read or a correctly-`q=`-filtered `/books` read at the right moment — the
  trace-generation source/model itself was not inspected here (out of scope for this fork); this
  is the natural next question for whoever investigates generation strategy.
