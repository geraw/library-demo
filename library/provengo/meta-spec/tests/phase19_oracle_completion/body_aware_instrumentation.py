"""
Phase 19 -- body-aware precondition/trigger/divergence/detection instrumentation for
C1 and C2, parallel to Phase 17's `precondition_trigger_instrumentation.py` but
comparing response BODIES via the new Phase 19 contract checks, not status codes.

RESEARCH / EXPERIMENTAL ARTIFACT ONLY. Does not modify
`precondition_trigger_instrumentation.py` -- that frozen Phase 17 module stays
untouched; this is a new, separate module for the two mutants it cannot classify
(status is identical for reference and mutant in both C1 and C2).

Design note on the classification taxonomy: for both C1 and C2, the "precondition"
and "trigger" coincide at the SAME event (the combined-filter GET for C1; the padded
create for C2) -- exactly as Phase 17's own catalog describes C2 ("Trigger: coincides
with the precondition") and as is operationally true for C1 (a combined-filter GET
request IS the one event that could reveal AND-vs-OR divergence; there is no earlier
separate "setup" step distinct from this event). Consequently
STATE_REACHED_TRIGGER_NOT_EXECUTED is not a reachable category for either family here
and is omitted from this module's taxonomy (not silently merged with another category
-- its absence is structural, not a measurement gap).

A further simplification, disclosed rather than hidden: for C1, "the genuine
precondition" (at least one loan matching only one of the two filters) is not detected
by a separate reconstruction step -- it falls out directly and provably from the check
function itself (`check_combined_loan_filter_subset`): an OR-mutant's result differs
from the reference's at a combined-filter event if and only if such a loan exists, so
replaying the trigger event against the mutant and checking the SAME body-contract
function used for detection is simultaneously the precondition test. This means
TRIGGER_EXECUTED_NO_DIVERGENCE here conflates "trigger occurred but no genuinely
distinguishing loan existed" with "trigger occurred, distinguishing loan existed, but
the mutant coincidentally matched" (the latter cannot occur for C1's deterministic OR
mutant, so the conflation is vacuous in practice, not swept under the rug).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
from replay_driver import reset_sut, replay_full_trace, ResetFailedError  # noqa: E402


class BodyFailureMode(str, Enum):
    STATE_NOT_REACHED = "STATE_NOT_REACHED"
    TRIGGER_EXECUTED_NO_DIVERGENCE = "TRIGGER_EXECUTED_NO_DIVERGENCE"
    DETECTED = "DETECTED"
    INVALID_BASELINE = "INVALID_BASELINE"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class BodyAwareDiagnosticSpec:
    name: str
    mutant_url: str
    find_trigger: Callable[[List[Any]], Optional[int]]
    check_fn: Callable[[str, str, Any, Optional[int], Any], List[str]]


@dataclass
class BodyDiagnosticResult:
    mutant_name: str
    mode: BodyFailureMode
    trigger_event_index: Optional[int] = None
    reference_violations: List[str] = None  # noqa: RUF012
    mutant_violations: List[str] = None  # noqa: RUF012
    note: str = ""


def diagnose_one_trace_body_aware(
    events: List[Any],
    ref_log: List[Any],
    spec: BodyAwareDiagnosticSpec,
) -> BodyDiagnosticResult:
    """Classify a single already-replayed-against-the-reference trace for one
    body-aware mutant spec. Caller supplies `ref_log` (one reference replay reused
    across both C1 and C2's diagnoses of the same trace, mirroring Phase 17's own
    reuse pattern)."""
    idx = spec.find_trigger(ref_log)
    if idx is None:
        return BodyDiagnosticResult(spec.name, BodyFailureMode.STATE_NOT_REACHED)

    if idx >= len(ref_log):
        return BodyDiagnosticResult(spec.name, BodyFailureMode.INCONCLUSIVE, note="trigger index beyond replay log")

    ref_detail = ref_log[idx].detail if hasattr(ref_log[idx], "detail") else {}
    ref_violations = spec.check_fn(
        ref_detail.get("method"), ref_detail.get("url"), ref_detail.get("sent_body"),
        ref_detail.get("actual_status"), ref_detail.get("actual_body"),
    )
    if ref_violations:
        return BodyDiagnosticResult(
            spec.name, BodyFailureMode.INVALID_BASELINE, trigger_event_index=idx,
            reference_violations=ref_violations,
            note="reference itself violates the contract check -- not a valid data point",
        )

    try:
        reset_sut(spec.mutant_url)
    except ResetFailedError as e:
        return BodyDiagnosticResult(spec.name, BodyFailureMode.INCONCLUSIVE, note=f"mutant reset failed: {e}")

    mut_log, _, _ = replay_full_trace(events[: idx + 1], spec.mutant_url)
    mut_detail = mut_log[idx].detail if idx < len(mut_log) and hasattr(mut_log[idx], "detail") else {}
    mut_violations = spec.check_fn(
        mut_detail.get("method"), mut_detail.get("url"), mut_detail.get("sent_body"),
        mut_detail.get("actual_status"), mut_detail.get("actual_body"),
    )

    if not mut_violations:
        return BodyDiagnosticResult(
            spec.name, BodyFailureMode.TRIGGER_EXECUTED_NO_DIVERGENCE, trigger_event_index=idx,
        )

    return BodyDiagnosticResult(
        spec.name, BodyFailureMode.DETECTED, trigger_event_index=idx,
        mutant_violations=mut_violations,
    )
