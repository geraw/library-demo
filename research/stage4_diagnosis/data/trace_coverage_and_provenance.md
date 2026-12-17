# Stage 4.1 — Provenance verification and per-pool trace coverage (TIER2 only)

Read-only. TIER1 (non-production stage1_6_13/stage2_9/stage3_0 pools) is untouched here and
stays separate per instruction — this file is about the 12 real production pools only.

## 1. Provenance of the 53 TIER2 entries

**Producing scripts found** (from `source` fields in `all_cache_entries_raw.json`): all 53 trace
back to `overnight_research_campaign/scripts/eval_ctd_only.py` and
`eval_phase9_retest.py`, both of which call `evaluate_with_cache()` in
`stage1_4_1_operational_readiness/scripts/cached_evaluate_v4.py`.

**`cached_evaluate_v4.py` (lines 29-35) is decisive:**
```python
from replay_protocol import EVALUATOR_VERSION, valid_diagnostics, valid_result
...
FAULT_INVENTORY_VERSION = EVALUATOR_VERSION
...
EVALUATOR_SCRIPT = str(FULL15_SCRIPTS / "evaluate_selected_ensemble_v4.py")
```
It tags every result with **whatever `EVALUATOR_VERSION` equals at the time the script runs** —
not a hardcoded or mistaken string — and it always invokes the same
`evaluate_selected_ensemble_v4.py` (the `summarize_counts()`-based v4 evaluator), as a subprocess,
never the older v1/v3 evaluator.

**Direct inspection of a real source file** (`overnight_research_campaign/data/ctd_only_eval/pool_0.json`)
confirms: top-level keys are exactly `label, indices, status_by_fault, detected,
applicable_evaluated, notes, elapsed_s, fault_inventory_version, approach, rank_score,
num_exact_ties` — **no** `fault_evidence`, `evidence_schema_version`, or `replay_diagnostics` key
exists in the file at all (not null-and-dropped by the cache loader — genuinely absent from the
source). This exact field set matches `evaluate_ensemble_full_v4()`'s return dict plus its own
`main()`'s added `approach`/`rank_score`/`num_exact_ties` lines — **minus** the three fields
(`fault_evidence`, `evidence_schema_version`, `replay_diagnostics`) that the *current* live copy of
that function also returns.

**Conclusion (moderate-high confidence, not certain):** these 53 entries were produced by an
**earlier revision of the same `evaluate_selected_ensemble_v4.py` / `replay_protocol.py` pair**,
before `fault_evidence`/`replay_diagnostics`/`evidence_schema_version` were added and before
`EVALUATOR_VERSION` was bumped from `"v4_14fault_plus_b3"` to `"...{+}_evidence_2"`. The rollup
function itself (`summarize_counts()`) is intrinsic to `evaluate_ensemble_full_v4()` and has no
dependency on those added fields — so **the `summarize_counts()` priority semantics most likely
did govern these 53 entries too**, not the older, divergent v1/v3 `_ensemble_status_from_adapter_result`.
Caveat: this whole `bug_detection_eval` tree is **untracked in git** (`git log` on
`replay_protocol.py` returns nothing — no commit history exists to directly confirm the historical
code), so this is inference from field-shape and code-path evidence, not a certainty from git
blame. Treat the NOT_APPLICABLE-rollup inference below as **probable, not proven**.

## 2. A real content mismatch found, orthogonal to the above — must be flagged

`eval_ctd_only.py` line 32 reads pools from `overnight_research_campaign/data/pools/pool_{p}.json`
— **not** from `ranking_framework_v4/data/pools_v4/pool_{p}.json`. Directly hashed both copies of
"pool_0" (`sha256(json.dumps(trace, sort_keys=True))` per trace, 10 traces each): **zero hash
overlap between the two pool_0 files.** They are not the same content, despite sharing a filename
convention and poolSize=10. **The earlier Stage 4 repo-map's claim that `pools_v4` and
`overnight_research_campaign/data/pools` hold "the same physical file" is corrected here: it does
not hold for pool_0 as directly verified, and should not be assumed for pool_1/pool_2 either**
(the only other pools `pools_v4` actually has on disk — it has no `pool_3.json` through
`pool_11.json` at all, so the claim was unverifiable for 9 of 12 pools regardless). Since the 53
TIER2 **evaluations themselves ran against `overnight_research_campaign/data/pools/`**, that is
the authoritative trace content for everything below — `pools_v4`'s copies are irrelevant to the
TIER2 evidence and were not used further here.

## 3. Trace identities (sha256 content hash per trace, all 12 pools, 10 traces each)

Computed directly from `overnight_research_campaign/data/pools/pool_{0..11}.json` (full parse,
`sha256(json.dumps(trace, sort_keys=True))` per trace — same method as the codebase's own
`trace_identity()`). Full hash list: `research/stage4_diagnosis/data/pool_trace_hashes.json`
(144 KB). All 12 files parsed successfully; all have exactly 10 traces.

## 4. Per-pool touched-slot coverage (reusing `ceiling_analysis.md`'s numbers, cross-checked)

No recomputation needed — `ceiling_analysis.md`'s "distinct trace slots touched" lines were
reused as instructed. Cross-checked against the raw cache entries: consistent.

