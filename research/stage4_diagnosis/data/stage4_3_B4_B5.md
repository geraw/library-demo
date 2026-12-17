# Stage 4.3 — Deep Reverse Engineering: B4 and B5

Read-only. No mutant/SUT/oracle/evaluator file modified. No SUT launched (all trace analysis below
is static, pure-Python scanning of existing trace JSON via a new, separate script —
`research/stage4_diagnosis/data/stage4_3_b4_b5_finder_scan.py` — which imports but does not edit
`trace_observer.py`). Pool source: `overnight_research_campaign/data/pools/pool_0..11.json`
(confirmed authoritative in Stage 4.1), 120 traces total.

Labels used throughout: `[CODE: file:line]`, `[ORACLE: ...]`, `[TRACE-EVIDENCE: hash/pool/slot]`,
`[HYPOTHESIS: ...]`.

---

## B4

### Task 1 — code-level mechanism

The healthy and faulty implementations are **the same file**, mode-dispatched
`[CODE: library/mutants-v003/mutants.py:12-16]` (`create(mode)`; `mode='baseline'`/`'original'` =
healthy, `mode='B4'` = faulty) — not two separate files. The relevant mechanism is a
request-scoped cache for `search_loans` (filtered `GET /loans`), built inside a single
`@app.before_request` hook `[CODE: mutants.py:52-82]`:

- A cache entry for key `(userId, bookId)` is created the first time that filtered query is run
  while the matching loan is part of a "crossed" cross-hold cycle (`crossed()`,
  `[CODE: mutants.py:30-36]`: loan `(u,b)` is crossed with another loan `(v,y)` iff `u` holds a
  hold on `y` and `v` holds a hold on `b`). `[CODE: mutants.py:74-81]`.
- `cache_change(u,b)` `[CODE: mutants.py:45-51]`, called from `add_loan`/`delete_loan`
  (`[CODE: mutants.py:119]`, `[CODE: mutants.py:156]`), marks a matching entry `dirty=True` if its
  cross-hold leases are still active, or evicts it immediately if not.
- While `dirty=True`, a repeat filtered query stages the live, correct response into
  `entry['refresh']` `[CODE: mutants.py:70-71]` (the real response is also what's actually
  returned to the caller at this point — the staleness never leaks here).
- The divergence is in `delete_hold`'s final lease-release loop, `[CODE: mutants.py:179-185]`:
  when the last cross-hold lease on a dirty entry is released, **baseline evicts the entry**
  (`st['cache'].pop(k)` — forces a fresh, correct recompute on the next query). **B4 instead does
  `entry['dirty']=False` and nothing else** `[CODE: mutants.py:182-184]` — `entry['rows']` (the
  original, now-obsolete response captured at entry-creation time) is never replaced with
  `entry['refresh']` (the correct, newer response that was already captured and is simply
  discarded). The next filtered read for that key then hits the fast cached path
  `[CODE: mutants.py:67-68]` and returns the **obsolete** rows.
- **Violated invariant**: a filtered `GET /loans?userId=&bookId=` must reflect the *current* state
  of that (user, book) pair once the pair's protecting holds are both released — not a stale
  snapshot from before an intervening delete+recreate.
- **Observable only when**: (a) the cross-hold cycle existed, (b) the pair was deleted and
  *recreated* (not just deleted) while at least one hold-lease was still held, so the entry stayed
  `dirty` across a query that captured a genuinely *different*, non-empty `refresh` than its
  current `rows`, and (c) both holds are eventually released. If the pair is never recreated, or
  the second filtered read happens while the entry is NOT dirty, or `refresh` is the same as `rows`
  (e.g. only one query ever ran), the merge is either never exercised or is a no-op — `[ORACLE:
  fault_oracles.py:510-518]` documents this exact timing trap explicitly: *"the first attempt
  queried only while the loan was already deleted, getting an EMPTY `refresh`... Only then does
  releasing BOTH cross-hold leases... trigger `entry['dirty']=False` while leaving the entry's
  original (now-obsolete) `rows` untouched."*
- **Code location** = `mutants.py`'s `delete_hold` cache-eviction branch. **Business operation
  affected** = a filtered loan lookup (`GET /loans?userId=&bookId=`). **State condition to
  activate** = a specific create→read→delete→recreate→read→release sequence on a crossed pair.
  **External manifestation** = the filtered read's JSON body shows the wrong loan `id`.

