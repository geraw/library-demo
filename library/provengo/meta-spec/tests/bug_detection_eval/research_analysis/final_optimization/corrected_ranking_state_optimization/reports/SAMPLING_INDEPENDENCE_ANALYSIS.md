# Random Sampling, Fault Inventory, and Independence (Phase 8)

## Methodology compliance, reaffirmed
This corrected campaign's own new scripts (`select_corrected_phase9.js`,
`select_new_candidate_formula.js`) operate exclusively on the overnight campaign's existing 12
pools, which were themselves built by Stage 3.7's approved population-mixing + random-draw
mechanism (150 natural traces + 19 generated B2-variants + 19 generated B3-variants, drawn by plain
random sampling, seed=777, zero hand-edited pools — `B2_B3_SAMPLING_ANALYSIS.md`). No pool was
modified, no fault-specific trace was manually inserted into any individual pool, by this phase or
any phase of this corrected campaign. All ranking functions and candidates compared in this
corrected campaign received the identical pool files and the identical exhaustive C(10,5) selection
budget — reconfirmed by direct inspection of `select_corrected_phase9.js`/
`select_new_candidate_formula.js`'s own code, which loads one pool file per pool index and runs
every formula against it.

## Fault inventory: preserved exactly
15 faults named in every report and CSV in this corrected campaign (`PER_FAULT_DETECTION_MATRIX.csv`).
**C2 remains unresolved and excluded**, reported as `NOT_APPLICABLE` in every record this phase
touches (both new replays, pool_0 and pool_2, and the baseline). Not modified, not silently dropped,
not treated as a miss.

## Independence re-confirmed, with the same caveat Stage 3.7 already disclosed
Stage 3.7's own validation (on a separate, larger 500-pool draw from the same population shape)
found independently-drawn pools are **not disjoint**: 42.9% of pool-pairs share at least one trace.
This applies identically to the 12 pools used throughout the overnight campaign and this corrected
campaign, since they come from the same population-and-draw mechanism. This phase did not compute
the exact overlap fraction specifically for these 12 pools (a quick, cheap follow-up, not done here
for time) — the qualitative caveat (apparent agreement between two ranking functions on these 12
pools could be partly inflated by shared traces, not fully independent evidence) applies and should
be carried into any significance claim drawn from this pool set, consistent with every report in
this corrected campaign reporting p-values as real-but-not-significant rather than confirmed.

## Trace reuse across pools: consequence for this phase's own new findings
Phase 4's mink3 comparison and Phase 6's new candidate formula were both evaluated on this same
12-pool set — their reported win/loss counts share this same non-disjointness caveat. Neither
result should be read as 12 fully independent data points.

## For future independent validation (Phase 9)
Per this phase's own instruction, any future confirmatory run must draw a **genuinely fresh**
population with an **independent seed**, not reuse these 12 pools or redraw repeatedly from the
same fixed population — this is the first, non-negotiable line item in
`INDEPENDENT_VALIDATION_PROTOCOL.md`.

## Not every pool needs every fault opportunity — reaffirmed
Consistent with Stage 3.7's and the overnight campaign's finding that B2 is absent from 3/12 pools
and B3 from 4/12, this phase did not attempt to force every pool to contain every rare-fault
opportunity, and no Ranking Function in this phase's new experiments was ever forced to select a
fault-triggering candidate — every selection in `select_corrected_phase9.js` and
`select_new_candidate_formula.js` is the real, unmodified argmax of the respective scoring formula.
