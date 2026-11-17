"""
Phase 17 Section 5 -- generic precondition/trigger/divergence/detection instrumentation.

RESEARCH / EXPERIMENTAL ARTIFACT ONLY. Generalizes Phase 16's one-off
`n2_n3_failure_mode_audit.py` script into a reusable module that any future mutant can
plug into, instead of requiring a dedicated re-audit script after the fact (this was
Phase 16's own Section K2 recommendation).

Independence from feature coverage (task Section 5's explicit requirement): this module
never imports or reads anything from phase14b_features/ (the 13 suspicious / 5 basic
State Features). It operates purely on a replayed trace's REST event log -- the same
reference-SUT replay log `mutation_pilot.replay_driver.replay_full_trace` already
produces -- and a per-mutant "diagnostic spec" supplied by the caller. Output
classification never feeds back into ensemble selection; it is read-only diagnostic
output.

Classification taxonomy (task Section 5, 7 categories):
    STATE_NOT_REACHED
    STATE_REACHED_TRIGGER_NOT_EXECUTED
    TRIGGER_EXECUTED_NO_DIVERGENCE
    DIVERGENCE_NOT_OBSERVED_BY_ORACLE
    DETECTED
    INVALID_BASELINE
    INCONCLUSIVE

A caller supplies a `MutantDiagnosticSpec`:
    - precondition_scan(events, ref_log) -> Optional[PreconditionInfo]
        Returns None if the precondition was never established in this trace, else an
        object carrying at least a `trigger_event_index` (the index of the event that,
        if executed, would exercise the fault) PLUS enough information for the caller's
        own divergence check to know what "correct" looks like.
    - oracle_expected_reference_status: the status the REFERENCE SUT must return at the
      trigger index for the baseline to be considered valid (if the reference itself
      doesn't behave as expected, the whole trace is INVALID_BASELINE for this mutant,
      not a real data point).
    - oracle_divergence_check(ref_status, mut_status) -> bool
        True iff the mutant's status differs from the reference's in the way this
        mutant's design predicts a defect would manifest.

This module intentionally stays SUT-agnostic beyond "replay the trigger index against
both URLs and compare resulting statuses" -- it does not special-case N1/N2/N3 by name.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
from replay_driver import load_trace, reset_sut, replay_full_trace, http_request, ResetFailedError  # noqa: E402


class FailureMode(str, Enum):
    STATE_NOT_REACHED = "STATE_NOT_REACHED"
    STATE_REACHED_TRIGGER_NOT_EXECUTED = "STATE_REACHED_TRIGGER_NOT_EXECUTED"
    TRIGGER_EXECUTED_NO_DIVERGENCE = "TRIGGER_EXECUTED_NO_DIVERGENCE"
    DIVERGENCE_NOT_OBSERVED_BY_ORACLE = "DIVERGENCE_NOT_OBSERVED_BY_ORACLE"
    DETECTED = "DETECTED"
    INVALID_BASELINE = "INVALID_BASELINE"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass
class PreconditionInfo:
    """What a mutant's own `precondition_scan` callback reports once it finds the
    state it needs. `trigger_event_index` may equal the precondition's own event index
    when precondition and trigger coincide (e.g. N1, where the fault-triggering create
    IS the precondition); for mutants where the precondition is established earlier and
    a LATER event exercises it (e.g. N2's delete-then-recreate), the two indices differ
    and `trigger_event_index` may be None if no qualifying later event exists in this
    trace (-> STATE_REACHED_TRIGGER_NOT_EXECUTED)."""
    precondition_event_index: int
    trigger_event_index: Optional[int]
    context: Dict[str, Any] = None  # noqa: RUF012 (dataclass default handled by caller)


@dataclass
class MutantDiagnosticSpec:
    name: str
    mutant_url: str
    precondition_scan: Callable[[List[Any], List[Any]], Optional[PreconditionInfo]]
    expected_reference_status_at_trigger: int
    is_divergence: Callable[[Optional[int], Optional[int]], bool]


@dataclass
class DiagnosticResult:
    mutant_name: str
    mode: FailureMode
    precondition_event_index: Optional[int] = None
    trigger_event_index: Optional[int] = None
    reference_status_at_trigger: Optional[int] = None
    mutant_status_at_trigger: Optional[int] = None
    note: str = ""


def diagnose_one_trace(
    events: List[Any],
    ref_log: List[Any],
    spec: MutantDiagnosticSpec,
) -> DiagnosticResult:
    """Classify a single already-replayed (against the REFERENCE) trace for one mutant's
    diagnostic spec. Does NOT itself replay against the reference -- caller supplies
    `ref_log` so that one reference replay can be reused across multiple mutants'
    diagnoses of the same trace (avoids N redundant reference replays for N mutants)."""
    info = spec.precondition_scan(events, ref_log)
    if info is None:
        return DiagnosticResult(spec.name, FailureMode.STATE_NOT_REACHED)

    if info.trigger_event_index is None:
        return DiagnosticResult(
            spec.name,
            FailureMode.STATE_REACHED_TRIGGER_NOT_EXECUTED,
            precondition_event_index=info.precondition_event_index,
        )

    ti = info.trigger_event_index
    if ti >= len(ref_log):
        return DiagnosticResult(spec.name, FailureMode.INCONCLUSIVE, note="trigger index beyond replay log")

    ref_detail = ref_log[ti].detail if hasattr(ref_log[ti], "detail") else {}
    ref_status = ref_detail.get("actual_status")

    if ref_status != spec.expected_reference_status_at_trigger:
        return DiagnosticResult(
            spec.name, FailureMode.INVALID_BASELINE,
            precondition_event_index=info.precondition_event_index,
            trigger_event_index=ti, reference_status_at_trigger=ref_status,
            note=f"reference did not return expected {spec.expected_reference_status_at_trigger} at trigger",
        )

    # Replay the SAME trace's events up to and including the trigger against the mutant,
    # to observe its status at the trigger index under identical preceding history.
    try:
        reset_sut(spec.mutant_url)
    except ResetFailedError as e:
        return DiagnosticResult(spec.name, FailureMode.INCONCLUSIVE, note=f"mutant reset failed: {e}")

    mut_log, _, _ = replay_full_trace(events[: ti + 1], spec.mutant_url)
    mut_status = mut_log[ti].detail.get("actual_status") if ti < len(mut_log) else None

    if not spec.is_divergence(ref_status, mut_status):
        return DiagnosticResult(
            spec.name, FailureMode.TRIGGER_EXECUTED_NO_DIVERGENCE,
            precondition_event_index=info.precondition_event_index, trigger_event_index=ti,
            reference_status_at_trigger=ref_status, mutant_status_at_trigger=mut_status,
        )

    # A genuine status-code divergence occurred. This project's oracle (status-code-only,
    # Section G/baseline) by construction DOES observe a status-code divergence -- so this
    # reaches DETECTED, not DIVERGENCE_NOT_OBSERVED_BY_ORACLE. The latter category is
    # reachable only for a hypothetical body-only-divergence mutant under the historical
    # oracle mode (see contract_aware_oracle.py's HISTORICAL_STATUS_ONLY vs CONTRACT_AWARE
    # distinction) -- demonstrated separately in test_contract_aware_oracle.py, not here,
    # since none of N1/N2/N3 are body-only defects.
    return DiagnosticResult(
        spec.name, FailureMode.DETECTED,
        precondition_event_index=info.precondition_event_index, trigger_event_index=ti,
        reference_status_at_trigger=ref_status, mutant_status_at_trigger=mut_status,
    )
