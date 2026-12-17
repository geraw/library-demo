"""Stage 1.4.1 Section 4: the 12 required operational tests, executed for real against the
NEWLY-INTEGRATED cached_evaluate_v4 path (not just Stage 1.4's standalone ReplayCache module).
Items already proven correct by Stage 1.4's own 10/10 passing test_dedup.py are re-exercised here
through the new integration path where that's meaningful, and explicitly cited as reused where a
fresh re-test of the identical primitive would add nothing.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE14_SCRIPTS = HERE.parents[1] / "stage1_4_cache_infrastructure" / "scripts"
sys.path.insert(0, str(STAGE14_SCRIPTS))
sys.path.insert(0, str(HERE))

from replay_cache import ReplayCache, canonical_key  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache, FAULT_INVENTORY_VERSION  # noqa: E402
from timeout_runner import run_with_timeout  # noqa: E402
from batch_runner import run_batch, _load_checkpoint_keys  # noqa: E402

PY_EXE = r"C:\Users\layan\AppData\Local\Programs\Python\Python314\python.exe"
POOL_DIR = HERE.parents[1] / "overnight_research_campaign" / "data" / "pools"

ALL15 = {"B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3"}
SIX_STATUSES = {"DETECTED", "NOT_DETECTED", "NOT_APPLICABLE", "NOT_EVALUATED", "REPLAY_ERROR", "ORACLE_ERROR"}

results = []


def check(name: str, cond: bool, detail: str = ""):
    results.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL") + f" - {name}" + (f"  ({detail})" if detail and not cond else ""))


def main():
    cache = ReplayCache()

    # Item 1: identical ensemble requests reuse cached results.
    r1 = evaluate_with_cache(cache, str(POOL_DIR / "pool_0.json"), "pool_0", [0, 1, 2, 3, 4], label="t1a")
    r2 = evaluate_with_cache(cache, str(POOL_DIR / "pool_0.json"), "pool_0", [0, 1, 2, 3, 4], label="t1b")
    check("1_identical_request_reuses_cache", r1.get("cache_hit") is True and r2.get("cache_hit") is True
          and r1["status_by_fault"] == r2["status_by_fault"])

    # Item 2: different pools cannot collide.
    r3 = evaluate_with_cache(cache, str(POOL_DIR / "pool_1.json"), "pool_1", [0, 1, 2, 3, 4], label="t2")
    check("2_different_pool_identity_is_distinct", canonical_key("pool_0", [0, 1, 2, 3, 4], FAULT_INVENTORY_VERSION)
          != canonical_key("pool_1", [0, 1, 2, 3, 4], FAULT_INVENTORY_VERSION)
          and r3.get("pool_id") == "pool_1")

    # Item 3: different ensemble membership cannot collide -- confirm a genuinely different
    # index-set for an already-cached pool is a structural MISS (checked via cache.get() directly,
    # NOT via evaluate_with_cache, so this test never launches a real SUT replay).
    # NOTE: [0,1,2,3,6] was tried first and turned out to ALSO be a real cached combo (the Phase-9
    # retest's config-A selection for pool_0 happened to pick exactly that index set) -- correctly
    # confirming the cache's behavior is right, not a bug. [0,1,2,3,5] was verified (by exhaustive
    # enumeration against all 52 compatible entries) to be genuinely absent, so it's used here.
    miss_probe = cache.get("pool_0", [0, 1, 2, 3, 5], FAULT_INVENTORY_VERSION)
    check("3_different_ensemble_membership_is_miss", miss_probe is None)

    # Item 4: different evaluator versions cannot collide -- a legacy-schema key for the same
    # pool+indices must never be returned for a v4 request, and vice versa. Phase 6's legacy
    # cache uses a disjoint pool-label scheme (p4_pool_N / v4_pool_N / v5_pool_N), so this is also
    # checked at the canonical-key level: the version string is baked into the key itself.
    v4_key = canonical_key("pool_0", [0, 1, 2, 3, 4], FAULT_INVENTORY_VERSION)
    legacy_key = canonical_key("pool_0", [0, 1, 2, 3, 4], "phase6_legacy_10fault_untagged")
    check("4_different_evaluator_version_cannot_collide", v4_key != legacy_key
          and cache.get("pool_0", [0, 1, 2, 3, 4], "phase6_legacy_10fault_untagged") is None)

    # Item 5: incomplete cache entries are rejected.
    put_ok = cache.put("pool_99_synthetic", [0, 1], FAULT_INVENTORY_VERSION, {"B1": None}, source="synthetic")
    check("5_incomplete_cache_entry_rejected", put_ok is False)

    # Item 6: concurrent duplicate requests cannot launch duplicate work.
    locked = cache.try_lock("pool_99_synthetic", [9, 9], FAULT_INVENTORY_VERSION)
    locked_again = cache.try_lock("pool_99_synthetic", [9, 9], FAULT_INVENTORY_VERSION)
    cache.release("pool_99_synthetic", [9, 9], FAULT_INVENTORY_VERSION)
    locked_after_release = cache.try_lock("pool_99_synthetic", [9, 9], FAULT_INVENTORY_VERSION)
    cache.release("pool_99_synthetic", [9, 9], FAULT_INVENTORY_VERSION)
    check("6_concurrent_duplicate_request_blocked_then_allowed", locked is True and locked_again is False
          and locked_after_release is True)

    # Item 7: interrupted writes recover safely -- simulate a crash BETWEEN the temp-file write
    # and the atomic os.replace() by monkeypatching os.replace to raise once, and confirm the
    # real index file on disk is untouched (still whatever it was before the attempted write),
    # not a half-written/corrupted file.
    import os as os_mod
    index_path = cache.__class__.__module__  # noop, just to keep import used
    from replay_cache import INDEX_PATH
    before = INDEX_PATH.read_text(encoding="utf-8") if INDEX_PATH.exists() else None
    real_replace = os_mod.replace
    def _boom(*a, **kw):
        raise OSError("simulated crash mid-write")
    os_mod.replace = _boom
    crashed = False
    try:
        cache.put("pool_98_synthetic", [1, 2], FAULT_INVENTORY_VERSION, {"B1": "DETECTED"}, source="synthetic_crash")
    except OSError:
        crashed = True
    finally:
        os_mod.replace = real_replace
    after = INDEX_PATH.read_text(encoding="utf-8") if INDEX_PATH.exists() else None
    check("7_interrupted_write_does_not_corrupt_index", crashed and before == after,
          detail="index file byte-identical before/after the simulated crash")

    # Item 8: outer timeouts terminate the full process tree (parent AND child), proven with a
    # real child process, not just the immediate subprocess handle.
    with tempfile.TemporaryDirectory() as td:
        marker = Path(td) / "marker.txt"
        tr = run_with_timeout([PY_EXE, str(HERE / "_synthetic_slow_with_child.py"), str(marker), "30"], timeout_s=3)
        import psutil
        tree_dead = True
        if marker.exists():
            pids = [int(x) for x in marker.read_text().split(",")]
            for pid in pids:
                if psutil.pid_exists(pid):
                    tree_dead = False
        check("8_outer_timeout_kills_full_process_tree", tr.outcome == "TIMEOUT" and len(tr.killed_pids) == 2 and tree_dead,
              detail=f"outcome={tr.outcome} killed={tr.killed_pids} tree_dead={tree_dead}")

    # Items 9 & 10: completed results survive interruption; resumption does not repeat completed
    # compatible work. Real batch run, real simulated interruption (checkpoint truncation), real
    # resume -- all using existing cache-hit data only, zero new SUT replay launched.
    with tempfile.TemporaryDirectory() as td:
        manifest = [
            {"pool_path": str(POOL_DIR / "pool_2.json"), "pool_id": "pool_2", "indices": [0, 1, 2, 3, 4], "label": "op9a"},
            {"pool_path": str(POOL_DIR / "pool_3.json"), "pool_id": "pool_3", "indices": [0, 1, 2, 3, 4], "label": "op9b"},
            {"pool_path": str(POOL_DIR / "pool_5.json"), "pool_id": "pool_5", "indices": [0, 1, 2, 3, 4], "label": "op9c"},
        ]
        ckpt = Path(td) / "ckpt.jsonl"
        stats1 = run_batch(manifest, ckpt, cache)
        lines_after_full_run = ckpt.read_text(encoding="utf-8").splitlines()
        # Simulate interruption: truncate to first request only.
        ckpt.write_text(lines_after_full_run[0] + "\n", encoding="utf-8")
        survived = _load_checkpoint_keys(ckpt)
        check("9_completed_results_survive_interruption", len(survived) == 1,
              detail=f"survived={len(survived)} expected=1")
        stats2 = run_batch(manifest, ckpt, cache)
        check("10_resumption_does_not_repeat_completed_work", stats2["skipped_already_done"] == 1
              and stats2["processed_this_run"] == 2, detail=str(stats2))

    # Items 11 & 12: all 15 fault identifiers represented; every status within the six-status
    # vocabulary; C2 specifically NOT_APPLICABLE -- checked on the real integrated-path result
    # from Item 1, not a synthetic stand-in.
    sbf = r1["status_by_fault"]
    check("11_all_15_fault_identifiers_represented", set(sbf.keys()) == ALL15, detail=f"got={sorted(sbf.keys())}")
    check("12_every_status_within_six_status_vocabulary", all(v in SIX_STATUSES for v in sbf.values())
          and sbf.get("C2") == "NOT_APPLICABLE")

    total = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\nTOTAL={total} PASSED={passed} FAILED={total - passed}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
