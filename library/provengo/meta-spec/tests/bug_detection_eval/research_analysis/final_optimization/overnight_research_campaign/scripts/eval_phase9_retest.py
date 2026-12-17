"""Evaluates the Phase-9-retest config-C ensembles (baseline + all 5 advanced features) that
differ from config A on this campaign's pools.

Stage 1.4.2/Final-closure migration: the original ad-hoc `already_cached()` (a local scan of just
this script's own two output subdirectories) is replaced by the shared, cross-campaign
`ReplayCache`/`evaluate_with_cache()` path (canonical key pool_id|sorted(indices)|
fault_inventory_version, which already indexes this script's own prior output files plus the
other 3 campaigns' -- so an ensemble index tuple already evaluated by ANY prior script in this
research line is now reused, not just this one). Output file shape on disk is unchanged (still
the full evaluate_ensemble_full_v4-shaped dict, now normalized identically on both the cache-hit
and cache-miss paths -- see cached_evaluate_v4.evaluate_with_cache's HIT-branch field derivation)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
FO = CAMPAIGN.parent
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))
from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache  # noqa: E402

RETEST_DIR = CAMPAIGN / "data" / "phase9_retest"


def main():
    pool_indices = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else list(range(12))
    out_dir = CAMPAIGN / "data" / "phase9_retest_eval"
    out_dir.mkdir(exist_ok=True)
    cache = ReplayCache()
    for p in pool_indices:
        retest = json.loads((RETEST_DIR / f"pool_{p}.json").read_text())
        a_idx, c_idx = retest["A"]["selected_indices"], retest["C"]["selected_indices"]
        pool_path = CAMPAIGN / "data" / "pools" / f"pool_{p}.json"

        for name, idx in [("A", a_idx), ("C", c_idx)]:
            out_path = out_dir / f"pool_{p}_{name}.json"
            if out_path.exists():
                continue
            label = f"pool{p}_phase9retest_{name}"
            result = evaluate_with_cache(cache, str(pool_path), f"pool_{p}", idx, label=label)
            out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            print(f"pool_{p} config {name} {idx}: cache_hit={result.get('cache_hit')} "
                  f"outcome={result.get('outcome', 'HIT')} detected={result.get('detected')}")


if __name__ == "__main__":
    main()
