"""Compares the 3 repeated ensemble-selection runs per function (same pool, same CLI args,
different process invocations -- no --seed flag exists on `provengo ensemble`, confirmed via
--help) to see whether the OPTIMIZER'S SELECTED ENSEMBLE varies run-to-run despite an identical
reported score, and whether mathematically-identical functions (combinedCoverageFunctionV3 vs
ws1BalancedRankingFunction) select the same ensemble as each other.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data" / "stability"
POOL_PATH = HERE.parents[2] / "real_fault_detection_sprint" / "data" / "fresh_pool.json"


def trace_hash(trace):
    reduced = [
        {"method": (e.get("data") or {}).get("method"), "url": (e.get("data") or {}).get("url"),
         "parameters": (e.get("data") or {}).get("parameters")}
        for e in trace
    ]
    return hashlib.sha256(json.dumps(reduced, sort_keys=True).encode()).hexdigest()[:12]


def main():
    pool = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    pool_hash_to_idx = {trace_hash(t): i for i, t in enumerate(pool)}

    files = sorted(DATA_DIR.glob("ens_*.json"))
    by_function = {}
    for f in files:
        # ens_<function>_size<N>_rep<K>.json
        stem = f.stem[len("ens_"):]
        fn_part, rep_part = stem.rsplit("_rep", 1)
        ensemble = json.loads(f.read_text(encoding="utf-8"))
        indices = tuple(sorted(pool_hash_to_idx.get(trace_hash(t), -1) for t in ensemble))
        by_function.setdefault(fn_part, []).append((int(rep_part), indices))

    print(f"{len(pool)}-trace pool, {len(files)} runs across {len(by_function)} functions\n")
    all_selected_sets = {}
    for fn, reps in sorted(by_function.items()):
        reps.sort()
        unique_selections = sorted(set(idx for _, idx in reps))
        print(f"{fn}:")
        for rep, idx in reps:
            print(f"  rep{rep}: pool_indices={idx}")
        print(f"  -> {len(unique_selections)} distinct ensemble(s) across {len(reps)} repeats: {unique_selections}")
        all_selected_sets[fn] = unique_selections
        print()

    fns = list(all_selected_sets.keys())
    print("Cross-function comparison (selection overlap despite identical/near-identical scores):")
    for i in range(len(fns)):
        for j in range(i + 1, len(fns)):
            a, b = set(all_selected_sets[fns[i]]), set(all_selected_sets[fns[j]])
            print(f"  {fns[i]} vs {fns[j]}: shared selections = {a & b if (a & b) else 'NONE'}")


if __name__ == "__main__":
    main()
