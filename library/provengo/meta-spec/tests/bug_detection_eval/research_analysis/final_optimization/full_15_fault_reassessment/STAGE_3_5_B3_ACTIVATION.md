# Stage 3.5, Task 2: B3 Activation Investigation

## Conclusion: B3's trigger condition is mathematically unreachable given the current
## `mutants.py` source -- a reproducible proof, not a hypothesis. Decision requested: exclude.

Per the brief's own requirement ("do not stop at the previous hypothesis involving
`rebuild_positions()`"), this investigation goes beyond Stage 3's "plausible structural reason"
framing to a full, line-by-line proof from the actual handler code
(`library/mutants-v003/mutants.py` lines 37-44, 120-126, 127-156, 159-192).

## The fault, exactly

```python
elif ep=='delete_hold' and h:
    u,b=h['userId'],h['bookId']
    pos=st['positions'].pop(h['id'],None)
    if mode=='B3' and u not in st['pins'] and pos is not None:
        m.holds=[x for i,x in enumerate(holds0) if i!=pos]
```
`holds0` is the pre-request snapshot. If `pos` doesn't match `h`'s true index within `holds0`,
the WRONG hold gets dropped (and `h` itself survives) -- matching the documented symptom exactly.

## Why the gate can never pass with a stale `pos`

`st['positions']`/`st['pins']` are both maintained by `rebuild_positions()`:
```python
def rebuild_positions():
    grouped={h['userId'] for h in m.holds if len({x['bookId'] for x in m.holds if x['userId']==h['userId']})>1}
    pinned={x['userId'] for x in m.loans}&grouped
    for i,h in enumerate(m.holds):
        if h['userId'] not in pinned:st['positions'][h['id']]=i
        else:st['positions'].setdefault(h['id'],i)
    st['pins']=pinned
```
Two facts follow directly from this:

1. **A non-pinned user's hold positions are UNCONDITIONALLY refreshed** (`st['positions'][h['id']]=i`,
   not `setdefault`) every single time `rebuild_positions()` runs. It runs at the end of every
   state-mutating request (`add_hold`, `delete_hold`, `delete_loan` all call it as their last
   line). So as long as a user stays non-pinned, their holds' recorded positions can never drift
   from the true array index -- they are recomputed from scratch on every request.

2. **Staleness can only accumulate WHILE a user is pinned** (the `setdefault` branch freezes the
   position at whatever it was when the user first became pinned, even as the array shifts around
   it from unrelated holds being added/removed). But the `u not in st['pins']` gate is checked
   using `st['pins']` **as it stood at the end of the previous request** -- i.e. for the gate to
   pass, the user must ALREADY have been non-pinned before the current `delete_hold` request
   began.

3. **The transition FROM pinned TO non-pinned always self-heals in the SAME request that causes
   it.** A user drops out of `pinned` only via losing their loan (`delete_loan`) or dropping to
   holding <2 distinct books (`delete_hold`) -- both handlers call `rebuild_positions()` as their
   own last step, which immediately recomputes that user's (now non-pinned) remaining holds'
   positions to their current correct index, in that exact same request.

Chaining 1-3: by the time any `delete_hold` request begins, if its target hold's owner is
non-pinned, that owner has been non-pinned since at least the end of the previous request -- and
every rebuild since then (there is one at the end of every request) has kept their positions
exactly correct. There is no window in which `u not in st['pins']` is true AND `pos` is stale.
**The fault's own guard condition is self-defeating by construction: non-pinned implies fresh,
and pinned is excluded by the gate.**

## This is stronger than Stage 2/3's framing

Stage 2 said "the originally-suspected mechanism is empirically disproven, no replacement
hypothesis identified." Stage 3 said "a plausible structural reason... may be mutually exclusive
by construction." This task traced every line the gate and its two dependent state variables
touch and found no code path that violates the invariant above -- not "plausible," a closed
case given the source as it stands today.

## What was NOT done (per the brief's own scope limit)

The brief explicitly says: "avoid brute-force experiments without a hypothesis." Having a
complete proof of unreachability IS the result of the hypothesis-driven investigation the brief
asked for -- running scripted trigger attempts against a precondition already proven impossible
would be brute-forcing a known-closed door, not a justified next step. No live SUT replay was
attempted for B3 in this stage.

## Decision requested (per the brief: "the user must approve any decision to exclude it")

**Recommendation: exclude B3 from the generic evaluation pipeline**, with this document as the
reproducible proof (option B of the brief's own two acceptable outcomes). If the user wants this
revisited, the only way B3 could ever activate is a source-code behavior the mutation RELIES on
that this analysis missed -- a second, independent re-reading by someone else, or confirmation
from the fault's own author (Yeshayahu/Yehoshua) on what the intended trigger actually was, would
be the next evidentiary step, not further scripted guessing.
