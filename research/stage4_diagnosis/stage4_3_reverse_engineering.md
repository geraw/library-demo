# Stage 4.3 — Deep Business-Level Reverse Engineering of B4, B5, B6, C1

Read-only analytical investigation. No mutant, SUT, oracle, evaluator, ReplayCache, ranking-function
or State-definition file was modified. No SUT process was launched at any point — every per-trace
finding below comes from running the real `find_*_candidates` finder logic as pure, static Python
against already-existing trace JSON (no server, no HTTP). No new traces were generated. C2 was not
investigated. The strict F3 guard and the offline F1 evidence helper were not touched. No git
operation was performed. All existing working-tree changes were left as found.

Authoritative pool source (confirmed in Stage 4.1): `overnight_research_campaign/data/pools/pool_0.json`
.. `pool_11.json`, 120 traces total. Trace content hashes: `research/stage4_diagnosis/data/pool_trace_hashes.json`.
Corpus-wide stats (computed directly, see `research/stage4_diagnosis/data/population_stats.json`):
**120 traces; REST-event trace length max 80, median 75.0, min 24, mean 64.84; 7 distinct real
numeric user ids {1..7} and 6 distinct real numeric book ids {1..6} corpus-wide**, after filtering
out `@{USER_N}`/`@{BOOK_N}` template placeholders and `>=1,000,000,000`-style deliberately-missing-id
burn markers that also appear in the raw trace data.

Labeling discipline used throughout: `[CODE: file:line]` (direct code citation), `[ORACLE: ...]`
(the detection pipeline/reference oracle's own behavior, cited), `[TRACE-EVIDENCE: trace hash /
pool+slot]` (observed from real trace data), `[HYPOTHESIS: ...]` (inference, not independently
confirmed — flagged honestly rather than rounded up to certainty).

Per the time-box instruction: Tasks 1-3 were completed for all four faults first, then Task 6 for
all four, then a short Task 4 pass (shared patterns) given remaining time. **Task 5 (LLM-generation
reasoning) was explicitly skipped this session, per instruction — not started.**

Full underlying sub-reports (more exhaustive per-fault detail, checkpoint distributions, and the raw
scan scripts): `research/stage4_diagnosis/data/stage4_3_B4_B5.md`,
`research/stage4_diagnosis/data/stage4_3_B6_C1.md`.

---

## B4

### 1. Actual code-level fault mechanism
Single mode-dispatched file `[CODE: library/mutants-v003/mutants.py:12-16]`. A request-scoped cache
for filtered `GET /loans?userId=&bookId=` is built only for pairs caught in a "crossed" cross-hold
cycle `[CODE: mutants.py:30-36]` (`u` holds `y`, `v` holds `b`, where loan is `(u,b)` and the other
loan is `(v,y)`). `cache_change()` `[CODE: mutants.py:45-51]` marks a dirty entry's staged correct
response into `entry['refresh']` on repeat reads `[CODE: mutants.py:70-71]`. The bug: in
`delete_hold`'s final lease-release loop `[CODE: mutants.py:179-185]`, healthy evicts the cache entry
on the last lease release (forcing a fresh recompute); **B4 instead sets `entry['dirty']=False` and
discards the already-captured correct `refresh`, leaving the obsolete `rows` in place**
`[CODE: mutants.py:182-184]`. The next filtered read then serves stale data from the fast cached path
`[CODE: mutants.py:67-68]`.

### 2. Violated business rule
A filtered `GET /loans?userId=&bookId=` must reflect the *current* state of that pair once its
protecting cross-holds are both released — not a snapshot from before an intervening delete+recreate.

### 3. Required entities and relationships
2 distinct users, 2 distinct books `[CODE: mutants.py:30-36, crossed() requires v≠u, y≠b]`. The
classic swap-desire cycle: u1 loans b1, u2 loans b2, u1 holds b2, u2 holds b1. The u1-b1 loan must
later be **deleted and recreated** while both cross-holds remain active.

### 4. Required initial state
None beyond empty/reset — the shape is built entirely in-sequence.

### 5. Minimal meaningful triggering sequence (11 steps)
`POST loan(u1,b1)` → `POST loan(u2,b2)` → `POST hold(u1,b2)` → `POST hold(u2,b1)` [cross complete] →
`GET loans?u1,b1` [creates cache entry] → `DELETE loan(u1,b1)` [marks dirty] →
`POST loan(u1,b1)` again [recreates, new id — the step that never naturally occurs] →
`GET loans?u1,b1` [captures a differing `refresh`, still dirty] → `DELETE hold #1` →
`DELETE hold #2` [last lease: healthy evicts, faulty marks clean without updating] →
`GET loans?u1,b1`: healthy returns the new loan, faulty returns the old one.
Full 11-op table with exact expected/faulty behavior per step: `stage4_3_B4_B5.md` Task 2.D.