Cross-check: `fault_oracles.py`'s `check_B4` docstring and scripted sequence
`[ORACLE: fault_oracles.py:502-551]` matches this code reading exactly, field for field — no
discrepancy found. The docstring itself notes an **earlier, simpler scripted sequence failed to
activate the fault** ("an initial version only reached Provengo-level reachability without
activating the fault") until the query/recreate ordering was corrected — i.e. even the
doctoral-researcher's own first attempt at a scripted trigger needed a fix. `[ORACLE: cited above]`

### Task 2 — required business scenario

- **A. Required entities**: exactly 2 users (`u1`,`u2`) and 2 books (`b1`,`b2`), distinct
  `[CODE: mutants.py:30-36]` (the `crossed()` check requires `v≠u, y≠b`).
- **B. Required relationships**: `u1` loans `b1`; `u2` loans `b2`; `u1` holds `b2`; `u2` holds
  `b1` — the classic swap-desire cycle. The `u1`-`b1` loan must later be deleted and **recreated**
  while **both** cross-holds remain active throughout that window (released only at the very end).
- **C. Required initial conditions**: none beyond an empty/reset database — the shape is built from
  scratch in-sequence.
- **D. Minimal triggering sequence** (11 ordered operations, matching
  `[ORACLE: fault_oracles.py:519-522]` exactly):
  1. `POST /loans` (u1,b1) — expected: 201, creates loan1.
  2. `POST /loans` (u2,b2) — expected: 201.
  3. `POST /holds` (u1,b2) — expected: 201 — establishes half the cross.
  4. `POST /holds` (u2,b1) — expected: 201 — completes the cross; `crossed()` now true for (u1,b1).
  5. `GET /loans?userId=u1&bookId=b1` — expected: `[loan1]` both arms — **creates the cache entry**
     (healthy and faulty behave identically here).
  6. `DELETE /loans/u1/b1` — expected: 200 both arms — marks the entry `dirty` (leases still held).
  7. `POST /loans` (u1,b1) again — expected: 201, creates loan2 (a **new** id) — recreates the pair
     *before* the next read, not after.
  8. `GET /loans?userId=u1&bookId=b1` — expected: `[loan2]` both arms — still dirty, captures a
     genuinely non-empty, *different* `refresh` (loan2) than the stale cached `rows` (loan1).
  9. `DELETE /holds/<h1>` — expected: 200 both arms — releases one lease (not yet both).
  10. `DELETE /holds/<h2>` — expected: 200 both arms — releases the **last** lease: healthy evicts
      the entry; faulty marks it clean without updating rows.
  11. `GET /loans?userId=u1&bookId=b1` — **healthy**: `[loan2]` (fresh, correct). **faulty**:
      `[loan1]` (stale, obsolete) — **this is the observable divergence**.
- **E. Required observation**: specifically step 11's filtered `GET /loans?userId=&bookId=`
  response body's `id` field, compared against the known id of the *most recently created* loan
  for that pair. A simpler observation (e.g. just checking the delete's status code, or an
  unfiltered `GET /loans`) would miss it entirely — the unfiltered list endpoint is never cached by
  this mechanism at all `[CODE: mutants.py:64]` (only `ep=='search_loans'` is intercepted), and the
  delete/recreate steps themselves always return correct status codes on both arms — the bug is
  purely in a subsequent *read's* body.

### Task 3 — why existing traces miss it

Ran the actual finder logic (`find_b4_candidates`'s checkpoint structure, reproduced read-only in
`stage4_3_b4_b5_finder_scan.py`, not editing `b456_fault_adapters.py`) against all 120 traces.
**0/120 traces contain the full candidate shape** `[TRACE-EVIDENCE: b4_b5_finder_scan_results.json]`.
Checkpoint distribution (how far each trace gets before its chain breaks):

| Reached checkpoint | # traces | What's missing |
|---|---|---|
| 0 — no loans at all | 9 | (1) no relevant entities |
| 1a — fewer than 2 distinct valid loan pairs | 12 | (2) insufficient relationship multiplicity |
| 1b — valid pairs exist, but **no cross-hold cycle ever found** | 82 | (3) missing relationship between entities |
| 2 — cross-hold found, but no filtered read afterward | 6 | (6) missing post-operation observation |
| 3 — read found, but no delete of that pair afterward | 8 | (4) missing lifecycle transition |
| **4 — delete found, but no *recreate* of that pair afterward** | **3 (closest)** | **(4) missing lifecycle transition** |
| 5-9 | 0 | (never reached by any trace) |

**The dominant failure mode by far (94/120 = 78%) is reaching only checkpoint 0/1**: either no
relevant loan activity at all, or — most commonly (82/120, 68%) — loans exist but **no two loans
ever form a genuine cross-hold swap-desire cycle**. This is a *missing relationship between
entities* failure, not a volume problem: having loans and holds isn't enough; they must
specifically interlock in the swap shape.

**Closest partial matches (checkpoint 4 — furthest any trace gets)**: 3 traces —
`[TRACE-EVIDENCE: pool_3 slot 0, hash eb2a653d04f61baa9531e62ee2bf0be3cee9fe34057a2fea5f6648a120874f21]`,
`[TRACE-EVIDENCE: pool_7 slot 3, hash 88f3d7b8377fdd36ebc657a70a19c8a2ef386a0e410d15e8f24f48672fe74aa3]`,
`[TRACE-EVIDENCE: pool_7 slot 7, hash a433334667c5eb6493d1819ff4ae10311c667d817a1d9a8a6702c0852f35ffc1]`.
Each has the full cross-hold cycle AND a filtered read AND a delete of the pair afterward — but
**never recreates** the same (user,book) pair afterward. **First missing condition category:
(4) missing lifecycle transition** (the pair is deleted but never re-created). `[HYPOTHESIS: this
is consistent with undirected sampling rarely "wasting" a repeat create on an id it just freed,
when there are usually other untried (user,book) combinations available to explore instead —
not verified against the trace generator's own selection policy in this pass.]`

A structural match (finder returns ≥1 candidate) was **never achieved** by any trace — so this
corpus provides no case where "structural resemblance" could be mistaken for "genuine activation
opportunity"; the distinction simply never arose here. `[HYPOTHESIS/caveat per task instructions]`

### Task 6 — ranked missing conditions, B4

- **Essential preconditions**: 2 distinct users, 2 distinct books, 2 loans, 2 cross-holds (the full
  swap cycle). **Present in natural traces**: partially — 94/120 have ≥2 users/books and some
  loan/hold activity, but the specific *cross* relationship is present in only 38/120 (120 − 9 − 12
  − 82+... — more precisely, 120 − 9 (no loans) − 12 (no pairs) − 82 (pairs but no cross) = 17
  traces reach the cross at all, i.e. checkpoints 2+3+4 = 6+8+3 = 17). **Absent**: the cross shape
  itself in 82/103 trace-with-pairs cases.
- **Necessary but non-sufficient**: the first filtered read (creates the cache entry) and the
  delete — present in 11/17 cross-having traces (checkpoints 3+4), absent in 6/17.
- **Triggering operation**: the *recreate* of the deleted pair while leases are still held — absent
  in all 120 traces; this is the operation with zero natural occurrence given the cross shape.
- **Required observation**: the final filtered read — never reached because the triggering
  operation never occurs first.
- **Most important missing condition**: **the cross-hold swap cycle itself** (82/120 traces with
  loan activity never form it) is the single largest bottleneck by trace count, but among traces
  that DO reach the cross shape, the **recreate-after-delete** step is the one that *always* fails
  (0/17) — it is the more *structurally specific* gap, since undirected sampling has no reason to
  revisit a just-deleted pair rather than explore a new one. `[HYPOTHESIS: ranking rather than hard
  measurement, per the "no arbitrary scores" instruction — both are real bottlenecks; the cross
  cycle is the higher-volume gap, the recreate step is the more specific/structural one.]`

---

## B5

### Task 1 — code-level mechanism

Also `mode='B5'` in the same `mutants.py`, with **two separate modified branches** (not one):

1. **`add_loan`, `[CODE: mutants.py:113-115]`**:
   ```python
   rebound = forward.get('user_side') is not None and forward.get('book_side') is not None
   if mode != 'B5' or not old or not lease or not rebound:
       st['pairs'][pair] = deepcopy(data)
   ```
   Baseline **always** refreshes `st['pairs'][pair]` to the newly-created loan's data. B5 skips
   this refresh specifically when the pair has a prior cached descriptor (`old`), an active
   cross-lease (`lease`), and **both** `pair_forward` sides have been independently "rebound" by
   *other*, unrelated pairs' own `add_loan` calls `[CODE: mutants.py:107-109]` — never by the
   pair's own recreation. When skipped, `st['pairs'][pair]` keeps pointing at the **earlier**
   loan incarnation's id.
2. **`delete_loan`, `[CODE: mutants.py:137-138]`**:
   ```python
   old = st['pairs'].get(pair)
   if mode == 'B5' and old and old['id'] != removed['id']:
       m.loans = [x for x in loans0 if x['id'] != old['id']]
   ```
   By this point the *real* handler (`views[ep]`, already executed earlier in the request,
   `[CODE: mutants.py:83]`) has already correctly removed the current loan from `m.loans`. B5's
   extra step then **overwrites `m.loans` with `loans0`** (the pre-request snapshot, which still
   contains the just-deleted current loan) filtered only by `old['id']` — the *stale* cached id
   from step 1, not the current loan's real id. Since `old['id'] != removed['id']`, nothing in
   `loans0` matches the filter, so **the just-deleted loan is silently restored** — effectively
   undoing the handler's own correct deletion.
- **Violated invariant**: after a successful (`200`) `DELETE` of a loan, that loan must no longer
  appear in any subsequent read. B5 violates this specifically when the deleted pair's cached
  `pairs[pair]['id']` (set stale by branch 1) disagrees with the loan actually being deleted.
- **Observable only when** branch 1's staleness condition (rebound via two *other*, independent
  pairs) has already occurred, so that branch 2 finds a genuine `old['id']) != removed['id']`
  mismatch to act on. Branch 1 alone, without a later delete-of-the-recreated-pair, produces no
  externally visible effect (the stale `pairs` dict is purely internal bookkeeping until
  branch 2 reads it).
