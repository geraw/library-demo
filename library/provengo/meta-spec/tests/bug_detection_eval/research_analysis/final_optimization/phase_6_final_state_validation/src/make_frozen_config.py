"""Phase 6 section 8: writes the frozen, machine-readable independent-validation configuration
file with a timestamp and sha256 hash, BEFORE any Phase-6 fresh pool is generated/used for
selection or replay. Run this with the challenger decided from development evidence only
(section 7) -- never re-run after observing any fresh-pool outcome.
"""
from __future__ import annotations
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent


def main():
    challenger_mask = int(sys.argv[1])
    challenger_features = sys.argv[2].split(",") if sys.argv[2] else []
    rationale = sys.argv[3] if len(sys.argv) > 3 else ""

    config = {
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "model_revision": "b1bf56f",
        "branch": "ranking-framework-improvements",
        "ranking_function": "hy3ProfileALogRankingFunction",
        "ctd": "full original 26-unit CTD, unmodified",
        "state_ctd_weight": 0.5,
        "ensemble_size": 5,
        "tie_breaking": "deterministic, lowest lexicographic trace-index tuple among exact (1e-12) ties",
        "fault_inventory": ["B1", "F1", "F6", "F2", "F5", "F3", "F4", "C1", "C3", "B2"],
        "primary_metric": "count of distinct DETECTED faults in the 9-fault applicable set (excludes C1, which shows NOT_APPLICABLE on every ensemble examined to date)",
        "baseline_A": {
            "name": "original_five",
            "features": ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
                         "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"],
            "mask": 31,
        },
        "challenger": {
            "mask": challenger_mask,
            "features": challenger_features,
            "selection_rationale": rationale,
        },
        "candidate_generation_command": 'provengo.bat --batch-mode sample --overwrite --size 10 --max-length 80 -o <path> .',
        "pool_count": 15,
        "pool_source": "data/pools_p6/pool_0.json .. pool_14.json",
        "statistical_plan": {
            "unit_of_analysis": "pool (paired across methods within each pool)",
            "primary_comparison": "challenger vs. original_five (baseline_A)",
            "test": "Wilcoxon signed-rank on paired per-pool differences (sign-test fallback if scipy unavailable)",
            "stopping_rule": "fixed at the pre-registered 15 pools; no early stopping, no extension",
        },
        "non_inferiority_margin": {
            "value": 0.5,
            "unit": "mean distinct detected faults (out of the 9-fault applicable set)",
            "justification": (
                "Phase 4's real paired SD of differences between competing configurations on this "
                "same metric was 0.71-1.23 (STATISTICAL_VALIDATION.md); a margin smaller than that "
                "noise floor could not be resolved at this sample size, so 0.5 (half a detected "
                "fault) is chosen as a materially meaningful but not overly strict threshold -- "
                "roughly 13% of the ~3.8 mean observed throughout this campaign. Decided here, "
                "before any Phase-6 fresh pool exists, not fit to the independent-validation data."
            ),
        },
        "sample_size_and_stopping_rule": "15 fresh pools, fixed in advance (within the brief's 10-20, preferably 15-20, range); no early stopping; no extension if the result is ambiguous -- an inconclusive outcome is reported as such, not chased with more pools.",
        "eligibility_rule_for_replay_errors": (
            "Same as Phase 4: full six-status vocabulary preserved (DETECTED/NOT_DETECTED/"
            "NOT_APPLICABLE/NOT_EVALUATED/REPLAY_ERROR/ORACLE_ERROR). REPLAY_ERROR and "
            "NOT_APPLICABLE/NOT_EVALUATED are never recoded as misses. The known UnmappedIdError "
            "(root-caused in Phase 3 of this campaign: RTV placeholder referenced before creation) "
            "is handled by retaining explicit REPLAY_ERROR status on affected ensembles, per Phase "
            "4's own frozen decision (a candidate pre-filter was built and rejected as over-broad) "
            "-- this rule is applied uniformly and was decided before Phase 6 existed, let alone "
            "before any Phase-6 pool was generated."
        ),
        "note": (
            "Procedural disclosure: the 15 fresh pools (data/pools_p6/) were, due to a background "
            "process that did not terminate when its orchestrating script was stopped, already "
            "fully generated on disk BEFORE this freeze file was written (see "
            "INTEGRITY_AND_REGRESSION_REPORT.md for the full account). This file's own "
            "'frozen_at' timestamp is therefore later than the pools' generation timestamps. This "
            "is disclosed, not hidden. It does not constitute a leakage of independent-validation "
            "outcomes into the challenger decision: the challenger (and every field above) was "
            "decided entirely from the 11 pre-existing development pools and the cross-phase "
            "replay cache (section 4-7 of this phase), and no selection, scoring, or replay was "
            "performed against any Phase-6 fresh pool before this file was written."
        ),
    }
    raw = json.dumps(config, indent=2, sort_keys=False)
    h = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    config["_self_sha256_of_content_above"] = h
    out = PHASE6 / "data" / "frozen_config_p6.json"
    out.write_text(json.dumps(config, indent=2), encoding="utf-8")
    (PHASE6 / "data" / "frozen_config_p6.sha256.txt").write_text(h + "\n", encoding="utf-8")
    print(f"Wrote {out}\nsha256={h}")


if __name__ == "__main__":
    main()
