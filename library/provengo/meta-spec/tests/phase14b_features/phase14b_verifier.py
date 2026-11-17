"""
Phase 14B independent ground-truth verifier for the revised suspicious-state and basic-state
feature catalogs.

Deliberately does NOT import phase14b_markers.js, lib_stories.js, dal.js, or
verify_state_features.py's predicate methods. It reconstructs model state directly from the raw
REST create/delete event stream using the same "Create: "/"Delete: " genuine-completion
convention already established and independently validated elsewhere in this research program
(verify_state_features.py, ensemble-code.js's extractLoanOrHoldCreateParams) - reusing that
convention is not reusing "the predicate implementation under test" (Section 9's requirement):
the predicates below are written fresh from the business-rule definitions in
canonical_feature_specs.json, not copied from phase14b_markers.js's JS logic.

NUMBER_OF_BOOKS=4 below is cross-checked against the live value, not independently guessed:
confirmed equal to lib_stories.js:4's NUMBER_OF_BOOKS at the time this file was written
(2026-11-07). If that constant is ever changed, this value must be updated to match - there is no
mechanism here that reads it automatically, since this module intentionally has no dependency on
the JS spec files.
"""
import json

NUMBER_OF_BOOKS = 4

# Canonical names (Stage A's naming is canonical; Phase 14B task text aliases are documented in
# canonical_feature_specs.json, not used as dict keys here).
SUSPICIOUS_FEATURES = [
    "LOAN_BLOCKED_VIA_USER_ONLY",
    "LOAN_BLOCKED_VIA_BOOK_ONLY",
    "LOAN_BLOCKED_VIA_BOTH",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_TWO_BOOKS_VIA_HOLDS_ONLY",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "BOOK_DELETE_BLOCKED_BY_HOLD_ONLY",
    "BOOK_DELETE_BLOCKED_BY_LOAN_ONLY",
    "USER_DELETE_BLOCKED_BY_HOLD_ONLY",
    "USER_DELETE_BLOCKED_BY_LOAN_ONLY",
    "LOAN_AND_HOLD_SAME_PAIR",
    "ALL_BOOKS_ON_LOAN",
]

# Dropped from Stage A's original 15-item list as PROVEN LOGICALLY EQUIVALENT to a feature already
# present (see canonical_feature_specs.json "dropped_as_redundant" for the proofs) - not
# implemented here, deliberately, per Section 11's "report before freezing" instruction rather
# than silently keeping or silently dropping them.
DROPPED_AS_REDUNDANT = ["BOOK_DELETE_BLOCKED_BOTH", "USER_DELETE_BLOCKED_BOTH"]

BASIC_FEATURES = [
    "BOOK_DELETE_ELIGIBLE",
    "USER_DELETE_ELIGIBLE",
    "LOAN_CREATABLE",
    "HOLD_WITHOUT_LOAN",
    "MULTI_USER_BOOK_RELATIONS",
]

ALL_FEATURES = SUSPICIOUS_FEATURES + BASIC_FEATURES


def get_data(ev):
    return ev.get("data", ev) if isinstance(ev, dict) else {}


def is_genuine(d, verb):
    p = d.get("parameters") or {}
    desc = p.get("description") or ""
    return d.get("lib") == "REST" and d.get("method") == verb and desc.startswith(
        "Create: " if verb == "POST" else "Delete: "
    )


