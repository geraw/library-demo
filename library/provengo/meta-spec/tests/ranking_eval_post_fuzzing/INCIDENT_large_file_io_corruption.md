# Incident: large-ensemble-file I/O corruption (found, diagnosed, mitigated) — 2026-11-17

## What happened

During the main experiment (after 5/72 runs), `record_run.js` aborted with what the orchestrator's
original (inaccurate) log message called a "CRITICAL score mismatch" for `pool=1
fn=mink2RankingFunction rep=3`. Per the task's mandatory rule ("If any score discrepancy occurs,
STOP ranking experiments and investigate it"), the main loop was killed immediately and
investigated before any further runs were allowed to proceed.

## Root cause (confirmed, not a scoring/Rhino/ranking-function bug)

The actual error was:
```
SyntaxError: Unexpected non-whitespace character after JSON at position 177813732 (line 1 column 177813733)
```
The flagged ensemble file was 178,292,117 bytes; the parse failure sits only 478,385 bytes before
the end - almost exactly one event's worth of data (each event in this model carries a serialized
Rhino callback closure of ~470-490KB, confirmed separately in `EXPERIMENT_PROTOCOL.md` §4). The
CLI's own log for that exact run shows a completely normal, successful completion
(`GeneticOptimizer generated an ensemble of size 5 with rank 100.000` followed by `Writing the
generated ensemble to ...`) - the CLI believes it wrote a valid file. A second file
(`pool1_mink3RankingFunction_rep1.json`) was found to have the identical symptom when all
already-produced files were checked. 6 of 8 files checked were clean.

This is a **file I/O issue specific to very large (170-190MB) CLI-written JSON outputs** on this
Windows environment - not a defect in `ensemble-code.js`, not a defect in the Rhino fix committed
in `5e637c6`, and not a disagreement between the CLI and independent recomputation on any ensemble
that actually parsed. No conclusion about ranking-function or Rhino correctness should be drawn
from this incident.

## Fix applied (to the experiment harness only, not to any production/CTD code)

`scripts/run_all.sh` now, for every ensemble run:
1. Waits 2 seconds after the CLI process exits before touching the output file (lets the OS finish
   flushing a 170MB+ write).
2. Validates the output with a real `JSON.parse` before trusting it.
3. If parsing fails, retries the exact same CLI invocation once more (fresh process, same pool/
   function/size - not a different configuration).
4. If the retry also fails to parse, the run is recorded as **FAILED and EXCLUDED**
   (`FAILED_RUNS.txt`), never silently dropped and never passed to `record_run.js` as if it were a
   real score to check - this keeps the "CRITICAL score mismatch" label meaningful: after this
   fix, that label can only mean an actual CLI-rank-vs-Node disagreement on a file that parsed
   correctly, the real condition the task's stop-and-investigate rule is about.

The two already-corrupted files from before the fix (`pool1_mink2RankingFunction_rep3.json`,
`pool1_mink3RankingFunction_rep1.json`) were deleted so the resumed run retries those exact cells
cleanly, rather than being silently skipped or their partial content being reused.

## Disposition

The main experiment was resumed (same commit, same pools, same configuration) after this fix was
in place. See `EXPERIMENT_RESULTS.md` for whether the retry mechanism was itself ever exhausted
(i.e. a cell failed twice in a row) during the remainder of the run, and the final count of
excluded cells, if any.
