# Candidate Generation Redesign

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
This is a **design document with a supporting technical smoke test**, not an implementation of
the full redesign and not a ranking comparison — no ranking function was run against any fault
outcome in producing it, and the 7 ranking functions themselves were not read, modified, or
re-derived from here (`ensemble-code.js` was not touched).

## Why a redesign is needed (evidence, not assumption)

The prior pilot found 0/20 candidates detected any of the 3 generically-evaluable faults (B1,
F1, F6). This document investigates *why*, using the existing pilot pool itself rather than
guessing, via a new, fault-independent structural analysis
(`candidate_generation_design/structural_metrics.py`) run against the real 10-trace pool from
`ranking_pilot/pools/pilot_size3_pool1.json`:

```
trace  num_rest_events  entity_revisit_depth  lifecycle_recreate_cycles  max_cross_entity_fanout  max_concurrent_holds_per_book
0      80               3.2                   0                          3                        4
1      80               3.3                   0                          2                        2
2      76               3.2                   0                          2                        3
3      75               2.3                   0                          5                        4
4      77               3.0                   0                          4                        5
5      77               2.7                   0                          3                        4
6      76               2.25                  0                          5                        5
7      80               2.9                   0                          4                        5
8      76               2.44                  0                          4                        3
9      75               2.11                  0                          4                        4
```

**The single clearest, most actionable finding: `lifecycle_recreate_cycles` is 0 in every one of
the 10 naturally-sampled traces.** Not one trace in this pool ever deletes an entity and then
reuses that same model-local id slot for a new one. This is a direct, structural explanation for
why faults whose precondition requires create→delete→recreate on the same logical entity (C3's
book-id reuse, B5's loan recreate-then-return, B2's handoff cycle, all independently confirmed
reachable by `GuidedReachabilityProbe.java` in `ALL_FAULTS_REACHABILITY_REPORT.md` but never
naturally sampled) are structurally absent from this pool — not a coincidence of which 10 traces
happened to be drawn, but a property of what `provengo sample`'s default random-walk algorithm
tends to produce. The other three metrics (`entity_revisit_depth` 2.1-3.3, `max_cross_entity_fanout`
2-5, `max_concurrent_holds_per_book` 2-5) show the pool already has *some* structural diversity —
the gap is specifically in **lifecycle recreation**, not in cross-entity interaction generally.

## Track 1 — Natural Candidates

**Unchanged from the existing, already-validated workflow** — this document does not redesign
Track 1, it formalizes it as the control condition:

- `provengo sample --overwrite --size 10 --max-length 80 -o <pool>.json .` — no fault-specific
  guidance, no manually inserted sequences, no filtering on any fault outcome.
- `provengo ensemble --ranking-function=<fn> --size=<3|5> -s <pool>.json -o <out>.json .` for each
  of the 8 functions, against the same pool.
- Fixed-seed random baselines drawn from the same pool (`random_candidates.py`, seed recorded
  before any replay).
- **Pools are regenerated independently per pool index** (3 per size, per the task's original
  spec — the prior pilot's 1-pool reduction was a time-budget cut for that pilot only, not a
  permanent change to this track's design).

Track 1 measures ranking-function behavior on the distribution `provengo sample` actually
produces today — exactly the distribution every production use of the tool already sees.

## Track 2 — Fault-Relevant Candidates

**Mechanism: post-generation structural selection from a larger natural sample, not generation
guided by fault logic, and never guided by any single fault's exact sequence.**

1. Generate a **larger-than-usual natural sample** (e.g. `--size 30` instead of 10) using the
   identical, unmodified `provengo sample` command as Track 1 — same algorithm, same model, same
   lack of fault awareness.
2. Compute the four structural metrics above (`structural_metrics.py`, already demonstrated
   against real data, Section above) for every trace in that larger sample.
3. **Select** (not synthesize) the 10 traces that jointly maximize a fault-independent structural
   score — e.g. a simple weighted sum of normalized `entity_revisit_depth`,
   `lifecycle_recreate_cycles`, `max_cross_entity_fanout`, and `max_concurrent_holds_per_book` —
   to form the Track 2 pool.
4. Hand that selected 10-trace pool to the *exact same* `provengo ensemble --ranking-function=<fn>`
   step as Track 1, unmodified.

**Why this satisfies "do not insert the exact known triggering sequence for each fault into every
candidate"**: nothing here constructs or inserts a sequence. The selection criterion is defined
purely in terms of entity-identifier reuse counts, interaction counts, and concurrency counts —
properties computable from *any* trace from *any* model, with no reference to B1's ticket-handoff
structure, B4's cache-lease timing, or any other fault's specific code path. A trace could score
highly on every metric here while still never happening to satisfy any one fault's precise
precondition — the mechanism raises the *structural* likelihood of the kinds of interaction this
business model's faults tend to depend on (confirmed, not assumed: all 12 validated faults'
preconditions, read again for this document, involve at least one of: repeated action on the same
entity, multiple users/books in relation to each other, or concurrent holds on one book — see the
table in `ORACLE_VALIDATION_REPORT.md`/`fault_oracles.py`), without targeting any one of them.

