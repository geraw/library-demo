# Independent Pool Generation

## Pool count, decided before generation

**10** fresh pools -- the brief's stated minimum. Decided and written into `frozen_config.json`
before `scripts/generate_pools.sh` was run, i.e. before any pool existed or any outcome could have
influenced the count.

## Generation

Command (identical to every prior phase): `provengo.bat --batch-mode sample --overwrite --size 10
--max-length 80 -o <path> .`, run from `/c/Users/layan/library-demo/library/provengo`, model
revision `b1bf56f`. No `--seed` flag exists in this CLI version; independence is achieved through
separate process invocations and verified post-hoc by trace hashing (below), not through an
explicit seed parameter.

All 10 pools generated in well under 2 minutes total (fast relative to some prior phases' sessions,
consistent with machine/load variance noted in Phase 5's own report -- not a methodology change).

## Independence verification

`src/verify_independence.py`: every trace in all 10 fresh pools and all 11 development pools (3
from Phase 4 of the ranking-framework track, 8 from Phase 5) was hashed with SHA-256 over
canonicalized JSON (first 16 hex chars, same convention as every prior phase).

- Development-pool hashes collected: **110** (11 pools x 10 traces)
- Fresh-pool traces: **100** (10 pools x 10 traces)
- Overlap between fresh and development pools: **0**
- Duplicates within the 10 fresh pools: **0**
- **VERIFIED_INDEPENDENT = True**

No trace was filtered, discarded, or regenerated based on activating any feature or detecting any
fault -- each pool was generated once with `--overwrite`, before any selection/replay step ran.

## Disk footprint

10 pools x ~355-369MB each (provengo's own trace serialization overhead, the same known issue
flagged in every prior phase) = ~3.6GB. Disk was at 34GB free / 93% used immediately after
generation -- comfortably above this phase's 5GB stop threshold throughout.
