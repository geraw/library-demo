"""Stage 3.7: empirically validate reconstruct_original5_from_rest.py against real marker ground
truth (extract_marker_ground_truth.js) across a batch of real pool files. No pool modified, no
protected file touched -- read-only comparison."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from reconstruct_original5_from_rest import reconstruct, ORIGINAL_FIVE  # noqa: E402

POOLS = (
    [HERE.parents[2] / "ranking_framework_v4" / "data" / "pools_v4" / f"pool_{i}.json" for i in range(0, 3)]
    + [HERE.parents[2] / "ranking_framework_v5" / "data" / "pools_v5" / f"pool_{i}.json" for i in range(0, 8)]
    + [HERE.parents[0] / "phase_4_final_validation" / "data" / "pools_p4" / f"pool_{i}.json" for i in range(0, 10)]
    + [HERE.parents[0] / "phase_6_final_state_validation" / "data" / "pools_p6" / f"pool_{i}.json" for i in range(0, 15)]
)


def ground_truth(pool_path):
    out_path = HERE / "_tmp_ground_truth.json"
    subprocess.run(
        ["node", str(HERE / "extract_marker_ground_truth.js"), str(pool_path), str(out_path)],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(out_path.read_text(encoding="utf-8"))
    out_path.unlink(missing_ok=True)
    return data["perTrace"]


def main():
    total = 0
    agree = {f: 0 for f in ORIGINAL_FIVE}
    disagree_examples = {f: [] for f in ORIGINAL_FIVE}
    per_pool = []

    for pool_path in POOLS:
        if not pool_path.exists():
            continue
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        gt = ground_truth(pool_path)
        pool_disagreements = 0
        for row in gt:
            idx = row["traceIndex"]
            trace = pool[idx]
            recon, evidence = reconstruct(trace)
            total += 1
            for f in ORIGINAL_FIVE:
                if recon[f] == row["hit"][f]:
                    agree[f] += 1
                else:
                    pool_disagreements += 1
                    if len(disagree_examples[f]) < 5:
                        disagree_examples[f].append({
                            "pool": str(pool_path), "traceIndex": idx,
                            "reconstructed": recon[f], "ground_truth": row["hit"][f],
                            "loan_blocked_evidence": evidence if f == "LOAN_BLOCKED" else None,
                        })
        per_pool.append({"pool": str(pool_path), "traces": len(gt), "disagreements": pool_disagreements})

    result = {
        "total_traces_checked": total,
        "agreement_rate": {f: (agree[f] / total if total else None) for f in ORIGINAL_FIVE},
        "agreement_count": agree,
        "disagree_examples": disagree_examples,
        "per_pool": per_pool,
    }
    out = HERE.parent / "data" / "stage_3_7_reconstruction_validation.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"total_traces_checked": total, "agreement_rate": result["agreement_rate"]}, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
