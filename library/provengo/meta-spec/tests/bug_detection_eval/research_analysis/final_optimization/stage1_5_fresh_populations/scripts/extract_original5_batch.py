"""Stage 1.5 Part B7: batch-extracts the 5 original state features for every trace in a pool
file, using Stage 1.1/1.2/3.7's already-validated reconstruct() -- the authoritative common
representation for natural AND enriched (B2/B3) traces alike, per Stage 1.2's own recommendation.
Imported, not reimplemented."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]
sys.path.insert(0, str(FO / "full_15_fault_reassessment" / "scripts"))
from reconstruct_original5_from_rest import reconstruct  # noqa: E402


def main():
    pool_path = sys.argv[1]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    per_trace = []
    for trace in pool:
        hit, evidence = reconstruct(trace)
        per_trace.append({"original5": hit})
    print(json.dumps({"n_traces": len(pool), "per_trace": per_trace}))


if __name__ == "__main__":
    main()
