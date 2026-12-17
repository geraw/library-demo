# Fault-Detection Experiment Audit — Reconstructed from Raw Data

## 1. The two experiments, reconstructed and distinguished

See `CURRENT_RESEARCH_STATE.md` §3 for the full disambiguation. Summary:

| | Experiment 1: `ranking_pilot_3fault` | Experiment 2: `real_fault_detection_sprint` |
|---|---|---|
| Independent pools | **12** (3 per track×size cell, 2 tracks × 2 sizes) | **1** |
| Traces per pool | 10 (Track 1) / 15 raw → 10 selected (Track 2) | 10 |
| Candidates/ensembles | 132 (11 per pool: 8 ranking-selected + 3 random) | 22 (8 fns × 2 sizes + 3 seeds × 2 sizes, all from the *same* 10-trace pool) |
| Ensemble sizes | 3 and 5 | 3 and 5 |
| Faults evaluated | B1, F1, F6 (generic-applicable only) | B1, F1, F6 (same 3) |
| Candidate generation | `provengo sample` (Track 1, natural) + structural selection script (Track 2, "fault-relevant") | `provengo sample` only |
| Replay/oracle | `fault_oracles.py` via `sut_launcher.py`, paired healthy/faulty | same infrastructure |
| Can support ranking-function comparison? | **Yes, with real statistical caveats** (n=33/cell, 3 pools, exploratory) — the strongest existing fault-detection evidence this program has | **Weakly** — 1 pool, so any function-vs-function difference is confounded with that single pool's idiosyncrasies; useful as a single data point, not as independent confirmation of anything |

**Experiment 1 is better-powered and should be treated as the primary existing fault-detection
evidence; Experiment 2 is a single additional (non-independent-pool) data point.** This is a
correction of implicit framing in the immediately-prior sprint session, which presented its
single-pool result (`combinedCoverageFunctionV3` tying random) as a headline finding without this
context. The 132-candidate pilot, run earlier in this same research program, already found
ranking-selected candidates beating random in all 4 of its cells — the sprint's n=1-pool result is
not inconsistent with that (both findings can be true; one pool can go against the general trend),
but should not be weighted as equal evidence.

## 2. Reconstructing experimental protocol (Experiment 1, the stronger one)

From `RANKING_PILOT_3FAULT_REPORT.md` §§1-2, 10 and its "Reproduction" section (verified against
the actual commands, not just the prose):

1. **Candidate = one trace.** Generated via `provengo sample --overwrite --size 10 --max-length 80
   -o pools/<...>.json .` (Track 1) or `--size 15` raw then reduced to 10 via
   `select_structural_pool.py` (Track 2).
2. **Ensemble = N traces selected from one pool** via `provengo ensemble -s <pool>.json -o
   <out>.json --ranking-function=<fn> --size=<N> .` for each of the 8 functions, or
   `random_candidates.py <pool> <N> <seed>` for the 3 random baselines.
3. **All 8 ranking functions and the 3 random baselines received the literal same pool file** for
   a given (track, size, pool-index) cell — confirmed by the single `pools/<...>.json` input path
   shared across all `provengo ensemble --ranking-function=...` invocations in the reproduction
   script. **CONFIRMED equal experimental conditions within a cell.**
4. **Replay**: `scripts/run_batch.sh` drives each selected ensemble's traces through
   `fault_oracles.py`'s `check_B1`/`check_F1`/`check_F6` via `sut_launcher.py`, against both the
   healthy reference and the relevant faulty SUT, for every (trace, fault) pair.
5. **Aggregation**: `build_manifest.py` + `aggregate_3fault.py`, producing the per-cell tables
   quoted in `FAULT_DETECTION_EXPERIMENT_AUDIT` tables above and in `RANKING_FUNCTION_AUDIT.md`.

## 3. REPLAY_INCOMPLETE handling — verified correct

185 of ~1,716 (trace, fault) pairs were marked `REPLAY_INCOMPLETE`
(`RANKING_PILOT_3FAULT_REPORT.md:40-48`), root-caused to a **deterministic trace-content property**
(an `UnmappedIdError` from a trace referencing an entity id that an earlier, business-rule-rejected
create never actually produced) — reproduced identically in both the healthy and faulty arm of the
same trace, confirming it is not a flaky infrastructure issue. **The report states explicitly that
none of these 185 were counted as a detection or a miss.** This is exactly the discipline this
brief's integrity rules require (never conflate `NOT_EVALUATED`/`REPLAY_INCOMPLETE` with a miss).
**CONFIRMED correct** by re-reading the report's own disclosure, not merely trusting its summary
line.

## 4. What this audit did NOT re-run

Per this brief's own restriction ("Do not run experiments or initiate long-running processes"),
raw per-(trace,fault) result files under `ranking_pilot_3fault/raw_results/` and
`real_fault_detection_sprint/results/` were **read, not regenerated**. The per-cell counts in
`RANKING_FUNCTION_AUDIT.md` §4 and this file's tables are taken from the reports' own stated
numbers, cross-checked against the reconciled file counts those reports themselves describe
(132 ensemble/score/result files; 22 `ens_*.json` files), not against re-executing a single replay.
This is the correct and necessary limit for a read-only audit; the "repeated-run" experiment
proposed in `NEXT_EXPERIMENT_PROTOCOL.md` is the appropriate place to generate genuinely new
confirmatory data.

## 5. Track comparison (Natural vs. Fault-Relevant) — re-confirmed as inconclusive

`RANKING_PILOT_3FAULT_REPORT.md` §6 reports Track 2 (structurally-selected, "fault-relevant")
underperforming Track 1 (natural) at size 3 (0.818 vs. 1.515 mean detected) but slightly
outperforming at size 5 (1.758 vs. 1.636), and explains this as expected: Track 2's structural
selection metrics were motivated by the 9 body/state faults this pilot does not evaluate, not by
F1/F6's actual preconditions. **CONFIRMED as reported; the report's own "mixed, inconclusive"
framing is accurate and is not overridden by anything found in this audit.**
