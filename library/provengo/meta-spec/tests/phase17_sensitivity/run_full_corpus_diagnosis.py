"""
Phase 17 Section 5/C -- run the generic precondition_trigger_instrumentation module
over the full, already-frozen 100-trace Phase 15 `fresh_pools` corpus for N1/N2/N3, as
an independent cross-check against Phase 16's one-off script's results (not a new
confirmatory S-vs-B comparison -- this never touches feature coverage or ensemble
selection).
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
from replay_driver import reset_sut, replay_full_trace  # noqa: E402
from precondition_trigger_instrumentation import diagnose_one_trace  # noqa: E402
from n1_n2_n3_diagnostic_specs import SPECS  # noqa: E402

REFERENCE_URL = "http://127.0.0.1:23250"
POOLS_DIR = os.path.join(HERE, "..", "phase15_evaluation", "fresh_pools")
NUM_POOLS = 10


def main():
    tallies = {name: Counter() for name in SPECS}
    detail_rows = []
    total = 0
    for p in range(1, NUM_POOLS + 1):
        pool_id = f"pool{p:02d}"
        traces = json.load(open(os.path.join(POOLS_DIR, f"{pool_id}.json")))
        for t_idx, events in enumerate(traces):
            total += 1
            reset_sut(REFERENCE_URL)
            ref_log, _, _ = replay_full_trace(events, REFERENCE_URL)
            row = {"pool": pool_id, "trace": t_idx}
            for name, spec in SPECS.items():
                result = diagnose_one_trace(events, ref_log, spec)
                tallies[name][result.mode.value] += 1
                row[name] = result.mode.value
            detail_rows.append(row)

    summary = {name: dict(c) for name, c in tallies.items()}
    print("Total traces:", total)
    for name, counts in summary.items():
        print(name, counts)

    out = {"total_traces": total, "summary": summary, "per_trace": detail_rows}
    with open(os.path.join(HERE, "full_corpus_diagnosis_results.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote full_corpus_diagnosis_results.json")


if __name__ == "__main__":
    main()
