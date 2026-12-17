# Stage 4 Diagnosis — Repo Map

Read-only map. Nothing in this document was inferred beyond what the cited files show. Where
the code/docs do not state something, this says "unknown" rather than guessing.

Base path for all relative paths below (unless stated otherwise):
`library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/`

---

## 1. Trace pools

Pools are plain JSON arrays of traces; each trace is itself a JSON array of event dicts. Each
event has a `data` object; the ones that matter for replay have `data.lib == "REST"` (the filter
used throughout the evaluator code, e.g. `evaluate_selected_ensemble_v4.py`'s
`(e.get("data") or {}).get("lib") == "REST"`). Non-REST-relevant `data.callback` fields contain a
base64 Java-serialized Rhino (`org.mozilla.javascript.InterpretedFunction`) blob — this is
Provengo's own trace-serialization overhead, not something any script in this repo generates.

Three separate generations of pools exist, not one shared set:

- **`ranking_framework_v4/data/pools_v4/pool_0.json` … `pool_11.json`** (12 pools, ~290–365 MB
  each). Confirmed `poolSize: 10` traces/pool from the small sidecar file
  `pool_0_extraction.json` (`"poolPath": "data/pools_v4/pool_0.json", "poolSize": 10, ...`). This
  is the same physical file four later campaigns read from via the equivalent path
  `overnight_research_campaign/data/pools/pool_N.json` (12 pools there too, confirmed by directory
  listing: `pool_0.json … pool_11.json`, 180–355 MB each). `replay_cache.py`'s own comment states
  this identity was "confirmed by direct grep of every one of their loading scripts."
