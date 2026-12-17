"""Stage 1.4 section 4: real, executable deduplication tests. Uses the real indexed cache
(built from real historical files) plus synthetic records for scenarios that need a controlled
setup the real data doesn't happen to exercise."""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay_cache import ReplayCache, canonical_key  # noqa: E402

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append((name, detail))
    print(("PASS" if cond else "FAIL"), "-", name, ("::" + detail if detail and not cond else ""))


def main():
    c = ReplayCache()

    # 1. Identical pool + identical trace indices -> cache hit.
    #    Use a real entry already in the index.
    real_key = next(iter(c.entries))
    rec = c.entries[real_key]
    hit = c.get(rec["pool_id"], rec["indices"], rec["fault_inventory_version"])
    check("1_identical_pool_and_indices_is_hit", hit is not None and hit["status_by_fault"] == rec["status_by_fault"])

    # 2. Different trace ORDERING with identical canonical (sorted) indices -> still a hit.
    reordered = list(reversed(rec["indices"]))
    hit2 = c.get(rec["pool_id"], reordered, rec["fault_inventory_version"])
    check("2_reordered_indices_same_canonical_set_is_hit", hit2 is not None and hit2["status_by_fault"] == rec["status_by_fault"],
          f"orig={rec['indices']} reordered={reordered}")

    # 3. Different pool identity -> cache miss (even with identical indices + version).
    miss_pool = c.get("pool_this_pool_id_does_not_exist_999", rec["indices"], rec["fault_inventory_version"])
    check("3_different_pool_identity_is_miss", miss_pool is None)

    # 4. Different Ensemble membership (different indices, same pool) -> cache miss.
    different_membership = [i + 1000 for i in rec["indices"]]  # guaranteed not to exist
    miss_membership = c.get(rec["pool_id"], different_membership, rec["fault_inventory_version"])
    check("4_different_ensemble_membership_is_miss", miss_membership is None)

    # 5. Different evaluator version -> cannot silently reuse incompatible results.
    #    Same pool+indices, but request the LEGACY schema version instead of the real tag.
    miss_version = c.get(rec["pool_id"], rec["indices"], "some_other_evaluator_version_v99")
    check("5_different_evaluator_version_cannot_silently_reuse", miss_version is None)

    # 6. Different fault inventories cannot silently reuse incompatible results.
    #    Concretely: a key that legitimately exists ONLY under the legacy 10-fault version must
    #    NOT be returned when the caller asks for the current 14-fault version, even same pool+indices.
    legacy_keys = [k for k, v in c.entries.items() if v["fault_inventory_version"] == "phase6_legacy_10fault_untagged"]
    if legacy_keys:
        lk = legacy_keys[0]
        lv = c.entries[lk]
        should_miss = c.get(lv["pool_id"], lv["indices"], "v4_14fault_plus_b3")
        check("6_legacy_entry_not_reused_for_current_schema_request", should_miss is None,
              f"pool={lv['pool_id']} indices={lv['indices']}")
    else:
        check("6_legacy_entry_not_reused_for_current_schema_request", False, "no legacy entries found to test with")

    # 7. Incomplete cached results are rejected (never indexed, never returned).
    #    We know from indexing that 14 Phase 6 entries had status_by_fault=null -- confirm NONE
    #    of those 14 made it into c.entries (the valid, servable index).
    incomplete_in_invalid = len(c.invalid) == 14
    incomplete_leaked_into_valid = any(
        v is None for v in (e.get("status_by_fault") for e in c.entries.values())
    )
    check("7_incomplete_results_rejected_not_indexed", incomplete_in_invalid and not incomplete_leaked_into_valid,
          f"invalid_count={len(c.invalid)} any_null_in_valid={incomplete_leaked_into_valid}")

    # 8. Interrupted writes cannot produce apparently valid partial records.
    #    Simulate: call put() with a status_by_fault missing a key value that's not a valid status
    #    (an "interrupted"/garbage write) -- must be refused, not silently accepted.
    bad_write_accepted = c.put("pool_synthetic_test", [0, 1, 2], "v4_14fault_plus_b3",
                                {"B1": "DETECTED", "F1": None}, source="synthetic_test_8")  # noqa
    check("8_interrupted_or_garbage_write_refused", bad_write_accepted is False)
    # And a genuinely complete synthetic write IS accepted and then retrievable (positive control
    # for the same mechanism, so test 8's "refused" isn't vacuously true because put() is broken).
    good_write_accepted = c.put("pool_synthetic_test", [0, 1, 2], "v4_14fault_plus_b3",
                                 {f: "NOT_APPLICABLE" for f in ["B1", "B2", "B3", "B4", "B5", "B6",
                                                                 "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C3"]},
                                 source="synthetic_test_8_positive_control")
    retrieved = c.get("pool_synthetic_test", [2, 1, 0], "v4_14fault_plus_b3")  # also exercises reordering
    check("8b_positive_control_complete_write_then_hit", good_write_accepted and retrieved is not None)

    # 9. Concurrent duplicate requests cannot launch duplicate replays.
    #    try_lock() must succeed exactly once for a given key until release() is called.
    first = c.try_lock("pool_synthetic_lock_test", [5, 6, 7], "v4_14fault_plus_b3")
    second = c.try_lock("pool_synthetic_lock_test", [7, 6, 5], "v4_14fault_plus_b3")  # same canonical key, reordered
    c.release("pool_synthetic_lock_test", [5, 6, 7], "v4_14fault_plus_b3")
    third_after_release = c.try_lock("pool_synthetic_lock_test", [5, 6, 7], "v4_14fault_plus_b3")
    check("9_concurrent_duplicate_request_blocked_then_allowed_after_release",
          first is True and second is False and third_after_release is True)
    c.release("pool_synthetic_lock_test", [5, 6, 7], "v4_14fault_plus_b3")

    print()
    print(f"TOTAL={len(PASS) + len(FAIL)} PASSED={len(PASS)} FAILED={len(FAIL)}")
    if FAIL:
        print("FAILURES:", FAIL)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