### 6. Healthy-vs-mutant behavioral difference
Final filtered read's JSON body `id` field: correct (new loan) on healthy, obsolete (old loan) on
faulty. Both arms return identical status codes throughout — the divergence is purely in a read's
body, several steps after the actual bug-triggering delete.

### 7. Required oracle observation
The final filtered `GET /loans?userId=&bookId=` body's `id`, compared to the known id of the most
recently created loan for that pair `[ORACLE: fault_oracles.py:502-551]`. An unfiltered `GET /loans`
would never trigger or expose this — only `search_loans` is intercepted `[CODE: mutants.py:64]`.

### 8. Evidence from existing traces
**0/120 traces reach the full candidate shape** `[TRACE-EVIDENCE: b4_b5_finder_scan_results.json]`.
Checkpoint distribution: 9 traces have no loans at all; 12 have fewer than 2 valid pairs; **82
(68%) have pairs but never form the cross-hold cycle at all**; 6 reach the cross but never read
afterward; 8 read but never delete; **3 traces (closest match) delete the pair but never recreate
it** — `[TRACE-EVIDENCE: pool_3 slot 0, hash eb2a653d04f61baa9531e62ee2bf0be3cee9fe34057a2fea5f6648a120874f21]`,
`[TRACE-EVIDENCE: pool_7 slot 3, hash 88f3d7b8377fdd36ebc657a70a19c8a2ef386a0e410d15e8f24f48672fe74aa3]`,
`[TRACE-EVIDENCE: pool_7 slot 7, hash a433334667c5eb6493d1819ff4ae10311c667d817a1d9a8a6702c0852f35ffc1]`.

### 9. Exact reason existing traces fail to expose it
Two compounding gaps: (a) **category (3) missing relationship between entities** — the swap-desire
cross-hold cycle itself is absent in 82/120 traces with loan activity, the single largest-volume
bottleneck; (b) **category (4) missing lifecycle transition** — even among the 17 traces that do
reach the cross, 0/17 ever recreate a just-deleted pair (`[HYPOTHESIS: undirected sampling has no
reason to revisit a freed (user,book) pair when untried combinations remain available]`).

### 10. Potential generic business motif (FAULT-DERIVED, diagnostic only — see Task 4 below)
"Reciprocal-interest cycle" (two parties each wanting what the other currently holds) plus
"delete-then-immediately-recreate the same relationship."

### 11. Implications for LLM-based scenario generation
Not assessed — Task 5 explicitly skipped this session.

---

## B5

### 1. Actual code-level fault mechanism
Same file, mode `B5`, **two separate modified branches**. Branch 1, `add_loan`
`[CODE: mutants.py:113-115]`: baseline always refreshes `st['pairs'][pair]` to the new loan's data;
B5 skips this refresh when the pair has a prior cached descriptor, an active cross-lease, and
**both** `pair_forward` sides were independently "rebound" by *other*, unrelated pairs' own
`add_loan` calls `[CODE: mutants.py:107-109]`. Branch 2, `delete_loan`
`[CODE: mutants.py:137-138]`: when `old['id'] != removed['id']` (the stale cached id disagrees with
the loan actually being deleted), B5 overwrites `m.loans` with the pre-request snapshot filtered by
the *stale* id — which matches nothing, so **the just-deleted loan is silently restored**.

### 2. Violated business rule
After a successful (200) `DELETE` of a loan, that loan must never reappear in any subsequent read.

### 3. Required entities and relationships
**3 distinct users and 3 distinct books** `[CODE: mutants.py:107-109]` — one more party than B4,
because the "rebound" condition needs two *separate* triangulating events: a third user loaning and
returning the same book, and the original user loaning and returning an unrelated third book — both
strictly between the pair's first delete and its recreate.

### 4. Required initial state
Empty database; no ordering constraint between the two triangulation branches relative to each
other, but both must complete before the pair is recreated.

