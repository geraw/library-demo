# Stage 3.6: B3 Legitimate-Trace Investigation

## Conclusion: B3 IS legitimately activatable via a pure-REST sequence. Stage 3.5's proof was
## correct but incomplete -- it covered only one of TWO `mode=='B3'` branches in `mutants.py`.
## A second, independent branch was found, hand-derived into a real sequence, empirically
## confirmed against the live healthy/faulty SUT, generalized into a reusable finder/detector,
## and wired into the generic pipeline (v4). B3 moves from excluded to fully wired/evaluable.

## 1. What Stage 3.5 proved, and what it missed

`STAGE_3_5_B3_ACTIVATION.md` gives a correct, rigorous proof that the `mode=='B3'` branch inside
`delete_hold` (`mutants.py` line 162: `if mode=='B3' and u not in st['pins'] and pos is not
None:`) can never fire with a stale `pos`, because a non-pinned user's recorded position is
unconditionally refreshed by `rebuild_positions()` on every request, and the pinned-to-non-pinned
transition always self-heals in the same request that causes it. **That proof still stands for
the branch it analyzes.**

But `mutants.py` contains a **second, textually separate** `mode=='B3'` check, inside the
`delete_loan` handler (lines 150-154):

```python
if not st['pins'] and st['pending_repairs']:
    if mode=='B3':
        # Missing incarnation check lets an obsolete repair overwrite a repinned region.
        for repair in st['pending_repairs'].values():
            if repair['superseded']:st['positions'].update(repair['positions'])
    st['pending_repairs'].clear()
```

Stage 3.5's citation range (`lines 37-44, 120-126, 127-156, 159-192`) technically spans this
block, but its "The fault, exactly" section quotes only the `delete_hold` branch and never
analyzes this one. This investigation re-read the full handler and found this second branch
writes directly into `st['positions']` -- a second writer Stage 3.5's invariant ("non-pinned
implies fresh") did not account for, because it implicitly assumed `rebuild_positions()` was the
only thing that ever touches that dict.

## 2. The mechanism, traced from source

`delete_loan`'s full sequence (lines 143-155):

```python
old_pins=set(st['pins'])
stale={x['id']:st['positions'].get(x['id']) for x in m.holds if x['userId']==u and u in old_pins}
rebuild_positions()
if stale and st['pins']:
    st['pending_repairs'].setdefault(u,{'loan_id':removed['id'],
        'positions':{k:v for k,v in stale.items() if v is not None},'superseded':False})
if not st['pins'] and st['pending_repairs']:
    if mode=='B3':
        for repair in st['pending_repairs'].values():
            if repair['superseded']:st['positions'].update(repair['positions'])
    st['pending_repairs'].clear()
```

And `add_loan` (line 116-118) marks a pending repair `superseded` if its owner takes a new loan
before it's applied:
```python
if u in st['pending_repairs']:
    st['pending_repairs'][u]['superseded']=True
```

Chained together, this is a genuine, exploitable corruption path:

