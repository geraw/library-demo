"""Stage 4.51 section 9: compares the OFFICIAL R50 Log ranking function (called live, unmodified,
via score_with_ensemble_code.js -- never reimplemented) against an experimental "+Motif"
extension that adds Motifs A/B/C as 3 more equally-weighted, log-aggregated coverage features
alongside the existing States 4/5/9, keeping the exact same formula shape
(sum(log(1+count)/log(1+N)) / n_features) and the same 50/50 state/parameter split.

ensemble-code.js itself is never touched. The CTD parameter half is read from the same real
function for every arm/variant (it does not depend on States or Motifs at all). State-feature
truth for Arm A/B comes from the REAL native Ctrl markers the official function reads natively;
for Arm C (no native markers -- see states/validate_against_native_markers.py) the official
Node call necessarily scores state=0, so Arm C's baseline column is reported AS the real
official function would score it (0 state contribution), not patched -- a fault-specific,
hand-built trace with no real sampling run behind it gets no native-marker credit under the
real ranking function exactly as it would in production. The same caveat applies symmetrically
to the "+Motif" variant's own state-feature inputs for Arm C, which is why Arm C's extended
score uses the independently-validated states/official_states_detector.py port (100% agreement
with native markers on Arm A/B, see validate_against_native_markers.py) instead of the
native-marker read alone, clearly labeled per-arm below.

Every pool (5 per arm x 3 arms = 15) is scored once; results are frozen to disk before any
fault-outcome cross-referencing happens (section 9's own instruction), kept arm-separate.
"""
from __future__ import annotations
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
EVAL_DIR = STAGE_DIR.parents[1]
META_SPEC_DIR = EVAL_DIR.parents[1]
ENSEMBLE_CODE = META_SPEC_DIR / "ensemble-code.js"
POOLS_DIR = STAGE_DIR / "data" / "pools"
SCORER_JS = HERE / "score_with_ensemble_code.js"

sys.path.insert(0, str(STAGE_DIR / "motifs"))
sys.path.insert(0, str(STAGE_DIR / "states"))
import motif_a_relationship_chain as MA  # noqa: E402
import motif_b_deferred_effect as MB  # noqa: E402
import motif_c_reuse_after_release as MC  # noqa: E402
from official_states_detector import STATE_DETECTORS  # noqa: E402

ARMS = ["A", "B", "C"]
NATIVE_MARKER_NAME = {
    "state4": "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "state5": "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "state9": "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS",
}


