# Post-Fix Rerun Results

Labeled **post-fix** - run after the CTD_UNIVERSE fix (and the additional fixes it led to, see
`../advisor_ranking_comparison/CLI_RANK_ROOT_CAUSE.md` for the original bug and this directory's
own findings for what else was fixed this round). Does not overwrite or replace
`../advisor_ranking_comparison/`'s pre-fix results, which remain as historical evidence of the bug.

## Scope reduction - why this is 1 pool, not 3

**The user's machine hit critical disk pressure during this task** (free space dropped to as low
as ~87MB on a 476GB volume at one point, unrelated to the fix itself - each `provengo ensemble`
export is ~50MB regardless of pool size, due to a serialized-callback field it embeds per event,
and several were generated/cleaned up during debugging). Running the originally-planned 3-pool x
8-function design would repeat that exposure three times. Per the task's own instruction
("Execute the rerun if resources permit, with a bounded runtime and disk budget" /
"if validation fails, do not run the full experiment"), this was scaled down to **1 pool, same 8
functions, same optimizer settings**, with the raw ~50MB export deleted immediately after each
function's result was extracted - never more than one in flight at a time. The original 3-pool
design (exact commands below) is left for the user to run once disk space is confirmed available.

## Result: validation passes for real, on every function

| Function | CLI printed rank | Independently recomputed | Match |
|---|---:|---:|---|
| ws1BalancedRankingFunction | 44.028 | 44.028 | exact |
| mink2RankingFunction | 39.028 | 39.028 | exact |
| mink3RankingFunction | 37.361 | 37.361 | exact |
| mink5RankingFunction | 36.028 | 36.028 | exact |
| iw2ProfileBRankingFunction | 34.417 | 34.417 | exact |
| hy2ProfileBLinearRankingFunction | 29.622 | 29.622 | exact |
| hy3ProfileALogRankingFunction | 35.786 | 35.786 | exact |
| combinedCoverageFunctionV3 (production) | 44.028 | 44.028 | exact |

All 8 of 8 - the printed CLI rank and the score independently recomputed from the real exported
`ensemble.json` (via `extract_selected.js`, Node `vm`, the real unmodified `ensemble-code.js`)
agree exactly (diff 0.000) for every function, including the production default. This did NOT
happen before the fixes (see `CLI_RANK_ROOT_CAUSE.md` and this round's findings) - it is a direct,
measured confirmation that the corrected runtime now optimizes the intended State + CTD
objective, not a degenerate proxy.

State/CTD coverage was identical across all 8 functions for this one pool (20.00% state, 68.06%
CTD) - consistent with this being a single 10-trace pool where the genetic search (30
generations) likely converged to the same or a near-identical best 5-subset regardless of which
function drove it; this is expected at n=1 and is not itself evidence about whether the
functions behave differently in general (the pre-fix 24-run study already showed they do, using
the - now confirmed correct - offline recomputation method throughout).

## Reproducibility - the full 3-pool design, to run once disk space allows

```
cd library/provengo
for i in 1 2 3; do
  curl -s -X POST http://127.0.0.1:23242/reset
  provengo sample --overwrite --size=10 --max-length=20 .
  cp products/run-source/samples.json <save-location>/pool${i}_raw.json
  node meta-spec/tests/advisor_ranking_comparison/extract_pool.js <save-location>/pool${i}_raw.json <save-location>/pool${i}_extract.json
  for fn in ws1BalancedRankingFunction mink2RankingFunction mink3RankingFunction mink5RankingFunction \
            iw2ProfileBRankingFunction hy2ProfileBLinearRankingFunction hy3ProfileALogRankingFunction combinedCoverageFunctionV3; do
    provengo ensemble --algorithm=genetic --ranking-function=$fn --size=5 --num-of-generations=30 -o <tmp>.json .
    node meta-spec/tests/advisor_ranking_comparison/extract_selected.js <tmp>.json <save-location>/pool${i}_extract.json <save-location>/pool${i}_${fn}.json
    rm <tmp>.json   # ~50MB per run - delete immediately, do not accumulate
  done
done
```
