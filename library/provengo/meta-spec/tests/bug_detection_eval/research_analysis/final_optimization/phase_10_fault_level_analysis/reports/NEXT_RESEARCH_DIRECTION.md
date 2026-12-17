# Next Research Direction — Phase 10 Recommendation

## Ranked recommendation

### 1st priority — **D: improve/clean trace generation** (targeted, cheap, addresses a confirmed defect first)

`FAULT_BLIND_SPOTS.md` shows the confirmed `UnmappedIdError`-class generation defect (RTV
placeholder referenced before creation) is not confined to the single originally-diagnosed
`v4_pool_2` trace — it recurs, confirmed, in 3 additional development pools, and a likely-related
but unconfirmed `HOLD`/`USER`-type pattern appears even more widely. This is the only one of the 5
candidate explanations in `RANKING_SELECTION_ANALYSIS.md` that points to an actual, already-located
code-level defect rather than a property of the business domain or the ranking mechanism.
**Rationale for ranking it first**: it is the cheapest to act on (no new feature design, no new
theory needed — the detector already exists), it directly affects data quality for every future
experiment in this campaign (not just this one), and acting on it is a precondition for trusting
any future fault-detection comparison on these same 11 pools, including a future re-run of Phase
9's experiment once cleaned.

### 2nd priority — **B: fault-oriented State Features targeting `B1` and `B2` specifically**

`FAULT_BLIND_SPOTS.md` gives concrete, source-grounded hypotheses for both long-standing blind
spots: `B1` needs a hold-queue ownership hand-off sequence no current feature models; `B2`'s
precondition is a narrower, exact version of the already-tried `CROSSED_LOAN_HOLD_TWO_USERS_
TWO_BOOKS` concept. Designing a feature (or a trace-generation bias) specifically targeting the
*exact* oracle precondition for either fault is a more promising path to actually moving the
0%-detection faults than further broad-spectrum feature discovery (Phase 7's approach), since
Phase 9 already showed 5 broadly-reasonable new candidates move selection without moving detection.
**Rationale**: these are the only 2 of the 9 primary faults with zero detections ever, across the
entire campaign — the highest-value, most legible target for new work, and the hypotheses are
evidence-based, not speculative.

### 3rd priority — **A: continue general State Feature discovery**

Phase 7/8/9 already executed one full cycle of this (18 candidates → 7 prioritized → 5
implemented → 0 incremental fault-detection value found). Continuing in the same general,
business-logic-driven mode without first addressing D or B risks repeating Phase 9's outcome:
features that are real, correctly implemented, and genuinely novel by occurrence/overlap metrics,
but detection-neutral because the addressable fault surface (Section C in
`RANKING_SELECTION_ANALYSIS.md`) is narrow and mostly already saturated. Not abandoned — just
lower priority until D and B are attempted.

### 4th priority — **C: investigate fault-inventory representativeness**

Whether the 9 primary faults (out of the full 15-fault literature inventory, several of which —
`B3`-`B6` — remain unwired into the generic pipeline per long-standing campaign history) adequately
represent this system's real defect surface is a legitimate question, but it is a larger,
slower-moving research question than the other three, and this phase found no new evidence either
way beyond what was already known. Worth returning to once the more immediately actionable items
above are done.

### Not separately ranked — **E: a combination**

Given the ranking above, the practical recommendation is simply to do 1 and 2 before 3, not to
treat "a combination" as its own distinct path — the four options are not mutually exclusive, and
doing D first is close to a prerequisite for meaningfully re-attempting 3 or evaluating 2's results
on this same pool set later.

## Smallest scientifically justified next experiment

**Correction (made during Phase 10 recovery): this section originally proposed re-running
`trace_validity_filter.py` against all 11 pools as the next step, on the assumption that only the
5 `REPLAY_ERROR`-flagged pools had been checked. That full 11-pool scan was actually already
completed later in the same work session — see `FAULT_BLIND_SPOTS.md` Section "Follow-up: full
11-pool scan" and `data/full_validity_scan_all_11_pools.json` — this file just wasn't updated to
reflect it before the process crashed. All 11 pools are confirmed flagged at 3-7/10 traces each,
with `BOOK`-type (confirmed-bug-class) violations in 6 of 11 pools.**

With that step now done, the actual smallest next experiment is the **single-trace replay
experiment** proposed in `RANKING_SELECTION_ANALYSIS.md`'s "Missing evidence" section: replay each
of the handful of traces identified in `CONFIGURATION_DIFFERENCES.md`'s swap examples (e.g.
`v5_pool_2` trace 1 vs. trace 5, `v4_pool_2` trace 1 vs. trace 5) as a size-1 ensemble, to directly
test explanation B (whether swapped trace pairs carry genuinely equivalent per-trace fault
coverage, rather than just equivalent ensemble-level outcomes by coincidence of what else is in
the 5-trace set). This requires a handful of new single-trace replays — a small, targeted
experiment, not a new generation or feature-design effort — and would settle whether "different
ensembles, same faults" (explanation A) rests on genuine trace-level equivalence or on ensemble-
level compensation among the other 4 traces each ensemble shares.

A second, equally cheap option is the `v5_pool_6` `HOLD`-type hand-trace proposed in
`FAULT_BLIND_SPOTS.md`'s Section 3 follow-up list, to resolve whether that pool's unconfirmed
flags are genuine defects.