1. A user U1 pins (loan + 2-distinct-book hold group). Their hold positions freeze
   (`rebuild_positions`'s `setdefault` branch stops refreshing them while pinned).
2. An **unrelated** earlier hold gets deleted while U1 is pinned, shifting U1's TRUE array index
   down -- but U1's frozen recorded position does not follow, becoming genuinely stale.
3. U1 unpins (`delete_loan`) -- `rebuild_positions()` correctly refreshes U1's position to the
   new true index. But `delete_loan` ALSO snapshots the pre-rebuild (stale) value into
   `pending_repairs[U1]`, gated on another user (U2) still being globally pinned at that moment.
4. U1 repins with a new loan -- `add_loan` marks that stale snapshot `superseded=True`. U1's
   actual position stays correct (the repin's `rebuild_positions` call is a no-op here).
5. U2 unpins -- correctly self-heals, but global `pins` is still non-empty (U1 is repinned), so
   U2's own repair is queued too (not superseded).
6. U1 unpins again -- `rebuild_positions()` re-confirms U1's position is correct (no-op) AND, in
   the SAME request, global `pins` finally empties out. This fires the `if not st['pins'] and
   st['pending_repairs']:` block: U1's SUPERSEDED repair gets reapplied, **overwriting the
   correct value `rebuild_positions` just set two lines earlier in the same request** with the
   stale snapshot from step 3.
7. A `delete_hold` on one of U1's holds now reads the corrupted position while U1 is, correctly
   per the gate, non-pinned -- `mode=='B3' and u not in st['pins']` passes, and the wrong hold
   gets deleted.

## 3. Empirical confirmation against the real SUT (not just source analysis)

`scripts/b3_deferred_repair_chain.py` builds this exact 23-event sequence (1 shim user + 2 real
users, pure REST calls through `fault_oracles.Client`, no API bypass) and runs it against real
`baseline` and `B3` `library/mutants-v003/mutants.py` servers via the existing, unmodified
`sut_launcher.start_literature_v003`.

**Result** (`data/b3_deferred_repair_chain_result.json`):

| Arm | Targeted hold (h1a) | Sibling hold (h1b) |
|---|---|---|
| healthy | **deleted** (correct) | survives |
| faulty (B3) | **survives** (wrong) | **deleted instead** |

`divergence_observed: true`, `matches_prediction: true`.

**Negative control**: the identical sequence with the one "shim hold deletion" step removed (so
no index-shift staleness is ever introduced) produces **zero divergence** -- healthy and faulty
both correctly delete the targeted hold. This isolates the shim-deletion-induced staleness as the
necessary trigger, not some unrelated server nondeterminism.

## 4. Generalization: a real finder/detector, not just one hand-built script

`scripts/b3_deferred_repair_adapter.py` reimplements `mutants.py`'s own `positions`/`pins`/
`pending_repairs` bookkeeping (not just the one 23-event sequence) as a generic simulator driven
by any trace's REST event stream, and flags every `DELETE /holds/<id>` event where the simulated
"buggy" position would differ from the true current index. Unit-tested against the hand-derived
sequence: **predicts the exact same divergence** (`target=HOLD2 (h1a), wrong_victim=HOLD3 (h1b)`)
that the live-SUT run independently confirmed -- the simulator and the real server agree.

The detector (`_b3_deferred_repair_detected`) resolves model-local hold identifiers to each
replay's own real SUT-assigned ids via `id_map` (the same pattern `state_fault_adapters.py`
already uses for B4/B5/B6 -- an id-matching bug was caught and fixed during this investigation
when an early version compared model-local numbers directly against real SUT ids, which never
match). Positive control (against B3) returns `True`; negative control (same read, against the
unrelated B1 fault) returns `False` -- no false positive.

## 5. Corpus scan: confirmed rare, not confirmed common

`scripts/b3_deferred_repair_adapter.py` run as a script scans the full existing trace corpus:
**1,573 traces scanned, 0 natural occurrences.** This is the same situation Stage 3.5 found for
B2's real trigger shape -- the choreography is real and legitimate, but complex enough that
undirected sampling essentially never produces it by chance. Targeted trace generation is
required to actually exercise it, exactly as the user's own clarification anticipated.

## 6. Pipeline integration

`scripts/evaluate_selected_ensemble_v4.py` extends v3 (13 faults) with B3 via the standard
dict-override pattern (`state_fault_adapters.py`, `b2_generalized_adapter.py`, and v3's own
module are all imported unmodified; only a fresh copy of the FINDERS/DETECTORS dicts is
extended). **Regression-clean**: re-ran the full v4 pipeline on the same 2 real ensembles
(`v4_pool_1` indices `[0,1,5,7,8]`, `v5_pool_6` indices `[0,3,4,7,8]`) Stage 3.5 used for its own
regression check -- **0/13 mismatches** against the saved v3 results on every other fault. B3
itself reports `NOT_APPLICABLE` on both (expected, given section 5's corpus-scan result).

## 7. The candidate trace, and why it is NOT inserted into a real pool here

The validated 23-event sequence is saved as a standalone file,
`data/b3_deferred_repair_candidate_trace.json`, in the same clean REST-event format already used
by `validate_b456_controls.py` for B4/B5/B6 (confirmed against real pool JSON in that module's
own docstring). It replayed successfully against the real healthy SUT with every
`expectedResponseCodes` constraint satisfied -- it represents legitimate, accepted API usage
throughout, not a forced or rejected sequence.

It was **not** spliced into one of the campaign's real candidate pools (e.g.
`ranking_framework_v4/data/pools_v4/pool_1.json`, 366MB). Inspection showed those pool files are
raw Provengo `sample` recordings with a separate extraction-index file (`pool_1_extraction.json`)
that selects candidate sub-traces from the raw recording by position -- a format this
investigation did not have scope to safely reverse-engineer and hand-edit without risking silent
corruption of production pool data used by past and future comparisons. Building this trace into
an actual shared candidate pool is a pool-generation task, left to whichever stage formally
freezes the 15-fault experimental protocol (the master campaign's own Stage 4), not performed
unilaterally here.

## Decision

No decision is required from the user for B3 any more: it is fully wired, validated two ways
(live-SUT empirical + independent simulator), and regression-clean. The one open follow-up is
mechanical, not scientific: a future pool-generation step needs to fold
`data/b3_deferred_repair_candidate_trace.json` into whatever pools Stage 4 generates, so B3 has
at least one trace in the pool that can report something other than `NOT_APPLICABLE`.