- **`ranking_framework_v5/data/pools_v5/pool_0.json` … `pool_7.json`** (8 pools, 10 traces each —
  stated explicitly in `ranking_framework_v5/reports/INDEPENDENT_POOL_GENERATION.md`: "8 fresh,
  independent 10-trace pools"). These are **freshly generated, independent of v4's pools** — the
  same report verifies by SHA-256 that all 80 v5 traces are "mutually distinct — zero duplicates,
  zero overlap" with any other pool, including the separate development pool
  `real_fault_detection_sprint/data/fresh_pool.json` (size 5, used only for formula validation).
- Older/superseded pool locations also exist and were not reused by anything current:
  `ranking_pilot/pools/`, `ranking_pilot_3fault/pools/`, `state_feature_conservative_validation/pools/`.
  Their internal format was not compared against the v4/v5 format in this pass; flagged as
  "unknown whether format-compatible" in Open Questions.

Each pool's companion `pool_N_extraction.json` records per-trace CTD state-feature hits
(`stateHits`, `ctdUnitsHit`) used for ranking-function state terms — not fault-detection evidence.

---

## 2. Per-trace replay/evaluation result storage

Canonical class: `final_optimization/stage1_4_cache_infrastructure/scripts/replay_cache.py`
(`ReplayCache`). Contract: `.../stage1_4_cache_infrastructure/scripts/replay_protocol.py`.

**Precise answer to "per trace × per mutant, or only per Ensemble?": both, asymmetrically.**

- The **cache key and the stored verdict** are per-**Ensemble** (`pool_id` + sorted trace
  `indices`) × per-**fault**:
  `canonical_key = f"{pool_id}|{json.dumps(sorted(indices))}|{fault_inventory_version}"`.
  A cache entry's `status_by_fault` holds one of the six statuses per fault for the whole
  ensemble, and `fault_evidence[fault]` holds only an **aggregate count** of how many traces in
  the ensemble landed in each status (`trace_status_counts`), not which trace. `valid_result()`
  in `replay_protocol.py` enforces that these counts sum to `len(indices)`.
- **Exception — F1 and C3 only**: a second, stricter record type (`replay_diagnostics`,
  `evidence_schema_version = "f1_c3_replay_diagnostics_v1"`, checked by `valid_diagnostics()`)
  additionally persists one row **per trace** with `trace_hash` (via `trace_identity()`),
  `pool_slot`, `ensemble_position`, and the full `healthy`/`mutant` replay-observation detail.
  `valid_diagnostics()` literally asserts `set(faults) != {"F1", "C3"}` is rejected — no other
  fault gets this per-trace-identity record in the current schema.
- For the other 12 faults (B1–B6 minus none, F2–F6, C1), `evaluate_ensemble_full_v4()` **does**
  compute a per-trace classification internally (the `rows` dict built at
  `full_15_fault_reassessment/scripts/evaluate_selected_ensemble_v4.py` lines ~192–208) but only
  the aggregate `Counter` survives into the persisted result — which specific trace produced which
  status for, e.g., B4 or F2 is not recoverable from the stored cache record.

`ReplayCache` itself is a read-only index over two untouched inputs plus one writable overlay:
1. Legacy `phase_6_final_state_validation/data/master_replay_cache.json` (92 entries, 10-fault
   schema, no version tag) — tagged internally as `fault_inventory_version =
   "phase6_legacy_10fault_untagged"`, `compatible_with_current_pipeline: False`. 14/92 of its
   entries are structurally broken (`status_by_fault` is JSON `null`) and are routed to `.invalid`,
   never silently merged.
2. Globbed result files from 4 later campaigns (`overnight_research_campaign/data`,
   `corrected_ranking_state_optimization/data`, `final_state_feature_selection/data`,
   `stage1_state_feature_correctness/data`) — first-writer-wins per canonical key, matching
   `build_master_cache.py`'s own convention.
3. A writable overlay index at `stage1_4_cache_infrastructure/data/unified_cache_index.json`, plus
   a separate strict `preflight_records/` store keyed by `sha256(key|pool_content_hash)` used by
   `get()`/`put()`.

`ranking_framework_v5`'s own result files (`pools_v5/pool_N_eval_{A,B,C}.json`) are **not**
indexed by `ReplayCache` at all — see §3 and §6.

---

## 3. Ensemble-level detection decision

The canonical rollup, `summarize_counts()`,
`final_optimization/stage1_4_cache_infrastructure/scripts/replay_protocol.py` lines 18–39:

```python
def summarize_counts(counts):
    """A positive remains proven; a negative requires all applicable evidence."""
    if counts.get("DETECTED"):
        status = "DETECTED"
    elif counts.get("ORACLE_ERROR"):
        status = "ORACLE_ERROR"
    elif counts.get("REPLAY_ERROR"):
        status = "REPLAY_ERROR"
    elif counts.get("NOT_EVALUATED"):
        status = "NOT_EVALUATED"
    elif counts.get("NOT_DETECTED"):
        status = "NOT_DETECTED"
    else:
        status = "NOT_APPLICABLE"
    ...
```

Logic: detection is a true **union (OR)** — if any trace in the ensemble is `DETECTED`, the
ensemble is `DETECTED`, full stop. A negative verdict is **not** a simple "no trace detected it":
it additionally requires that nothing in the ensemble is unresolved. Priority order after
`DETECTED` is `ORACLE_ERROR` > `REPLAY_ERROR` > `NOT_EVALUATED` > `NOT_DETECTED` > `NOT_APPLICABLE`
— any unresolved evidence anywhere blocks a clean `NOT_DETECTED`/`NOT_APPLICABLE` verdict. This is
called from `evaluate_ensemble_full_v4()` in `evaluate_selected_ensemble_v4.py` (line 209:
`out_status[fault], evidence[fault] = summarize_counts(dict(counts))`), where `counts` is a
`Counter` built from one classification per trace per fault.

**This is not the only ensemble-rollup implementation in the repo (answer to point D):**

- `ranking_framework_v4/src/evaluate_selected_ensemble.py` (the earliest/v1 evaluator) has its own
  `_ensemble_status_from_adapter_result()` (lines 85–103), used for body/state faults in that
  file's `evaluate_ensemble_full()`. Its priority order differs: it checks `"NOT_DETECTED" in
  classifications` **before** checking for incomplete/error evidence, so a mix of
  `NOT_DETECTED` + `REPLAY_INCOMPLETE` classifications resolves to `NOT_DETECTED` there, whereas
  `summarize_counts()` would resolve the same mix to `REPLAY_ERROR`. This is a genuine semantic
  divergence between the two functions, not just a refactor.
- `full_15_fault_reassessment/scripts/evaluate_selected_ensemble_v3.py` (Stage 3.5) still imports
  and uses `_ensemble_status_from_adapter_result` (not `summarize_counts`) for its state-fault
  rollup — its own docstring (lines ~28–34) explicitly warns that "an earlier draft of this file
  reimplemented its own rollup inline and had a real bug (silently downgraded a genuine
  REPLAY_ERROR to NOT_APPLICABLE…)," caught by regression comparison against v2's saved results.
  So the rollup logic has already had at least one confirmed bug in an intermediate version.
- `full_15_fault_reassessment/scripts/evaluate_selected_ensemble_v4.py` (Stage 3.6, the newest of
  the three) switches over to `summarize_counts()` from `replay_protocol.py` uniformly for every
  fault group (status/body/state/B4–B6) — it does not call `_ensemble_status_from_adapter_result`
  at all. v4 is internally consistent on one rollup function; v1 and v3 are not fully consistent
  with each other or with v4.
- `ranking_framework_v5/src/aggregate_results.py` does **not** reimplement any rollup logic — it
  is pure aggregation/statistics over already-computed `pool_N_eval_{A,B,C}.json` files (reads
  `ev["detected"]`, `ev["status_by_fault"]` etc. as given). But those `eval_*.json` files
  themselves carry no `fault_inventory_version` tag and only 10 fault keys (`B1, F1, F6, F2, F5,
  F3, F4, C1, C3, B2` — confirmed from a live file,
  `pools_v5/pool_0_eval_A.json`), matching the "FROZEN 10-fault list" stated in
  `ranking_framework_v5/reports/FROZEN_EXPERIMENTAL_PROTOCOL.md`. Which evaluator script actually
  produced these `pool_N_eval_X.json` files was not located in this pass — **unknown**. It predates
  or deliberately excludes the 14-fault/B3 schema (`EVALUATOR_VERSION =
  "v4_14fault_plus_b3_evidence_2"`), and is not indexed by `ReplayCache` (its directory is not in
  `LATER_CAMPAIGN_DIRS`, and its files are untagged, which `replay_cache.py`'s loader would in any
  case classify as `.invalid`/untrusted rather than merge in).

---

## 4. Oracle locations per fault

| Fault | File | Finder / Detector | What it inspects (one line) |
|---|---|---|---|
| B1 | `ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py` | generic `replay_full()` + `FAULTS["B1"] = ("literature_v003","B1")` | HTTP **status code** of every event in the trace vs. the trace's own `expectedResponseCodes`, healthy vs. faulty arm (`mismatch_indices`); no fault-specific precondition shape required. |
| F1 | same file, `FAULTS["F1"] = ("netbox_gitea","F1")` | same generic status-mismatch comparator | same generic status-code comparison, `netbox_gitea` SUT family. |
| F6 | same file, `FAULTS["F6"] = ("netbox_gitea","F6")` | same generic status-mismatch comparator | same generic status-code comparison. |
| F2 | `ranking_framework_v2/src/fault_pipeline_adapter.py`, `FAULT_SPECS["F2"]` | `find_precondition_pairs` (per module) | the **response body** of a `POST /holds` event — specifically the `bookId` field is checked against the actor pairing (different book, same user) per the module's `FAULT_SPECS` entry; a wrong-value bug, not a status-code bug. |
| F5 | same file, `FAULT_SPECS["F5"]` | same mechanism | `POST /holds` response body's `userId` field (different user, same book pairing). |
| F3 | `ranking_framework_v3/src/state_fault_adapters.py` | `find_f3_candidates` / `_f3_detected` | a later `GET /holds` (optionally filtered) **response body list**, after `delete_hold` — checks whether the deleted hold's id is still (wrongly) present. |
| F4 | same file | `find_f4_candidates` / `_f4_detected` | a later `GET /loans?userId=&bookId=` **response body list** for the OLD (user,book) pair after reassignment — must be empty; faulty arm returns non-empty. |
| C1 | same file | `find_c1_candidates` / `_c1_detected` | an unfiltered `GET /loans` **response body list length** after two independent loans exist — must be ≥2; faulty arm returns <2. |
| C3 | same file | `find_c3_candidates` / `_c3_detected` | `GET /books/{id}` **response body** (status + `title` field) for a freshly created "third" book after an earlier book was deleted — faulty arm's body/title matches the stale surviving second book instead of the fresh one. |
| B2 | `ranking_framework_v3/src/state_fault_adapters.py` (original, **superseded**) `find_b2_candidates`/`_b2_detected`; **corrected** version used from Stage 3.5 onward: `full_15_fault_reassessment/scripts/b2_generalized_adapter.py`, `find_b2_chain_candidates`/`_b2_chain_detected` (file not opened in this pass — location only, confirmed by the import in `evaluate_selected_ensemble_v3.py`) | — | original: a later `GET /loans` filtered to an untouched (user,book) pair, checked as a one-element list vs. empty, after a "crossed loan/hold" shape and a book delete. Corrected adapter's exact inspection point: **unknown** (not read this pass). |
| B3 | `full_15_fault_reassessment/scripts/b3_deferred_repair_adapter.py` | `find_b3_deferred_repair_candidates` / `_b3_deferred_repair_detected` | simulates the real `mutants.py` bookkeeping state machine (`positions`/`pins`/`pending_repairs`) over the abstract REST event stream, then checks whether a `DELETE /holds/<id>` event's simulated "buggy" position differs from the hold's true current index at that moment — i.e. would B3 delete the wrong hold. Per the module's own docstring, this targets B3's *second* trigger path (`delete_loan`'s `pending_repairs` mechanism, `mutants.py:143-155`), distinct from the `delete_hold` branch (`mutants.py:162`) that an earlier stage proved self-defeating. |
| B4 | `full_15_fault_reassessment/scripts/b456_fault_adapters.py` | `find_b4_candidates` / `_b4_detected` | a filtered read's response body after a cross-hold shape (u1↔b2, u2↔b1) — checks whether a recreated loan's id (not the original's) appears; "mirrors `check_B4` exactly," per the module docstring, from `fault_oracles.py` (not itself opened in this pass). |
| B5 | same file | `find_b5_candidates` / `_b5_detected` | response state after a cross shape plus a third user's loan+return — mirrors `check_B5` (`fault_oracles.py:554-589` per the docstring); exact field/endpoint inspected: **unknown** (not read this pass beyond the docstring's cross-reference). |
| B6 | same file | `find_b6_candidates` / `_b6_detected` | response state after one holder leases two books with a delete in between — mirrors `check_B6` (`fault_oracles.py:333-374` per the docstring); exact field/endpoint: **unknown** (not read this pass beyond the docstring's cross-reference). |
| C2 | not wired into the generic pipeline at all | n/a | excluded by design — per `evaluate_selected_ensemble_v3.py`'s docstring, "oracle-validated and activation-proven via a scripted direct-API trigger, but proven unreachable by the Provengo model's own trace-generation mechanism" (the model's `createHold` bthread is spawned once per `UserBook.CanCreateHold` incarnation and cannot be re-triggered for an already-held pair without altering the protected model). Always reports `NOT_APPLICABLE`. |

`doctoral_sut_copies/BUG_README.MD` and `PROVENANCE.md` were located but not opened in this pass
(read-only, out of scope for this map beyond confirming their existence) — they may carry
additional prose detail on injection points; not cross-checked here.

B4/B5/B6/B3's own precondition "mirrors `check_B*` exactly" claims were taken from the adapter
module docstrings, not independently verified against `fault_oracles.py` in this pass.

---

## 5. Past stage result files: 2.7, 2.9, 3.0, 3.3, 3.4

No stage in this numbering range has a README or report `.md` file in its own directory, and no
markdown anywhere in `bug_detection_eval` describes stages "2.7/2.9/3.0/3.3/3.4" by that exact
label (checked by grep). What follows is read directly off the data files and the one or two
comment lines each script carries — **purpose beyond what is quoted is unknown**.

- **`stage2_7_real_replay/`**: `data/frozen.json` — a frozen replay queue, `version:
  "v4_14fault_plus_b3_evidence_2"`, 6 queued ensemble-replay jobs (`queue` field), each with
  `pool_id`, `arm`, `indices`, `pool_sha256`, a canonical `key` matching `replay_cache.py`'s key
  format, and `trace_hashes`. `data/attempts.jsonl` — 13 lines, a start/end timing+cache-hit log
  for running that queue (e.g. `{"phase":"start","j":1,"key":"...", "cache":"MISS"}` /
  `{"phase":"end", ..., "elapsed":85.6, "launches":1}`). Purpose beyond "ran a small frozen set of
  real replays against the 14-fault evaluator, logging cache hit/miss and timing": unknown.
- **`stage2_9/`**: `score_population.js` loads and sandboxes `stage1_6/scripts/select.js`'s
  scorer (`ec, names, score, seven, advanced`) up to a literal marker string in that file, to
  score a generated trace population. `analyze_population.py` imports `population.py` (from
  `stage1_6_13/scripts`), `evaluate_selected_ensemble_v4` and `fault_pipeline_adapter` (from
  `full_15_fault_reassessment/scripts`), and `diagnostic_evaluator` (from
  `stage1_6_recovery/scripts`). Data: `design.json` (batch schedule `[80,120,120,80]`,
  `batch_size: 10`, `timeout: 240`, plus source-file SHA-256 hashes for `dal.js`,
  `interfaces.library.js`, `lib_stories.js`, `data.js`, `provengo.yml`, `utils.js` — an
  integrity/provenance pin), 4 `batch_NN_dXX.{lean,raw.json.gz,meta,log}.json` files (`d80`/`d120`
  = presumably max trace length, not confirmed in text), `frozen_pools.json`, `scores.json`,
  `static.json`, `approved_replay.jsonl`. Purpose beyond "generate/score batches of traces against
  a frozen scorer and a frozen set of source-file hashes": unknown.
- **`stage3_0_replication/`**: same script pair and same data-file shape as `stage2_9` (6 batches
  instead of 4; `approved_matched_replays.jsonl` instead of `approved_replay.jsonl`), pointed at
  its own `data/` directory. Given the shared script content and the directory name
  ("replication"), this is almost certainly a repeat/larger run of `stage2_9`'s process — but that
  relationship is not stated anywhere in text, so it is recorded here as a structural observation,
  not a confirmed fact.
- **`stage3_3_expansion/`**: `business_states.js` — defines `CANDIDATE_IDS = [16, 18, 19, 20]` and
  predicate functions (`hasCrossPath`, etc.) over "eligible model traces," with the comment
  "Expected HTTP success advances the modeled history, not a live SUT state" — i.e. these are
  **state-coverage features for the ranking function**, not fault oracles. Has its own test file
  (`business_states.test.js`), a `freeze_memberships.py`, and output `frozen_memberships.json` /
  `scores.json`. `approved_matched_replays.jsonl` also present. Purpose beyond "add/validate new
  candidate state features (ids 16/18/19/20) and freeze which traces exhibit them, plus score
  them": unknown.
- **`stage3_4_lifecycle/`**: `lifecycle_state.js` — defines a single `STATE_ID = 21` and an
  `assessTrace()` function tracking an `active` map (loan/hold lifecycle), comment "Expected REST
  statuses reconstruct the healthy model history" — another single new state-coverage feature, not
  a fault oracle. Has `lifecycle_state.test.js` and `approved_replays.jsonl`. No `scores.json`/
  `frozen_memberships.json` counterpart found in this directory (unlike 3.3) — unknown whether
  scoring for this stage happens elsewhere or wasn't run/persisted.

None of stages 2.7/2.9/3.0/3.3/3.4 touch the oracle/fault-detection code described in §4; 2.9 and
3.0 are trace-population generation+scoring runs, 3.3 and 3.4 are ranking-function state-feature
additions, and 2.7 is a small real-replay timing/cache run against the 14-fault evaluator.

---

## 6. Open questions

- **B3 pool gap (confirmed from code, unresolved):** `evaluate_selected_ensemble_v4.py`'s own
  docstring states B3 will report `NOT_APPLICABLE` on every pool generated so far ("0/1573 existing
  traces across the whole corpus naturally contain this choreography") until a pool is built that
  includes the validated candidate trace at
  `full_15_fault_reassessment/data/b3_deferred_repair_candidate_trace.json`. The same docstring
  says the real production pools (e.g. the 290–365 MB `pools_v4/pool_N.json` files) use "a raw-
  recording + separate extraction-index format this investigation did not have scope to safely
  reverse-engineer and hand-edit without risking silent corruption of production pool data." So:
  B3 is currently **structurally unable to be DETECTED on any existing pool**, and no one has
  reconciled the candidate-trace format with the real pool format. This directly affects any
  Stage 4 fault-coverage analysis that includes B3.
- **v5 is on a separate, narrower, untagged protocol.** `ranking_framework_v5` (the most recent
  framework) generated its own 8 pools (`pools_v5/`, independent of v4's 12 `pools_v4/pool_N.json`
  — verified zero hash overlap), and its `eval_{A,B,C}.json` result files carry only the **old
  10-fault list** (`B1, F1, F6, F2, F5, F3, F4, C1, C3, B2` — no B3, B4, B5, B6) with **no
  `fault_inventory_version` tag**. These results are not merged into the unified `ReplayCache`
  (its directories aren't in `LATER_CAMPAIGN_DIRS`, and untagged files are routed to `.invalid` by
  `replay_cache.py`'s own loader, never silently treated as current-schema). Which evaluator script
  actually produced `pools_v5/pool_N_eval_{A,B,C}.json` was not located in this pass — unknown. Any
  Stage 4 analysis that wants to combine v4-era and v5-era results needs to resolve whether v5's
  10-fault results are even comparable to v4's 14-fault ones, and under what re-evaluation (if any)
  they'd need to be brought onto the current `v4_14fault_plus_b3_evidence_2` schema.
- **Ensemble-rollup logic is not uniform across the codebase's history.** Three different
  functions compute "ensemble status from per-trace classifications" at different points in the
  repo's evolution: `_ensemble_status_from_adapter_result` (v1, `evaluate_selected_ensemble.py`),
  the same function reused by v3 (`evaluate_selected_ensemble_v3.py`), and `summarize_counts`
  (`replay_protocol.py`, used only by v4, `evaluate_selected_ensemble_v4.py`). v1/v3's function and
  v4's `summarize_counts` disagree on priority order between `NOT_DETECTED` and unresolved
  (`REPLAY_ERROR`/`NOT_EVALUATED`) evidence in a mixed ensemble (see §3 for the concrete
  difference). v3's own docstring confirms at least one real bug was already found and fixed in
  this area once. It is unknown whether any currently-live result file (besides those produced
  directly by `evaluate_selected_ensemble_v4.py`) was actually computed with the v1/v3 rollup
  function rather than v4's — i.e., whether any cached/reused result in `ReplayCache` could carry
  a verdict computed under the older, now-known-divergent rollup rule.
- **B2's corrected adapter (`b2_generalized_adapter.py`) was not opened in this pass** — its exact
  precondition shape and detection comparison are known only by name
  (`find_b2_chain_candidates`/`_b2_chain_detected`) and by the fact that it replaces the original
  `find_b2_candidates`/`_b2_detected` in `state_fault_adapters.py`. Needed before trusting any B2
  result produced after Stage 3.5.
- **B4/B5/B6's exact inspected field/endpoint is only known via their docstrings' cross-reference
  to `fault_oracles.py`'s `check_B4`/`check_B5`/`check_B6`** — `fault_oracles.py` itself was not
  opened in this pass. The adapters' own docstrings claim an exact mirror; not independently
  verified here.
- **Relationship between `stage2_9` and `stage3_0_replication`** (same scripts, `stage3_0` has 6
  batches vs. `stage2_9`'s 4) is inferred from directory naming and file-shape similarity only —
  not stated anywhere in text. Likewise, whether `stage3_4_lifecycle`'s new state feature
  (`STATE_ID = 21`) was ever scored/frozen the way `stage3_3_expansion`'s features were (it has no
  `scores.json`/`frozen_memberships.json` counterpart) is unknown — could mean "not yet run" or
  "scored elsewhere," not determined here.
- **Older pool formats** (`ranking_pilot/pools/`, `ranking_pilot_3fault/pools/`,
  `state_feature_conservative_validation/pools/`) were located but not opened — unknown whether
  format-compatible with the current `pools_v4`/`pools_v5` trace-array-of-REST-events shape, or
  with what any current evaluator expects.
- **`doctoral_sut_copies/BUG_README.MD` and `PROVENANCE.md`** were located but not read in this
  pass; they may contain additional first-hand detail on fault injection points that would
  strengthen or correct the one-line oracle summaries in §4.
