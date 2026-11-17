"""Supplementary, clearly-exploratory tie-break tier analysis for M1/M2_M3/M4/M5,
recomputed from the stored per_trace_rows in reports_phase15_results.json (no new SUT
calls). Not part of the primary metric (N1) - see phase15_protocol_freeze.md."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase14b_features"))
import common_selection as cs  # noqa: E402
import phase14b_verifier as pv  # noqa: E402


class Rec:
    __slots__ = ("trace_index", "features_gt", "exploratory_detected")

    def __init__(self, trace_index, features_gt, exploratory_detected):
        self.trace_index = trace_index
        self.features_gt = features_gt
        self.exploratory_detected = exploratory_detected


def ensemble_detects_fam(ensemble, fam):
    return any(t.exploratory_detected[fam] for t in ensemble)


def main():
    data = json.load(open(os.path.join(HERE, "reports_phase15_results.json")))
    fams = ["M1", "M2_M3", "M4", "M5"]
    summary = {fam: [] for fam in fams}

    for pool_id, rows in data["per_trace_rows"].items():
        recs = []
        for r in rows:
            m1 = r["exploratory_classifications"]["M1"] == "DETECTED"
            m2m3 = r["exploratory_classifications"]["M2"] == "DETECTED" or r["exploratory_classifications"]["M3"] == "DETECTED"
            m4 = r["exploratory_classifications"]["M4"] == "DETECTED"
            m5 = r["exploratory_classifications"]["M5"] == "DETECTED"
            recs.append(Rec(r["trace_index"], set(r["features_gt"]), {"M1": m1, "M2_M3": m2m3, "M4": m4, "M5": m5}))

        all_combos = list(cs.all_ensembles(recs, 5))

        for feat_label, feats in [("S", pv.SUSPICIOUS_FEATURES), ("B", pv.BASIC_FEATURES)]:
            best_score = None
            tied = []
            for combo in all_combos:
                score = cs.generic_L_vector(combo, feats)
                if best_score is None or score > best_score:
                    best_score = score
                    tied = [combo]
                elif score == best_score:
                    tied.append(combo)
            for fam in fams:
                hits = sum(1 for combo in tied if ensemble_detects_fam(combo, fam))
                rate = hits / len(tied) if tied else None
                ceiling = any(ensemble_detects_fam(combo, fam) for combo in all_combos)
                summary[fam].append({
                    "pool": pool_id, "method": feat_label, "tier_size": len(tied),
                    "reach_rate": rate, "ceiling_achievable": ceiling,
                })

    for fam in fams:
        print(f"=== {fam} ===")
        s_rates = [r["reach_rate"] for r in summary[fam] if r["method"] == "S" and r["ceiling_achievable"]]
        b_rates = [r["reach_rate"] for r in summary[fam] if r["method"] == "B" and r["ceiling_achievable"]]
        n_ceiling = sum(1 for r in summary[fam] if r["method"] == "S" and r["ceiling_achievable"])
        print(f"  pools where ceiling achievable: {n_ceiling}/10")
        if s_rates:
            print(f"  mean S tier ceiling-reach-rate (ceiling-achievable pools only): {sum(s_rates)/len(s_rates):.3f}")
        if b_rates:
            print(f"  mean B tier ceiling-reach-rate (ceiling-achievable pools only): {sum(b_rates)/len(b_rates):.3f}")
        for r in summary[fam]:
            print("   ", r)

    with open(os.path.join(HERE, "reports_phase15_exploratory_tiebreak.json"), "w") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