### 5. Minimal meaningful triggering sequence (12 steps)
Cross-hold cycle (same 4 ops as B4) → `DELETE loan(u1,b1)` → `POST loan(u3,b1)` → `DELETE loan(u3,b1)`
[sets `book_side`] → `POST loan(u1,b3)` → `DELETE loan(u1,b3)` [sets `user_side`, rebound now true] →
`POST loan(u1,b1)` again [recreate — silently not reflected in cached pairs] →
`DELETE loan(u1,b1)` [real handler removes it correctly, but B5's extra step restores it via the
stale id] → `GET loans?u1,b1`: healthy `[]`, faulty `[loan2]`. Full table: `stage4_3_B4_B5.md`
Task 2.D.

### 6. Healthy-vs-mutant behavioral difference
Final filtered read: empty on healthy, contains the supposedly-deleted loan on faulty — despite the
delete itself returning 200 on both arms `[ORACLE: fault_oracles.py:597]`.

### 7. Required oracle observation
The final filtered `GET /loans?userId=&bookId=` body's emptiness after the delete
`[ORACLE: fault_oracles.py:554-601]`. The delete's own status code (200 on both arms) is necessary
but not sufficient evidence by itself.

### 8. Evidence from existing traces
**0/120 reach the full shape** `[TRACE-EVIDENCE: b4_b5_finder_scan_results.json]`. 9 no loans; 12
fewer than 2 pairs; **79 (66%) never form the cross cycle**; 10 reach the cross but never delete;
**10 traces (closest match) delete the pair but no third user ever loans the freed book**
`[TRACE-EVIDENCE: pool_3 slot 0, hash eb2a653d04f61baa9531e62ee2bf0be3cee9fe34057a2fea5f6648a120874f21]`,
`[TRACE-EVIDENCE: pool_3 slot 9, hash 8fa52db5cc68c1bf62f6dcb02709960f13502f2c00f45d7ebe6bac60ee733773]`,
`[TRACE-EVIDENCE: pool_7 slot 0, hash 03a33813c7b6d1b518c69420eada9a20a486ac21c8e1d81c3736e4d7364ffb0d]`.

