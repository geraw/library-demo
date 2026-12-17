"""Result contract for the v4 evaluator after the Stage 1.5.1 preflight."""

from collections import Counter

EVALUATOR_VERSION = "v4_14fault_plus_b3_evidence_2_b2_success_gated"  # Stage 4.52.1 Part 4: find_b2_chain_candidates now gates on expectedResponseCodes; bumped so no legacy ungated-B2 cache entry is ever reused.
EVIDENCE_SCHEMA_VERSION = "f1_c3_replay_diagnostics_v1"
FAULT_IDS = frozenset(
    ("B1", "B2", "B3", "B4", "B5", "B6",
     "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3")
)
SIX_STATUSES = frozenset(
    ("DETECTED", "NOT_DETECTED", "NOT_APPLICABLE",
     "NOT_EVALUATED", "REPLAY_ERROR", "ORACLE_ERROR")
)
UNRESOLVED_STATUSES = frozenset(("REPLAY_ERROR", "ORACLE_ERROR", "NOT_EVALUATED"))


def summarize_counts(counts):
    """A positive remains proven; a negative requires all applicable evidence."""
    if counts.get("DETECTED"):
        status = "DETECTED"
    elif counts.get("ORACLE_ERROR"):
        status = "ORACLE_ERROR"
    elif counts.get("REPLAY_ERROR"):
        status = "REPLAY_ERROR"
    elif counts.get("NOT_EVALUATED"):
        status = "NOT_EVALUATED"
    elif counts.get("NOT_DETECTED"):
        status = "NOT_DETECTED"
    else:
        status = "NOT_APPLICABLE"
    replay_failure = "none"
    if counts.get("REPLAY_ERROR"):
        replay_failure = (
            "partial" if counts.get("DETECTED") or counts.get("NOT_DETECTED")
            else "complete" if not (counts.get("ORACLE_ERROR") or counts.get("NOT_EVALUATED"))
            else "undetermined"
        )
    return status, {"trace_status_counts": counts, "replay_failure": replay_failure}


def valid_result(record, indices, *, reusable=False):
    """Check all faults and reconstruct each verdict from its trace evidence."""
    if not isinstance(record, dict) or record.get("fault_inventory_version") != EVALUATOR_VERSION:
        return False
    if ("evidence_schema_version" in record
            and record["evidence_schema_version"] != EVIDENCE_SCHEMA_VERSION):
        return False
    expected_indices = sorted(indices)
    if not expected_indices or record.get("indices") != expected_indices:
        return False
    statuses = record.get("status_by_fault")
    evidence = record.get("fault_evidence")
    if not isinstance(statuses, dict) or set(statuses) != FAULT_IDS:
        return False
    if not isinstance(evidence, dict) or set(evidence) != FAULT_IDS:
        return False
    if statuses["C2"] != "NOT_APPLICABLE":
        return False
    for fault in FAULT_IDS:
        detail = evidence[fault]
        counts = detail.get("trace_status_counts") if isinstance(detail, dict) else None
        if (
            not isinstance(counts, dict)
            or not set(counts) <= SIX_STATUSES
            or any(type(n) is not int or n <= 0 for n in counts.values())
            or sum(counts.values()) != len(expected_indices)
        ):
            return False
        if fault == "C2" and counts != {"NOT_APPLICABLE": len(expected_indices)}:
            return False
        status, expected_detail = summarize_counts(counts)
        if statuses[fault] != status or detail != expected_detail:
            return False
        if reusable and UNRESOLVED_STATUSES.intersection(counts):
            return False
    return True


def valid_diagnostics(record, pool_id, indices):
    """Check the new raw output, independently of historical verdict-only cache records."""
    if record.get("evidence_schema_version") != EVIDENCE_SCHEMA_VERSION:
        return False
    diagnostic = record.get("replay_diagnostics")
    if (not isinstance(diagnostic, dict) or diagnostic.get("pool_id") != pool_id
            or diagnostic.get("ensemble_indices") != indices):
        return False
    faults = diagnostic.get("faults")
    if not isinstance(faults, dict) or set(faults) != {"F1", "C3"}:
        return False
    for fault, rows in faults.items():
        if not isinstance(rows, list) or len(rows) != len(indices):
            return False
        statuses = Counter()
        for position, (slot, row) in enumerate(zip(indices, rows)):
            if (not isinstance(row, dict) or row.get("fault_id") != fault
                    or row.get("pool_slot") != slot or row.get("ensemble_position") != position
                    or not isinstance(row.get("trace_hash"), str) or not row["trace_hash"]
                    or not isinstance(row.get("status"), str) or row["status"] not in SIX_STATUSES
                    or not all(isinstance(row.get(arm), dict) for arm in ("healthy", "mutant"))):
                return False
            statuses[row["status"]] += 1
        if statuses != record["fault_evidence"][fault]["trace_status_counts"]:
            return False
    return True
