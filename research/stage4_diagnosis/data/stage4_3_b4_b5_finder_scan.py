"""Stage 4.3 read-only static analysis script (B4+B5 half). Does NOT modify, import-and-mutate,
or replay against any SUT. Re-derives find_b4_candidates/find_b5_candidates's own checkpoint
structure (copied/instrumented here, not editing the real adapter file) to find, per trace, the
furthest checkpoint reached before the chain breaks -- a pure read-only diagnostic over existing
trace JSON. No SUT launched, no new traces generated, no production file touched."""
import json, sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\research_analysis\ranking_framework_v3\src")
from trace_observer import TraceObserver  # noqa: E402 (reused unmodified, read-only import)

POOLS_DIR = Path(r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\research_analysis\final_optimization\overnight_research_campaign\data\pools")

CP_NAMES = {
    0: "no REST events / no loans at all",
    1: "fewer than 2 distinct (user,book) loan pairs (insufficient relationship multiplicity)",
    2: "no cross-hold pair found for any (u1,b1)/(u2,b2) loan pair (missing relationship between entities)",
    3: "cross-hold pair exists, but no GET /loans?u1&b1 read after it (missing post-operation observation)",
    4: "read1 exists, but no DELETE of (u1,b1) after it (missing lifecycle transition)",
    5: "delete1 exists, but no recreate POST /loans(u1,b1) after it (missing lifecycle transition)",
    6: "recreate exists, but no second GET /loans?u1&b1 read after it (missing post-operation observation)",
    7: "read2 exists, but missing DELETE of hold1 or hold2 after it (missing lifecycle transition)",
    8: "both hold deletes exist, but no final GET /loans?u1&b1 read after the last one (missing post-operation observation)",
    9: "FULL B4 CANDIDATE SHAPE PRESENT",
}

CP5_NAMES = {
    0: "no REST events / no loans at all",
    1: "fewer than 2 distinct (user,book) loan pairs (insufficient relationship multiplicity)",
    2: "no cross-hold pair found for any (u1,b1)/(u2,b2) loan pair (missing relationship between entities)",
    3: "cross-hold pair exists, but no DELETE of (u1,b1) after it (missing lifecycle transition)",
    4: "delete1 exists, but no third-user loan+delete on b1 (book_side) after it (missing relationship between entities)",
    5: "book_side branch exists, but no u1-loan+delete on a third book (user_side) after delete1 (missing relationship between entities)",
    6: "both branches exist, but no recreate POST /loans(u1,b1) after both complete (missing lifecycle transition)",
    7: "recreate exists, but no final DELETE of (u1,b1) after it (missing lifecycle transition)",
    8: "final delete exists, but no GET /loans?u1&b1 read after it (missing post-operation observation)",
    9: "FULL B5 CANDIDATE SHAPE PRESENT",
}


def b4_max_checkpoint(obs: TraceObserver):
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"),
              obs.write_param_key(i, "id", "HOLD")) for i in obs.find("POST", "/holds")]
    holds = [(i, u, b, hk) for i, u, b, hk in holds if u and b and hk]
    if not loans:
        return 0, None, "no_loans"
    best = 1
    best_detail = None
    pairs_found = False
    cross_found = False
    for li1, u1, b1 in loans:
        for li2, u2, b2 in loans:
            if li2 == li1 or u1 == u2 or b1 == b2:
                continue
            pairs_found = True
            h1s = [(hi, hk) for hi, hu, hb, hk in holds if hu == u1 and hb == b2]
            h2s = [(hi, hk) for hi, hu, hb, hk in holds if hu == u2 and hb == b1]
            if not h1s or not h2s:
                continue
            cross_found = True
            for hi1, hk1 in h1s:
                for hi2, hk2 in h2s:
                    cross_done = max(li1, li2, hi1, hi2)
                    cp = 2
                    reads1 = [r for r in obs.find("GET", "/loans") if r > cross_done
                              and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                    if not reads1:
                        if cp > best:
                            best, best_detail = cp, (u1, b1, u2, b2)
                        continue
                    cp = 3
                    for r1 in reads1:
                        dels1 = [d for d in obs.find("DELETE", "") if d > r1 and set(obs.path_keys(d)) == {u1, b1}]
                        if not dels1:
                            if cp > best:
                                best, best_detail = cp, (u1, b1, u2, b2)
                            continue
                        cp = 4
                        for d1 in dels1:
                            recreates = [i for i in obs.find("POST", "/loans") if i > d1
                                         and obs.write_param_key(i, "userId", "USER") == u1
                                         and obs.write_param_key(i, "bookId", "BOOK") == b1]
                            if not recreates:
                                if cp > best:
                                    best, best_detail = cp, (u1, b1, u2, b2)
                                continue
                            cp = 5
                            for rc in recreates:
                                reads2 = [r for r in obs.find("GET", "/loans") if r > rc
                                          and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                if not reads2:
                                    if cp > best:
                                        best, best_detail = cp, (u1, b1, u2, b2)
                                    continue
                                cp = 6
                                for r2 in reads2:
                                    dh1s = [d for d in obs.find("DELETE", "") if d > r2 and obs.path_keys(d) == [hk1]]
                                    dh2s = [d for d in obs.find("DELETE", "") if d > r2 and obs.path_keys(d) == [hk2]]
                                    if not dh1s or not dh2s:
                                        if cp > best:
                                            best, best_detail = cp, (u1, b1, u2, b2)
                                        continue
                                    cp = 7
                                    for dh1 in dh1s:
                                        for dh2 in dh2s:
                                            if dh1 == dh2:
                                                continue
                                            last_del = max(dh1, dh2)
                                            finals = [r for r in obs.find("GET", "/loans") if r > last_del
                                                      and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                            cp2 = 9 if finals else 8
                                            if cp2 > best:
                                                best, best_detail = cp2, (u1, b1, u2, b2)
    sub = "no_pairs" if not pairs_found else ("no_cross" if not cross_found else "ok")
    return best, best_detail, sub


def b5_max_checkpoint(obs: TraceObserver):
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/holds")]
    holds = [(i, u, b) for i, u, b in holds if u and b]
    if not loans:
        return 0, None, "no_loans"
    best = 1
    best_detail = None
    pairs_found = False
    cross_found = False
    for li1, u1, b1 in loans:
        for li2, u2, b2 in loans:
            if li2 == li1 or u1 == u2 or b1 == b2:
                continue
            pairs_found = True
            h1s = [hi for hi, hu, hb in holds if hu == u1 and hb == b2]
            h2s = [hi for hi, hu, hb in holds if hu == u2 and hb == b1]
            if not h1s or not h2s:
                continue
            cross_found = True
            cross_done = max(li1, li2, h1s[0], h2s[0])
            cp = 2
            first_dels = [d for d in obs.find("DELETE", "") if d > cross_done and set(obs.path_keys(d)) == {u1, b1}]
            if not first_dels:
                if cp > best:
                    best, best_detail = cp, (u1, b1, u2, b2)
                continue
            cp = 3
            for d_first in first_dels:
                u3_loans = [(i, u3) for i, u3, b in loans if b == b1 and u3 not in (u1, u2) and i > d_first]
                if not u3_loans:
                    if cp > best:
                        best, best_detail = cp, (u1, b1, u2, b2)
                    continue
                cp = 4
                for li3, u3 in u3_loans:
                    d3s = [d for d in obs.find("DELETE", "") if d > li3 and set(obs.path_keys(d)) == {u3, b1}]
                    if not d3s:
                        if cp > best:
                            best, best_detail = cp, (u1, b1, u2, b2)
                        continue
                    cp = 5
                    for d3 in d3s:
                        u1_other = [(i, b3) for i, u, b3 in loans if u == u1 and b3 not in (b1, b2) and i > d_first]
                        if not u1_other:
                            if cp > best:
                                best, best_detail = cp, (u1, b1, u2, b2)
                            continue
                        cp = 6
                        for li4, b3 in u1_other:
                            d4s = [d for d in obs.find("DELETE", "") if d > li4 and set(obs.path_keys(d)) == {u1, b3}]
                            if not d4s:
                                if cp > best:
                                    best, best_detail = cp, (u1, b1, u2, b2)
                                continue
                            cp = 7
                            for d4 in d4s:
                                both_done = max(d3, d4)
                                recreates = [i for i in obs.find("POST", "/loans") if i > both_done
                                             and obs.write_param_key(i, "userId", "USER") == u1
                                             and obs.write_param_key(i, "bookId", "BOOK") == b1]
                                if not recreates:
                                    if cp > best:
                                        best, best_detail = cp, (u1, b1, u2, b2)
                                    continue
                                cp = 8
                                for rc in recreates:
                                    final_dels = [d for d in obs.find("DELETE", "") if d > rc and set(obs.path_keys(d)) == {u1, b1}]
                                    if not final_dels:
                                        if cp > best:
                                            best, best_detail = cp, (u1, b1, u2, b2)
                                        continue
                                    for fd in final_dels:
                                        reads = [r for r in obs.find("GET", "/loans") if r > fd
                                                 and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                        cp2 = 9 if reads else 8
                                        if cp2 > best:
                                            best, best_detail = cp2, (u1, b1, u2, b2)
    sub = "no_pairs" if not pairs_found else ("no_cross" if not cross_found else "ok")
    return best, best_detail, sub


def main():
    results_b4 = []
    results_b5 = []
    for p in range(12):
        f = POOLS_DIR / f"pool_{p}.json"
        traces = json.loads(f.read_text(encoding="utf-8"))
        for slot, trace in enumerate(traces):
            rest = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
            obs = TraceObserver(rest)
            cp4, det4, sub4 = b4_max_checkpoint(obs)
            cp5, det5, sub5 = b5_max_checkpoint(obs)
            results_b4.append({"pool": f"pool_{p}", "slot": slot, "checkpoint": cp4, "detail": det4, "sub": sub4})
            results_b5.append({"pool": f"pool_{p}", "slot": slot, "checkpoint": cp5, "detail": det5, "sub": sub5})

    for name, results, names_map in (("B4", results_b4, CP_NAMES), ("B5", results_b5, CP5_NAMES)):
        print(f"\n=== {name} ===")
        full = [r for r in results if r["checkpoint"] == 9]
        print(f"traces reaching FULL candidate shape (checkpoint 9): {len(full)}/120")
        best_overall = max(r["checkpoint"] for r in results)
        print(f"max checkpoint reached by any trace: {best_overall} ({names_map[best_overall]})")
        closest = [r for r in results if r["checkpoint"] == best_overall]
        print(f"traces reaching that max ({len(closest)}):")
        for r in closest[:5]:
            print(f"  {r['pool']} slot {r['slot']} detail={r['detail']}")
        from collections import Counter
        dist = Counter(r["checkpoint"] for r in results)
        print("checkpoint distribution:", dict(sorted(dist.items())))
        sub_dist = Counter((r["checkpoint"], r["sub"]) for r in results if r["checkpoint"] == 1)
        print("checkpoint-1 sub-category breakdown (no_pairs vs no_cross):", dict(sub_dist))

    out = Path(r"C:\Users\layan\library-demo\research\stage4_diagnosis\data\b4_b5_finder_scan_results.json")
    out.write_text(json.dumps({"B4": results_b4, "B5": results_b5}, indent=2), encoding="utf-8")
    print("\nsaved full per-trace results to", out)


if __name__ == "__main__":
    main()
