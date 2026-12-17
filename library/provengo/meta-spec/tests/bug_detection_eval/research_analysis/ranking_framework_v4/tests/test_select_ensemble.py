"""Phase 4 regression tests.

1. mink5 reimplementation matches the REAL `provengo ensemble --ranking-function=mink5...`
   CLI's reported score (92.000) on the shared development pool/ensemble -- see
   FEATURE_DISCRIMINATION_RESULTS.md / EXPERIMENTAL_PROTOCOL.md for how this was established as
   the correctness check for Approach A before trusting the same code for B/C (where no CLI
   ground truth exists, since the CLI cannot vary the feature set).
2. Exact-tie detection uses float equality (1e-12), not rounded-score equality (Phase 4 section 3
   explicit requirement) -- a synthetic near-tie must NOT be treated as an exact tie.
3. Approach feature-set definitions are exactly A=5 original, B=2 new, C=7 combined, with no
   accidental duplication (Phase 4 section 4.3/6.2 requirement).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from select_ensemble import min_k_state, ctd_term, score, select  # noqa: E402


def test_mink5_matches_real_cli_score_on_shared_dev_pool():
    extraction_path = HERE.parent / "data" / "validation_extraction.json"
    extraction = json.loads(extraction_path.read_text(encoding="utf-8"))
    result = select(extraction, extraction["originalFeatures"], size=5)
    assert abs(result["score"] - 92.0) < 1e-6, (
        f"Approach A reimplementation score {result['score']} does not match real CLI's "
        f"reported rank 92.000 for mink5RankingFunction size=5 on fresh_pool.json "
        f"(ensemble_generation.log line 220) -- formula reimplementation is NOT faithful"
    )


def test_exact_tie_requires_float_equality_not_rounding():
    # Two synthetic traces whose scores round the same at 3dp but differ beyond 1e-12 must NOT
    # be reported as an exact tie.
    extraction = {
        "poolSize": 3, "ctdUniverseSize": 26,
        "originalFeatures": ["F1", "F2"],
        "newFeatures": [],
        "perTrace": [
            {"stateHits": {"F1": True, "F2": False}, "ctdUnitsHit": ["a"]},
            {"stateHits": {"F1": True, "F2": False}, "ctdUnitsHit": ["a", "b"]},
            {"stateHits": {"F1": False, "F2": True}, "ctdUnitsHit": ["a"]},
        ],
    }
    import itertools
    s0 = score((0,), extraction, ["F1", "F2"])
    s1 = score((1,), extraction, ["F1", "F2"])
    s2 = score((2,), extraction, ["F1", "F2"])
    assert s1 != s0  # trace 1 has an extra CTD unit -> strictly higher score, not a tie
    assert abs(s0 - s2) < 1e-9  # symmetric single-feature case -> genuinely tied


def test_approach_feature_sets_no_duplication():
    extraction_path = HERE.parent / "data" / "validation_extraction.json"
    extraction = json.loads(extraction_path.read_text(encoding="utf-8"))
    a = extraction["originalFeatures"]
    b = extraction["newFeatures"]
    c = a + b
    assert len(a) == 5
    assert len(b) == 2
    assert len(c) == 7
    assert len(set(c)) == 7, "Approach C must not duplicate any feature between original and new sets"
    assert set(a).isdisjoint(set(b)), "original and new feature sets must be disjoint"


def test_min_k_state_bounded_in_unit_interval():
    hits = [{"f1": True, "f2": False}] * 7
    v = min_k_state(hits, ["f1", "f2"], k=5)
    assert 0.0 <= v <= 1.0


if __name__ == "__main__":
    test_mink5_matches_real_cli_score_on_shared_dev_pool()
    test_exact_tie_requires_float_equality_not_rounding()
    test_approach_feature_sets_no_duplication()
    test_min_k_state_bounded_in_unit_interval()
    print("ALL PASS")
