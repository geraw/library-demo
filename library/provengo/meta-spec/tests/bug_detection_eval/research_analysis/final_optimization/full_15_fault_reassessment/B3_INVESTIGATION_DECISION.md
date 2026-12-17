# B3 Investigation Decision: Limited Review (Stage 3, Task 4)

## Decision: do not invest further engineering effort in B3 right now.

This is a LIMITED, cheap, source-level review as the brief requires (not a fresh expensive
investigation) -- but it goes one step further than Stage 2's own disproof and finds a specific,
falsifiable reason the fault's guard condition may be structurally self-defeating, rather than
merely "no replacement hypothesis found yet."

## The mutation and its guard, read directly from `mutants.py` (lines 159-163)

```python
elif ep=='delete_hold' and h:
    u,b=h['userId'],h['bookId']
    pos=st['positions'].pop(h['id'],None)
    if mode=='B3' and u not in st['pins'] and pos is not None:
        m.holds=[x for i,x in enumerate(holds0) if i!=pos]
```

For the mutation to delete the WRONG hold, `pos` (the cached list-index for this hold id) must be
STALE relative to the hold's TRUE current index in `holds0`, at the moment this specific user's
hold is deleted, AND `u` (that same user) must NOT be in `st['pins']`.

## Why this combination looks mutually exclusive, by construction

`rebuild_positions()` (lines 37-44) runs unconditionally at the end of **every** hold-touching
request (`add_hold`, `delete_hold`), and recomputes BOTH `st['pins']` and `st['positions']` fresh
from the CURRENT list each time:

```python
pinned={x['userId'] for x in m.loans}&grouped   # recomputed every call
for i,h in enumerate(m.holds):
    if h['userId'] not in pinned: st['positions'][h['id']]=i      # unconditional refresh
    else: st['positions'].setdefault(h['id'],i)                    # frozen only while pinned
```

A hold's position is only ever allowed to go stale while its owner is **pinned** (the `setdefault`
branch, which only writes once). The moment that owner stops being pinned -- for ANY reason, at
the very next `rebuild_positions()` call, which runs after literally every mutating request -- the
unconditional branch fires and the position is refreshed to the CURRENT true index immediately.
Since nothing can shift the list order between two requests (requests are handled synchronously,
one at a time), **by the time a user is next observed as non-pinned, their holds' positions have
already just been refreshed against the current list** at that exact transition. There is no
window in which `u not in st['pins']` AND `pos` is simultaneously stale, because the same
`rebuild_positions()` call that updates pin-membership also unconditionally refreshes position for
every user whose pin status just became "not pinned."

This is consistent with, and sharpens, Stage 2's own finding (`ORACLE_VALIDATION_REPORT.md` Sec6/8):
an instrumented scratch copy showed `pos` always matched the true index across two attempted desync
sequences; the account above explains *why*, from the position-tracking invariant itself, rather
than only reporting the negative empirical result.

## What would be needed to overturn this (not attempted here, correctly out of scope)

This argument could be wrong if there is some other code path that mutates `m.holds`' ordering
without going through the `add_hold`/`delete_hold` handlers (e.g. a bulk/admin endpoint, or a
different mutation mode's side effect that reorders the list in a way `rebuild_positions()` doesn't
immediately follow) -- a full search for such a path was not performed (that would be the
"expensive investigation" this task is explicitly told to avoid without evidence first). If a
future researcher wants to pursue B3 further, the concrete, falsifiable next step is: search for
any handler that touches `m.holds`' order without ending in a call to `rebuild_positions()`, or
any way multiple requests could interleave non-atomically. Absent such a path, B3 is best treated
as provisionally dead under the business logic's own self-healing design, not merely "not yet
triggered."
