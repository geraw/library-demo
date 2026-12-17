"""Unit validation: feed the generalized finder a hand-built trace matching EXACTLY the 17-step
sequence from Stage 3's b2_three_book_chain.py (constructed from the same user/book assignment),
and confirm it finds exactly 1 candidate with the expected owner/surviving_book."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ranking_framework_v3" / "src"))
from trace_observer import TraceObserver
from b2_generalized_adapter import find_b2_chain_candidates


def ev(method, url, params, expected=None):
    """`expected` defaults to the success code real generated/seeded traces always carry on every
    POST/DELETE (confirmed: 6159/6159 real POST/DELETE events across the Arm A/B/C corpus, plus
    the canonical b2_three_book_chain_candidate_trace.json fixture, set expectedResponseCodes on
    every one -- Stage 4.52.1 Part 4). This fixture reflects that realistic shape instead of the
    field's prior, unrealistic omission."""
    if expected is None and method in ("POST", "DELETE"):
        expected = [201] if method == "POST" else [200]
    d = {"lib": "REST", "method": method, "url": "http://x" + url, "parameters": params}
    if expected is not None:
        d["expectedResponseCodes"] = expected
    return {"data": d}


def build_trace():
    # U1=1 U2=2 U3=3 U4=4 U5=5 U6=6 U7=7 ; B1=1 B2=2 B3=3
    t = []
    t.append(ev("POST", "/loans", {"id": 101, "userId": 1, "bookId": 1}))          # 0: L1 U1->B1
    t.append(ev("POST", "/holds", {"id": 201, "userId": 2, "bookId": 1}))          # 1: hold U2 on B1
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK1}", {}))                          # 2: retire B1 under U1
    t.append(ev("POST", "/loans", {"id": 102, "userId": 1, "bookId": 2}))          # 3: L2 U1->B2
    t.append(ev("POST", "/loans", {"id": 103, "userId": 3, "bookId": 1}))          # 4: U3 reloans B1 -> handoffs[B1]
    t.append(ev("POST", "/holds", {"id": 202, "userId": 4, "bookId": 2}))          # 5: hold U4 on B2
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK2}", {}))                          # 6: retire B2 under U1
    t.append(ev("POST", "/loans", {"id": 104, "userId": 1, "bookId": 3}))          # 7: L3 U1->B3
    t.append(ev("POST", "/loans", {"id": 105, "userId": 5, "bookId": 2}))          # 8: U5 reloans B2 -> handoffs[B2]
    t.append(ev("POST", "/holds", {"id": 203, "userId": 6, "bookId": 3}))          # 9: hold U6 on B3
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK3}", {}))                          # 10: retire B3 under U1
    t.append(ev("DELETE", "/loans/@{USER5}/@{BOOK2}", {}))                          # 11: free B2 again
    t.append(ev("POST", "/loans", {"id": 106, "userId": 1, "bookId": 2}))          # 12: L4 U1->B2 (final)
    t.append(ev("POST", "/loans", {"id": 107, "userId": 7, "bookId": 3}))          # 13: U7 reloans B3 -> handoffs[B3]
    t.append(ev("DELETE", "/holds/@{HOLD201}", {}))                                 # 14: clear hold on B1
    t.append(ev("DELETE", "/loans/@{USER3}/@{BOOK1}", {}))                          # 15: clear loan on B1
    t.append(ev("DELETE", "/books/@{BOOK1}", {}))                                   # 16: delete_book(B1) -- trigger
    t.append(ev("GET", "/loans", {"userId": "@{USER1}", "bookId": "@{BOOK2}"}))     # 17: observation read
    return t


def main():
    trace = build_trace()
    obs = TraceObserver(trace)
    cands = find_b2_chain_candidates(obs)
    print("candidates found:", len(cands))
    for c in cands:
        print(c)
    assert len(cands) == 1, f"expected exactly 1 candidate, got {len(cands)}"
    c = cands[0]
    assert c["owner"] == "USER1", c
    assert c["surviving_book"] == "BOOK2", c
    assert c["deleted_book"] == "BOOK1", c
    assert c["read_idx"] == 17, c
    print("PASS: generalized finder correctly identifies the hand-derived 3-book chain shape.")


if __name__ == "__main__":
    main()
