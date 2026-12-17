"""Computes frequency, co-occurrence, redundancy, pool-distribution, and detection-association
statistics for the 5 State Features and 26 CTD units, from feature_data.json (132 real pilot
candidates). Offline only -- no SUT calls."""
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "feature_data.json").read_text(encoding="utf-8"))

STATE_FEATURES = ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
                   "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"]
CTD_UNITS = json.loads((HERE / "feature_data.json").read_text(encoding="utf-8"))  # placeholder, replaced below


def point_biserial(binary_x, binary_y):
    """Correlation between two 0/1 vectors (phi coefficient), with explicit undefined handling."""
    n = len(binary_x)
    if n < 2:
        return None, "fewer than 2 candidates"
    if len(set(binary_x)) == 1:
        return None, "feature is constant (always/never present) across all candidates"
    if len(set(binary_y)) == 1:
        return None, "outcome is constant across all candidates"
    mx, my = sum(binary_x) / n, sum(binary_y) / n
    cov = sum((binary_x[i] - mx) * (binary_y[i] - my) for i in range(n))
    vx = sum((binary_x[i] - mx) ** 2 for i in range(n))
    vy = sum((binary_y[i] - my) ** 2 for i in range(n))
    if vx == 0 or vy == 0:
        return None, "zero variance"
    return cov / math.sqrt(vx * vy), None


def analyze_binary_features(get_present_fn, feature_names, label):
    n = len(data)
    results = {}
    presence_vectors = {}
    for f in feature_names:
        vec = [1 if get_present_fn(row, f) else 0 for row in data]
        presence_vectors[f] = vec
        freq = sum(vec)
        by_pool = defaultdict(lambda: [0, 0])
        for row, v in zip(data, vec):
            key = (row["track"], row["size"], row["pool_id"])
            by_pool[key][0] += v
            by_pool[key][1] += 1
        pool_rates = {str(k): round(c / t, 3) if t else None for k, (c, t) in by_pool.items()}
        assoc = {}
        for outcome in ["detected_B1", "detected_F1", "detected_F6"]:
            y = [row[outcome] for row in data]
            rho, reason = point_biserial(vec, y)
            assoc[outcome] = {"phi": rho, "undefined_reason": reason}
        results[f] = {
            "frequency": freq, "of_total": n, "frequency_pct": round(100 * freq / n, 1),
            "saturated_always_present": freq == n, "never_present": freq == 0,
            "per_pool_rate": pool_rates, "detection_association": assoc,
        }
    # pairwise co-occurrence / redundancy (phi between feature pairs)
    redundancy = {}
    for i, f1 in enumerate(feature_names):
        for f2 in feature_names[i + 1:]:
            rho, reason = point_biserial(presence_vectors[f1], presence_vectors[f2])
            redundancy[f"{f1}__{f2}"] = {"phi": rho, "undefined_reason": reason}
    return results, redundancy, presence_vectors


def main():
    n = len(data)
    print(f"Loaded {n} candidates.\n")

    state_results, state_redundancy, state_vectors = analyze_binary_features(
        lambda row, f: f in row["state_features_hit"], STATE_FEATURES, "state")

    print("=== STATE FEATURES ===")
    for f, r in state_results.items():
        print(f"{f}: freq={r['frequency']}/{r['of_total']} ({r['frequency_pct']}%) "
              f"saturated={r['saturated_always_present']} never={r['never_present']}")
        for outcome, a in r["detection_association"].items():
            print(f"    vs {outcome}: phi={round(a['phi'],3) if a['phi'] is not None else None} "
                  f"({a['undefined_reason'] or 'defined'})")
    print("\nState feature pairwise redundancy (phi):")
    for pair, r in state_redundancy.items():
        print(f"  {pair}: phi={round(r['phi'],3) if r['phi'] is not None else None} ({r['undefined_reason'] or 'defined'})")

    ctd_units = json.loads((HERE / "..").joinpath("scripts", "feature_data.json").read_text(encoding="utf-8"))
    # Recover the exact 26-unit universe from the extraction script's own stdout capture isn't
    # available here; rebuild from CTD_ACTION data embedded in any candidate's own hit list union
    # is insufficient (a unit never hit by anyone would be invisible) -- so the universe is read
    # directly from ensemble-code.js's own CTD_FEASIBLE_COMBINATIONS_BY_ACTION structure, verbatim,
    # not re-derived by guessing.
    all_units = [
        "createBook:VALID", "createUser:VALID",
        "createLoan:VALID,VALID", "createLoan:VALID,VALID_NONEXISTENT",
        "createLoan:VALID_NONEXISTENT,VALID", "createLoan:VALID_NONEXISTENT,VALID_NONEXISTENT",
        "createLoan:DELETED,VALID", "createLoan:VALID,DELETED",
        "createHold:VALID,VALID", "createHold:VALID,VALID_NONEXISTENT",
        "createHold:VALID_NONEXISTENT,VALID", "createHold:VALID_NONEXISTENT,VALID_NONEXISTENT",
        "createHold:DELETED,VALID", "createHold:VALID,DELETED",
        "deleteBook:VALID", "deleteBook:VALID_NONEXISTENT", "deleteBook:DELETED",
        "deleteUser:VALID", "deleteUser:VALID_NONEXISTENT", "deleteUser:DELETED",
        "deleteHold:VALID", "deleteHold:VALID_NONEXISTENT", "deleteHold:DELETED",
        "deleteLoan:VALID", "deleteLoan:VALID_NONEXISTENT", "deleteLoan:DELETED",
    ]
    assert len(all_units) == 26

    ctd_results, ctd_redundancy, ctd_vectors = analyze_binary_features(
        lambda row, u: u in row["ctd_units_hit"], all_units, "ctd")

    print("\n\n=== CTD UNITS ===")
    for u, r in ctd_results.items():
        print(f"{u}: freq={r['frequency']}/{r['of_total']} ({r['frequency_pct']}%) "
              f"saturated={r['saturated_always_present']} never={r['never_present']}")

    out = {
        "n_candidates": n,
        "state_features": state_results, "state_redundancy": state_redundancy,
        "ctd_units": ctd_results,
        "all_26_units": all_units,
    }
    (HERE / "feature_analysis_output.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nFull analysis written to {HERE / 'feature_analysis_output.json'}")


if __name__ == "__main__":
    main()