def official_score(pool_path: Path) -> dict:
    out = subprocess.run(["node", str(SCORER_JS), str(ENSEMBLE_CODE), str(pool_path)],
                          capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def log_agg_score(ensemble: list, feature_fns: list) -> float:
    """Exact port of ensemble-code.js's stateCoverageLogScore, generalized from 3 fixed
    STATE_FEATURES to an arbitrary list of boolean-per-trace feature functions."""
    if not ensemble:
        return 0.0
    denom = math.log(1 + len(ensemble))
    if denom == 0:
        return 0.0
    total = 0.0
    for fn in feature_fns:
        count = sum(1 for trace in ensemble if fn(trace))
        total += math.log(1 + count) / denom
    return total / len(feature_fns)


def state_feature_fns_for_arm(arm: str) -> list:
    """Arm A/B: read the real native Ctrl marker (matches what ensemble-code.js itself reads).
    Arm C: no native markers exist (synthetic generation, never run through Provengo/Rhino) --
    use the independently-validated port instead, clearly labeled."""
    if arm in ("A", "B"):
        def make(marker):
            return lambda trace: any(
                e.get("data", {}).get("lib") == "Ctrl"
                and e.get("data", {}).get("verb") == "marker"
                and e.get("data", {}).get("value") == marker
                for e in trace)
        return [make(NATIVE_MARKER_NAME[k]) for k in ("state4", "state5", "state9")]
    else:
        return [STATE_DETECTORS[k] and (lambda trace, k=k: STATE_DETECTORS[k](trace)["present"])
                for k in ("state4", "state5", "state9")]


MOTIF_FNS = [MA.present, MB.present, MC.present]


def main():
    report = {}
    for arm in ARMS:
        report[arm] = {"state_feature_source": "native_ctrl_marker" if arm in ("A", "B")
                        else "ported_official_states_detector (validated 100% agreement vs "
                             "native markers on Arm A/B, no native markers exist for Arm C)"}
        pools_summary = []
        state_fns = state_feature_fns_for_arm(arm)
        for pool_idx in range(1, 6):
            pool_path = POOLS_DIR / f"arm_{arm}" / f"pool_{pool_idx}.json"
            ensemble = json.loads(pool_path.read_text())

            official = official_score(pool_path)
            parameter = official["parameter"]  # identical function, reused for both variants

            baseline_state = log_agg_score(ensemble, state_fns)
            baseline_combined = 100 * (0.5 * baseline_state + 0.5 * parameter)

            extended_state = log_agg_score(ensemble, state_fns + MOTIF_FNS)
            extended_combined = 100 * (0.5 * extended_state + 0.5 * parameter)

            pools_summary.append({
                "pool": pool_idx,
                "official_node_call": official,
                "baseline_state_reimpl_check": round(baseline_state, 6),
                "baseline_combined_reimpl_check": round(baseline_combined, 6),
                "extended_state_plus_motifs": round(extended_state, 6),
                "extended_combined_plus_motifs": round(extended_combined, 6),
                "delta_combined": round(extended_combined - official["combined"], 6),
            })
        report[arm]["pools"] = pools_summary
        report[arm]["avg_official_combined"] = round(
            sum(p["official_node_call"]["combined"] for p in pools_summary) / len(pools_summary), 4)
        report[arm]["avg_extended_combined"] = round(
            sum(p["extended_combined_plus_motifs"] for p in pools_summary) / len(pools_summary), 4)
        report[arm]["avg_delta"] = round(
            report[arm]["avg_extended_combined"] - report[arm]["avg_official_combined"], 4)
        # Fair "+Motif gain" uses the SAME state-feature source on both sides (reimpl baseline
        # vs extended), so it isolates the motifs' own contribution without conflating it with
        # Arm C's separate native-marker-absence handicap on the literal official live call.
        report[arm]["avg_baseline_reimpl_combined"] = round(
            sum(p["baseline_combined_reimpl_check"] for p in pools_summary) / len(pools_summary), 4)
        report[arm]["avg_delta_fair_same_source"] = round(
            report[arm]["avg_extended_combined"] - report[arm]["avg_baseline_reimpl_combined"], 4)

    out_path = STAGE_DIR / "data" / "ranking_comparison_r50_vs_motifs.json"
    out_path.write_text(json.dumps(report, indent=2))

    print("R50 Log baseline (official, live ensemble-code.js call) vs R50+MotifABC (experimental, "
          "equal-weight 6-feature log aggregation), per arm, averaged over 5 pools:\n")
    for arm in ARMS:
        r = report[arm]
        print(f"  Arm {arm} [{r['state_feature_source']}]:")
        print(f"    avg official combined        = {r['avg_official_combined']}")
        print(f"    avg baseline (reimpl, fair)   = {r['avg_baseline_reimpl_combined']}")
        print(f"    avg extended (+motifs)        = {r['avg_extended_combined']}")
        print(f"    avg delta (ext - official)    = {r['avg_delta']}")
        print(f"    avg delta (ext - fair baseline)= {r['avg_delta_fair_same_source']}")
        if arm in ("A", "B"):
            for p in r["pools"]:
                reimpl = p["baseline_combined_reimpl_check"]
                off = p["official_node_call"]["combined"]
                if abs(reimpl - off) > 1e-6:
                    print(f"    ** pool {p['pool']}: Python 3-feature reimpl ({reimpl}) != "
                          f"official Node call ({off}) -- formula mismatch, investigate **")
        else:
            off_combined_native = [p["official_node_call"]["combined"] for p in r["pools"]]
            print(f"    (Arm C note: the real official function reads native markers only, so "
                  f"its own live call scores state=0 for every Arm C pool -- official combined "
                  f"values here [{off_combined_native}] reflect that; 'baseline_..._reimpl_check' "
                  f"intentionally substitutes the validated ported detector instead, so it will "
                  f"NOT match the live call, by design, not a bug.)")

    print(f"\nWrote full frozen comparison to {out_path}")


if __name__ == "__main__":
    main()
