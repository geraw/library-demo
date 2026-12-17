"""Read-only static scan: run the real, unmodified find_b6_candidates / find_c1_candidates
finder functions against all 120 existing traces. No SUT launched, no files other than this
script and its output JSON written. Imports the real adapter modules; does not edit them."""
import json, sys, hashlib
from pathlib import Path

EVAL_DIR = Path(r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval")
B456_DIR = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_DIR = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
sys.path.insert(0, str(V3_DIR))
sys.path.insert(0, str(B456_DIR))

from state_fault_adapters import TraceObserver, find_c1_candidates  # noqa: E402
from b456_fault_adapters import find_b6_candidates  # noqa: E402

POOLS_DIR = EVAL_DIR / "research_analysis" / "final_optimization" / "overnight_research_campaign" / "data" / "pools"

results = {"B6": [], "C1": []}

for p in range(12):
    traces = json.loads((POOLS_DIR / f"pool_{p}.json").read_text(encoding="utf-8"))
    for slot, trace in enumerate(traces):
        rest = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
        th = hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]
        obs = TraceObserver(rest)

        # --- B6 ---
        try:
            b6_cands = find_b6_candidates(obs)
        except Exception as e:
            b6_cands = None
            b6_err = f"{type(e).__name__}: {e}"
        else:
            b6_err = None

        # manual partial-progress probe for B6 (mirrors the finder's own nested structure)
        loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
                 for i in obs.find("POST", "/loans")]
        loans = [(i, u, b) for i, u, b in loans if u and b]
        holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"),
                  obs.write_param_key(i, "id", "HOLD")) for i in obs.find("POST", "/holds")]
        holds = [(i, u, b, hk) for i, u, b, hk in holds if u and b and hk]
        distinct_loan_pairs = len({(u, b) for _, u, b in loans})
        two_diff_user_loans = any(
            ua != ub and b1 != b2
            for _, ua, b1 in loans for _, ub, b2 in loans
        )
        # does any holder have a hold on two books that are each independently loaned by a DIFFERENT user than the holder?
        holder_two_book_hits = 0
        for lia, ua, b1 in loans:
            for lib, ub, b2 in loans:
                if ua == ub or b1 == b2:
                    continue
                h1s = [(hi, hu, hk) for hi, hu, hb, hk in holds if hb == b1]
                h2s = [(hi, hu, hk) for hi, hu, hb, hk in holds if hb == b2]
                for hi1, uu1, hk1 in h1s:
                    for hi2, uu2, hk2 in h2s:
                        if uu1 == uu2:
                            holder_two_book_hits += 1
        num_books_get = len(obs.find("GET", "/books"))

        results["B6"].append({
            "pool": f"pool_{p}", "slot": slot, "trace_hash16": th,
            "candidates_found": len(b6_cands) if b6_cands is not None else None,
            "error": b6_err,
            "num_loans": len(loans), "num_holds": len(holds),
            "distinct_loan_pairs": distinct_loan_pairs,
            "has_two_different_user_loans_diff_books": two_diff_user_loans,
            "holder_two_book_hold_shape_hits": holder_two_book_hits,
            "num_get_books_calls": num_books_get,
        })

        # --- C1 ---
        try:
            c1_cands = find_c1_candidates(obs)
        except Exception as e:
            c1_cands = None
            c1_err = f"{type(e).__name__}: {e}"
        else:
            c1_err = None

        loan_creates = obs.find("POST", "/loans")
        pairs = []
        for i in loan_creates:
            u = obs.write_param_key(i, "userId", "USER")
            b = obs.write_param_key(i, "bookId", "BOOK")
            if u and b:
                pairs.append((i, u, b))
        distinct_pairs_c1 = len({(u, b) for _, u, b in pairs})
        get_loans_idx = obs.find("GET", "/loans")
        filtered_count = 0
        unfiltered_count = 0
        first_unfiltered_after_2pairs_preceded_by_filtered = False
        if len(pairs) >= 2:
            after_both = sorted(i for i, _, _ in pairs)[1]
            seen_filtered_before_unfiltered = False
            for r in get_loans_idx:
                params = (obs.events[r].get("data") or {}).get("parameters") or {}
                has_filter = any(k in params for k in ("userId", "bookId"))
                if has_filter:
                    filtered_count += 1
                else:
                    unfiltered_count += 1
                if r <= after_both:
                    continue
                params2 = (obs.events[r].get("data") or {}).get("parameters") or {}
                has_filter2 = any(k in params2 for k in ("userId", "bookId"))
                if has_filter2:
                    seen_filtered_before_unfiltered = True
                else:
                    if seen_filtered_before_unfiltered:
                        first_unfiltered_after_2pairs_preceded_by_filtered = True
                    break

        results["C1"].append({
            "pool": f"pool_{p}", "slot": slot, "trace_hash16": th,
            "candidates_found": len(c1_cands) if c1_cands is not None else None,
            "error": c1_err,
            "num_loan_creates": len(loan_creates), "distinct_loan_pairs": distinct_pairs_c1,
            "num_get_loans_calls": len(get_loans_idx),
            "filtered_get_loans_count": filtered_count, "unfiltered_get_loans_count": unfiltered_count,
            "filtered_before_first_unfiltered_after_2pairs": first_unfiltered_after_2pairs_preceded_by_filtered,
        })

