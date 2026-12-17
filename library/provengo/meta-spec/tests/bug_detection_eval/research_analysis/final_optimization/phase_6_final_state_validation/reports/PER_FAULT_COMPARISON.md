# Per-Fault Comparison (A vs. Challenger, Independent Validation, n=15)

Full six-status vocabulary preserved; no status recoded. Source: `data/independent_validation_raw.json`.

| Fault | A status counts | Challenger status counts | Moved? |
|---|---|---|---|
| B1 | NOT_DETECTED x15 | NOT_DETECTED x15 | no |
| B2 | NOT_DETECTED x5, NOT_APPLICABLE x8, REPLAY_ERROR x2 | identical | no |
| C1 | NOT_APPLICABLE x15 | identical | no (excluded from primary metric, as always) |
| **C3** | DETECTED x10, NOT_DETECTED x5 | **DETECTED x11**, NOT_DETECTED x4 | **+1 detection** (challenger) |
| F1 | DETECTED x12, NOT_DETECTED x3 | identical | no |
| F2 | DETECTED x3, NOT_DETECTED x8, NOT_APPLICABLE x2, REPLAY_ERROR x2 | identical | no |
| F3 | DETECTED x1, NOT_DETECTED x3, NOT_APPLICABLE x9, REPLAY_ERROR x2 | DETECTED x1, NOT_DETECTED x2, **NOT_APPLICABLE x10**, REPLAY_ERROR x2 | 1 pool's NOT_DETECTED became NOT_APPLICABLE (not a detection change) |
| **F4** | DETECTED x4, NOT_DETECTED x5, NOT_APPLICABLE x2, **REPLAY_ERROR x4** | **DETECTED x5**, NOT_DETECTED x6, NOT_APPLICABLE x2, **REPLAY_ERROR x2** | **+1 detection net** (challenger); 2 fewer REPLAY_ERROR too |
| F5 | DETECTED x13, NOT_DETECTED x2 | identical | no |
| **F6** | DETECTED x12, NOT_DETECTED x3 | **DETECTED x11**, NOT_DETECTED x4 | **−1 detection** (challenger) |

## Reading the three faults that actually moved

- **C3** (+1 for challenger): one pool where A's selection missed C3 and the challenger's
  selection caught it.
- **F4** (net +1 for challenger, and notably **2 fewer REPLAY_ERROR**): the challenger's
  selections happened to avoid 2 of the `UnmappedIdError`-prone ensembles that A's selection hit
  on this independent pool set -- coincidental (the challenger was not selected or tuned to avoid
  this; see `FROZEN_INDEPENDENT_VALIDATION_PROTOCOL.md`), not a designed property.
- **F6** (−1 for challenger): the only fault where the challenger's independent-pool performance
  is strictly worse than A's.

No fault shows a REPLAY_ERROR or NOT_APPLICABLE count that differs enough to suggest a systematic
pipeline issue specific to one configuration -- the small movements above are consistent with
ordinary pool-to-pool sampling variation in which 5 traces get selected, not with either
configuration being structurally worse at triggering a particular fault class.

## Combined with development-pool evidence

On the 11 development pools (`DEVELOPMENT_FAULT_DETECTION_RESULTS.md`), A and the challenger were
byte-identical on every pool for every fault (0W/11T/0L). The 3 faults that move at all appear
only on independent data -- consistent with development pools not fully capturing the selection
boundary cases that occasionally arise on fresh data, which is exactly why the brief requires
independent validation rather than treating development-pool ties as sufficient.
