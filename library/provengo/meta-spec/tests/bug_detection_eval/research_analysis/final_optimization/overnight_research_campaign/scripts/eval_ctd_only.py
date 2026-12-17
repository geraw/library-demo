"""Evaluates the CTD-only (0% State) selection's real fault-detection consequence for the given
pools.

Final-closure migration (previously only demonstrated as a sibling file in
stage1_4_2_final_gap_closure/scripts/migrated_eval_ctd_only_demo.py -- now wired into this script
itself as the real executable path): routes through the shared, cross-campaign ReplayCache
instead of this script's own narrower two-subdirectory `already_cached()` scan."""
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


def main():
    pool_indices = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else list(range(12))
    out_dir = CAMPAIGN / "data" / "ctd_only_eval"
    out_dir.mkdir(exist_ok=True)
    cache = ReplayCache()
    for p in pool_indices:
        sweep = json.loads((CAMPAIGN / "data" / "weight_ctd_sweep" / f"pool_{p}.json").read_text())
        idx = sweep["part8"]["r0_100"]["selected_indices"]
        out_path = out_dir / f"pool_{p}.json"
        if out_path.exists():
            continue
        pool_path = CAMPAIGN / "data" / "pools" / f"pool_{p}.json"
        label = f"pool{p}_ctdonly"
        result = evaluate_with_cache(cache, str(pool_path), f"pool_{p}", idx, label=label)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"pool_{p} CTD-only {idx}: cache_hit={result.get('cache_hit')} "
              f"outcome={result.get('outcome', 'HIT')} detected={result.get('detected')}")


if __name__ == "__main__":
    main()
