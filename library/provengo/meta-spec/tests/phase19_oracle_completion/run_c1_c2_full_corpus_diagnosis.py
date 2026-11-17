"""
Phase 19 -- run C1 and C2's body-aware diagnostic specs over the full, already-frozen
100-trace Phase 15 `fresh_pools` corpus, live against the real reference SUT and the
real C1/C2 mutant servers. Mirrors `phase18_readiness/run_c3_full_corpus_diagnosis.py`
exactly in structure, swapped for body-aware (not status-only) classification.
Diagnostic only -- never touches feature coverage or ensemble selection.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
from replay_driver import reset_sut, replay_full_trace  # noqa: E402
from body_aware_instrumentation import diagnose_one_trace_body_aware  # noqa: E402
from c1_c2_diagnostic_specs import C1_SPEC, C2_SPEC  # noqa: E402

REFERENCE_URL = "http://127.0.0.1:23250"
POOLS_DIR = os.path.join(HERE, "..", "phase15_evaluation", "fresh_pools")
NUM_POOLS = 10


def main():
    tally = {"C1": Counter(), "C2": Counter()}
    detail_rows = []
    total = 0
    for p in range(1, NUM_POOLS + 1):
        pool_id = f"pool{p:02d}"
        traces = json.load(open(os.path.join(POOLS_DIR, f"{pool_id}.json")))
        for t_idx, events in enumerate(traces):
            total += 1
            reset_sut(REFERENCE_URL)
            ref_log, _, _ = replay_full_trace(events, REFERENCE_URL)

            r1 = diagnose_one_trace_body_aware(events, ref_log, C1_SPEC)
            r2 = diagnose_one_trace_body_aware(events, ref_log, C2_SPEC)
            tally["C1"][r1.mode.value] += 1
            tally["C2"][r2.mode.value] += 1
            detail_rows.append({
                "pool": pool_id, "trace": t_idx,
                "C1": r1.mode.value, "C1_trigger_index": r1.trigger_event_index,
                "C2": r2.mode.value, "C2_trigger_index": r2.trigger_event_index,
            })

    print("Total traces:", total)
    print("C1", dict(tally["C1"]))
    print("C2", dict(tally["C2"]))

    out = {
        "total_traces": total,
        "summary": {"C1": dict(tally["C1"]), "C2": dict(tally["C2"])},
        "per_trace": detail_rows,
    }
    with open(os.path.join(HERE, "c1_c2_full_corpus_diagnosis_results.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote c1_c2_full_corpus_diagnosis_results.json")


if __name__ == "__main__":
    main()