### 9. Exact reason existing traces fail to expose it
Same **category (3)** cross-hold-cycle bottleneck as B4 (91/120, larger share than B4's 82/120), plus
a *second*, strictly deeper **category (3)** gap unique to B5: the triangulating third-party loan on
the freed book, absent in 0/29 traces that do reach the cross. B5's bug requires a genuinely
3-party relationship pattern, structurally rarer under undirected sampling than B4's single-step
recreate gap.

### 10. Potential generic business motif (FAULT-DERIVED, diagnostic only)
Same reciprocal-interest cycle as B4, plus "third-party interference with a released resource before
it is reused" — a cross-entity-interference pattern one level deeper than B4's.

### 11. Implications for LLM-based scenario generation
Not assessed — Task 5 skipped.

---

## B6

### 1. Actual code-level fault mechanism
Same `mutants.py`, mode `B6`, `delete_hold`'s snapshot-restoration loop
`[CODE: mutants.py:186-191]`. A "catalog snapshot" is created as a side effect of `GET /books`
`[CODE: mutants.py:215-223]` whenever a single holder currently holds two or more books each
simultaneously on loan to someone else, tagged with that holder's relevant hold ids as a lease set.
Each hold-delete drains its id from every snapshot's lease set; once a snapshot's leases are fully
drained, its rows are written back into the live catalog. Healthy guards this write-back with
`bid not in st['deleted']` (skip books deleted in the interim); **B6 replaces the guard with
`mode=='B6' or ...`, making the write-back unconditional** `[CODE: mutants.py:190]` — a validly
deleted book reappears in the catalog.

### 2. Violated business rule
A deleted book must never again appear in `GET /books` results `[ORACLE: fault_oracles.py:371-373]`.

### 3. Required entities and relationships
3 distinct users (2 loaners + 1 holder — confirmed one user cannot hold 2 simultaneous loans, the
SUT itself rejects that with 400 `[ORACLE: fault_oracles.py:334-347]`), 2 distinct books. The holder
has an active hold on each book; each book is, at hold- and snapshot-creation time, on loan to a
*different* one of the other two users; both holds must coexist before the qualifying `GET /books`.

### 4. Required initial state
None beyond empty/reset.

### 5. Minimal meaningful triggering sequence (11 steps)
`POST loan(A,b1)` → `POST loan(B,b2)` → `POST hold(U,b1)` → `POST hold(U,b2)` →
`GET /books?q=b1` [creates snapshot, lease={h1,h2}] → `DELETE loan(A,b1)` →
`DELETE hold(h1)` [1 of 2 leases drained] → `DELETE /books/b1` [marked deleted] →
`DELETE loan(B,b2)` → `DELETE hold(h2)` [last lease: healthy skips b1, faulty restores it] →
`GET /books?q=b1`: healthy `[]`, faulty b1 reappears. Full table: `stage4_3_B6_C1.md` Task 2.

### 6. Healthy-vs-mutant behavioral difference
The resurrected book's row reappears only in a `GET /books?q=<id>` filtered by exactly the deleted
book's id, only after the final qualifying hold-release — not before, not in an unfiltered listing.

### 7. Required oracle observation
`GET /books?q=<deleted id>` specifically, after the last qualifying hold-release
`[ORACLE: fault_oracles.py:365-368]`. An unfiltered `GET /books`, or checking right after the
`DELETE /books` call itself, would both miss it — the resurrection only happens later, at the
snapshot-release step `[CODE: b456_fault_adapters.py:211-215]`.

### 8. Evidence from existing traces
**0/120 traces produce any candidate** `[TRACE-EVIDENCE: stage4_3_b6_c1_finder_scan_results.json]`.
But the core relationship shape (holder with holds on two books each loaned by a different user)
**does occur in 32/120 traces (27%)** — entities/relationships are not scarce here. `GET /books`
calls occur in 92/120 (77%). Yet **not one of those calls is ever a `q=`-filtered read of the right
book id positioned after both qualifying holds exist** — not even in the richest-relationship
traces in the whole corpus: `[TRACE-EVIDENCE: pool_7 slot 6, hash 08f1f941a19969fa…, 142
holder-shape hits, only 1 GET /books call]`, `[TRACE-EVIDENCE: pool_9 slot 7, hash a4bbe8575c020ede…,
178 holder-shape hits, 3 GET /books calls]`.

### 9. Exact reason existing traces fail to expose it
**Category (6), missing post-operation observation** — specifically the read's *parameterization*
(the right `q=` filter at the right narrative moment), not the underlying entities or relationships,
which are present over a quarter of the time. This is a shape problem, not a volume problem: more
traces of the same undirected kind would not obviously help `[HYPOTHESIS]`.

### 10. Potential generic business motif (FAULT-DERIVED, diagnostic only)
"Deferred cache/snapshot invalidation on delete, bypassed under a narrow interleaving" — the same
archetype as B4 (and, more loosely, B5): a performance-optimization bookkeeping structure that
normally invalidates correctly on delete, but a weakened guard lets stale/resurrected state leak
back under a specific release-ordering condition.

### 11. Implications for LLM-based scenario generation
Not assessed — Task 5 skipped.

---

## C1

### 1. Actual code-level fault mechanism
Different subsystem entirely — the `featurefuzz` family, `feature-mutants-v001/server.py:22-29`
`[CODE]`:
```python
def search_loans_with_fault():
    response = app.make_response(search_loans())
    if response.status_code == 200 and {"userId", "bookId"}.intersection(request.args):
        selected = response.get_json()
        if 0 < len(selected) < len(original.loans):
            original.loans[:] = selected
    return response
```
The healthy `search_loans` is a pure read. The faulty version, only when the request is filtered by
`userId`/`bookId` **and** the filtered result is a non-empty strict subset of the full list,
**overwrites the entire shared backing list in place** with just the filtered subset — a permanent,
SUT-wide deletion of every unmatched loan, triggered as a side effect of an ordinary read.

### 2. Violated business rule
A read must never mutate unrelated state; a loan must persist until explicitly deleted
`[ORACLE: fault_oracles.py:397-399]`.

### 3. Required entities and relationships
2 distinct users, 2 distinct books (the production finder also accepts same-user/different-book or
different-user/same-book, as long as the (user,book) pairs differ `[CODE: state_fault_adapters.py:
187-190]`). Both loans must be active simultaneously at the time of the filtered read.

### 4. Required initial state
None beyond empty state.

### 5. Minimal meaningful triggering sequence (4 steps)
`POST loan(Dana,A)` → `POST loan(Yossi,B)` → `GET /loans?userId=Dana` [returns `[loan1]` correctly
on both arms, but faulty silently sets the real backing list to just `[loan1]`] →
`GET /loans` unfiltered: healthy `[loan1,loan2]`, faulty `[loan1]` only.

### 6. Healthy-vs-mutant behavioral difference
The filtered read's own response is identical and correct on both arms — the corruption is invisible
at that step. It only becomes visible in a **later, different** read's missing data.

### 7. Required oracle observation
An **unfiltered** `GET /loans`, strictly after the filtered one, checked for length
`[ORACLE: fault_oracles.py:391-393]`. Checking only the filtered read's own result would always miss
it — that response is correct in both arms by construction.

### 8. Evidence from existing traces
**0/120 traces produce any candidate.** But **106/120 (88%) already have ≥2 distinct (user,book)
loan pairs**, and **103 of those 106 also have ≥1 filtered `GET /loans` call after both pairs
exist** (589 filtered calls total across the corpus) `[TRACE-EVIDENCE: stage4_3_b6_c1_finder_scan_
results.json]`. The write side is abundant. But **0 of 120 traces contain a single unfiltered
`GET /loans` call anywhere, at all, in the entire trace** `[TRACE-EVIDENCE: aggregate count over all
120 traces = 0]`.

### 9. Exact reason existing traces fail to expose it
**Category (6), missing post-operation observation — unambiguous and total.** This directly
resolves the earlier Stage 4 "C1 mystery" (never once DETECTED in 110 historical cells despite a
"structurally common" precondition): the precondition genuinely is common (88-96% of traces
qualify), but the one specific read the oracle needs never occurs, not once, anywhere in the
120-trace corpus. Not a confound in the oracle, not a volume problem — a clean, total absence of one
read shape. `[HYPOTHESIS: the trace generator's "search loans" action apparently always attaches a
filter parameter; the generator's own source was not inspected this pass to confirm the root cause
— flagged as the single most promising, cheaply-checkable next step.]`

### 10. Potential generic business motif (FAULT-DERIVED, diagnostic only)
"Read-triggered state mutation masked by a correct-looking local response" — a fault family where
the oracle must look at *subsequent, unrelated* reads, not the triggering read itself.

### 11. Implications for LLM-based scenario generation
Not assessed — Task 5 skipped.

---

## Task 4 — Shared business patterns (FAULT-DERIVED, diagnostic only)

**These patterns are derived only from these four faults' own code and trace evidence. They are
not, and must not be treated as, the method's general motif catalog — that catalog is separate,
built from the resource/business model directly, not reverse-engineered from known fault IDs.**

- **Shared by B4 and B5 `[FAULT-DERIVED]`**: a "reciprocal-interest cross-hold cycle" (two users each
  holding what the other has on loan) is the common entry gate for both — and is itself the single
  largest-volume bottleneck for both (82/120 and 91/120 traces respectively never form it). This is
  a specific, non-trivial multi-party relationship shape that undirected/fuzzed generation reaches
  only ~15-17% of the time even when loan/hold activity exists at all.
- **Shared by B4, B5, and B6, more loosely `[FAULT-DERIVED]`**: all three live in the same source file
  and share one deeper code-level archetype — a performance cache or deferred "snapshot" structure
  that is *supposed* to invalidate correctly when the underlying entity is deleted or recreated, but
  a weakened guard (mode-conditional in all three cases) lets stale or resurrected data leak back
  under one specific interleaving. This is a code-pattern similarity, not a business-scenario one —
  it does not imply B4/B5/B6 need similar traces, only that they were introduced the same way.
- **Shared by B6 and C1 `[FAULT-DERIVED]`**: both have their underlying entities/relationships present
  at non-trivial rates in the natural corpus (27% and 88-96% respectively) — the bottleneck for both
  is entirely on the **read side**: a specific query parameterization (`q=<id>` for B6, *no* filter
  at all for C1) that never naturally occurs, even though the corresponding writes are common. This
  is categorically different from B4/B5's problem, which is a **write-side relationship scarcity**.
- **Pattern unique to B5 `[FAULT-DERIVED]`**: third-party interference with a resource between its
  release and its reuse (a "triangulation" shape) — not present in B4, B6, or C1's requirements.
- **Pattern unique to C1 `[FAULT-DERIVED]`**: the fault-triggering operation and the fault-revealing
  observation are different reads entirely (the filtered read triggers corruption silently; only a
  *later, different* unfiltered read reveals it) — B4/B5/B6 all reveal their fault in the *same*
  read that would naturally follow the trigger, just with stale content.
- **Generalization candidate `[HYPOTHESIS, FAULT-DERIVED]`**: across all four, "the write-side shape
  is reachable at meaningful rates; the specific read shape needed to observe it is not" is true for
  B6 and C1 outright, and partially true for B4/B5 once their deeper relationship gate is cleared.
  This suggests read/query *parameterization* diversity may be as important a generation target as
  entity/relationship diversity — but this is inferred from only 4 faults and is not independently
  verified against the trace generator's own source in this pass.

---

## Comparative table

| Fault | Core mechanism (1 line) | Required entities | Dominant missing condition | Category | Natural occurrence of write-side shape | Natural occurrence of required read | Closest match (trace) |
|---|---|---|---|---|---|---|---|
| **B4** | Delete-eviction guard replaced by a no-op "mark clean," leaving a stale cached filtered-loans row | 2 users, 2 books | Cross-hold cycle (82/120 missing it); among those with it, recreate-after-delete (0/17) | (3) then (4) | Cross cycle: 17/120 (14%) | N/A — never reached | `pool_7` slot 3/7, `pool_3` slot 0 (delete w/o recreate) |
| **B5** | Two-branch stale-id bookkeeping lets a real delete be silently undone | 3 users, 3 books | Cross-hold cycle (91/120 missing it); among those with it, 3rd-party triangulating loan (0/29) | (3) then (3), deeper | Cross cycle: 29/120 (24%) | N/A — never reached | `pool_3` slot 0/9, `pool_7` slot 0 (cross + 1st delete only) |
| **B6** | Delete-of-book guard in a deferred snapshot-restore loop made unconditional | 3 users, 2 books | A `q=`-filtered `GET /books` on the right id, at the right moment | (6) | Holder-shape: 32/120 (27%) | 0/120 (0%) — never correctly parameterized | `pool_7` slot 6, `pool_9` slot 7 (richest shape, still 0 candidates) |
| **C1** | A filtered read with a non-empty, partial result permanently compacts the real backing list | 2 users, 2 books | An **unfiltered** `GET /loans`, anywhere | (6) | 2 concurrent pairs: 106/120 (88%) | 0/120 (0%) — never occurs at all | No partial match beyond write-side — write side present in 103/120, read absent in all |

---

## What's verified vs. what remains hypothesis

**Verified by direct code reading `[CODE]`**: all four mutants' exact modified logic vs. the healthy
baseline, with file:line citations. All four reference oracles (`fault_oracles.py`) were
cross-checked against the production finder/detector code and found consistent, no discrepancy in
any of the four. The business rule "one user cannot hold two simultaneous loans" (relevant to B6's
entity count) is confirmed from the oracle's own documented correction history.

**Verified by direct, reproducible static scan of all 120 real traces `[TRACE-EVIDENCE]`**: 0/120
candidates for all four faults. B4/B5's bottleneck is a specific multi-party write-side relationship
shape that's rare-to-absent. B6/C1's underlying write-side shapes are present at meaningful-to-high
rates (27% and 88-96%), but their required read observations are completely absent (0% for both).

**Hypothesis, not independently confirmed this pass `[HYPOTHESIS]`**: *why* the trace generator never
produces an unfiltered `/loans` read (C1) or a correctly `q=`-parameterized `/books` read at the
right moment (B6), and why undirected sampling never revisits a just-released resource (B4) or
produces 3-party triangulation (B5). The trace-generation source/model itself was not inspected in
this pass for any of the four faults — this is the natural, concrete next question.

## What to investigate next
The single cheapest, highest-leverage next check (per both sub-reports' own flagged suggestion): read
the trace generator's own action-selection logic to confirm (or refute) **whether it ever issues an
unfiltered `GET /loans` or a `q=`-parameterized `GET /books` call at all**, independent of any
specific fault. If it structurally never does, that is a single generation-side fix with potential
payoff across both B6 and C1 simultaneously, before any new State-feature or ranking-function work is
considered — consistent with the user's own constraint to not recommend further State expansion
without evidence it addresses the diagnosed bottleneck.
