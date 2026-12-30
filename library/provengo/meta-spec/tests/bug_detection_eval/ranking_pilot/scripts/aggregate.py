"""Aggregates per-candidate scores + fault-detection results into the pilot's summary metrics
(Section 9 of the task spec). Only the 3 generically-evaluable status faults (B1, F1, F6) get
correlation/precision metrics -- the other 9 are reported as NOT_EVALUATED counts only, never
coerced into 0 (see evaluate_candidate.py's own docstring for why)."""
import json
import math
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
FUNCS = ["ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction",
         "mink5RankingFunction", "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction",
         "hy3ProfileALogRankingFunction", "combinedCoverageFunctionV3"]
STATUS_FAULTS = ["B1", "F1", "F6"]


def spearman(xs, ys):
    """Returns (rho, note). note explains why rho is None when undefined (constant vector)."""
    n = len(xs)
    if n < 2:
        return None, "fewer than 2 candidates"
    if len(set(xs)) == 1:
        return None, "ranking scores are constant across all candidates"
    if len(set(ys)) == 1:
        return None, "detection counts are constant across all candidates (no variance to correlate)"

    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg_rank
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    vx = sum((rx[i] - mx) ** 2 for i in range(n))
    vy = sum((ry[i] - my) ** 2 for i in range(n))
    if vx == 0 or vy == 0:
        return None, "zero variance in ranks (degenerate tie structure)"
    return cov / math.sqrt(vx * vy), None


def main(score_files, result_files, out_path):
    candidates = []
    for sf, rf in zip(score_files, result_files):
        score = json.loads(Path(sf).read_text())
        result = json.loads(Path(rf).read_text())
        candidates.append({"score_file": sf, "result_file": rf, "score": score, "result": result})

    per_function = {}
    for fn in FUNCS:
        xs = [c["score"]["scores"][fn] for c in candidates]
        for fault in STATUS_FAULTS:
            ys = [1 if c["result"]["fault_detected"].get(fault) else 0 for c in candidates]
            rho, note = spearman(xs, ys)
            per_function.setdefault(fn, {})[fault] = {"spearman_rho": rho, "undefined_reason": note}
        total_detected = [sum(1 if c["result"]["fault_detected"].get(f) else 0 for f in STATUS_FAULTS) for c in candidates]
        rho, note = spearman(xs, total_detected)
        per_function[fn]["total_of_3"] = {"spearman_rho": rho, "undefined_reason": note}

    per_fault_frequency = {}
    for fault in STATUS_FAULTS:
        n_detected = sum(1 for c in candidates if c["result"]["fault_detected"].get(fault))
        per_fault_frequency[fault] = {"detected_by_n_candidates": n_detected, "of_total": len(candidates)}
    not_evaluated_faults = [f for f in candidates[0]["result"]["fault_detected"].keys() if f not in STATUS_FAULTS] if candidates else []

    summary = {
        "num_candidates": len(candidates),
        "status_faults_evaluated": STATUS_FAULTS,
        "body_state_faults_not_evaluated": not_evaluated_faults,
        "per_function_spearman": per_function,
        "per_fault_detection_frequency": per_fault_frequency,
        "total_infra_errors": sum(len(c["result"].get("infra_errors", [])) for c in candidates),
    }
    Path(out_path).write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    # usage: aggregate.py out.json score1.json result1.json score2.json result2.json ...
    out_path = sys.argv[1]
    rest = sys.argv[2:]
    score_files = rest[0::2]
    result_files = rest[1::2]
    main(score_files, result_files, out_path)
