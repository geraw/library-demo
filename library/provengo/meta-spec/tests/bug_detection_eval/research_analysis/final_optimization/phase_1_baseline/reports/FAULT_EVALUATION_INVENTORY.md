# Fault Evaluation Inventory (verified against `fault_oracles.py` source this phase)

## Full oracle inventory: 14 faults (CONFIRMED, re-derived from source, not cited from a report)

`grep "^def check_"` on `bug_detection_eval/fault_oracles.py` this phase found exactly 14
check functions: `F1, F6, B1, F2, F3, F4, F5, B6, C1, C3, B2, B3, B4, B5`. No `check_C2` exists —
consistent with every prior phase's "C2 unreachable" finding (not re-investigated this phase).

## Frozen 10-fault evaluation inventory used by the A/B/C experiments (CONFIRMED this phase,
re-derived from the three adapter modules' source, not from any report's claim)

| Adapter module | Faults | Count |
|---|---|---|
| `ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py` (`FAULTS` dict) | B1, F1, F6 | 3 |
| `ranking_framework_v2/src/fault_pipeline_adapter.py` (`FAULT_SPECS` dict) | F2, F5 | 2 |
| `ranking_framework_v3/src/state_fault_adapters.py` (`DETECTORS` dict) | F3, F4, C1, C3, B2 | 5 |
| **Total** | | **10** |

10 + the 4 oracle-validated-but-not-wired faults (`B3, B4, B5, B6`) = 14, matching
`fault_oracles.py` exactly. **No discrepancy found** (Phase 5 had already re-verified this and
found none; this phase re-derived it independently from source again and got the same answer).

## Per-fault status (consolidated across all phases, most authoritative source cited)

| Fault | Oracle | Wired into generic pipeline | Natural applicability | Positive detection evidence |
|---|---|---|---|---|
| B1 | yes | yes | always applicable | **Never detected, in any phase, on any natural trace** (0/24 Phase 5, 0/22 sprint) |
| F1 | yes | yes | always applicable | Fires often (15/24 Phase 5 primary evaluations) |
| F6 | yes | yes | always applicable | Fires almost always (23/24) |
| F5 | yes | yes | always applicable | Fires every single time this phase (24/24) — most reliable detector in the inventory |
| F2 | yes | yes | sometimes (precondition-dependent) | Meaningful rate (9/24) but also the most error-prone adapter (5/24 REPLAY_ERROR) |
| C3 | yes | yes | always applicable | **~29% of evaluations (7/24), not "every pool" as an earlier phase's own n=3 summary implied** — genuinely probabilistic, not deterministic (Phase 5 correction, CONFIRMED on n=24) |
| F4 | yes | yes | sometimes | Meaningful rate (11/24) |
| F3 | yes | yes | rare (13/24 NOT_APPLICABLE) | **Never detected in Phase 5's 8-pool sample (0/24)** — Phase 4's single natural-sampling detection (n=1, already flagged PRELIMINARY there) does not repeat. Treat as a one-off observation, not a reproducible capability, until/unless it recurs. |
| B2 | yes (adapter exists) | yes | sometimes (7/24 NOT_APPLICABLE) | **Never detected, any phase** — does not activate even on its own hand-scripted trigger (3/3 attempts, Phase 3) |
| C1 | yes | yes | **essentially never** (0/220 Phase 3, 0/24 Phase 5 — precondition shape has not occurred naturally in any sample taken so far) | none — not force-fit, correctly left NOT_APPLICABLE throughout |
| B3 | yes (adapter exists, Phase 3) | no (backlog) | — | Does not activate even on its own scripted trigger (3/3, Phase 3) — same unresolved problem as B2, distinct engineering blocker from B4-B6 |
| B4, B5, B6 | yes | **no — pure integration backlog, not a research gap** | activate reliably on their own scripted trigger | Not evaluated on natural traces; wiring them in is "a cheap engineering extension, not new research" (Phase 3's own characterization, re-confirmed by the next audit) |

## What this means for Phase 2 of the optimization sequence

The currently *usable* fault set for any new A/B/C-style comparison is effectively **6 faults
that actually fire on natural traces with any regularity**: F1, F5, F6, F2, F4, C3. B1, F3, B2, C1
are nominally "evaluable" (status is computed, not NOT_EVALUATED) but contribute essentially zero
discriminating signal at current sample sizes (B1: never detected; F3/B2/C1: detected 0 times in
24+ evaluations each). **CONFIRMED** from the per-fault tally above, built fresh from
Phase 5's raw per-evaluation records this phase (`data/unified_experimental_dataset.csv`'s
`detected_faults`/`applicable_faults` columns), not merely restated from a report.
