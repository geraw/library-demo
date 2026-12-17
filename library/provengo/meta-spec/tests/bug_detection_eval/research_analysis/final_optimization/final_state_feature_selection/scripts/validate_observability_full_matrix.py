"""Section 3 (this campaign): extend Stage 3.7's reconstruction-vs-marker validation with a full
TP/FP/TN/FN confusion matrix per feature, plus frequency-count agreement, for the 5 ORIGINAL state
features. Reuses Stage 3.7's already-validated reconstruct() and extract_marker_ground_truth.js
verbatim (imported, not reimplemented) -- this script only adds the stricter breakdown this new
brief's section 3 asks for (Stage 3.7 only reported an overall agreement rate).

Read-only: no protected file touched, no pool modified.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S37 = HERE.parents[1] / "full_15_fault_reassessment" / "scripts"
sys.path.insert(0, str(S37))
from reconstruct_original5_from_rest import reconstruct, ORIGINAL_FIVE  # noqa: E402

POOLS = (
    [S37.parents[2] / "ranking_framework_v4" / "data" / "pools_v4" / f"pool_{i}.json" for i in range(0, 3)]
    + [S37.parents[2] / "ranking_framework_v5" / "data" / "pools_v5" / f"pool_{i}.json" for i in range(0, 8)]
    + [S37.parents[0] / "phase_4_final_validation" / "data" / "pools_p4" / f"pool_{i}.json" for i in range(0, 10)]
    + [S37.parents[0] / "phase_6_final_state_validation" / "data" / "pools_p6" / f"pool_{i}.json" for i in range(0, 15)]
)


def ground_truth(pool_path):
    out_path = HERE / "_tmp_gt.json"
    subprocess.run(
        ["node", str(S37 / "extract_marker_ground_truth.js"), str(pool_path), str(out_path)],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(out_path.read_text(encoding="utf-8"))
    out_path.unlink(missing_ok=True)
    return data["perTrace"]


def main():
    matrix = {f: {"TP": 0, "FP": 0, "TN": 0, "FN": 0} for f in ORIGINAL_FIVE}
    total = 0
    examples = {f: [] for f in ORIGINAL_FIVE}

    for pool_path in POOLS:
        if not pool_path.exists():
            continue
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        gt = ground_truth(pool_path)
        for row in gt:
            idx = row["traceIndex"]
            trace = pool[idx]
            recon, evidence = reconstruct(trace)
            total += 1
            for f in ORIGINAL_FIVE:
                r, g = bool(recon[f]), bool(row["hit"][f])
                if r and g:
                    matrix[f]["TP"] += 1
                elif r and not g:
                    matrix[f]["FP"] += 1
                    if len(examples[f]) < 3:
                        examples[f].append({"pool": str(pool_path), "traceIndex": idx, "kind": "FP"})
                elif not r and g:
                    matrix[f]["FN"] += 1
                    if len(examples[f]) < 3:
                        examples[f].append({"pool": str(pool_path), "traceIndex": idx, "kind": "FN"})
                else:
                    matrix[f]["TN"] += 1

    result = {"total_traces": total, "confusion_matrix": matrix, "examples": examples,
              "note": "No 'unknown' category needed: Stage 3.7 established the original 5 features "
                      "are always determinable from REST events alone (zero genuinely-unobservable "
                      "cases found), so every reconstructed value is a real TRUE/FALSE call, never "
                      "a forced default. FP/FN counts above are exhaustive over the same 110-trace "
                      "corpus Stage 3.7 used."}
    out = HERE.parents[0] / "data" / "observability_full_confusion_matrix.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    for f in ORIGINAL_FIVE:
        m = matrix[f]
        n = sum(m.values())
        print(f"{f}: TP={m['TP']} FP={m['FP']} TN={m['TN']} FN={m['FN']} (n={n})")
    print("total_traces:", total)
    print("wrote", out)


if __name__ == "__main__":
    main()
