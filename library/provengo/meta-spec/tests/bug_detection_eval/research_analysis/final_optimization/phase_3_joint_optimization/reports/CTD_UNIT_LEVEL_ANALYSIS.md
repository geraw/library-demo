# Experiment C: CTD Unit-Level Analysis (26 units)

**Data**: trace-level `ctdUnitsHit` from every existing `*_extraction.json` across all 11 pools
(110 traces total), already produced by Phase 4/5's unmodified `extract_pool_features.js` (which
itself calls the real, unmodified `ctdParameterCoverageDetails`). Pure aggregation, no new
classification logic, no SUT contact (`src/ctd_and_feature_analysis.py`).

## Coverage of the universe

**All 26/26 CTD units were hit at least once** across the 110 traces -- none of the declared
feasible-combination universe is dead on this pool set. 0 units were rare (trace-level occurrence
< 5%).

## Saturation (trace level)

| Category | Count | Units |
|---|---:|---|
| **Exactly saturated (100%, zero discriminating information)** | 5 | `createBook:VALID`, `createUser:VALID`, `deleteBook:VALID`, `deleteHold:VALID_NONEXISTENT`, `deleteUser:VALID` |
| Near-saturated (95-99%) | 7 | `createHold:VALID,VALID_NONEXISTENT`, `createHold:VALID_NONEXISTENT,VALID`, `createHold:VALID_NONEXISTENT,VALID_NONEXISTENT`, `createLoan:VALID_NONEXISTENT,VALID_NONEXISTENT`, `deleteBook:VALID_NONEXISTENT`, `deleteLoan:VALID_NONEXISTENT`, `deleteUser:VALID_NONEXISTENT` |
| Genuinely discriminating (5-95%) | 14 | remainder |

**5 of 26 units (19%) are constant across every trace examined -- they contribute literally zero
bits of discriminating information at the trace level, regardless of weighting.** A further 7
(27%) are near-constant. Together, **46% of the declared 26-unit universe carries little to no
discriminating signal on this pool set** -- a more precise, source-grounded restatement of the
earlier audit's informal "CTD behaves like ~4-5 informative units" impression. Note that this
46% figure is at the *trace* level; at the *ensemble* level (what the ranking functions actually
score, after unioning 5 traces), additional saturation on top of this is expected and separately
documented in Phase 2/3's tie-frequency findings -- these are two different, compounding effects,
not the same number restated.

## Pairwise redundancy

0 pairs among the **non-constant** units exceed Pearson r > 0.9 (correlation is undefined, not
reported as 1.0, for the 5 exactly-constant units -- a constant vector has no variance to
correlate). **So beyond the 5 dead units, the remaining 21 are not strongly pairwise redundant
with each other** -- the universe's weakness is concentrated in a specific, identifiable, small
subset, not spread evenly across all 26.

## A frozen "Reduced CTD" alternative (defined, not fault-tested this phase)

Per the brief's instruction to freeze alternative CTD configurations mathematically before testing
them: a **Reduced CTD** configuration -- the same `ctdParameterCoverageDetails` classification,
scored only over the 21 non-constant units (universe size 21, not 26) -- is a well-defined,
semantically justified alternative (it removes exactly the units proven to carry zero information,
nothing else). It was **not evaluated for fault-detection impact this phase** -- defined here as a
frozen candidate for `FINAL_VALIDATION_PROTOCOL.md` / the next phase, consistent with the brief's
"do not create arbitrary CTD variants merely to increase the number of experiments" instruction:
this one variant has a clear, falsifiable rationale; more would not.

## Confidence

- 26/26 hit, 5 exactly saturated, 7 near-saturated, 0 pairwise-redundant among the rest:
  **CONFIRMED** (full enumeration over all 110 available traces, not sampled).
- Whether the Reduced-CTD variant would change fault detection: **HYPOTHESIS**, untested.