class Phase14bState:
    def __init__(self):
        self.users = set()
        self.books = set()
        self.active_loans = set()     # (userId, bookId)
        self.active_holds = {}        # holdId -> (userId, bookId)
        self.books_ever_deleted = False

    # --- relation helpers, each scoped to a single entity id (Section 4's requirement that an
    # entity-specific predicate must not be influenced by an unrelated entity's relationships) ---
    def book_has_loan(self, book):
        return any(b == book for (u, b) in self.active_loans)

    def book_has_hold(self, book):
        return any(b == book for (u, b) in self.active_holds.values())

    def user_has_loan(self, user):
        return any(u == user for (u, b) in self.active_loans)

    def user_has_hold(self, user):
        return any(u == user for (u, b) in self.active_holds.values())

    def user_loan_book(self, user):
        """The book of user's single active loan, or None - at most one, by the SUT's per-user
        loan cap (sut.py add_loan)."""
        for (u, b) in self.active_loans:
            if u == user:
                return b
        return None

    # --- 5 suspicious features already instrumented pre-Phase-14B (re-verified independently) ---
    def loan_blocked_via(self, user, book):
        if (user, book) in self.active_loans:
            return None
        via_user = self.user_has_loan(user)
        via_book = self.book_has_loan(book)
        if via_user and via_book:
            return "both"
        if via_user:
            return "user"
        if via_book:
            return "book"
        return None

    def loan_blocked_via_user_only(self):
        return any(self.loan_blocked_via(u, b) == "user" for u in self.users for b in self.books)

    def loan_blocked_via_book_only(self):
        return any(self.loan_blocked_via(u, b) == "book" for u in self.users for b in self.books)

    def loan_blocked_via_both(self):
        return any(self.loan_blocked_via(u, b) == "both" for u in self.users for b in self.books)

    def book_loaned_with_active_hold(self):
        loaned = set(b for (u, b) in self.active_loans)
        held = set(b for (u, b) in self.active_holds.values())
        return len(loaned & held) > 0

    def book_with_multiple_active_holds(self):
        counts = {}
        for (u, b) in self.active_holds.values():
            counts[b] = counts.get(b, 0) + 1
        return any(c >= 2 for c in counts.values())

    # --- new Phase 14 features ---
    def user_two_books_via_holds_only(self):
        """Independent of USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS - deliberately NOT mutually
        exclusive with it in general: a user with one loan and two holds on two further distinct
        books satisfies both (see canonical_feature_specs.json's documented counterexample)."""
        holds_by_user = {}
        for (u, b) in self.active_holds.values():
            holds_by_user.setdefault(u, set()).add(b)
        return any(len(books) >= 2 for books in holds_by_user.values())

    def user_loan_plus_hold_different_books(self):
        for u in self.users:
            loan_book = self.user_loan_book(u)
            if loan_book is None:
                continue
            for (hu, hb) in self.active_holds.values():
                if hu == u and hb != loan_book:
                    return True
        return False

    def book_delete_blocked_by_hold_only(self):
        return any(self.book_has_hold(b) and not self.book_has_loan(b) for b in self.books)

    def book_delete_blocked_by_loan_only(self):
        return any(self.book_has_loan(b) and not self.book_has_hold(b) for b in self.books)

    def user_delete_blocked_by_hold_only(self):
        return any(self.user_has_hold(u) and not self.user_has_loan(u) for u in self.users)

    def user_delete_blocked_by_loan_only(self):
        return any(self.user_has_loan(u) and not self.user_has_hold(u) for u in self.users)

    def loan_and_hold_same_pair(self):
        return any((u, b) in self.active_loans for (u, b) in self.active_holds.values())

    def all_books_on_loan(self):
        if self.books_ever_deleted:
            return False
        if len(self.books) != NUMBER_OF_BOOKS:
            return False
        return all(self.book_has_loan(b) for b in self.books)

    # --- 5 basic baseline features (BOOK_DELETE_ELIGIBLE etc. - reused definitions, re-verified) --
    def book_delete_eligible(self):
        return any(not self.book_has_loan(b) and not self.book_has_hold(b) for b in self.books)

    def user_delete_eligible(self):
        return any(not self.user_has_loan(u) and not self.user_has_hold(u) for u in self.users)

    def loan_creatable(self):
        return any(not self.user_has_loan(u) and not self.book_has_loan(b)
                   for u in self.users for b in self.books)

    def hold_without_loan(self):
        for (u, b) in self.active_holds.values():
            if not self.user_has_loan(u) and not self.book_has_loan(b):
                return True
        return False

    def multi_user_book_relations(self):
        rels = list(self.active_loans) + list(self.active_holds.values())
        for i in range(len(rels)):
            for j in range(i + 1, len(rels)):
                if rels[i][0] != rels[j][0] and rels[i][1] != rels[j][1]:
                    return True
        return False

    def evaluate_all(self):
        return {
            "LOAN_BLOCKED_VIA_USER_ONLY": self.loan_blocked_via_user_only(),
            "LOAN_BLOCKED_VIA_BOOK_ONLY": self.loan_blocked_via_book_only(),
            "LOAN_BLOCKED_VIA_BOTH": self.loan_blocked_via_both(),
            "BOOK_LOANED_WITH_ACTIVE_HOLD": self.book_loaned_with_active_hold(),
            "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": self.book_with_multiple_active_holds(),
            "USER_TWO_BOOKS_VIA_HOLDS_ONLY": self.user_two_books_via_holds_only(),
            "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": self.user_loan_plus_hold_different_books(),
            "BOOK_DELETE_BLOCKED_BY_HOLD_ONLY": self.book_delete_blocked_by_hold_only(),
            "BOOK_DELETE_BLOCKED_BY_LOAN_ONLY": self.book_delete_blocked_by_loan_only(),
            "USER_DELETE_BLOCKED_BY_HOLD_ONLY": self.user_delete_blocked_by_hold_only(),
            "USER_DELETE_BLOCKED_BY_LOAN_ONLY": self.user_delete_blocked_by_loan_only(),
            "LOAN_AND_HOLD_SAME_PAIR": self.loan_and_hold_same_pair(),
            "ALL_BOOKS_ON_LOAN": self.all_books_on_loan(),
            "BOOK_DELETE_ELIGIBLE": self.book_delete_eligible(),
            "USER_DELETE_ELIGIBLE": self.user_delete_eligible(),
            "LOAN_CREATABLE": self.loan_creatable(),
            "HOLD_WITHOUT_LOAN": self.hold_without_loan(),
            "MULTI_USER_BOOK_RELATIONS": self.multi_user_book_relations(),
        }


