# Phase 15 — Frozen Experimental Protocol

Recorded BEFORE any fresh Stage 15B trace is generated or any detection result is seen.

## Frozen inputs (verified against live files, not narrative summaries)

- Suspicious feature set (S, 13 features) and basic feature set (B, 5 features): from
  `../phase14b_features/canonical_feature_specs.json`, sha256
  `d7c9626bde9940844898e0cdb3a7ebdffd1252ee43afcbee2522a787c1619e23` — re-verified by
  re-hashing the live file at the start of this phase (matches).
- Common selection rule: `../phase14b_features/common_selection.py`
  (`select_by_feature_set`, `generic_L_vector`, `count_ties_at_top`) — used UNMODIFIED,
  imported not copied.
- Primary defect family: **N1 only** (`mutant_n1_empty_title_accepted_sut.py`), per
  `phase15_mutant_audit.md`.
- Secondary exploratory families (non-independent, labeled, never mixed into the
  primary metric): M1, {M2,M3}, M4, M5, reused unmodified from `../mutation_pilot/`.

## Settings

- Candidate pool size: **10 traces/pool** (task default).
- Ensemble size: **5 traces** (task default). `C(10,5) = 252` ensembles/pool/method.
- Trace generation: `provengo sample --overwrite --size 10 --max-length 80`, run once
  per pool, against the live reference SUT (port 23250, reset before each run).
- Number of independent pools: **10** (double Phase 11B's 5, chosen per the task's
  explicit preference, BEFORE seeing any result). Execution-cost estimate used to pick
  this number: diagnostic runs in this phase measured ~6-8s/trace generation time (60s
  for 10 traces, 79s for 15), so 10 pools x 10 traces ~= 10-14 minutes of generation.
  Detection requires, per pool: 10 traces x 2 SUT targets (reference sanity-check +
  N1 mutant) = 20 full-trace replays for the primary metric, plus 10 traces x 5
  exploratory mutant targets = 50 more replays for the secondary metrics - all using
  the already-optimized (~0.005s/request) replay driver, estimated at a few seconds
  per full 80-event trace replay. Total estimated wall-clock budget: under 90 minutes.
  This is judged feasible within this session; a materially larger pool count (e.g.
  50+) was not chosen because it would not change the fundamental limitation already
  known going in (N1 is a near-saturating family - see below), and the task explicitly
  warns against choosing sample size to chase significance.
- Pool/trace identifiers: `poolNN_traceMM` (NN = 01..10, MM = 00..09), stored in
  `fresh_pools/manifest.json` with generation timestamp and the exact CLI invocation.
- Random seeds: Provengo's sampler uses `java.util.Random()` with no exposed seed
  parameter (confirmed in Phase 14B's Section K investigation) - seeds are NOT
  separately recorded because none can be fixed; this is a known, pre-existing
  limitation of the tooling, not something this phase introduces.
- Duplicate checks: each pool's 10 traces are hashed (sha256 of the raw JSON array
  entry) and compared within-pool and across pools; any exact duplicate is flagged,
  not silently kept or discarded.
- Tie-breaking: `common_selection.py`'s deterministic lowest-sum-of-trace-index rule
  (same convention as `ranking_core.py`'s `tiebreak_key_primary`), applied identically
  to both methods.
- Primary metric: `D_family(E) = |DetectedFamilies(E)|` over the single-family set
  {N1}, i.e. 0 or 1 per ensemble. `Delta(pool) = D_family(S-selected) - D_family(B-selected)`.
- Secondary metrics: per-mutant detection flags for M1/M2/M3/M4/M5 (labeled
  exploratory/non-independent), selected-ensemble overlap, top-tied-tier sizes and
  ceiling-reach rates (Phase 13-style) for both S and B, feature-cardinality /
  rarity descriptive stats.
- Stopping rule: generate exactly 10 pools; do not generate additional pools after
  seeing any detection result, regardless of outcome.
- Infrastructure-failure handling: a replay yielding `InfrastructureError`/connection
  failure is recorded as `INCONCLUSIVE` for that specific trace x target pair, not as
  NOT_DETECTED and not as DETECTED; if the reference SUT itself fails to reproduce its
  own trace's recorded expectations for reasons other than N1's own known fuzz-replay
  edge cases, that trace's baseline is `INVALID_BASELINE` and is excluded from that
  pool's analysis with the reason documented, not silently dropped.
- Planned sensitivity analysis: re-derive the primary comparison with N1 excluded, to
  show what (if anything) the exploratory M1-M5 secondary metrics would have shown on
  the same fresh pools/ensembles - reported as exploratory, never as a substitute
  primary result.

## Predeclared caveat (stated here, before generation, not after)

N1 is already known (Section 2.1 of the mutant audit) to appear in ~90% of
individually-sampled traces. With 5-trace ensembles, this makes P(ensemble fails to
cover N1) astronomically small for almost any reasonable selection rule, so the primary
`Delta` is expected to be 0 (tie) in most or all of the 10 pools. This is predicted
BEFORE running Stage 15B, not an excuse constructed afterward - the experiment is run
anyway because it is the only way to get a real, honest primary measurement, and a
uniform-tie result is itself the correct, fully reportable answer to "does S beat B on
the one independently-validated held-out family available," not a failure of execution.
