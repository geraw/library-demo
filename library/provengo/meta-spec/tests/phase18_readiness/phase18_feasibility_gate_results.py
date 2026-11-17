"""
Phase 18 Section 10/12 -- apply the Phase 17 feasibility_gate.py formula (unchanged,
reused, not reimplemented) to REAL, measured per-trace detection data for N1/N2/N3/C3,
regrouped at n=10 (the actual frozen Phase 15 pools), n=30 and n=50 (real traces
regrouped into larger candidate-pool sizes for feasibility MEASUREMENT purposes only --
never used as the actual final-experiment pools), and n=100 (all 100 real traces as one
group). No Method S / Method B outcome is read, computed, or referenced anywhere in this
script (Section 9 neutrality).

Thresholds (NON_DISCRIMINATING_LOW=0.05, NON_DISCRIMINATING_HIGH=0.95) are Phase 17's
own, predeclared before Phase 17 ever measured a family -- reused verbatim here, not
re-tuned.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
from feasibility_gate import classify, feasibility_gate  # noqa: E402

PHASE17_DIAG = json.load(open(os.path.join(HERE, "..", "phase17_sensitivity", "full_corpus_diagnosis_results.json")))
C3_DIAG = json.load(open(os.path.join(HERE, "c3_full_corpus_diagnosis_results.json")))

# Build a single pool-ordered per-trace DETECTED flag table for all 4 families.
rows17 = PHASE17_DIAG["per_trace"]
rowsC3 = {(r["pool"], r["trace"]): r["C3"] for r in C3_DIAG["per_trace"]}

detect = {"N1": [], "N2": [], "N3": [], "C3": []}
pool_of = []
for r in rows17:
    pool_of.append(r["pool"])
    for fam in ["N1", "N2", "N3"]:
        detect[fam].append(1 if r[fam] == "DETECTED" else 0)
    detect["C3"].append(1 if rowsC3[(r["pool"], r["trace"])] == "DETECTED" else 0)

assert len(pool_of) == 100, f"expected 100 traces, got {len(pool_of)}"

pool_ids = [f"pool{p:02d}" for p in range(1, 11)]


def indices_for(pids):
    return [i for i, p in enumerate(pool_of) if p in pids]


def report_grouping(label, groupings):
    print(f"\n=== {label} ===")
    verdicts_per_group = []
    for g in groupings:
        idxs = indices_for(g)
        n = len(idxs)
        verdicts = []
        for fam in ["N1", "N2", "N3", "C3"]:
            k = sum(detect[fam][i] for i in idxs)
            v = classify(fam, n=n, k=k)
            verdicts.append(v)
            print(f"  group={g} fam={fam} n={n} k={k} p={round(v.p_detect,4)} band={v.band}")
        passes = feasibility_gate(verdicts)
        print(f"  -> gate (>=2 SENSITIVE_TO_SELECTION families) passes for this group: {passes}")
        verdicts_per_group.append((g, verdicts, passes))
    return verdicts_per_group


# n=10: the ACTUAL 10 frozen Phase 15 pools, individually (real, not regrouped).
report_grouping("n=10 (actual frozen Phase 15 pools, each evaluated separately)", [[pid] for pid in pool_ids])

# n=30/50/100: real traces regrouped (feasibility measurement only, not new final-exp pools).
report_grouping("n=30 (real traces regrouped into 3 groups of 3 pools)", [pool_ids[0:3], pool_ids[3:6], pool_ids[6:9]])
report_grouping("n=50 (real traces regrouped into 2 groups of 5 pools)", [pool_ids[0:5], pool_ids[5:10]])
report_grouping("n=100 (all 100 real traces as one group)", [pool_ids[0:10]])

# Phase 17's own predeclared representative-mean convention, for direct comparability
# with its n=10 verdicts (mean k rounded, applied once rather than per-pool):
print("\n=== n=10, Phase 17's predeclared representative-mean convention (for comparability) ===")
import statistics  # noqa: E402
for fam in ["N1", "N2", "N3", "C3"]:
    per_pool_k = []
    for pid in pool_ids:
        idxs = indices_for([pid])
        per_pool_k.append(sum(detect[fam][i] for i in idxs))
    mean_k = statistics.mean(per_pool_k)
    v = classify(fam, n=10, k=round(mean_k))
    print(f"  fam={fam} per_pool_k={per_pool_k} mean_k={mean_k} rounded_k={round(mean_k)} "
          f"p={round(v.p_detect,4)} band={v.band}")
