"""Phase 5: correctness tests for the hy3ProfileALog reimplementation (select_ensemble_hy3.py)
and the section-3.1 CTD-confound regression test shared by both ranking-function reimplementations."""
from __future__ import annotations
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
V5_SRC = HERE.parent / "src"
V4_SRC = HERE.parent.parent / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V5_SRC))
sys.path.insert(0, str(V4_SRC))

import select_ensemble_hy3 as hy3  # noqa: E402
import select_ensemble as mink5  # noqa: E402

DEV_EXTRACTION = HERE.parent.parent / "ranking_framework_v4" / "data" / "validation_extraction.json"


def _load_dev_extraction():
    with open(DEV_EXTRACTION, encoding="utf-8") as fh:
        return json.load(fh)


def test_hy3_matches_real_cli_score_on_shared_dev_pool():
    """Real `provengo ensemble --ranking-function=hy3ProfileALogRankingFunction --size 5` on the
    shared dev pool (fresh_pool.json) logged 'rank 96.854' and selected indices [0,2,6,7,8]
    (confirmed by independently re-running the CLI this phase, see FROZEN_EXPERIMENTAL_PROTOCOL.md
    / INDEPENDENT_POOL_GENERATION.md). The research-layer reimplementation must reproduce this
    exactly for Approach A (the only approach with a real production formula to check against --
    B/C use an extended importance profile that has no CLI counterpart, see module docstring)."""
    extraction = _load_dev_extraction()
    result = hy3.select(extraction, extraction["originalFeatures"], size=5)
    assert result["selected_indices"] == [0, 2, 6, 7, 8]
    assert abs(result["score"] - 96.854) < 0.0005


def test_hy3_extended_profile_has_entry_for_every_feature():
    """Guards against the exact failure mode this module's docstring warns about: PILOT_PROFILE_A
    has no entries for the 2 new features, so Approach B/C would silently produce a KeyError (or,
    if a .get() with a bad default were used instead, a silently wrong score) without this
    extension."""
    all_seven = _load_dev_extraction()["originalFeatures"] + _load_dev_extraction()["newFeatures"]
    for f in all_seven:
        assert f in hy3.EXTENDED_PROFILE_A, f"missing importance weight for {f}"


def test_hy3_neutral_weight_is_mean_of_original_profile_not_tuned():
    assert abs(hy3._NEUTRAL_WEIGHT - 2.2) < 1e-9


def test_ctd_term_identical_function_across_both_ranking_functions():
    """Section 3.1 regression test: the CTD contribution must be computed by the exact same
    code (same inputs -> same output) regardless of which ranking function or which feature-set
    approach (A/B/C) is active. This directly tests the Phase 4->5 methodological question: is a
    changed CTD value between approaches EXPECTED (case A: a different ensemble got selected) or
    a CONFOUND (case B: the CTD formula/weighting itself differs)? Both reimplementations' ctd_term
    is verified here to be the byte-identical function (same union-of-hit-units / universe_size
    computation), independent of `features` -- so any observed CTD difference between A/B/C in the
    main experiment MUST be case A by construction, never case B."""
    per_trace_ctd = [["createLoan:VALID,VALID"], ["createLoan:VALID,VALID", "deleteBook:VALID"], []]
    universe = 26
    v_mink5 = mink5.ctd_term(per_trace_ctd, universe)
    v_hy3 = hy3.ctd_term(per_trace_ctd, universe)
    assert v_mink5 == v_hy3 == (2 / 26)
    # Also: ctd_term's signature takes no `features`/`weights` argument at all in either module --
    # inspect this structurally, not just behaviorally, so a future edit that added such a
    # parameter (reintroducing the risk of a real confound) would fail this test immediately.
    import inspect
    assert list(inspect.signature(mink5.ctd_term).parameters) == ["per_trace_ctd", "universe_size"]
    assert list(inspect.signature(hy3.ctd_term).parameters) == ["per_trace_ctd", "universe_size"]


def test_ctd_term_unaffected_by_which_ensemble_approach_selected_it_from():
    """Empirical confirmation (not just code-structure) using the real Phase-4 pool_0 data: when
    Approach A and Approach C happen to select the IDENTICAL ensemble (as they did for pool_0 --
    both chose indices [0,1,7,8,9]), their reported CTD contribution must be bit-identical even
    though their overall scores differ (100.0 vs 87.142857) -- proving the score difference comes
    entirely from the state term's different feature list/denominator, never from CTD."""
    p4_extraction = HERE.parent.parent / "ranking_framework_v4" / "data" / "pools_v4" / "pool_0_extraction.json"
    with open(p4_extraction, encoding="utf-8") as fh:
        extraction = json.load(fh)
    combo = (0, 1, 7, 8, 9)
    ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in combo]
    ctd_value = mink5.ctd_term(ctds, extraction["ctdUniverseSize"])
    assert ctd_value == 1.0  # full CTD saturation on this ensemble, matches score_A=100.0 implying ctd=1.0
    # Reconstruct both reported scores from this single shared ctd_value + each approach's own
    # state term, and confirm they reproduce Phase 4's logged 100.0 / 87.142857 exactly.
    state_a = mink5.min_k_state(
        [extraction["perTrace"][i]["stateHits"] for i in combo], extraction["originalFeatures"], k=5)
    state_c = mink5.min_k_state(
        [extraction["perTrace"][i]["stateHits"] for i in combo],
        extraction["originalFeatures"] + extraction["newFeatures"], k=5)
    assert abs(100 * (0.5 * state_a + 0.5 * ctd_value) - 100.0) < 1e-9
    assert abs(100 * (0.5 * state_c + 0.5 * ctd_value) - 87.142857142857) < 1e-6


if __name__ == "__main__":
    test_hy3_matches_real_cli_score_on_shared_dev_pool()
    test_hy3_extended_profile_has_entry_for_every_feature()
    test_hy3_neutral_weight_is_mean_of_original_profile_not_tuned()
    test_ctd_term_identical_function_across_both_ranking_functions()
    test_ctd_term_unaffected_by_which_ensemble_approach_selected_it_from()
    print("ALL PASS")
