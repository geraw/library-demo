"""Final-closure Part A regression tests: confirm the 2 newly-migrated runners
(eval_phase9_retest.py, run_ranking_comparison.py) and the now-actually-wired eval_ctd_only.py
produce cache HITS (zero new subprocess) with status_by_fault/detected/applicable_evaluated
IDENTICAL to their own real historical output files -- not merely "a cache entry exists somewhere",
but the exact migrated call path used by each script's own evaluate_with_cache() invocation.

Reuses Stage 1.4/1.4.1/1.4.2's already-passing 10+12 tests unmodified (not rerun here, since
nothing those tests exercise changed in this session -- only the HIT-branch field-normalization
fix in cached_evaluate_v4.py and the 3 runner call sites changed).
"""
import json
import sys
from pathlib import Path

FO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))
from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache  # noqa: E402

PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS" if cond else "FAIL") + f" - {name}" + (f" ({detail})" if detail and not cond else ""))


def main():
    cache = ReplayCache()

    # 1) eval_ctd_only.py's real target: pool_10 [0,1,2,3,7]
    histo = json.loads((FO / "overnight_research_campaign" / "data" / "ctd_only_eval" / "pool_10.json").read_text())
    pool_path = FO / "overnight_research_campaign" / "data" / "pools" / "pool_10.json"
    r1 = evaluate_with_cache(cache, str(pool_path), "pool_10", [0, 1, 2, 3, 7], label="regress_ctdonly")
    check("1_ctd_only_cache_hit_no_subprocess", r1.get("cache_hit") is True)
    check("2_ctd_only_status_matches_historical", r1.get("status_by_fault") == histo.get("status_by_fault"))
    check("3_ctd_only_detected_field_present_and_matches", r1.get("detected") == histo.get("detected"))

    # 2) eval_phase9_retest.py's real target: pool_0 config A, indices [0,1,2,3,6]
    histo2 = json.loads((FO / "overnight_research_campaign" / "data" / "phase9_retest_eval" / "pool_0_A.json").read_text())
    pool0_path = FO / "overnight_research_campaign" / "data" / "pools" / "pool_0.json"
    r2 = evaluate_with_cache(cache, str(pool0_path), "pool_0", [0, 1, 2, 3, 6], label="regress_phase9_A")
    check("4_phase9retest_cache_hit_no_subprocess", r2.get("cache_hit") is True)
    check("5_phase9retest_status_matches_historical", r2.get("status_by_fault") == histo2.get("status_by_fault"))
    check("6_phase9retest_applicable_evaluated_matches", r2.get("applicable_evaluated") == histo2.get("applicable_evaluated"))

    # 3) run_ranking_comparison.py's real target: pool_0 indices [0,2,3,6,7]
    histo3 = json.loads((FO / "overnight_research_campaign" / "data" / "evaluations" / "pool_0" /
                          "eval_mink5RankingFunction_hy2ProfileBLinearRankingFunction_hy3ProfileALogRankingFunction.json").read_text())
    r3 = evaluate_with_cache(cache, str(pool0_path), "pool_0", [0, 2, 3, 6, 7], label="regress_rankcmp")
    check("7_rankcmp_cache_hit_no_subprocess", r3.get("cache_hit") is True)
    check("8_rankcmp_status_matches_historical", r3.get("status_by_fault") == histo3.get("status_by_fault"))
    check("9_rankcmp_detected_matches", r3.get("detected") == histo3.get("detected"))

    # 4) all 15 fault identifiers present through every migrated path, every time
    expected15 = {"B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3"}
    for i, r in enumerate([r1, r2, r3], start=1):
        check(f"10_{i}_all_15_faults_present", set(r.get("status_by_fault", {}).keys()) == expected15)
        check(f"11_{i}_c2_not_applicable", r.get("status_by_fault", {}).get("C2") == "NOT_APPLICABLE")

    print(f"\nTOTAL={len(PASS)+len(FAIL)} PASSED={len(PASS)} FAILED={len(FAIL)}")
    if FAIL:
        print("FAILED:", FAIL)
        sys.exit(1)


if __name__ == "__main__":
    main()
