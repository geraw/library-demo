"""Task D: offline counterfactual recomputation from the SAME 132 already-replayed candidates'
feature data. No new SUT calls. Every counterfactual is a pure recomputation from
feature_data.json (itself derived from the real, unmodified ensemble-code.js)."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "feature_data.json").read_text(encoding="utf-8"))
STATE_FEATURES = ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
                   "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"]
NON_SATURATED_CTD = ["createLoan:DELETED,VALID", "createLoan:VALID,DELETED",
                      "createHold:DELETED,VALID", "createHold:VALID,DELETED",
                      "deleteHold:DELETED", "deleteLoan:DELETED"]
ALL_26 = json.loads((HERE / "feature_analysis_output.json").read_text(encoding="utf-8"))["all_26_units"]


def spearman(xs, ys):
    n = len(xs)
    if n < 2 or len(set(xs)) == 1 or len(set(ys)) == 1:
        return None, "constant vector"

    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    n_ = len(xs)
    mx, my = sum(rx) / n_, sum(ry) / n_
    cov = sum((rx[i] - mx) * (ry[i] - my) for i in range(n_))
    vx = sum((rx[i] - mx) ** 2 for i in range(n_))
    vy = sum((ry[i] - my) ** 2 for i in range(n_))
    if vx == 0 or vy == 0:
        return None, "zero rank variance"
    return cov / math.sqrt(vx * vy), None


def score_state_only(row, features=STATE_FEATURES):
    hit = set(row["state_features_hit"])
    return 100 * len([f for f in features if f in hit]) / len(features)


def score_ctd_only(row, units):
    hit = set(row["ctd_units_hit"])
    return 100 * len([u for u in units if u in hit]) / len(units)


def score_combined(row, state_feats, ctd_units, w_state=0.5):
    return w_state * score_state_only(row, state_feats) + (1 - w_state) * score_ctd_only(row, ctd_units)


def score_repetition_sum(row):
    # uncapped sum of per-feature trace counts -- rewards repetition without bound
    return sum(row["state_features_trace_count"].values())


counterfactuals = {
    "state_only_all5": [score_state_only(r) for r in data],
    "state_only_4_excl_LOAN_BLOCKED": [score_state_only(r, STATE_FEATURES[1:]) for r in data],
    "ctd_only_all26": [score_ctd_only(r, ALL_26) for r in data],
    "ctd_only_6_nonsaturated": [score_ctd_only(r, NON_SATURATED_CTD) for r in data],
    "combined_state_all5_ctd_all26_5050": [score_combined(r, STATE_FEATURES, ALL_26) for r in data],
    "combined_state_excl_loanblocked_ctd_nonsaturated_5050": [
        0.5 * score_state_only(r, STATE_FEATURES[1:]) + 0.5 * score_ctd_only(r, NON_SATURATED_CTD) for r in data],
    "repetition_sum_uncapped": [score_repetition_sum(r) for r in data],
}

outcomes = {
    "num_detected": [r["num_detected"] for r in data],
    "detected_F1": [r["detected_F1"] for r in data],
    "detected_F6": [r["detected_F6"] for r in data],
}

print(f"n={len(data)} candidates\n")
results = {}
for name, scores in counterfactuals.items():
    n_distinct = len(set(round(s, 3) for s in scores))
    row = {"n_distinct": n_distinct, "min": round(min(scores), 2), "max": round(max(scores), 2)}
    for oname, ys in outcomes.items():
        rho, reason = spearman(scores, ys)
        row[f"rho_vs_{oname}"] = round(rho, 3) if rho is not None else None
        if rho is None:
            row[f"rho_vs_{oname}_reason"] = reason
    results[name] = row
    print(name, "->", row)

(HERE / "counterfactual_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
print(f"\nwrote {HERE / 'counterfactual_results.json'}")
