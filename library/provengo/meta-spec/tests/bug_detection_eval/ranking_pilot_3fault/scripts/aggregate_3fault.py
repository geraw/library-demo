"""Aggregates all candidates' scores + 3-fault detection results into CSV + summary JSON,
split by track and ensemble size (never merged into one headline number, per the task's
explicit instruction)."""
import csv
import json
import math
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
FUNCS = ["ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction",
         "mink5RankingFunction", "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction",
         "hy3ProfileALogRankingFunction", "combinedCoverageFunctionV3"]
FAULTS = ["B1", "F1", "F6"]


def spearman(xs, ys):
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


def load_candidates(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    out = []
    for row in manifest:
        score = json.loads(Path(row["score_file"]).read_text(encoding="utf-8"))
        result = json.loads(Path(row["result_file"]).read_text(encoding="utf-8"))
        out.append({**row, "score": score, "result": result})
    return out


def main(manifest_path, out_prefix):
    candidates = load_candidates(manifest_path)

    csv_rows = [["candidate_id", "track", "size", "pool_id", "method", "num_traces"]
                + FUNCS + ["detected_B1", "detected_F1", "detected_F6", "num_detected_of_3",
                           "infra_errors", "replay_duration_s"]]
    for c in candidates:
        r = c["result"]
        row = [c["candidate_id"], c["track"], c["size"], c["pool_id"], c["method"], r["num_traces"]]
        row += [c["score"]["scores"][fn] for fn in FUNCS]
        row += [1 if r["fault_detected"].get(f) else 0 for f in FAULTS]
        row += [r["num_detected_of_3"], len(r.get("infra_errors", [])), r.get("total_replay_duration_s")]
        csv_rows.append(row)
    with open(f"{out_prefix}_raw.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(csv_rows)

    summary = {}
    for track in ["track1_natural", "track2_fault_relevant"]:
        for size in [3, 5]:
            subset = [c for c in candidates if c["track"] == track and c["size"] == size]
            if not subset:
                continue
            key = f"{track}_size{size}"
            summary[key] = {"num_candidates": len(subset), "per_function": {}, "per_fault_frequency": {}}
            for fn in FUNCS:
                xs = [c["score"]["scores"][fn] for c in subset]
                total_detected = [c["result"]["num_detected_of_3"] for c in subset]
                rho, note = spearman(xs, total_detected)
                summary[key]["per_function"][fn] = {"spearman_rho": rho, "undefined_reason": note,
                                                      "mean_detected": sum(total_detected) / len(total_detected)}
            for fault in FAULTS:
                n_det = sum(1 for c in subset if c["result"]["fault_detected"].get(fault))
                summary[key]["per_fault_frequency"][fault] = {"detected_by_n": n_det, "of_total": len(subset)}
            summary[key]["total_infra_errors"] = sum(len(c["result"].get("infra_errors", [])) for c in subset)

    Path(f"{out_prefix}_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