- **Code location** = two separate `mutants.py` branches in `add_loan` and `delete_loan`.
  **Business operation affected** = loan return (`DELETE /loans/{u}/{b}`). **State condition to
  activate** = a prior independent "rebind" of both sides of the pair's forwarding record, from
  *other* loan activity, before the pair is deleted-then-recreated-then-deleted-again. **External
  manifestation** = the deleted loan reappearing in a filtered `GET /loans` read despite a `200`
  delete response.

Cross-check: `[ORACLE: fault_oracles.py:554-601]`'s `check_B5` docstring matches this reading
exactly — same two-branch mechanism, same "rebound via two independent other pairs" requirement,
same note that an earlier, simpler scripted attempt needed correcting. No discrepancy found.

### Task 2 — required business scenario

- **A. Required entities**: **3 distinct users** (`u1`,`u2`,`u3`) and **3 distinct books**
  (`b1`,`b2`,`b3`) — more than B4 requires, because the "rebound" condition needs two *separate*
  other-pair events (one touching `u1` on a different book, one touching `b1` with a different
  user), confirmed from `[CODE: mutants.py:107-109]`'s `pair_forward` loop over *every* `add_loan`
  call, not just the target pair's own.
- **B. Required relationships**: the same `u1`-`b1`/`u2`-`b2` cross-hold cycle as B4 (loans +
  reciprocal holds), **plus** two independent "triangulation" events: `u3` loans-then-returns `b1`
  (sets `book_side`), and `u1` loans-then-returns some third book `b3` (sets `user_side`) — both
  strictly *after* the first `u1`-`b1` delete, and both strictly *before* `u1`-`b1` is recreated.
