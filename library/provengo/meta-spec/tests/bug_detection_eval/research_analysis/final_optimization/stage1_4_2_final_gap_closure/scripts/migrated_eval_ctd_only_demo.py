"""Stage 1.4.2 Section 2 (Gap A): a REAL migration demonstration of
overnight_research_campaign/scripts/eval_ctd_only.py's core replay-invocation step onto the
shared cached_evaluate_v4.evaluate_with_cache() path, proven against a REAL historical combo
(pool_10, indices [0,1,2,3,7] -- the CTD-only selection every one of the 8 real ranking functions
also happened to agree on for that pool, per the overnight campaign's own CTD_STATE_INTERACTION.md).

This file does NOT edit eval_ctd_only.py in place (that script's own ad-hoc `already_cached()`
scan is left untouched, since it already produced real, correct historical results that must not
be altered) -- it demonstrates the migration pattern as a drop-in replacement for that script's
raw `subprocess.run([... V4_EVAL ...])` call, and proves the replacement is behavior-preserving on
real data: identical status_by_fault, and (the actual improvement) a cache HIT with zero new
subprocess spawned, instead of eval_ctd_only.py's own narrower two-subdirectory scan.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))

from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache, FAULT_INVENTORY_VERSION  # noqa: E402

POOL_ID = "pool_10"
INDICES = [0, 1, 2, 3, 7]
POOL_PATH = FO / "overnight_research_campaign" / "data" / "pools" / "pool_10.json"
HISTORICAL_OUT = FO / "overnight_research_campaign" / "data" / "ctd_only_eval" / "pool_10.json"


def main():
    historical = json.loads(HISTORICAL_OUT.read_text(encoding="utf-8"))
    assert historical["indices"] == INDICES, "sanity check: demo combo must match the real historical record"

    cache = ReplayCache()
    before_hits, before_misses = cache.hits, cache.misses

    result = evaluate_with_cache(cache, str(POOL_PATH), POOL_ID, INDICES,
                                  label="stage1_4_2_migration_demo")

    report = {
        "migration_target": "overnight_research_campaign/scripts/eval_ctd_only.py",
        "demo_combo": {"pool_id": POOL_ID, "indices": INDICES},
        "cache_hit": result.get("cache_hit"),
        "hits_delta": cache.hits - before_hits,
        "misses_delta": cache.misses - before_misses,
        "status_by_fault_matches_historical_file": result.get("status_by_fault") == historical.get("status_by_fault"),
        "subprocess_spawned": not result.get("cache_hit", False),
        "all_15_faults_present": set(result.get("status_by_fault", {}).keys()) == {
            "B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3"},
        "c2_status": result.get("status_by_fault", {}).get("C2"),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    main()