**Which structural requirements are, and are not, derived from a specific fault (explicit, per
the task's instruction):**

| Structural property | Source | Fault-specific? |
|---|---|---|
| `entity_revisit_depth` | General definition: mean REST-event references per created entity | No — pure graph-density definition |
| `lifecycle_recreate_cycles` | General definition: id-reuse after delete | No — but its *absence* was specifically noticed because C3/B5/B2 need it; the *metric* itself names no fault |
| `max_cross_entity_fanout` | General definition: distinct counterpart entities per user/book | No |
| `max_concurrent_holds_per_book` | General definition: peak simultaneous holds on one book | No — but it was chosen *because* B3/B6/F3/C2's precondition family involves multiple concurrent holds; flagged here as motivated-by-but-not-copied-from those faults |

The two properties flagged above (`lifecycle_recreate_cycles`, `max_concurrent_holds_per_book`)
were **chosen because of** the validated faults' known precondition shapes, even though their
*definitions* don't encode any one fault's literal sequence. This is disclosed explicitly rather
than left implicit, exactly per the task's instruction — a future reader should know that Track
2's selection criteria, while general in *form*, were not chosen in a vacuum.

### What Track 2 is not

It is **not** "run `StrictGuidedRun`'s or `fault_oracles.py`'s exact sequence and call it a
candidate" (explicitly excluded by the task). It is **not** conditioned on any fault-detection
outcome (the structural metrics are computed from the trace's own request log alone, never from
a replay against any doctoral SUT). It does not touch the ranking functions, CTD, or State
Coverage definitions at all — selection happens entirely *before* any ranking function ever sees
the pool.

## Fairness constraints

- **All 7 research functions + the production baseline receive the identical pool** within a
  given (track, size, pool-index) cell — scoring and selection both read the same pool file, no
  function sees a different candidate set than another.
- **The ranking functions have zero influence on which traces enter either track's pool.** Track
  1's pool is `provengo sample`'s raw output; Track 2's pool is selected by the structural metrics
  above, computed without calling any ranking function. Neither selection step imports or
  evaluates `ensemble-code.js`.
- **The two tracks are reported as two separate experimental conditions, never merged into one
  dataset** — distinct pool directories, distinct result files, a `track` column on every record
  this task's scripts/future scripts emit.

## Leakage prevention (Task D)

**Explicit, not hedged: the 12 validated faults were already used to develop and validate
`fault_oracles.py`, and Track 2's two fault-motivated metrics (above) were chosen by a researcher
who had already read all 12 faults' preconditions. The resulting experiment is not claimed to be
fully independent of that prior development — it cannot be, and this document does not pretend
otherwise.**

What *is* kept separate, and how:

- **Development data** (the hand-constructed sequences in `fault_oracles.py`, used to build and
  validate the oracle itself in the prior two tasks) is never reused as a *candidate* in any
  future ranking comparison, per the pilot task's own explicit instruction, carried forward here.
- **Pilot candidates** (`ranking_pilot/raw_ensembles/*.json`, 20 candidates, already fully
  evaluated with a 0/20 result) are kept as a separate, already-spent dataset — not reused as
  "final evaluation" data, so that a later report cannot be accused of selecting a pool that
  happened to produce a favorable result after the fact (it already produced its result, honestly
  reported, before this document existed).
- **Final-evaluation candidates** (to be generated under `NEXT_RANKING_EXPERIMENT_PROTOCOL.md`)
  must be **freshly generated pools**, not the pilot's pool and not any pool used while tuning
  Track 2's selection weights — this document does not propose specific numeric weights for the
  structural-score combination in Section "Track 2" step 3 precisely *because* picking them by
  trial against the final fault set would itself be a form of leakage; weight selection, if any,
  must happen against a disposable, clearly-labeled "development pool" generated and discarded
  before the real experiment's pools exist.
- **No detection outcome was used to choose, weight, or discard anything in this document.** The
  structural-metrics table above was computed once, on the already-existing pilot pool, purely to
  diagnose the pilot's own 0/20 result after the fact — it was not used to retroactively select
  which of the pilot's 20 candidates "should" have been kept, and none were re-evaluated.

## Smoke test of the Track 2 mechanism (executed in this task)

A fresh, independent 12-trace natural sample (`provengo sample --size 12 --max-length 80`, 68s,
a different sample from the one analyzed above) was generated, scored with the same four
structural metrics, and the top 10 selected by an unweighted sum of per-metric normalized scores
(`select_structural_pool.py`) — confirming the mechanism runs end to end on real data:

```
rank 1: trace 11  combined=2.917  revisit_depth=3.3  fanout=4  concurrent_holds=4
rank 2: trace 6   combined=2.907  revisit_depth=3.22 fanout=5  concurrent_holds=3
...
rank 12: trace 2  combined=1.267  revisit_depth=3.1  fanout=2  concurrent_holds=1   (NOT selected)
```

**`lifecycle_recreate_cycles` was 0 for all 12 traces in this second, independent sample too** —
corroborating evidence (22 traces across 2 independent samples, 0 recreate cycles in either) that
this is a real property of `provengo sample`'s default algorithm, not an artifact of one unlucky
pool. This is the single most important target for Track 2's selection weighting going forward.

The selected 10-trace pool was then handed to the *exact same* scoring path Track 1 uses
(`recompute_lib.js`'s `loadSandbox()`), with no special-casing: all 8 functions scored a 3-trace
sub-ensemble from it normally (`ws1Balanced`=100, `mink2`=80, `mink3`=70, `mink5`=62,
`iw2ProfileB`=100, `hy2ProfileBLinear`=64, `hy3ProfileALog`=76.3, `combinedCoverageFunctionV3`=100)
— confirming Task E's requirements that fault-relevant candidates can be generated without
manually injecting any fault's exact sequence, and that the same candidates are scorable by all
seven research functions plus the production baseline with zero code changes to the scoring path.

## Experimental protocol summary (detail in `NEXT_RANKING_EXPERIMENT_PROTOCOL.md`)

Two tracks × 2 sizes × 3 independent pools per (track, size) = 12 pools, each scored by all 8
functions + random baselines, each candidate fault-evaluated against the same 12-fault set under
the now-reliable full-80-event replay (`SUT_RELIABILITY_REPORT.md`). Full matrix, metrics, and
statistical plan in the dedicated protocol document.
