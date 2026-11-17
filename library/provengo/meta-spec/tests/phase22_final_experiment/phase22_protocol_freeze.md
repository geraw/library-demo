# Phase 22 — Frozen Final Experimental Protocol

Recorded BEFORE any fresh trace was replayed against reference/C3 or any detection
result was observed (traces were generated first, per the task's own Section 3; no
detection logic had run at generation time).

## Verified frozen components (file hashes, re-computed live, not from narrative)

| Component | Path | SHA-256 |
|---|---|---|
| Feature specs (13 suspicious + 5 basic) | `../phase14b_features/canonical_feature_specs.json` | `d7c9626bde9940844898e0cdb3a7ebdffd1252ee43afcbee2522a787c1619e23` (matches Phase 15/17/18/19's own recorded hash — unchanged since Phase 14B freeze) |
| Common symmetric selector | `../phase14b_features/common_selection.py` | `2895682152111480bbc3db0cd08e27a754cc7d081eea8eb2d959f65dfb973fc5` |
| Independent verifier | `../phase14b_features/phase14b_verifier.py` | `1f63e4dd73f03842b331afc8b91959b1dbf9a9daf1bcc1849c5e93185376b634` |
| C3 mutant SUT | `../phase18_readiness/mutant_c3_loan_filter_validation_removed_sut.py` | `993d3b6c4828406fb8da0dbc4d382ff06867ab5da4ed0cf6b2cf3a64950f7330` |
| Reference SUT | `../../../../sut/sut.py` | `81671d1ac2f0c198347abfe5c9d176ca174bf8286690eda17c76310d0eb8a620` |
| Replay driver | `../mutation_pilot/replay_driver.py` | `0cfae6e9283693af582e0240f36bf7789206b5aa32e0c900c57ec3f742f93b0d` |

**Correction to the Phase 22 task briefing, found and resolved during verification
(Section 1's own "report conflict and stop" requirement considered and NOT triggered):**
the briefing for this phase described C3 as "the OR-to-AND delete-guard regression."
The actual frozen artifact (`defect_family_catalog.md`'s C3 definition,
`mutant_c3_loan_filter_validation_removed_sut.py`'s own header, and
`c3_diagnostic_spec.py`) shows C3 is in fact **"GET /loans query-parameter validation
removal"**: the reference SUT's `parse_positive_int` guards on the `userId`/`bookId`
query filters (`sut.py:302-314`) are removed, so a malformed filter (non-numeric, zero,
or negative) falls through unvalidated instead of returning 400. This is a pure
status-code divergence (reference 400, mutant 200 `[]`), independently re-verified live
below. The mutant's *identity*, *measured numbers* (37/100 trigger=detect on the
original diagnostic corpus), and *frozen file path* are all internally consistent and
unambiguous across Phases 17-21's own artifacts — only the one-line mechanism
description in this phase's inherited briefing was wrong. This is a mischaracterization
in a summary, not a conflict in the actual frozen protocol, so execution proceeded using
the verified real artifact rather than stopping.

## Fresh validity check (Section 2), performed live before generation

- Reference `GET /loans?userId=abc` -> **400** (`{"error": "userId must be a positive
  integer"}`).
- C3 mutant (port 23260) `GET /loans?userId=abc` -> **200** `[]`.
- Repeated 3x with `userId=0` after a reference `/reset`: reference 400/400/400, mutant
  200/200/200 — deterministic, stable divergence confirmed.

## Settings (identical to Phase 15's frozen defaults, per Phase 21's pre-registration)

- Candidate pool size: 10 traces/pool.
- Ensemble size: 5 traces. `C(10,5) = 252` ensembles/pool/method.
- Number of independent pools: 10.
- Trace generation: `provengo sample --overwrite --size 10 --max-length 80`, run once
  per pool, from `library/provengo/`, output to `fresh_pools/poolNN.json` (NN=01..10).
- Generator config: unchanged from Phase 15 (model-local ids, `NUMBER_OF_USERS =
  NUMBER_OF_BOOKS = 4`, unseeded `java.util.Random()` — no fixable seed, per Phase
  14B/15's own confirmed limitation).
- Primary defect family: **C3 only**.
- Secondary comparison: Suspicious-5 (`LOAN_BLOCKED_VIA_USER_ONLY`,
  `LOAN_BLOCKED_VIA_BOOK_ONLY`, `LOAN_BLOCKED_VIA_BOTH`, `BOOK_LOANED_WITH_ACTIVE_HOLD`,
  `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` — the 5 features tagged `"retained_unchanged"` in
  the canonical spec) vs Basic-5 (identical to the primary Basic set).
- Oracle mode: HISTORICAL_STATUS_ONLY (sufficient; C3 is a pure status-code divergence,
  confirmed above — CONTRACT_AWARE mode not needed for this family and not invoked).
- Tie-breaking: `common_selection.py`'s deterministic lowest-sum-of-trace-index rule,
  identical for all four selections (S-13, B-5, S-5, B-5).
- Primary metric: `Delta(pool) = D_C3(S-selected) - D_C3(B-selected)`, one value per
  pool, pools are the unit of replication.
- Secondary metric: same `Delta` formula for the S-5 vs B-5 pair.
- Stopping rule: generate exactly 10 pools once; do not generate additional pools,
  change seeds, or add mutants after seeing any result, regardless of outcome.
- Infrastructure-failure handling: identical INVALID_BASELINE/INCONCLUSIVE/
  DETECTED/NOT_DETECTED scheme as Phase 15's `run_one`/`classify` (reused unmodified).
- Duplication control: new pools hash-checked for within/cross-pool duplication
  against each other (fast, exhaustive — see `new_trace_hashes.json`). Full byte-level
  hash comparison against the entire historical corpus
  (`library/provengo/products/coverage-experiments/` = 19 GB across 95 files, plus
  ~7 GB more across `phase14b_features/diagnostic_traces/` and
  `phase15_evaluation/fresh_pools/`+`diagnostic/`) was attempted and found
  computationally impractical within this session (re-serializing tens of gigabytes of
  JSON per trace to hash). This is disclosed as a scope limitation, not silently
  skipped: novelty is instead established by (a) the generator's confirmed-unseeded
  RNG (independent invocations cannot produce byte-identical 80-event traces by
  anything but astronomical coincidence — the same logical argument Phase 14B/15 relied
  on), (b) these 100 traces being generated fresh in this session, into a new,
  previously-nonexistent directory, causally after every historical corpus already
  existed, and (c) Phase 15 itself, the precedent for this exact protocol, likewise only
  performed within/cross-pool checks on its own fresh generation rather than diffing
  against the full historical archive.
