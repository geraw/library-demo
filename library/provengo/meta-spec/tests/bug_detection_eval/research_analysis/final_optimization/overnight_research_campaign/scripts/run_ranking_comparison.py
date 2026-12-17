"""Overnight campaign Part 5 + Part 9 driver: for each freshly-drawn pool (data/pools/pool_i.json,
real B2/B3 opportunity seeded at validated 10% ratio per Stage 3.7), run all 8 ranking functions'
real size-5 selection (select_all_functions.js, calling the unmodified ensemble-code.js functions
in a vm sandbox -- no reimplementation), deduplicate identical selected ensembles (by sorted index
tuple) so replay budget is spent once per distinct ensemble, then evaluate each distinct ensemble
against the real 14-fault pipeline (evaluate_selected_ensemble_v4.py) with the full six-status
vocabulary preserved. C2 is always reported NOT_APPLICABLE (deliberately excluded, see v4 module
docstring) -- it is kept visible in every record, never silently dropped or counted as a miss.
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
FO = CAMPAIGN.parent
POOLS_DIR = CAMPAIGN / "data" / "pools"
SELECT_OUT = CAMPAIGN / "data" / "selections"
EVAL_OUT = CAMPAIGN / "data" / "evaluations"
S37_SCRIPTS = HERE.parents[1] / "full_15_fault_reassessment" / "scripts"
P2_SELECT_JS = HERE.parents[1] / "phase_2_ranking_comparison" / "src" / "select_all_functions.js"
V4_EVAL = S37_SCRIPTS / "evaluate_selected_ensemble_v4.py"

# Final-closure migration: route all real evaluations through the shared, cross-campaign
# ReplayCache rather than this script's own narrower out_path.exists() + local-eval-dir reuse.
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))
from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache  # noqa: E402

FUNCTIONS = [
    "combinedCoverageFunctionV3", "ws1BalancedRankingFunction", "mink2RankingFunction",
    "mink3RankingFunction", "mink5RankingFunction", "iw2ProfileBRankingFunction",
    "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
]


def run_selection(pool_path: Path, pool_idx: int):
    out_dir = SELECT_OUT / f"pool_{pool_idx}"
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", str(P2_SELECT_JS), str(pool_path), str(out_dir), "5"], check=True,
                    cwd=str(HERE))
    return out_dir


def distinct_ensembles(pool_idx: int, select_dir: Path):
    """Map each distinct sorted-index-tuple ensemble -> list of ranking functions that chose it."""
    by_indices: dict[tuple, list[str]] = {}
    per_fn_select: dict[str, dict] = {}
    for fn in FUNCTIONS:
        p = select_dir / f"select_{fn}.json"
        sel = json.loads(p.read_text())
        key = tuple(sorted(sel["selected_indices"]))
        by_indices.setdefault(key, []).append(fn)
        per_fn_select[fn] = sel
    return by_indices, per_fn_select


def evaluate_distinct(pool_path: Path, pool_idx: int, by_indices: dict, per_fn_select: dict, cache: "ReplayCache"):
    eval_dir = EVAL_OUT / f"pool_{pool_idx}"
    eval_dir.mkdir(parents=True, exist_ok=True)
    results_by_key = {}
    for key, fns in by_indices.items():
        label = f"pool{pool_idx}_" + "_".join(fns)
        out_path = eval_dir / f"eval_{'_'.join(fns)}.json"
        if out_path.exists():
            results_by_key[key] = json.loads(out_path.read_text())
            continue
        result = evaluate_with_cache(cache, str(pool_path), f"pool_{pool_idx}", list(key), label=label)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        results_by_key[key] = result
    return results_by_key


def main():
    pool_files = sorted(POOLS_DIR.glob("pool_*.json"), key=lambda p: int(p.stem.split("_")[1]))
    if not pool_files:
        print("No pools found in", POOLS_DIR)
        return
    summary = []
    cache = ReplayCache()
    for pool_path in pool_files:
        pool_idx = int(pool_path.stem.split("_")[1])
        print(f"=== pool_{pool_idx} ===", flush=True)
        select_dir = run_selection(pool_path, pool_idx)
        by_indices, per_fn_select = distinct_ensembles(pool_idx, select_dir)
        print(f"  {len(by_indices)} distinct ensembles among {len(FUNCTIONS)} functions")
        results_by_key = evaluate_distinct(pool_path, pool_idx, by_indices, per_fn_select, cache)
        for key, fns in by_indices.items():
            r = results_by_key[key]
            for fn in fns:
                summary.append({
                    "pool": pool_idx, "function": fn, "indices": list(key),
                    "n_detected": len(r["detected"]), "detected": r["detected"],
                    "n_applicable_evaluated": len(r["applicable_evaluated"]),
                    "score": per_fn_select[fn]["score"],
                    "num_exact_ties": per_fn_select[fn]["num_exact_ties"],
                })
        Path(CAMPAIGN / "data" / "ranking_comparison_summary.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nWrote {len(summary)} (pool,function) records to ranking_comparison_summary.json")


if __name__ == "__main__":
    main()