| Pool | Touched slots (of 10) | Untested slots | Ensembles tested |
|---|---|---|---|
| pool_0 | 9: {0,1,2,3,4,6,7,8,9} | {5} | 5/252 |
| pool_1 | 7: {0,1,2,3,4,8,9} | {5,6,7} | 3/252 |
| pool_2 | 8: {0,1,2,3,4,7,8,9} | {5,6} | 4/252 |
| pool_3 | 8: {0,1,2,3,4,5,6,9} | {7,8} | 4/252 |
| pool_4 | 8: {0,1,2,3,4,7,8,9} | {5,6} | 4/252 |
| pool_5 | 9: {0,1,2,3,4,5,6,7,8} | {9} | 7/252 |
| pool_6 | 8: {0,1,2,3,4,6,8,9} | {5,7} | 5/252 |
| pool_7 | 9: {0,1,2,3,4,5,6,7,8} | {9} | 5/252 |
| pool_8 | 8: {0,1,2,3,4,5,7,8} | {6,9} | 4/252 |
| pool_9 | 7: {0,1,2,3,4,6,7} | {5,8,9} | 5/252 |
| pool_10 | 6: {0,1,2,3,4,7} | {5,6,8,9} | 2/252 |
| pool_11 | 7: {0,1,2,3,4,6,7} | {5,8,9} | 4/252 |

**Maximum touched-slot coverage across any pool: 9/10 (pool_0, pool_5, pool_7). No pool reaches
10/10.** This directly confirms the expectation stated in the task: a true, full, defensible upper
bound cannot be computed for any pool, for any fault, because at least one trace in every single
pool has never been evaluated by any tested ensemble.

## 5. NOT_APPLICABLE-rollup inference (applied only given §1's moderate-high-confidence provenance)

Per `summarize_counts()`: an ensemble-level `NOT_APPLICABLE` verdict can only occur if every one
of its 5 constituent traces was individually `NOT_APPLICABLE` for that fault (the `else` branch
fires only when `counts` contains no `DETECTED`/`ORACLE_ERROR`/`REPLAY_ERROR`/`NOT_EVALUATED`/
`NOT_DETECTED` key, and `counts` must sum to 5). Given §1's finding, this is applied below with an
explicit **"probable, not proven"** flag — if the historical rollup differed from today's
`summarize_counts()` after all, every claim in this section would need withdrawing.

For each pool, faults where **every tested ensemble was NOT_APPLICABLE** (from `ceiling_analysis.md`),
promoted here to a per-trace claim over the **touched slots only**:

| Pool | Faults where touched slots are confirmed individually NOT_APPLICABLE (probable) | Touched slots this covers |
|---|---|---|
| pool_0 | B4, B5, B6, C1, F2 | {0,1,2,3,4,6,7,8,9} (9 traces) — slot 5 unknown |
| pool_1 | B3, B4, B5, B6, C1, F3 | {0,1,2,3,4,8,9} (7 traces) — slots 5,6,7 unknown |
| pool_2 | B4, B5, B6, C1, F2 | {0,1,2,3,4,7,8,9} (8 traces) — slots 5,6 unknown |
| pool_3 | B3, B4, B5, B6, C1 | {0,1,2,3,4,5,6,9} (8 traces) — slots 7,8 unknown |
| pool_4 | B2, B4, B5, B6, C1 | {0,1,2,3,4,7,8,9} (8 traces) — slots 5,6 unknown |
| pool_5 | B3, B4, B5, B6, C1, F2, F3 | {0,1,2,3,4,5,6,7,8} (9 traces) — slot 9 unknown |
| pool_6 | B2, B3, B4, B5, B6, C1 | {0,1,2,3,4,6,8,9} (8 traces) — slots 5,7 unknown |
| pool_7 | B3, B4, B5, B6, C1, F3 | {0,1,2,3,4,5,6,7,8} (9 traces) — slot 9 unknown |
| pool_8 | B4, B5, B6, C1, F2, F3 | {0,1,2,3,4,5,7,8} (8 traces) — slots 6,9 unknown |
| pool_9 | B4, B5, B6, C1, F3 | {0,1,2,3,4,6,7} (7 traces) — slots 5,8,9 unknown |
| pool_10 | B4, B5, B6, C1, F3 | {0,1,2,3,4,7} (6 traces) — slots 5,6,8,9 unknown |
| pool_11 | B2, B3, B4, B5, B6, C1, F3 | {0,1,2,3,4,6,7} (7 traces) — slots 5,8,9 unknown |

**This is NOT an upper bound.** It is a confirmed exact per-trace fact for the touched slots only
— the untouched slot(s) in every pool remain completely unknown and could, in principle, be
`DETECTED` for any of these faults. Cross-pool, **B4, B5, B6, and C1 are NOT_APPLICABLE on every
single touched slot in all 12 pools with no exception** — the strongest, most consistent signal in
this whole dataset, though still bounded by incomplete coverage.

## 6. Corrected per-pool summary (fields exactly as requested)

For brevity, the "distinct traces evaluated completely" / "incomplete evidence" distinction: no
trace in any pool has *complete* per-fault evidence (no per-trace identity schema was ever
populated for TIER2 — see the earlier `matrix_coverage_summary.json`); the touched/untouched split
above is the only valid substitute. Faults confirmed `DETECTED` at least once per pool and the
genuinely mixed/unexplained faults are unchanged from `ceiling_analysis.md` §3 of the Stage 4
report and are not repeated here.

**No pool currently supports a true, full, defensible upper bound for any fault.** Every pool has
at least one untested trace slot (minimum 1, for pool_0/pool_5/pool_7; maximum 4, for pool_10).
The §5 NOT_APPLICABLE inference is the strongest claim obtainable from existing evidence, and it
is explicitly partial (touched slots only) and explicitly provenance-caveated (§1).
