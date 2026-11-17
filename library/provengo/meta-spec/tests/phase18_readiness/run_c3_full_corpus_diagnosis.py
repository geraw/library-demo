"""
Phase 18 -- run C3's diagnostic spec over the full, already-frozen 100-trace Phase 15
`fresh_pools` corpus, for real (live replay against the real reference SUT and the real
C3 mutant server), not structural JSON inference alone. Mirrors Phase 17's
run_full_corpus_diagnosis.py pattern exactly. Never touches feature coverage or
ensemble selection -- diagnostic only.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
from replay_driver import reset_sut, replay_full_trace  # noqa: E402
from precondition_trigger_instrumentation import diagnose_one_trace  # noqa: E402
from c3_diagnostic_spec import C3_SPEC  # noqa: E402

REFERENCE_URL = "http://127.0.0.1:23250"
POOLS_DIR = os.path.join(HERE, "..", "phase15_evaluation", "fresh_pools")
NUM_POOLS = 10


def main():
    tally = Counter()
    detail_rows = []
    total = 0
    for p in range(1, NUM_POOLS + 1):
        pool_id = f"pool{p:02d}"
        traces = json.load(open(os.path.join(POOLS_DIR, f"{pool_id}.json")))
        for t_idx, events in enumerate(traces):
            total += 1
            reset_sut(REFERENCE_URL)
            ref_log, _, _ = replay_full_trace(events, REFERENCE_URL)
            result = diagnose_one_trace(events, ref_log, C3_SPEC)
            tally[result.mode.value] += 1
            detail_rows.append({"pool": pool_id, "trace": t_idx, "C3": result.mode.value})

    print("Total traces:", total)
    print("C3", dict(tally))

    out = {"total_traces": total, "summary": {"C3": dict(tally)}, "per_trace": detail_rows}
    with open(os.path.join(HERE, "c3_full_corpus_diagnosis_results.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote c3_full_corpus_diagnosis_results.json")


if __name__ == "__main__":
    main()
