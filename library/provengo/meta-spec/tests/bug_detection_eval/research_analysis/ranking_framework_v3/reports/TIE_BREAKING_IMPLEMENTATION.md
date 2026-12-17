# Tie-Breaking Implementation (brief §4)

`src/tie_breaking.py`. None of these touch `StrictGuidedRun.java`, the optimizer, or any ranking
formula — they all operate AFTER repeated optimizer invocations have already discovered a set of
candidate ensembles, deciding only which one to keep when more than one shares the exact primary
score. The primary ranking score always decides which score wins.

## Canonicalization

`canonicalize(trace_ids)` sorts the trace-id tuple so the SAME selection in a different order is
never miscounted as a different ensemble — used by `analyze_stability.py` too (brief §3's own
canonicalization requirement).

## Exact-tie checking, not rounded

`exact_ties_only(scored, tolerance=0.0)` defaults to bit-for-bit equality. The brief explicitly
warns against treating rounded-score equality as proof of an exact mathematical tie; a caller
must pass a nonzero `tolerance` explicitly to relax this, so an accidental "close enough" bug
can't silently masquerade as a real tie.

## Strategy A — Original (reference configuration)

`strategy_a_original(discovered)` returns whatever the optimizer's first invocation produced,
untouched. Exists purely so every other strategy's effect has something fixed to be measured
against.

## Strategy B — Deterministic

`strategy_b_deterministic(tied)` returns the lexicographically smallest canonical ensemble among
already-tied candidates. Reproducible given the same discovered set — explicitly NOT a claim
that this is the smallest-possible ensemble that could ever exist at that score, only the
smallest ONE REPEATED RUNS HAPPENED TO SURFACE.

## Strategy C — Seeded random

`strategy_c_seeded_random(tied, seed)` sorts the tied candidates first (for determinism), then
uses a seeded `random.Random` to choose. Documented explicitly as NOT uniform sampling over every
mathematically optimal ensemble — only over however many a finite number of repeats discovered.

## Strategy D — Coverage-based secondary objective

`strategy_d_secondary_objective(tied, secondary_scores)` picks the highest-secondary-score tied
candidate, falling back to strategy B for ties within the secondary score itself (full
reproducibility end to end).

**The secondary metric actually implemented** (`complementary_diversity_score`) is a mean
pairwise Jaccard DISTANCE between traces' entity-touch sets (which USER/BOOK/HOLD keys each trace
references, from either write or read encoding — reusing `trace_observer.py`'s key extraction).
This is a deliberate, explicitly-labeled **simplification**, not a port of the real State
Features or 26-unit CTD universe into Python — that logic is JavaScript inside
`ensemble-code.js`, and reimplementing it correctly (including every normalization/weighting
rule the audit already found subtle bugs in) was judged out of scope for this phase's budget. The
brief's own suggested list ("State Feature repetition, underrepresented CTD combinations,
diversity between traces, complementary coverage") explicitly includes "diversity between
traces"/"complementary coverage" as one valid option, which is what was actually built — the
report is explicit that it is NOT also measuring state-feature repetition or CTD under-
representation, so no reader mistakes this proxy for the real coverage metric.

**It never looks at a fault/oracle outcome** — the touch-set is computed purely from REST event
structure (which entities a trace references), before any replay happens.

## Testing

11/11 unit tests, `tests/test_tie_breaking.py`: canonicalization order-independence, strategy A/B/C/D
behavior (including that strategy C's choice is seed-stable but varies across seeds, and that
strategy D correctly falls back to strategy B on a secondary-score tie), `exact_ties_only`'s
strict-vs-tolerant behavior, and the touch-set/diversity helpers (identical traces → 0.0 diversity,
fully disjoint traces → 1.0).