- **C. Required initial conditions**: empty database; no ordering constraint between the two
  triangulation branches relative to each other, but both must complete before the recreate.
- **D. Minimal triggering sequence** (11 ordered operations, matching
  `[ORACLE: fault_oracles.py:563-572]`):
  1. `POST /loans`(u1,b1) — 201.
  2. `POST /loans`(u2,b2) — 201.
  3. `POST /holds`(u1,b2) — 201.
  4. `POST /holds`(u2,b1) — 201 — cross complete; `pair_leases`/`pair_forward` created for (u1,b1).
  5. `DELETE /loans/u1/b1` — 200 — first delete of the pair.
  6. `POST /loans`(u3,b1) — 201 — a third user loans the same book.
  7. `DELETE /loans/u3/b1` — 200 — sets `pair_forward[(u1,b1)]['book_side']`.
  8. `POST /loans`(u1,b3) — 201 — u1 loans an unrelated third book.
  9. `DELETE /loans/u1/b3` — 200 — sets `pair_forward[(u1,b1)]['user_side']`; `rebound` now `True`.
  10. `POST /loans`(u1,b1) again — 201, creates loan2 — **this create is silently *not* reflected**
      in `st['pairs'][(u1,b1)]`, which stays pointed at loan1's id (the bug's internal trigger).
  11. `DELETE /loans/u1/b1` — expected 200, loan2 truly removed from `m.loans` by the real handler
      — but B5's extra step restores it using the stale `old['id']`=loan1's id, which doesn't match
      loan2, so **nothing is actually filtered out** and loan2 silently survives.
  12. `GET /loans?userId=u1&bookId=b1` — **healthy**: `[]`. **faulty**: `[loan2]` — divergence.
