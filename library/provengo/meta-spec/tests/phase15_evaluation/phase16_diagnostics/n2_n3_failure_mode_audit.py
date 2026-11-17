"""
Phase 16 -- re-audit of N2/N3 reachability using the full 100-trace Phase 15 fresh-pool
corpus (10 pools x 10 traces), instead of Phase 15's own 25-trace smoke-diagnostic batch.

This is a READ-ONLY diagnostic over already-frozen Phase 15 artifacts (fresh_pools/, the
already-validated mutant_n2/mutant_n3 SUT implementations). It does NOT generate new
traces, does NOT modify N2/N3, does NOT run a new confirmatory S-vs-B comparison, and does
NOT feed its findings back into feature/mutant selection. Its only purpose is to classify,
with the Section 5 four-failure-mode framework (A: state not reached / B: state reached,
trigger not executed / C: trigger executed, no divergence / D: divergence produced, oracle
missed it), why N2 and N3 were not detected in Phase 15.

Reuses, unmodified, by import: ../../mutation_pilot/replay_driver.py (reset_sut,
replay_full_trace, load_trace).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "mutation_pilot"))
from replay_driver import load_trace, reset_sut, replay_full_trace, ResetFailedError  # noqa: E402

REFERENCE_URL = "http://127.0.0.1:23250"
N2_URL = "http://127.0.0.1:23257"
N3_URL = "http://127.0.0.1:23258"

POOLS_DIR = os.path.join(HERE, "..", "fresh_pools")
NUM_POOLS = 10
TRACES_PER_POOL = 10


def get_data(ev):
    return ev.get("data", ev) if isinstance(ev, dict) else {}


def is_genuine(d, verb):
    p = d.get("parameters") or {}
    desc = p.get("description") or ""
    return d.get("lib") == "REST" and d.get("method") == verb and desc.startswith(
        "Create: " if verb == "POST" else "Delete: "
    )


def run_full(base_url, events):
    reset_sut(base_url)
    log, id_map, checks = replay_full_trace(events, base_url)
    return log, id_map, checks


def classify_n2(events, ref_log):
    """State-A/B/C evidence for N2 using the REFERENCE replay log (ground truth of what
    actually happened -- actual_status, not just the model's intended event)."""
    active_loans = set()  # (userId, bookId) using model-local ids for pairing, consistent
    # within one trace since ids are stable placeholders for a given logical entity.
    precondition_index = None  # index of the successful (status==200) loan delete
    precondition_pair = None
    trigger_index = None

    for i, ev in enumerate(events):
        d = get_data(ev)
        status = ref_log[i].detail.get("actual_status") if i < len(ref_log) else None
        if d.get("method") == "POST" and is_genuine(d, "POST"):
            body = d.get("parameters") or {}
            # genuine create-loan events carry description "Create: Loan ..." - identify by path
        path = d.get("url") or ""
        if status == 201 and "/loans" in path and is_genuine(d, "POST"):
            # pull userId/bookId from the sent (substituted) body in ref_log, which has concrete ids
            sent = ref_log[i].detail.get("sent_body") or {}
            u, b = sent.get("userId"), sent.get("bookId")
            if u is not None and b is not None:
                active_loans.add((u, b))
        if status == 200 and "/loans/" in path and is_genuine(d, "DELETE") and precondition_index is None:
            # URL shape: /loans/{userId}/{bookId}
            parts = path.rstrip("/").split("/")
            if len(parts) >= 4:
                try:
                    u, b = int(parts[-2]), int(parts[-1])
                except ValueError:
                    u, b = parts[-2], parts[-1]
                precondition_index = i
                precondition_pair = (u, b)
                active_loans.discard((u, b))
        if precondition_index is not None and i > precondition_index and trigger_index is None:
            if status is not None and "/loans" in path and d.get("method") == "POST" and is_genuine(d, "POST"):
                sent = ref_log[i].detail.get("sent_body") or {}
                u, b = sent.get("userId"), sent.get("bookId")
                if (u, b) == precondition_pair:
                    trigger_index = i

    if precondition_index is None:
        return {"mode": "A_STATE_NOT_REACHED", "precondition_index": None, "trigger_index": None}
    if trigger_index is None:
        return {"mode": "B_STATE_REACHED_TRIGGER_NOT_EXECUTED", "precondition_index": precondition_index,
                "trigger_index": None, "precondition_pair": precondition_pair}
    return {"mode": "TRIGGER_FOUND", "precondition_index": precondition_index, "trigger_index": trigger_index,
            "precondition_pair": precondition_pair}


def classify_n3(events, ref_log):
    """State-A/B/C evidence for N3: find a successful (status==200) hold-delete, and check
    (from ground-truth active-loan tracking up to that point) whether the hold's book had an
    active loan from ANY user at that moment (N3's guard does not check which user)."""
    active_loans_by_book = {}  # bookId -> count of active loans currently referencing it
    active_holds = {}  # holdId -> (userId, bookId)
    precondition_index = None
    trigger_pair = None

    for i, ev in enumerate(events):
        d = get_data(ev)
        status = ref_log[i].detail.get("actual_status") if i < len(ref_log) else None
        path = d.get("url") or ""
        if status == 201 and "/loans" in path and is_genuine(d, "POST"):
            sent = ref_log[i].detail.get("sent_body") or {}
            b = sent.get("bookId")
            if b is not None:
                active_loans_by_book[b] = active_loans_by_book.get(b, 0) + 1
        if status == 200 and "/loans/" in path and is_genuine(d, "DELETE"):
            parts = path.rstrip("/").split("/")
            if len(parts) >= 4:
                try:
                    b = int(parts[-1])
                except ValueError:
                    b = parts[-1]
                if b in active_loans_by_book:
                    active_loans_by_book[b] = max(0, active_loans_by_book[b] - 1)
        if status == 201 and "/holds" in path and is_genuine(d, "POST"):
            created = ref_log[i].detail.get("captured_id_mapping") or {}
            sent = ref_log[i].detail.get("sent_body") or {}
            for key, sid in created.items():
                active_holds[sid] = (sent.get("userId"), sent.get("bookId"))
        if status == 200 and "/holds/" in path and is_genuine(d, "DELETE") and precondition_index is None:
            parts = path.rstrip("/").split("/")
            hold_sid = parts[-1]
            try:
                hold_sid = int(hold_sid)
            except ValueError:
                pass
            pair = active_holds.get(hold_sid)
            if pair is not None:
                _, book = pair
                if active_loans_by_book.get(book, 0) > 0:
                    precondition_index = i
                    trigger_pair = pair

    if precondition_index is None:
        return {"mode": "A_STATE_NOT_REACHED", "precondition_index": None}
    return {"mode": "TRIGGER_FOUND", "precondition_index": precondition_index, "pair": trigger_pair}


def main():
    results = {"N2": {"A": 0, "B": 0, "trigger_found": 0, "per_trace": []},
               "N3": {"A": 0, "trigger_found": 0, "per_trace": []}}
    total = 0
    for p in range(1, NUM_POOLS + 1):
        pool_id = f"pool{p:02d}"
        path = os.path.join(POOLS_DIR, f"{pool_id}.json")
        traces = json.load(open(path))
        for t_idx, events in enumerate(traces):
            total += 1
            ref_log, ref_map, ref_checks = run_full(REFERENCE_URL, events)
            n2c = classify_n2(events, ref_log)
            n3c = classify_n3(events, ref_log)

            n2_divergence = None
            if n2c["mode"] == "TRIGGER_FOUND":
                n2_log, _, _ = run_full(N2_URL, events)
                ti = n2c["trigger_index"]
                ref_status = ref_log[ti]["actual_status"] if ti < len(ref_log) else None
                mut_status = n2_log[ti].detail.get("actual_status") if ti < len(n2_log) else None
                n2_divergence = (ref_status == 201 and mut_status != 201)
                results["N2"]["trigger_found"] += 1
            elif n2c["mode"] == "A_STATE_NOT_REACHED":
                results["N2"]["A"] += 1
            else:
                results["N2"]["B"] += 1

            n3_divergence = None
            if n3c["mode"] == "TRIGGER_FOUND":
                n3_log, _, _ = run_full(N3_URL, events)
                ti = n3c["precondition_index"]
                ref_status = ref_log[ti]["actual_status"] if ti < len(ref_log) else None
                mut_status = n3_log[ti].detail.get("actual_status") if ti < len(n3_log) else None
                n3_divergence = (ref_status == 200 and mut_status != 200)
                results["N3"]["trigger_found"] += 1
            else:
                results["N3"]["A"] += 1

            results["N2"]["per_trace"].append({"pool": pool_id, "trace": t_idx, **n2c, "divergence_confirmed": n2_divergence})
            results["N3"]["per_trace"].append({"pool": pool_id, "trace": t_idx, **n3c, "divergence_confirmed": n3_divergence})

    results["total_traces"] = total
    out_path = os.path.join(HERE, "n2_n3_failure_mode_results.json")
    json.dump(results, open(out_path, "w"), indent=2)
    print(f"N2: A(state-not-reached)={results['N2']['A']}  B(reached,trigger-not-executed)={results['N2']['B']}  trigger_found={results['N2']['trigger_found']} / {total}")
    for row in results["N2"]["per_trace"]:
        if row.get("divergence_confirmed") is True:
            print("  N2 DIVERGENCE CONFIRMED:", row)
    print(f"N3: A(state-not-reached)={results['N3']['A']}  trigger_found={results['N3']['trigger_found']} / {total}")
    for row in results["N3"]["per_trace"]:
        if row.get("divergence_confirmed") is True:
            print("  N3 DIVERGENCE CONFIRMED:", row)
    print("Wrote", out_path)


if __name__ == "__main__":
    main()
