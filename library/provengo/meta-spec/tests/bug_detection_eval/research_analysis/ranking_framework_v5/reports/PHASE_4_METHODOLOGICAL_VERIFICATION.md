# Phase 4 Methodological Verification

Performed before any Phase 5 pool was selected or replayed, per brief section 3 ("perform a
short, targeted verification before launching the new experiments").

## 3.1 CTD consistency — verified: Case A (expected), not Case B (confound)

**Question**: Phase 4 said "the CTD term changed simultaneously" when comparing Approach B against
A/C. Is that because a different ensemble was selected (expected), or because the CTD
definition/weight/normalization itself differs between A/B/C (a real confound)?

**Answer: Case A, confirmed three independent ways.**

1. **Code inspection.** `ctd_term(per_trace_ctd, universe_size)` in both
   `ranking_framework_v4/src/select_ensemble.py` and this phase's new
   `ranking_framework_v5/src/select_ensemble_hy3.py` takes exactly two arguments — the per-trace
   CTD-units-hit lists and the universe size (26) — and nothing else. It has no `features` or
   `weights` parameter. There is structurally no code path through which the feature-set approach
   (A/B/C) could reach the CTD computation. Verified by
   `tests/test_select_ensemble_hy3.py::test_ctd_term_identical_function_across_both_ranking_functions`,
   which also asserts this via `inspect.signature` so a future edit that *added* such a parameter
   would fail the test immediately, not just today's code.

2. **Synthetic test.** The same test feeds identical per-trace CTD data into both
   reimplementations and confirms bit-identical output (`2/26` in both cases, regardless of which
   ranking function or feature list is nominally "active").

3. **Real Phase 4 data.** `pool_0` is a case where Approach A and Approach C happened to select
   the *exact same* ensemble (`[0,1,7,8,9]`). Their CTD contribution is therefore necessarily
   identical by construction — and indeed, back-computing from Phase 4's logged scores
   (A=100.0, C=87.142857) with each approach's own state term confirms a single shared CTD value
   of exactly `1.0` (full 26/26 saturation) in both. The *entire* score difference is attributable
   to the state term's different feature-list length (5 vs. 7, changing the averaging
   denominator), never to CTD. Verified by
   `test_ctd_term_unaffected_by_which_ensemble_approach_selected_it_from`.

**Conclusion: no confound exists. No fix was necessary.** The CTD term is, and was, held
identical across A/B/C by construction in both Phase 4 and this phase; the only thing that ever
varies is which traces got selected (because the *state* term differs), which is exactly the
isolation the brief's section 6 asks for, not a violation of it.

## 3.2 Ensemble size — verified: 5, not 3, confirmed from code, not just prose

Phase 4's `select_ensemble.py::main()` calls `select(extraction, features, size=5)` — size is a
literal argument in the `main()` function, not read from any config that could have drifted. This
is structurally distinct from the ranking-stability experiments (Phase 2/3's
`run_stability_all7.sh` family), which fixed ensemble size at 3 throughout — confirmed by re-inspecting `ranking_framework_v3/data/stability_analysis.json`
directly this phase: every top-level key is suffixed `_size3` (e.g. `mink5RankingFunction_size3`)
and every recorded `pool_indices` array has exactly 3 elements (e.g. `["2","5","7"]`), not a
separately-stated config field but unambiguous from the data's own shape. Phase 5 continues to use size 5 throughout,
per the brief's own instruction ("use Ensemble Size 5 for the primary experiment").

## 3.3 Ranking formula, normalization, weights — verified against source

Re-read `ensemble-code.js:629-632` (`mink5RankingFunction`), `:516-552`
(`pilotObservationRecord`/`pilotMinKState`) directly (not from any report's paraphrase).
Confirmed: `mink5RankingFunction(ensemble) = 100 * (0.5 * pilotMinKState(r,5) + 0.5 * r.ctd)`,
exactly as `select_ensemble.py`'s `min_k_state`/`ctd_term`/`score` reimplement it. The 0.5/0.5
State/CTD weighting is identical across A/B/C by construction (it is a constant in the formula,
not a function of the feature list). The only place feature-set size enters the formula at all is
`min_k_state`'s own averaging denominator (`sum(...) / len(features)`) — this is the documented,
disclosed normalization caveat already present in Phase 4's `FINAL_FEATURE_SET_DEFINITIONS.md`
("Approach A's state term is averaged over 5 features; B's over 2; C's over 7... raw scores...
are not on the same scale"), re-verified here against source rather than re-stated from memory.

## 3.4 Fault inventory — verified against `fault_oracles.py` directly, discrepancy resolved

`fault_oracles.py`'s `FAULT_CHECKS` dict (line ~612-615) defines exactly 14 oracle functions:
`B1, F1, F6, F2, F3, F4, F5, B6, C1, C3, B2, B3, B4, B5` (no `C2` — consistent with every prior
phase's "C2 unreachable" finding; this phase did not re-investigate C2, out of scope).

Cross-checking the three adapter modules that feed `evaluate_selected_ensemble.py`:
- `ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py` → `FAULTS` = `{B1, F1, F6}` (3)
- `ranking_framework_v2/src/fault_pipeline_adapter.py` → `BODY_FAULTS` = `{F2, F5}` (2)
- `ranking_framework_v3/src/state_fault_adapters.py` → `FINDERS`/`DETECTORS` keys =
  `{F3, F4, C1, C3, B2}` (5)

Sum: 3 + 2 + 5 = **10**, matching Phase 4's "frozen fault inventory: B1, F1, F6, F2, F5, F3, F4,
C1, C3, B2" exactly — **no discrepancy found this time**. The 4 oracle-validated faults *not* in
this inventory (`B3, B4, B5, B6`) are exactly the ones Phase 3 documented as unwired-but-working
(`B4/B5/B6`) or non-activating-even-on-its-own-trigger (`B3`) — both correctly excluded as
out-of-scope backlog per the brief's own section 13 ("do not spend substantial time attempting to
solve B2/B3 or integrating every remaining fault"). 10 + 4 = 14, matching `fault_oracles.py`'s
total exactly.

**This phase's frozen inventory is unchanged from Phase 4's: B1, F1, F6, F2, F5, F3, F4, C1, C3,
B2.**
