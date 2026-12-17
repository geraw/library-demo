"""Stage 1.5 Part B10: the ONE real operational pilot authorized this session -- a genuinely new
SUT replay (cache miss guaranteed, since this pool/ensemble has never existed before this session)
through the newly-integrated cache+timeout infrastructure. The ensemble was chosen by real
ranking-function selection alone (hy3ProfileALogRankingFunction's own exhaustive-selection output
on fresh pool_0, indices [0,5,6,7,9], exact_ties=1) -- BEFORE any fault outcome for this pool was
ever computed, satisfying B10's "selected without inspecting fault outcomes" requirement by
construction (ranking selection only ever sees State+CTD scores, never fault labels)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure" / "scripts"))
sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness" / "scripts"))
from replay_cache import ReplayCache  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache, DEFAULT_TIMEOUT_S  # noqa: E402

POOL_PATH = HERE.parent / "data" / "pools_fresh" / "pool_0.json"
INDICES = [0, 5, 6, 7, 9]
POOL_ID = "pool_0_fresh_stage15_seed913171"  # distinct label from the historical "pool_0" namespace


def main():
    cache = ReplayCache()
    print(f"timeout_s={DEFAULT_TIMEOUT_S}", flush=True)
    t0 = time.time()
    result = evaluate_with_cache(cache, str(POOL_PATH), POOL_ID, INDICES, label="stage15_real_pilot")
    elapsed = round(time.time() - t0, 1)
    print(f"wall_clock_elapsed_s={elapsed}", flush=True)
    print(json.dumps({k: v for k, v in result.items() if k != "per_trace"}, indent=2)[:3000])

    # Subsequent cache-hit check: re-call immediately, must be cache_hit=True with zero new subprocess.
    t1 = time.time()
    result2 = evaluate_with_cache(cache, str(POOL_PATH), POOL_ID, INDICES, label="stage15_real_pilot_rehit")
    elapsed2 = round(time.time() - t1, 3)
    print(f"REHIT: cache_hit={result2.get('cache_hit')} elapsed_s={elapsed2}", flush=True)
    assert result2.get("cache_hit") is True, "expected a cache HIT on immediate re-request"
    assert result2.get("status_by_fault") == result.get("status_by_fault"), "rehit status mismatch"
    print("REHIT_VERIFIED_IDENTICAL", flush=True)


if __name__ == "__main__":
    main()
