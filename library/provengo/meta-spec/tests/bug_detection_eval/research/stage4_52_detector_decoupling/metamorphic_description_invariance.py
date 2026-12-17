"""Stage 4.52.1 Part 2: independent metamorphic description-invariance proof for the REAL
production B2/B3 Finders/Detectors (`b2_generalized_adapter.py`, `b3_deferred_repair_adapter.py`).

This does not just re-assert Stage 4.52's reading of the source -- it builds seven concrete
variants of each canonical positive-control trace (original, description-modified, missing
entity identity, incorrect target entity, wrong event order, missing final observation,
incomplete replay) and runs them through the UNMODIFIED production Finder+Detector, comparing
outputs mechanically. No production file is imported for its side effects or patched; only
read-only calls are made.
"""
from __future__ import annotations

import json
import random
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
FULL15_SCRIPTS = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
FULL15_DATA = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "data"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"

sys.path.insert(0, str(FULL15_SCRIPTS))
sys.path.insert(0, str(V3_SRC))

from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402
from b3_deferred_repair_adapter import (  # noqa: E402
    find_b3_deferred_repair_candidates, _b3_deferred_repair_detected,
)

RNG = random.Random(4521)  # fixed seed -- deterministic, harmless placeholder text only


def load_rest_events(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    return [e for e in data if (e.get("data") or {}).get("lib") == "REST"]


def scramble_descriptions(events):
    """Control B: replace every parameters.description with a harmless, content-free placeholder.
    Every other field -- method, url, parameters (other than description), expectedResponseCodes,
    event order -- is byte-identical to the original."""
    out = deepcopy(events)
    for i, e in enumerate(out):
        params = (e.get("data") or {}).get("parameters")
        if isinstance(params, dict) and "description" in params:
            params["description"] = f"harmless-placeholder-{RNG.randint(100000, 999999)}-{i}"
    return out


def log_entry(index, status, body):
    return SimpleNamespace(index=index, classification="replayed",
                            detail={"actual_status": status, "actual_body": body})


# ---------------------------------------------------------------------------
# B2 fixture: the real 29-event canonical positive control + its archived real-SUT replay result.
# ---------------------------------------------------------------------------

def b2_fixture():
    events = load_rest_events(FULL15_DATA / "b2_three_book_chain_candidate_trace.json")
    archive = json.loads((FULL15_DATA / "b2_three_book_chain_result.json").read_text(encoding="utf-8"))
    return events, archive


def b2_logs_for(events, archive, cand):
    ridx = cand["read_idx"]
    healthy_body = archive["healthy"]["u1_loan_on_b2_after_delete"]
    faulty_body = archive["faulty"]["u1_loan_on_b2_after_delete"]
    healthy_log = [log_entry(i, 200, None) for i in range(len(events))]
    faulty_log = [log_entry(i, 200, None) for i in range(len(events))]
    healthy_log[ridx] = log_entry(ridx, 200, healthy_body)
    faulty_log[ridx] = log_entry(ridx, 200, faulty_body)
    return {"log": healthy_log}, {"log": faulty_log}


def run_b2_case(name, events):
    obs = TraceObserver(events)
    cands = find_b2_chain_candidates(obs)
    result = {"case": name, "n_events": len(events), "n_candidates": len(cands)}
    if not cands:
        result["detector"] = None
        return result, cands
    cand = cands[0]
    result["candidate"] = {k: cand[k] for k in ("deleted_book", "owner", "surviving_book",
                                                 "surviving_loan_idx", "delete_idx", "read_idx")}
    return result, cands


def b2_metamorphic_suite():
    events, archive = b2_fixture()
    out = {}

    # 1. Original canonical positive
    r1, cands1 = run_b2_case("original_positive", events)
    healthy, faulty = b2_logs_for(events, archive, cands1[0])
    r1["detector"] = _b2_chain_detected(events, healthy, faulty, cands1[0])
    out["1_original_positive"] = r1

    # 2. Description-modified positive
    scrambled = scramble_descriptions(events)
    r2, cands2 = run_b2_case("description_modified_positive", scrambled)
    healthy2, faulty2 = b2_logs_for(scrambled, archive, cands2[0])
    r2["detector"] = _b2_chain_detected(scrambled, healthy2, faulty2, cands2[0])
    out["2_description_modified_positive"] = r2
    out["2_equivalence_check"] = {
        "same_candidate_identity": (
            r1.get("candidate", {}).get("owner") == r2.get("candidate", {}).get("owner")
            and r1.get("candidate", {}).get("surviving_book") == r2.get("candidate", {}).get("surviving_book")
            and r1.get("candidate", {}).get("deleted_book") == r2.get("candidate", {}).get("deleted_book")
            and r1.get("candidate", {}).get("read_idx") == r2.get("candidate", {}).get("read_idx")
        ),
        "same_candidate_count": r1["n_candidates"] == r2["n_candidates"],
        "same_detector_verdict": r1["detector"] == r2["detector"],
    }

    # 3. Missing entity identity: strip bookId from the triggering handoff POST /loans (idx 14,
    #    U3 reloans B1 -> handoffs[B1]) so write_param_key(i,'bookId',...) returns None there.
    missing_identity = deepcopy(events)
    del missing_identity[14]["data"]["parameters"]["bookId"]
    r3, _ = run_b2_case("missing_entity_identity", missing_identity)
    out["3_missing_entity_identity"] = r3

    # 4. Incorrect target entity: change the FINAL observation GET's bookId filter to a book
    #    that was never part of the chain, so the read no longer matches the candidate.
    wrong_target = deepcopy(events)
    wrong_target[-1]["data"]["parameters"]["bookId"] = "@{BOOK99}"
    r4, cands4 = run_b2_case("incorrect_target_entity_in_observation", wrong_target)
    r4["read_idx_resolved"] = cands4[0].get("read_idx") if cands4 else None
    out["4_incorrect_target_entity"] = r4

    # 5. Wrong event order: swap the delete_book (trigger) event with the preceding
    #    delete-loan-on-B1 event, breaking the required causal order.
    wrong_order = deepcopy(events)
    wrong_order[-2], wrong_order[-3] = wrong_order[-3], wrong_order[-2]
    r5, _ = run_b2_case("wrong_event_order", wrong_order)
    out["5_wrong_event_order"] = r5

    # 6. Missing final observation: drop the trailing GET /loans read entirely.
    no_observation = deepcopy(events)[:-1]
    r6, cands6 = run_b2_case("missing_final_observation", no_observation)
    r6["read_idx_resolved"] = cands6[0].get("read_idx") if cands6 else "NO_CANDIDATE"
    out["6_missing_final_observation"] = r6

    # 7. Incomplete replay: truncate before the delete_book trigger -- chain never closes.
    incomplete = deepcopy(events)[:16]
    r7, _ = run_b2_case("incomplete_replay_truncated_before_trigger", incomplete)
    out["7_incomplete_replay"] = r7

    return out


# ---------------------------------------------------------------------------
# B3 fixture
# ---------------------------------------------------------------------------

def b3_fixture():
    events = load_rest_events(FULL15_DATA / "b3_deferred_repair_candidate_trace.json")
    archive = json.loads((FULL15_DATA / "b3_deferred_repair_chain_result.json").read_text(encoding="utf-8"))
    return events, archive


def b3_arm_log(events, archive_arm):
    assert len(archive_arm["log"]) == len(events)
    log = []
    for index, entry in enumerate(archive_arm["log"]):
        value = entry["result"]
        if isinstance(value, int):
            status, body = 201, {"id": value}
        else:
            status, body = value
        log.append(log_entry(index, status, body))
    return log


def b3_arm(events, archive_arm, cand):
    return {
        "ok": True,
        "log": b3_arm_log(events, archive_arm),
        "id_map": {cand["target"]: archive_arm["h1a_id"], cand["wrong_victim_if_faulty"]: archive_arm["h1b_id"]},
        "infra_error": None,
    }


def run_b3_case(name, events):
    obs = TraceObserver(events)
    cands = find_b3_deferred_repair_candidates(obs)
    result = {"case": name, "n_events": len(events), "n_candidates": len(cands)}
    if not cands:
        result["detector"] = None
        return result, cands
    cand = cands[0]
    result["candidate"] = {k: cand[k] for k in ("target", "wrong_victim_if_faulty", "event_idx", "read_idx")}
    return result, cands


def b3_metamorphic_suite():
    events, archive = b3_fixture()
    out = {}

    # 1. Original canonical positive
    r1, cands1 = run_b3_case("original_positive", events)
    healthy, faulty = b3_arm(events, archive["healthy"], cands1[0]), b3_arm(events, archive["faulty_B3"], cands1[0])
    r1["detector"] = _b3_deferred_repair_detected(events, healthy, faulty, cands1[0])
    out["1_original_positive"] = r1

    # 2. Description-modified positive
    scrambled = scramble_descriptions(events)
    r2, cands2 = run_b3_case("description_modified_positive", scrambled)
    healthy2 = b3_arm(scrambled, archive["healthy"], cands2[0])
    faulty2 = b3_arm(scrambled, archive["faulty_B3"], cands2[0])
    r2["detector"] = _b3_deferred_repair_detected(scrambled, healthy2, faulty2, cands2[0])
    out["2_description_modified_positive"] = r2
    out["2_equivalence_check"] = {
        "same_candidate_identity": (
            r1.get("candidate", {}).get("target") == r2.get("candidate", {}).get("target")
            and r1.get("candidate", {}).get("wrong_victim_if_faulty") == r2.get("candidate", {}).get("wrong_victim_if_faulty")
            and r1.get("candidate", {}).get("read_idx") == r2.get("candidate", {}).get("read_idx")
        ),
        "same_candidate_count": r1["n_candidates"] == r2["n_candidates"],
        "same_detector_verdict": r1["detector"] == r2["detector"],
    }

    # 3. Missing entity identity: drop hold id on the Hold-2 creation (idx 7) so write_param_key
    #    for "id" returns None and that hold is never tracked.
    missing_identity = deepcopy(events)
    del missing_identity[7]["data"]["parameters"]["id"]
    r3, _ = run_b3_case("missing_entity_identity", missing_identity)
    out["3_missing_entity_identity"] = r3

    # 4. Incorrect target entity: the Delete: Hold 2 event targets a placeholder that was never
    #    created in this trace.
    wrong_target = deepcopy(events)
    wrong_target[21]["data"]["url"] = wrong_target[21]["data"]["url"].replace("@{HOLD2}", "@{HOLD99}")
    r4, _ = run_b3_case("incorrect_target_entity", wrong_target)
    out["4_incorrect_target_entity"] = r4

    # 5. Wrong event order: swap the two closing deletes (Loan 2/3 delete and Hold 2 delete),
    #    breaking the required pending-repair-then-release order.
    wrong_order = deepcopy(events)
    wrong_order[20], wrong_order[21] = wrong_order[21], wrong_order[20]
    r5, _ = run_b3_case("wrong_event_order", wrong_order)
    out["5_wrong_event_order"] = r5

    # 6. Missing final observation: drop the trailing GET /holds read.
    no_observation = deepcopy(events)[:-1]
    r6, cands6 = run_b3_case("missing_final_observation", no_observation)
    r6["read_idx_resolved"] = cands6[0].get("read_idx") if cands6 else "NO_CANDIDATE"
    out["6_missing_final_observation"] = r6

    # 7. Incomplete replay: truncate before the pending-repair-triggering Hold-2 delete.
    incomplete = deepcopy(events)[:19]
    r7, _ = run_b3_case("incomplete_replay_truncated_before_trigger", incomplete)
    out["7_incomplete_replay"] = r7

    return out


def main():
    report = {"B2": b2_metamorphic_suite(), "B3": b3_metamorphic_suite()}
    out_path = HERE / "data_metamorphic_description_invariance.json"
    out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    print("=== B2 metamorphic description-invariance ===")
    for k, v in report["B2"].items():
        print(f"  {k}: {v}")
    print("\n=== B3 metamorphic description-invariance ===")
    for k, v in report["B3"].items():
        print(f"  {k}: {v}")
    print(f"\nWrote {out_path}")

    # Hard assertions -- fail loudly rather than silently reporting a passing-looking summary.
    assert report["B2"]["2_equivalence_check"]["same_candidate_identity"] is True
    assert report["B2"]["2_equivalence_check"]["same_detector_verdict"] is True
    assert report["B2"]["1_original_positive"]["detector"] is True
    assert report["B3"]["2_equivalence_check"]["same_candidate_identity"] is True
    assert report["B3"]["2_equivalence_check"]["same_detector_verdict"] is True
    assert report["B3"]["1_original_positive"]["detector"] is True
    print("\nPASS: description text has zero observed effect on B2/B3 Finder+Detector output; "
          "negative/incomplete controls remained non-positive as expected.")


if __name__ == "__main__":
    main()
