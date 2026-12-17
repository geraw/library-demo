"""Stage 1.4.2 Section 5, items 13-14 (new this session; items 1-12 are reused unchanged from
Stage 1.4.1's operational_tests.py, re-run and reconfirmed 12/12 passing, not repeated here)."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))
from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache, FAULT_INVENTORY_VERSION  # noqa: E402

RUNNERS_NOT_RETROFITTED = {
    "corrected_ranking_state_optimization": ["select_corrected_phase9.js", "select_new_candidate_formula.js"],
    "final_state_feature_selection": ["exhaustive_subset_sweep.js", "frequency_and_correlation.js",
                                       "targeted_configs_analysis.js", "validate_observability_full_matrix.py"],
    "stage1_state_feature_correctness": ["frequency_count_agreement.py", "section9_targeted_masks.js"],
}

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL") + f" - {name}" + (f"  ({detail})" if detail else ""))


def main():
    # Item 13: the one runner classified "requires migration" (eval_ctd_only.py's pattern) has a
    # real, proven, cache-integrated path -- re-run the migration demo's own assertion here as a
    # formal test rather than only a standalone script.
    cache = ReplayCache()
    pool_path = FO / "overnight_research_campaign" / "data" / "pools" / "pool_10.json"
    historical = json.loads((FO / "overnight_research_campaign" / "data" / "ctd_only_eval" / "pool_10.json")
                             .read_text(encoding="utf-8"))
    result = evaluate_with_cache(cache, str(pool_path), "pool_10", [0, 1, 2, 3, 7], label="test13")
    check("13_migrated_runner_pattern_uses_shared_cache",
          result.get("cache_hit") is True and result.get("status_by_fault") == historical["status_by_fault"],
          "eval_ctd_only.py's migration target: real cache hit, status_by_fault matches historical record exactly")

    # Item 14: the 3 historical-only runners cannot accidentally be invoked as current evaluators
    # -- verified structurally: none of their source files reference replay_cache.py's put()/
    # ReplayCache or evaluate_selected_ensemble_v4.py at all, so there is no code path by which
    # invoking them could write an incompatible result into the shared cache as if it were a
    # current-schema entry.
    all_clean = True
    details = []
    for campaign, files in RUNNERS_NOT_RETROFITTED.items():
        for fname in files:
            fp = FO / campaign / "scripts" / fname
            if not fp.exists():
                all_clean = False
                details.append(f"MISSING:{fp}")
                continue
            src = fp.read_text(encoding="utf-8", errors="ignore")
            has_cache_write = bool(re.search(r"ReplayCache|ReplayCache\(\)|\.put\(|evaluate_selected_ensemble_v4", src))
            if has_cache_write:
                all_clean = False
                details.append(f"UNEXPECTED_EVALUATOR_REFERENCE:{fp}")
    check("14_historical_only_runners_cannot_write_current_cache", all_clean,
          "; ".join(details) if details else "none of the 7 historical-only scripts reference the cache or the v4 evaluator")

    total = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\nTOTAL={total} PASSED={passed} FAILED={total - passed}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
