"""Stage 4.51 Arm A: natural (unguided) baseline pools.

Splits the already-generated arm_A_natural_lean.json (50 traces, produced by
`provengo sample --algorithm full`, no motif/fault guidance of any kind) into
5 pools of 10, matching Arm B/C's pool shape for a fair comparison.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
POOLS_DIR = HERE.parent / "data" / "pools"
N_POOLS = 5
POOL_SIZE = 10


def main():
    traces = json.loads((POOLS_DIR / "arm_A_natural_lean.json").read_text())
    assert len(traces) == N_POOLS * POOL_SIZE, len(traces)

    arm_a_dir = POOLS_DIR / "arm_A"
    arm_a_dir.mkdir(parents=True, exist_ok=True)
    for pool_idx in range(N_POOLS):
        start = pool_idx * POOL_SIZE
        end = start + POOL_SIZE
        pool_traces = traces[start:end]
        (arm_a_dir / f"pool_{pool_idx + 1}.json").write_text(json.dumps(pool_traces))
        (arm_a_dir / f"pool_{pool_idx + 1}_manifest.json").write_text(json.dumps({
            "arm": "A_natural",
            "label": "NATURAL unguided samples (provengo sample --algorithm full, no fault/motif guidance)",
            "pool_index": pool_idx + 1,
            "n_traces": len(pool_traces),
        }, indent=2))
    print(f"Arm A split into {N_POOLS} pools of {POOL_SIZE} under {arm_a_dir}")


if __name__ == "__main__":
    main()
