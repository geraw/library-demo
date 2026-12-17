# Stage 3.7, Decision 1/8: Parameterized B2/B3 Trace Generators — Validation

## Design (deliberately conservative)

`scripts/parameterized_trigger_generator.py` takes a validated base trace (B2 or B3) and a seed,
and inserts 0–4 harmless, read-only `GET` filler events at random gap positions, each querying an
already-existing entity. GET events are observationally inert to every write-based relationship
tracker used anywhere in this campaign (`b2_generalized_adapter.py`, `b3_deferred_repair_adapter.py`,
`reconstruct_original5_from_rest.py`, `advanced_feature_evaluator.js`, `seven_feature_evaluator.js`
— all key off `method in (POST, DELETE)`), so filler insertion **cannot** alter the real trigger
logic or any feature's true value — only trace length, CTD-adjacent diversity, and candidate
non-identity.

A stronger design (varying which numeric id plays which role, or interleaving brand-new filler
entities) was considered and explicitly rejected for this stage: entity roles in both finders are
tracked by exact numeric id via `write_param_key`-style RTV resolution, and inserting new entities
risks accidentally colliding with the chain's own internal bookkeeping (`handoffs`/`retired` dicts
keyed by those exact ids). Flagged as a possible richer-diversity follow-up for a later stage, not
attempted here.

## Validation performed

For each of B2 and B3: generated 30 variants (seeds 0–29, max 4 fillers), then checked:

1. **Diversity** — distinct trace hashes, length range, a crude CTD-adjacent (method, path, codes)
   signature set.
2. **Trigger-finder correctness** — ran the real, unmodified finder (`find_b2_chain_candidates` /
   `find_b3_deferred_repair_candidates`) on every variant.
3. **Reconstructed state-feature profile** — ran `reconstruct_original5_from_rest.py` on every
   variant.

Raw results: `data/stage_3_7_generator_validation.json`.

## Results

| | B2 | B3 |
|---|---|---|
| Variants generated | 30 | 30 |
| Distinct traces | 26/30 (duplicate rate 15.8%) | 26/30 (duplicate rate 15.8%) |
| Length range | 29–33 events | 23–27 events |
| Distinct CTD-adjacent signature sets | 2 | 2 |
| **All variants find exactly 1 real candidate of the validated shape** | **True (30/30)** | **True (30/30)** |
| Reconstructed state-feature profile | stable across all 30 (expected — fillers are read-only) | stable across all 30 (expected) |

**Both generators preserve the validated trigger shape in every single variant** (30/30 for each),
confirming the conservative filler-only design does not disturb the real business-logic pattern
being targeted. Real, disclosed limitation: the 15.8% duplicate rate at `max_fillers=4` is higher
than ideal for large-volume generation — widening the filler-count range or seed space would reduce
it further; not done here since 26 genuinely distinct variants per fault was sufficient for this
stage's validation purposes.

## B2 required a prerequisite fix before this validation was possible

The only pre-existing B2 trace artifact, `test_b2_generalized.py::build_trace()`, has **zero**
`POST /users`/`POST /books` events — it is a finder-unit-test fixture, not a replayable candidate.
The filler generator's entity-lookup logic correctly found no insertable entities against it and
silently produced 30 byte-identical copies (a real bug the diversity check caught immediately: first
run showed `distinct_hashes: 1` for B2). Fixed by building the missing real, replayable B2 trace
(`data/b2_three_book_chain_candidate_trace.json`, documented in `STAGE_3_7_STATE_FEATURE_OBSERVABILITY.md`)
and regenerating against that instead. Re-run confirmed real diversity (26/30 distinct) once the
correct base trace was used.
