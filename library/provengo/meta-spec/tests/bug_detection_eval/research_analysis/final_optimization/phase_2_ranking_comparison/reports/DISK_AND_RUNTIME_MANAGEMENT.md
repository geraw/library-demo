# Disk and Runtime Management

## Disk volatility during this phase (candid account, not a single snapshot)

Disk free space on `C:` fluctuated significantly for reasons **outside this research workflow's
control** during setup, before any experiment in this phase ran:

| Point in time | Used | Free |
|---|---|---|
| Phase 1 baseline (prior phase) | 96% | ~23GB |
| Start of this phase's setup | 99% | 8.8GB |
| After investigation (~10 min later, no deletion occurred) | 92% | 39GB |
| Just before launching the replay batch | 92% | 40GB |
| During replay batch (this check) | 93% | 37GB |

The coordinator identified the two largest consumers (`ranking_pilot_3fault/raw_ensembles/` +
`pools/`, 25GB combined — an early, already-superseded pilot) and, with the user's explicit
approval, attempted to delete them. **Both the Bash `rm -rf` and the PowerShell `Remove-Item`
attempts were blocked by a permission classifier** ("Destructive or Unwanted Actions") before this
fork started. This phase did **not** retry that deletion (correctly instructed not to) and did
**not** delete any other historical directory. The ~30GB of headroom that did appear between the
two early readings above is unexplained by anything this research workflow did — most likely
something external (another process, a Windows cleanup, or a transient measurement artifact) — and
should not be assumed to persist.

## Monitoring discipline applied this phase

Disk free space was re-checked before launching the replay batch (40GB free) and once during it
(37GB free, this report). No new candidate pools were generated this phase (reused the 11 existing
Phase 4/5 pools entirely, per the brief's section 6 instruction and Phase 1's own protocol
recommendation) — the only new disk usage this phase produces is small JSON selection/replay
output (`data/selections/`, `data/replays/`), on the order of tens of KB per file, not GB. The
~5GB hard-stop threshold the coordinator set was never approached during this phase's actual
execution; the volatility above happened entirely before any of this phase's own work began.

## Runtime budget (staged plan A–E, per brief section 16)

Benchmarked: one real SUT replay of one 5-trace ensemble against the frozen 10-fault inventory =
**78–91 seconds** (two direct measurements this phase; Phase 1 had estimated 90–150s from prior
phases, consistent).

| Stage | What | Cost |
|---|---|---|
| A: scoring/selection | Exhaustive C(10,5)=252-combination search, all 8 functions, all 11 pools | ~seconds total (no replay) — completed |
| B: replay deduplication | Computed exact (pool, selected-ensemble) identity across all 8 functions × 11 pools = 88 (pool,function) pairs → only **38 distinct (pool,ensemble) pairs** actually need any replay at all; of those, **11 were already covered** by Phase 4/5's own existing `eval_A.json`/`eval_hy3_A.json` files (reused, not re-run) — completed |
| C: primary fault-detection comparison | Of the remaining 27 never-replayed (pool,ensemble) pairs, a **pre-registered subset of 14** (all 3 Phase-4 pools + 3 of 8 Phase-5 pools: pool_0, pool_3, pool_6 — chosen for pool diversity and cost, before seeing any outcome) was replayed this phase; the other 13 (across Phase-5 pools 1,2,4,5,7) are explicitly `NOT_EVALUATED` this phase, not silently dropped | ~14 × ~85s ≈ 20 minutes |
| D: feature-interaction (A/B/C) comparison | Not attempted this phase — out of budget; see `PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md`-equivalent next-phase recommendation below | deferred |
| E: statistics and recommendations | This phase's remaining reports | completed |

## Processes

Replay batch ran via `python src/run_replay_plan.py`, in the foreground of this fork's own shell
(no detached/background process left running unmanaged — it completes or is explicitly reported as
incomplete before this phase's final report). Output: `data/replays/run.log`. Recovery command if
interrupted: re-run `python src/run_replay_plan.py` from this directory — it skips any
`(pool,ensemble)` pair whose output file already exists, so it is safe to resume.