- **E. Required observation**: the filtered `GET /loans?userId=&bookId=` body's emptiness after
  the final delete. Checking only the delete's own status code would miss it entirely — B5's
  delete still returns `200` on both arms `[ORACLE: fault_oracles.py:597]` (`r.detected = status
  == 200 and stale_active` — the 200 status is necessary but not sufficient evidence by itself).

### Task 3 — why existing traces miss it

Same method as B4, against all 120 traces. **0/120 reach the full candidate shape**
`[TRACE-EVIDENCE: b4_b5_finder_scan_results.json]`:

| Reached checkpoint | # traces | What's missing |
|---|---|---|
| 0 — no loans at all | 9 | (1) no relevant entities |
| 1a — fewer than 2 distinct valid loan pairs | 12 | (2) insufficient relationship multiplicity |
| 1b — valid pairs exist, but no cross-hold cycle found | 79 | (3) missing relationship between entities |
| 2 — cross found, but no delete of the pair afterward | 10 | (4) missing lifecycle transition |
| **3 — delete found, but no *third-user* loan on b1 afterward** | **10 (closest)** | **(3) missing relationship between entities** |
| 4-9 | 0 | (never reached) |

Same dominant pattern as B4: 91/120 (76%) never even form the cross-hold cycle. **Closest partial
matches (checkpoint 3)**: 10 traces, including
`[TRACE-EVIDENCE: pool_3 slot 0, hash eb2a653d04f61baa9531e62ee2bf0be3cee9fe34057a2fea5f6648a120874f21]`
and
`[TRACE-EVIDENCE: pool_3 slot 9, hash 8fa52db5cc68c1bf62f6dcb02709960f13502f2c00f45d7ebe6bac60ee733773]`
and
`[TRACE-EVIDENCE: pool_7 slot 0, hash 03a33813c7b6d1b518c69420eada9a20a486ac21c8e1d81c3736e4d7364ffb0d]`
— each has the cross cycle and the first delete, but **no third user ever loans the freed book**.
First missing condition category: **(3) missing relationship between entities** (the
triangulating third-party loan never occurs). Note B5 needs the SAME cross-hold precondition as
B4 (checkpoint 1b is the dominant bottleneck for both), but its *additional*, deeper requirement
(two independent triangulating relationships) is strictly harder to reach by chance than B4's
single recreate step — consistent with B5 reaching its full shape in exactly 0 traces despite 10
getting one step further into the chain than B4's closest matches did on the *recreate* axis (but
B5's remaining gap, after checkpoint 3, is actually larger: 5 more steps vs. B4's 5 remaining from
checkpoint 4 — roughly comparable remaining depth). `[HYPOTHESIS: depth comparison, not a
measured probability]`

### Task 6 — ranked missing conditions, B5

- **Essential preconditions**: 3 distinct users, 3 distinct books, the cross-hold cycle (shared
  with B4) **plus** two independent triangulating loan+return events. **Present**: the cross cycle
  in 29/120 traces (checkpoints 2+3 = 10+10, plus any reaching further = 0); **absent** in 91/120.
- **Necessary but non-sufficient**: the first delete of the pair (present in 10/29 cross-having
  traces, i.e. those reaching checkpoint 3+).
- **Triggering operation**: both triangulation branches completing, then the recreate, then the
  final delete — **never observed even once** (0/120) past the first delete.
- **Required observation**: the final filtered read — never reached.
- **Most important missing condition**: as with B4, **the cross-hold cycle** is the highest-volume
  bottleneck (91/120 never reach it), but conditional on reaching the cross, **the third-party
  triangulating loan** (the specific relationship needed to set `book_side`) is the next universal
  blocker (0/29 ever get a third user to loan the freed book) — B5's bug is reachable only through
  a more elaborate, 3-party relationship pattern than B4's, which makes it structurally even rarer
  under undirected sampling despite sharing the same first bottleneck. `[HYPOTHESIS: qualitative
  ranking only, no numeric score assigned per instruction]`