out = Path(r"C:\Users\layan\library-demo\research\stage4_diagnosis\data\stage4_3_b6_c1_finder_scan_results.json")
out.write_text(json.dumps(results, indent=2), encoding="utf-8")

for fid in ("B6", "C1"):
    rows = results[fid]
    with_cands = [r for r in rows if (r["candidates_found"] or 0) > 0]
    print(f"{fid}: {len(with_cands)}/120 traces produce >=1 candidate")

b6_best = sorted(results["B6"], key=lambda r: (r["holder_two_book_hold_shape_hits"] > 0, r["distinct_loan_pairs"], r["num_holds"]), reverse=True)[:5]
print("\nB6 top-5 closest (by holder_two_book_hold_shape_hits, distinct_loan_pairs, num_holds):")
for r in b6_best:
    print(" ", r["pool"], r["slot"], r["trace_hash16"], "cands=", r["candidates_found"],
          "loans=", r["num_loans"], "holds=", r["num_holds"], "pairs=", r["distinct_loan_pairs"],
          "holder_shape_hits=", r["holder_two_book_hold_shape_hits"], "GET/books=", r["num_get_books_calls"])

c1_best = sorted(results["C1"], key=lambda r: (r["distinct_loan_pairs"], r["filtered_get_loans_count"], r["unfiltered_get_loans_count"]), reverse=True)[:8]
print("\nC1 top-8 closest (by distinct_loan_pairs, filtered count, unfiltered count):")
for r in c1_best:
    print(" ", r["pool"], r["slot"], r["trace_hash16"], "cands=", r["candidates_found"],
          "pairs=", r["distinct_loan_pairs"], "filtered=", r["filtered_get_loans_count"],
          "unfiltered=", r["unfiltered_get_loans_count"],
          "filtered_before_unfiltered=", r["filtered_before_first_unfiltered_after_2pairs"])

print("\nC1 distinct_loan_pairs distribution:", sorted({r["distinct_loan_pairs"] for r in results["C1"]}))
print("C1 traces with >=2 distinct loan pairs:", sum(1 for r in results["C1"] if r["distinct_loan_pairs"] >= 2))
print("C1 traces with >=2 distinct loan pairs AND >=1 filtered GET /loans:",
      sum(1 for r in results["C1"] if r["distinct_loan_pairs"] >= 2 and r["filtered_get_loans_count"] >= 1))
print("C1 traces with >=2 distinct loan pairs AND filtered-before-unfiltered pattern:",
      sum(1 for r in results["C1"] if r["filtered_before_first_unfiltered_after_2pairs"]))

print("\nB6 distinct_loan_pairs>=2 (different user, different book):",
      sum(1 for r in results["B6"] if r["has_two_different_user_loans_diff_books"]))
print("B6 traces with holder_two_book_hold_shape_hits > 0:",
      sum(1 for r in results["B6"] if r["holder_two_book_hold_shape_hits"] > 0))
print("B6 traces with any GET /books call at all:",
      sum(1 for r in results["B6"] if r["num_get_books_calls"] > 0))
