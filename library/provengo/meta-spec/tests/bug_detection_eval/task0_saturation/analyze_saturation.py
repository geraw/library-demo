"""
Builds the per-trace x per-mutant detection matrix from replay_matrix_raw.json, then derives
per-ensemble detection (OR over each already-selected ensemble's member trace indices) for both
ensemble sizes, for the 6 candidate ranking functions, using run_results.csv's own
selectedPoolIndices (read-only, proper CSV parser reused from ranking_eval_ensemble3).

Handling of the two investigated anomalies (documented in TASK0_MUTATION_SATURATION_REPORT.md,
not hidden here):
  - pool1 trace#1 (key "1_1"): REFERENCE itself cannot complete this trace (an id-reference-
    before-creation ordering issue in the trace's own event array, unrelated to any mutation -
    confirmed reproducible, not a transient blip). EXCLUDED from all analysis, all targets.
  - C1: every other (trace, C1) cell with no status-code divergence is NOT treated as "not
    detected" - C1 is marked NOT_MEASURABLE throughout, because its real divergence is in
    response body content (list membership under AND vs OR semantics), which this status-only
    replay cannot observe by construction (matches the historical catalog's own documented
    finding that C1 needs a new, content-aware oracle this script does not implement).
  - An UnmappedIdError on a MUTANT (not reference) for an otherwise-valid trace is treated as
    DETECTED: it means an earlier create/delete already diverged from the reference in a way
    that prevented a later id from ever being captured - a real downstream consequence of
    detection, not a measurement failure.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent

MUTANTS = ["M1", "M2", "M3", "M4", "M5", "N2", "N3", "C1"]
EXCLUDED_TRACES = {"1_1"}
CANDIDATES = ["mink3RankingFunction", "mink5RankingFunction", "hy2ProfileBLinearRankingFunction",
              "hy3ProfileALogRankingFunction", "combinedCoverageFunctionV3", "mink2RankingFunction"]


def load_detection_matrix():
    raw = json.load(open(HERE / "replay_matrix_raw.json"))
    detection = {}  # detection[traceKey][mutant] = True/False/"NOT_MEASURABLE"
    for key, targets in raw.items():
        if key in EXCLUDED_TRACES:
            continue
        detection[key] = {}
        for mutant in MUTANTS:
            divs = targets.get(mutant, [])
            if mutant == "C1":
                detection[key][mutant] = "NOT_MEASURABLE"
                continue
            detection[key][mutant] = len(divs) > 0  # any divergence (status mismatch OR UnmappedIdError) = detected
    return detection


def load_ensemble_selections(campaign_dir):
    """Reads run_results.csv (Python's stdlib csv module - RFC4180-correct, read-only) and
    returns a list of dicts with poolId/function/repId/selectedPoolIndices (as a list of ints)."""
    csv_path = HERE / ".." / ".." / campaign_dir / "run_results.csv"
    rows = []
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["function"] not in CANDIDATES:
                continue
            raw_indices = row["selectedPoolIndices"]
            sep = "-" if "-" in raw_indices else ","
            indices = [int(x) for x in raw_indices.split(sep) if x != ""]
            rows.append({"poolId": row["poolId"], "function": row["function"], "repId": row["repId"], "indices": indices})
    return rows


def ensemble_detects(pool_id, indices, mutant, detection):
    """OR over the ensemble's member trace indices. Returns True/False, or 'INDETERMINATE' if
    every member trace that could decide the outcome is excluded/not-measurable."""
    seen_any_valid = False
    for idx in indices:
        key = f"{pool_id}_{idx}"
        if key in EXCLUDED_TRACES or key not in detection:
            continue
        val = detection[key][mutant]
        if val == "NOT_MEASURABLE":
            continue
        seen_any_valid = True
        if val is True:
            return True
    return False if seen_any_valid else "INDETERMINATE"


def main():
    detection = load_detection_matrix()
    n_traces = len(detection)
    print(f"Usable traces: {n_traces}/30 (excluded: {sorted(EXCLUDED_TRACES)})")

    # --- Per-mutant trace-level saturation (across all 29 usable traces, pool-blind) ---
    per_mutant = {}
    for mutant in MUTANTS:
        if mutant == "C1":
            per_mutant[mutant] = {"measurable": False, "reason": "status-only oracle cannot observe C1's content-level divergence (list membership under AND vs OR semantics) - see report"}
            continue
        vals = [detection[k][mutant] for k in detection]
        n_detect = sum(1 for v in vals if v)
        per_mutant[mutant] = {
            "measurable": True,
            "trace_detection_rate": n_detect / len(vals),
            "n_detect": n_detect,
            "n_total": len(vals),
            "always_detected": all(vals),
            "never_detected": not any(vals),
        }

    # --- Per-mutant, per-ensemble-size saturation, using the already-selected ensembles ---
    ensemble_results = {}
    for campaign_dir, size_label in [("ranking_eval_post_fuzzing", "size5"), ("ranking_eval_ensemble3", "size3")]:
        rows = load_ensemble_selections(campaign_dir)
        ensemble_results[size_label] = {}
        for mutant in MUTANTS:
            cells = []
            for r in rows:
                outcome = ensemble_detects(r["poolId"], r["indices"], mutant, detection)
                cells.append({"poolId": r["poolId"], "function": r["function"], "repId": r["repId"], "detected": outcome})
            ensemble_results[size_label][mutant] = cells

    # Summaries per mutant per size: fraction of ensembles (across the 54 cells: 3 pools x 6
    # functions x 3 reps) that detect, excluding INDETERMINATE from the denominator.
    summary = {}
    for size_label, by_mutant in ensemble_results.items():
        summary[size_label] = {}
        for mutant, cells in by_mutant.items():
            determinate = [c for c in cells if c["detected"] != "INDETERMINATE"]
            n_det = sum(1 for c in determinate if c["detected"] is True)
            n_tot = len(determinate)
            n_indeterminate = len(cells) - n_tot
            # Does detection ever differ between functions, i.e. does this mutant discriminate?
            by_fn = {}
            for c in determinate:
                by_fn.setdefault(c["function"], []).append(c["detected"])
            fn_rates = {fn: sum(1 for v in vals if v) / len(vals) for fn, vals in by_fn.items()}
            discriminates = len(set(round(v, 6) for v in fn_rates.values())) > 1 if fn_rates else None
            summary[size_label][mutant] = {
                "n_ensembles_determinate": n_tot,
                "n_indeterminate": n_indeterminate,
                "detection_rate": (n_det / n_tot) if n_tot else None,
                "always_detected": (n_det == n_tot) if n_tot else None,
                "never_detected": (n_det == 0) if n_tot else None,
                "per_function_detection_rate": fn_rates,
                "discriminates_between_functions": discriminates,
            }

    with open(HERE / "per_mutant_trace_saturation.json", "w") as f:
        json.dump(per_mutant, f, indent=2)
    with open(HERE / "detection_matrix.json", "w") as f:
        json.dump(detection, f, indent=2)
    with open(HERE / "ensemble_detection_raw.json", "w") as f:
        json.dump(ensemble_results, f, indent=2)
    with open(HERE / "ensemble_saturation_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("\n=== Per-mutant trace-level saturation ===")
    print(json.dumps(per_mutant, indent=2))
    print("\n=== Per-mutant ensemble-level saturation summary ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
