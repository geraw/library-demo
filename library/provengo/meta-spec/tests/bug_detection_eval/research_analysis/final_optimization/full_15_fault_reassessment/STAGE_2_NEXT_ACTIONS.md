# Stage 2 → Stage 3 Next Actions

Ranked by value/risk, for user review before Stage 3 begins (per the master brief's explicit
stop-and-review instruction).

1. **Write generic per-trace adapters for B4, B5, B6** and wire them into
   `evaluate_selected_ensemble.py`'s `FROZEN_FAULT_INVENTORY`. Highest value, lowest risk: the
   oracle logic is already validated and proven correct; this is porting, not inventing. Would
   take the generically-evaluable fault count from 9-10 to 12-13.
2. **Reconcile C1's counting inconsistency**: either add it to Phase-6-style `APPLICABLE_FAULTS`
   sets going forward with a note on the historical exclusion, or document explicitly why it
   should stay excluded. Pure bookkeeping, near-zero risk.
3. **Design and attempt a 3-book handoff chain for B2**, aimed at resolving the specific id-reuse
   tension already identified in `mutants.py`'s cycle-closing check. Moderate effort, clear
   target, uncertain outcome (may still not activate).
4. **Fresh source-level re-analysis of B3's actual trigger mechanism** in `mutants.py`'s
   `delete_hold`/position logic, now that the original hypothesis is disproven. Needed before any
   further engineering on B3 is worthwhile.
5. **Do not prioritize further C2 investigation** — the existing structural evidence is strong;
   the one disclosed unexplored avenue (entity deletion/recreation cycles) is low-expected-value
   relative to items 1-4.
6. Only after 1-2 (and optionally 3-4) are resolved should Stage 3's broader Part 2.3-2.5 work
   (full generic pipeline integration regression tests, the formal 15-fault readiness
   re-classification) proceed — re-running it before closing the known B4/B5/B6 gap would just
   reproduce this stage's own finding.

This stage recommends Stage 3 scope be: implement items 1-2 as the primary deliverable, attempt
item 3 as a secondary deliverable if time permits, and explicitly defer item 4 to its own
follow-up unless the user wants it folded in. This keeps Stage 3 focused on the bounded,
well-understood engineering gap rather than open-ended research on B2/B3's deeper mechanisms.
