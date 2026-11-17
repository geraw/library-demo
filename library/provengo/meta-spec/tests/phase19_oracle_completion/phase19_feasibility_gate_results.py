"""
Phase 19 -- re-apply Phase 17's frozen, predeclared feasibility-gate thresholds
(`feasibility_gate.classify`/`feasibility_gate.feasibility_gate`, imported unmodified)
to REAL, measured per-pool detection counts for every family examined across this
research program: N1-N3 (Phase 15/16/17/18), C3 (Phase 18), and C1/C2 (Phase 19, new).

No threshold here was changed from Phase 17's own module. No Method-S-vs-Method-B
outcome is computed or referenced anywhere in this file.
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
sys.path.insert(0, os.path.join(HERE, "..", "phase18_readiness"))
from feasibility_gate import classify, feasibility_gate  # noqa: E402

POOL_IDS = [f"pool{p:02d}" for p in range(1, 11)]


def per_pool_k(results_path: str, family_key: str) -> dict:
    data = json.load(open(results_path))
    k = defaultdict(int)
    for row in data["per_trace"]:
        if row.get(family_key) == "DETECTED":
            k[row["pool"]] += 1
    return {p: k.get(p, 0) for p in POOL_IDS}


def main():
    n1n2n3_path = os.path.join(HERE, "..", "phase17_sensitivity", "full_corpus_diagnosis_results.json")
    c3_path = os.path.join(HERE, "..", "phase18_readiness", "c3_full_corpus_diagnosis_results.json")
    c1c2_path = os.path.join(HERE, "c1_c2_full_corpus_diagnosis_results.json")

    k_n1 = per_pool_k(n1n2n3_path, "N1")
    k_n2 = per_pool_k(n1n2n3_path, "N2")
    k_n3 = per_pool_k(n1n2n3_path, "N3")
    k_c3 = per_pool_k(c3_path, "C3")
    k_c1 = per_pool_k(c1c2_path, "C1")
    k_c2 = per_pool_k(c1c2_path, "C2")

    all_k = {"N1": k_n1, "N2": k_n2, "N3": k_n3, "C3": k_c3, "C1": k_c1, "C2": k_c2}

    print("Per-pool real k and SENSITIVE_TO_SELECTION verdicts (n=10, m=5):\n")
    sensitive_count_by_family = {}
    for fam, pools in all_k.items():
        verdicts = [classify(fam, n=10, k=k, m=5) for k in pools.values()]
        n_sensitive_pools = sum(1 for v in verdicts if v.band == "SENSITIVE_TO_SELECTION")
        sensitive_count_by_family[fam] = n_sensitive_pools
        print(f"{fam}: k per pool = {list(pools.values())}")
        for pid, v in zip(pools.keys(), verdicts):
            print(f"    {pid}: k={v.k} p={v.p_detect:.4f} -> {v.band}")
        print(f"  -> {n_sensitive_pools}/10 pools SENSITIVE_TO_SELECTION\n")

    # Gate requires >=2 independent families that are reliably (not just occasionally)
    # SENSITIVE_TO_SELECTION. Using the same "majority of real pools" criterion Phase 18
    # already established for C3 (7/10), not a new post-hoc rule.
    RELIABLY_SENSITIVE_MAJORITY = 6  # >=6/10 pools, matching Phase 18's own C3 precedent
    reliably_sensitive = [fam for fam, cnt in sensitive_count_by_family.items() if cnt >= RELIABLY_SENSITIVE_MAJORITY]
    print("Families reliably (>=6/10 pools) SENSITIVE_TO_SELECTION:", reliably_sensitive)
    gate_passes = len(reliably_sensitive) >= 2
    print("\nFEASIBILITY GATE (>=2 independent reliably-sensitive families) PASSES:", gate_passes)

    with open(os.path.join(HERE, "phase19_feasibility_gate_output.txt"), "w") as f:
        for fam, pools in all_k.items():
            verdicts = [classify(fam, n=10, k=k, m=5) for k in pools.values()]
            f.write(f"{fam}: k per pool = {list(pools.values())}\n")
            for pid, v in zip(pools.keys(), verdicts):
                f.write(f"    {pid}: k={v.k} p={v.p_detect:.4f} -> {v.band}\n")
            f.write(f"  -> {sensitive_count_by_family[fam]}/10 pools SENSITIVE_TO_SELECTION\n\n")
        f.write(f"Families reliably (>=6/10 pools) SENSITIVE_TO_SELECTION: {reliably_sensitive}\n")
        f.write(f"FEASIBILITY GATE (>=2 independent reliably-sensitive families) PASSES: {gate_passes}\n")


if __name__ == "__main__":
    main()