def replay_trace(events):
    """Returns (observed, marker_fired) dicts over ALL_FEATURES - "ever true over the whole
    trace" Set semantics, matching the Set-based coverage scoring convention used throughout this
    research program."""
    st = Phase14bState()
    observed = {k: False for k in ALL_FEATURES}
    marker_fired = {k: False for k in ALL_FEATURES}

    for ev in events:
        d = get_data(ev)
        if not isinstance(d, dict):
            continue

        feat = d.get("value")
        if d.get("lib") == "Ctrl" and d.get("verb") == "marker" and feat in marker_fired:
            marker_fired[feat] = True

        url = d.get("url") or ""
        p = d.get("parameters") or {}

        if is_genuine(d, "POST"):
            if "/users" in url and p.get("id") is not None:
                st.users.add(p["id"])
            elif "/books" in url and p.get("id") is not None:
                st.books.add(p["id"])
            elif "/loans" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_loans.add((p["userId"], p["bookId"]))
            elif "/holds" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_holds[p.get("id")] = (p["userId"], p["bookId"])
        elif is_genuine(d, "DELETE"):
            if "/users" in url and p.get("id") is not None:
                st.users.discard(p["id"])
            elif "/books" in url and p.get("id") is not None:
                st.books.discard(p["id"])
                st.books_ever_deleted = True
            elif "/loans" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_loans.discard((p["userId"], p["bookId"]))
            elif "/holds" in url and p.get("id") is not None:
                st.active_holds.pop(p["id"], None)

        snapshot = st.evaluate_all()
        for k, v in snapshot.items():
            if v:
                observed[k] = True

    return observed, marker_fired


def main(path):
    with open(path, "r", encoding="utf-8") as f:
        tests = json.load(f)

    true_count = {k: 0 for k in ALL_FEATURES}
    marker_count = {k: 0 for k in ALL_FEATURES}
    miss_count = {k: 0 for k in ALL_FEATURES}
    fp_count = {k: 0 for k in ALL_FEATURES}
    false_count = {k: 0 for k in ALL_FEATURES}

    for test in tests:
        observed, marker = replay_trace(test)
        for k in ALL_FEATURES:
            if observed[k]:
                true_count[k] += 1
                if not marker[k]:
                    miss_count[k] += 1
            else:
                false_count[k] += 1
                if marker[k]:
                    fp_count[k] += 1
            if marker[k]:
                marker_count[k] += 1

    n = len(tests)
    print(f"{n} traces\n")
    header = f"{'feature':<40}{'true':>8}{'marker':>8}{'miss':>8}{'miss rate':>12}{'false+':>8}{'fp rate':>10}"
    print(header)
    for k in ALL_FEATURES:
        miss_rate = (miss_count[k] / true_count[k]) if true_count[k] else float('nan')
        fp_rate = (fp_count[k] / false_count[k]) if false_count[k] else float('nan')
        miss_rate_s = f"{miss_rate:.1%}" if true_count[k] else "n/a (0 true)"
        fp_rate_s = f"{fp_rate:.1%}" if false_count[k] else "n/a (always true)"
        print(f"{k:<40}{true_count[k]:>5}/{n:<2}{marker_count[k]:>5}/{n:<2}{miss_count[k]:>5}/{n:<2}"
              f"{miss_rate_s:>12}{fp_count[k]:>5}/{n:<2}{fp_rate_s:>10}")
    return true_count, marker_count, miss_count, fp_count, n


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "diagnostic_traces/instrumented_diagnostic.json"
    main(path)
