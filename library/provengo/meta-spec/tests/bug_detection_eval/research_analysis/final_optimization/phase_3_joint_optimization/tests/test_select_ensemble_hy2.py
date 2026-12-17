"""Phase 3: correctness tests for the hy2ProfileBLinear reimplementation (select_ensemble_hy2.py),
mirroring ranking_framework_v5/tests' pattern for hy3. Ground truth for this phase's test is
obtained by calling the REAL unmodified hy2ProfileBLinearRankingFunction directly from
ensemble-code.js via a vm sandbox (same technique as select_all_functions.js) on the shared dev
pool -- not a recorded CLI log line, since no earlier phase happened to run the real CLI with
--ranking-function=hy2ProfileBLinearRankingFunction and log it. Verified once, by direct sandboxed
call, immediately before writing this test (see PHASE_3 readiness notes): real hy2 best score on
fresh_pool.json is 84.4 at indices [0,2,6,7,8]."""
from __future__ import annotations
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "src"
V4_DATA = HERE.parent.parent.parent.parent / "research_analysis" / "ranking_framework_v4" / "data"
sys.path.insert(0, str(SRC))

import select_ensemble_hy2 as hy2  # noqa: E402

DEV_EXTRACTION = V4_DATA / "validation_extraction.json"


def _load_dev_extraction():
    with open(DEV_EXTRACTION, encoding="utf-8") as fh:
        return json.load(fh)


def test_hy2_matches_real_sandboxed_ensemble_code_score_on_shared_dev_pool():
    """Ground truth: real ensemble-code.js's hy2ProfileBLinearRankingFunction, called unmodified
    via vm sandbox on fresh_pool.json, gives best score 84.4 at indices [0,2,6,7,8] (verified
    directly this phase). The Python reimplementation must reproduce this exactly for Approach A."""
    extraction = _load_dev_extraction()
    result = hy2.select(extraction, extraction["originalFeatures"], size=5)
    assert result["selected_indices"] == [0, 2, 6, 7, 8]
    assert abs(result["score"] - 84.4) < 0.0005


def test_hy2_extended_profile_has_entry_for_every_feature():
    all_seven = _load_dev_extraction()["originalFeatures"] + _load_dev_extraction()["newFeatures"]
    for f in all_seven:
        assert f in hy2.EXTENDED_PROFILE_B, f"missing importance weight for {f}"


def test_hy2_neutral_weight_is_mean_of_original_profile_not_tuned():
    assert abs(hy2._NEUTRAL_WEIGHT - 2.0) < 1e-9


def test_hy2_linear_freq_differs_from_hy3_log_freq():
    """Mathematical-distinctness guard for the brief's section 6/8 requirement: hy2's freqFn must
    actually be linear (not accidentally sharing hy3's log damping)."""
    assert hy2.linear_freq(3, 5) == 3 / 5
    assert hy2.linear_freq(0, 5) == 0.0
    assert hy2.linear_freq(5, 0) == 0.0  # size=0 guard, not a ZeroDivisionError


if __name__ == "__main__":
    test_hy2_matches_real_sandboxed_ensemble_code_score_on_shared_dev_pool()
    test_hy2_extended_profile_has_entry_for_every_feature()
    test_hy2_neutral_weight_is_mean_of_original_profile_not_tuned()
    test_hy2_linear_freq_differs_from_hy3_log_freq()
    print("4/4 PASS")
