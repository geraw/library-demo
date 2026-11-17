"""
Phase 15 Stage 15A -- Mutant N2 ("delete_loan reports success but does not remove the
record" -- a state-consistency defect).

This is a DELIBERATE, EXPERIMENTAL COPY of library/sut/sut.py (delete_loan,
sut.py:276-294 in the current reference implementation). The original
library/sut/sut.py is never modified by this file or by anything that runs it.

Reference behavior: DELETE /loans/<userId>/<bookId> removes the matching loan record
and returns 200. This mutant keeps the existence check (so "Loan not found" -> 404 is
unaffected) and still RETURNS 200, but skips the actual removal from the `loans` list:

    matched = [loan for loan in loans if ...]
    if not matched:
        return jsonify({"error": "Loan not found"}), 404
    # MUTATION: the line that reassigns `loans` to exclude the matched record is
    # removed. The loan stays in `loans` even though the response claims it was deleted.
    return jsonify({"message": "Loan deleted"}), 200

Independence from M1-M5 and N1: M1 (loan exclusivity cap), M2/M3 (hold-vs-loan delete
guard disjunct), M4 (hold-cap addition) and M5 (loan referencing a nonexistent book)
are all about whether a CREATE or DELETE is correctly accepted/rejected. N1 (this
phase's other new mutant) is about field validation on creation. N2 is different again:
it is about whether an operation's claimed EFFECT on stored state actually happens --
a "state consistency" / entity-lifecycle defect (explicitly one of the investigation
areas listed in the Phase 15 task's Section 5), not a business-rule-guard defect at
all. The delete REQUEST is correctly accepted; what differs is whether the deletion
actually occurred.

Reachability and observability (verified before acceptance via a live smoke test, see
phase15_mutant_audit.md Section 2 and phase15_smoke_test_results.json): this defect is
NOT directly visible in delete_loan's own response (200 either way) or in any list/
search endpoint's response (Phase 15's repository audit confirmed -- see
phase15_mutant_audit.md Section 4 -- that EVERY list/search-returning oracle in
interfaces.library.js, e.g. readSutList, checks only the HTTP status code, never body
content; this is a systemic, pre-existing oracle limitation, not specific to N2).
However, it IS observable through an entirely ordinary, already-modeled FOLLOW-UP
action: lib_stories.js's "createLoan" bthread (lib_stories.js:177-179) is driven by the
DAL's local `UserBook.CanCreateLoan` query, which is updated OPTIMISTICALLY the moment
the model's own "deleteLoan" bthread (lib_stories.js:226-228) fires -- the DAL assumes
the delete succeeded and removes the loan from ITS OWN local state regardless of what
the real SUT actually did (confirmed structurally in Phase 9A: DAL state is driven
purely by which events the model chose to execute, never by live SUT responses). This
makes the model's own engine naturally re-attempt createLoan for the SAME (user, book)
pair immediately after deleting it, expecting 201. Against the reference SUT this
succeeds (the loan is genuinely gone). Against N2, the real SUT still privately holds
the old loan record, so this retried createLoan hits sut.py's existing
"User already has an active loan" (or "Loan already exists") guard and returns 400
instead of the expected 201 -- a difference the EXISTING pure-status-code oracle
already detects, no new oracle machinery required.

Usage:
    python mutant_n2_delete_loan_noop_sut.py [port]

If no port is given, defaults to 23257 (a fresh Phase 15 mutant test port -- distinct
from 23250 [reference]/23251-23255 [M1-M5]/23256 [N1]).
"""

import logging
import random
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

from flask import Flask, Response, jsonify, request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

users: List[Dict[str, Any]] = []
books: List[Dict[str, Any]] = []
loans: List[Dict[str, Any]] = []
holds: List[Dict[str, Any]] = []


def parse_positive_int(value: Any, field_name: str) -> Tuple[bool, Optional[int], Optional[str]]:
    if isinstance(value, bool):
        return False, None, f"{field_name} must be a positive integer"
    if isinstance(value, int):
        numeric = value
    elif isinstance(value, str):
        value = value.strip()
        if value == "" or not re.fullmatch(r"\d+", value):
            return False, None, f"{field_name} must be a positive integer"
        numeric = int(value)
    else:
        return False, None, f"{field_name} must be a positive integer"

    if numeric <= 0:
        return False, None, f"{field_name} must be a positive integer"
    return True, numeric, None


_ID_MIN = 100000
_ID_MAX = 999999
_issued_ids: Dict[str, set] = {"users": set(), "books": set(), "loans": set(), "holds": set()}


def generate_unique_id(id_kind: str) -> int:
    issued = _issued_ids[id_kind]
    while True:
        candidate = random.randint(_ID_MIN, _ID_MAX)
        if candidate not in issued:
            issued.add(candidate)
            return candidate


def _reset_id_counter(id_kind: str, seeded_ids: set) -> None:
    _issued_ids[id_kind] = set(seeded_ids)


def get_json_object() -> Tuple[Optional[Dict[str, Any]], Optional[Response]]:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, (jsonify({"error": "request body must be a JSON object"}), 400)
    return payload, None


@app.route("/reset", methods=["POST"])
def reset_database() -> "tuple[Response, int]":
    global users, books, loans, holds

    users = []
    loans = []
    holds = []
    books = []

    if request.is_json:
        data = request.get_json(silent=True) or {}
        if isinstance(data, dict):
            if "users" in data:
                users.extend(data["users"])
            if "loans" in data:
                loans.extend(data["loans"])
            if "holds" in data:
                holds.extend(data["holds"])
            if "books" in data:
                books.extend(data["books"])

    _reset_id_counter("users", {u["id"] for u in users})
    _reset_id_counter("books", {b["id"] for b in books})
    _reset_id_counter("loans", {loan["id"] for loan in loans})
    _reset_id_counter("holds", {hold["id"] for hold in holds})

    return (
        jsonify(
            {
                "message": "Database reset",
                "status": {
                    "users": len(users),
                    "loans": len(loans),
                    "holds": len(holds),
                    "books": len(books),
                },
            }
        ),
        200,
    )


@app.route("/users", methods=["POST"])
def add_user() -> "tuple[Response, int]":
    payload, error = get_json_object()
    if error is not None:
        return error

    name = payload.get("name")
    if not isinstance(name, str) or name == "":
        return jsonify({"error": "name must be a non-empty string"}), 400

    user_id = generate_unique_id("users")
    user = {"id": user_id, "name": name}
    users.append(user)
    logger.info(f"Added new user: {user}")
    return jsonify(user), 201


@app.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id: str) -> "tuple[Response, int]":
    global users, loans, holds

    ok, parsed_user_id, err = parse_positive_int(user_id, "userId")
    if not ok:
        return jsonify({"error": err}), 400

    if any(loan.get("userId") == parsed_user_id for loan in loans) or any(
        hold.get("userId") == parsed_user_id for hold in holds
    ):
        return jsonify({"error": "Cannot delete user with active loans or holds"}), 400

    user = next((u for u in users if u.get("id") == parsed_user_id), None)
    if user is None:
        return jsonify({"error": "User not found"}), 404

    users = [u for u in users if u.get("id") != parsed_user_id]
    loans = [loan for loan in loans if loan.get("userId") != parsed_user_id]
    holds = [hold for hold in holds if hold.get("userId") != parsed_user_id]

    logger.info(f"Deleted user: {parsed_user_id}")
    return jsonify({"message": "User deleted"}), 200


@app.route("/users", methods=["GET"])
def search_users() -> Response:
    query = request.args.get("q", "").lower()
    results = [user for user in users if query in str(user).lower()] if query else users
    return jsonify(results)


@app.route("/books", methods=["POST"])
def add_book() -> "tuple[Response, int]":
    payload, error = get_json_object()
    if error is not None:
        return error

    title = payload.get("title")
    if not isinstance(title, str) or title == "":
        return jsonify({"error": "title must be a non-empty string"}), 400

    book_id = generate_unique_id("books")
    book = {"id": book_id, "title": title}
    books.append(book)
    logger.info(f"Added new book: {book}")
    return jsonify(book), 201


@app.route("/books/<book_id>", methods=["DELETE"])
def delete_book(book_id: str) -> "tuple[Response, int]":
    global books, loans, holds

    ok, parsed_book_id, err = parse_positive_int(book_id, "bookId")
    if not ok:
        return jsonify({"error": err}), 400

    if not any(b.get("id") == parsed_book_id for b in books):
        return jsonify({"error": "Book not found"}), 404

    if any(loan.get("bookId") == parsed_book_id for loan in loans) or any(
        hold.get("bookId") == parsed_book_id for hold in holds
    ):
        return jsonify({"error": "Cannot delete book with active loans or holds"}), 400

    books = [book for book in books if book.get("id") != parsed_book_id]
    loans = [loan for loan in loans if loan.get("bookId") != parsed_book_id]
    holds = [hold for hold in holds if hold.get("bookId") != parsed_book_id]

    logger.info(f"Deleted book: {parsed_book_id}")
    return jsonify({"message": "Book deleted"}), 200


@app.route("/books", methods=["GET"])
def search_books() -> Response:
    query = request.args.get("q", "").lower()
    results = [book for book in books if query in str(book).lower()] if query else books
    return jsonify(results)


@app.route("/books/<book_id>", methods=["GET"])
def get_book(book_id: str):
    ok, parsed_book_id, err = parse_positive_int(book_id, "bookId")
    if not ok:
        return jsonify({"error": err}), 400

    book = next((b for b in books if b.get("id") == parsed_book_id), None)
    if book is None:
        return jsonify({"error": "Book not found"}), 404
    return jsonify(book), 200


@app.route("/loans", methods=["POST"])
def add_loan() -> "tuple[Response, int]":
    payload, error = get_json_object()
    if error is not None:
        return error

    user_ok, user_id, user_err = parse_positive_int(payload.get("userId"), "userId")
    if not user_ok:
        return jsonify({"error": user_err}), 400

    book_ok, book_id, book_err = parse_positive_int(payload.get("bookId"), "bookId")
    if not book_ok:
        return jsonify({"error": book_err}), 400

    if not any(u.get("id") == user_id for u in users):
        return jsonify({"error": f"User {user_id} does not exist"}), 400
    if not any(b.get("id") == book_id for b in books):
        return jsonify({"error": f"Book {book_id} does not exist"}), 400

    if any(loan.get("userId") == user_id for loan in loans):
        return jsonify({"error": "User already has an active loan"}), 400
    if any(loan.get("bookId") == book_id for loan in loans):
        return jsonify({"error": "Book already has an active loan"}), 400
    if any(loan.get("userId") == user_id and loan.get("bookId") == book_id for loan in loans):
        return jsonify({"error": "Loan already exists"}), 400

    loan_id = generate_unique_id("loans")
    loan = {"id": loan_id, "userId": user_id, "bookId": book_id}
    loans.append(loan)
    logger.info(f"Added new loan: {loan}")
    return jsonify(loan), 201


@app.route("/loans/<user_id>/<book_id>", methods=["DELETE"])
def delete_loan(user_id: str, book_id: str) -> "tuple[Response, int]":
    global loans

    user_ok, parsed_user_id, user_err = parse_positive_int(user_id, "userId")
    if not user_ok:
        return jsonify({"error": user_err}), 400

    book_ok, parsed_book_id, book_err = parse_positive_int(book_id, "bookId")
    if not book_ok:
        return jsonify({"error": book_err}), 400

    matched = [loan for loan in loans if loan.get("userId") == parsed_user_id and loan.get("bookId") == parsed_book_id]
    if not matched:
        return jsonify({"error": "Loan not found"}), 404

    # MUTATION (vs. reference sut.py:292): the reassignment that removes the matched
    # loan(s) from `loans` is deleted. REFERENCE:
    #   loans = [loan for loan in loans if not (loan.get("userId") == parsed_user_id
    #            and loan.get("bookId") == parsed_book_id)]
    # The 404-if-not-found check above is untouched, so this mutant is indistinguishable
    # from the reference on a not-found delete; only a delete of a genuinely-existing
    # loan diverges (claims success, does not remove the record).
    logger.info(f"Deleted loan: userId={parsed_user_id}, bookId={parsed_book_id}")
    return jsonify({"message": "Loan deleted"}), 200


@app.route("/loans", methods=["GET"])
def search_loans() -> Response:
    user_id = request.args.get("userId")
    book_id = request.args.get("bookId")

    if user_id is not None:
        ok, parsed_user_id, err = parse_positive_int(user_id, "userId")
        if not ok:
            return jsonify({"error": err}), 400
    else:
        parsed_user_id = None

    if book_id is not None:
        ok, parsed_book_id, err = parse_positive_int(book_id, "bookId")
        if not ok:
            return jsonify({"error": err}), 400
    else:
        parsed_book_id = None

    results = loans
    if parsed_user_id is not None:
        results = [loan for loan in results if loan.get("userId") == parsed_user_id]
    if parsed_book_id is not None:
        results = [loan for loan in results if loan.get("bookId") == parsed_book_id]
    return jsonify(results)


@app.route("/holds", methods=["POST"])
def add_hold() -> "tuple[Response, int]":
    payload, error = get_json_object()
    if error is not None:
        return error

    user_ok, user_id, user_err = parse_positive_int(payload.get("userId"), "userId")
    if not user_ok:
        return jsonify({"error": user_err}), 400

    book_ok, book_id, book_err = parse_positive_int(payload.get("bookId"), "bookId")
    if not book_ok:
        return jsonify({"error": book_err}), 400

    if not any(u.get("id") == user_id for u in users):
        return jsonify({"error": f"User {user_id} does not exist"}), 400
    if not any(b.get("id") == book_id for b in books):
        return jsonify({"error": f"Book {book_id} does not exist"}), 400

    hold_id = generate_unique_id("holds")
    hold = {"id": hold_id, "userId": user_id, "bookId": book_id}
    holds.append(hold)
    logger.info(f"Added new hold: {hold}")
    return jsonify(hold), 201


@app.route("/holds/<hold_id>", methods=["DELETE"])
def delete_hold(hold_id: str) -> "tuple[Response, int]":
    global holds

    ok, parsed_hold_id, err = parse_positive_int(hold_id, "id")
    if not ok:
        return jsonify({"error": err}), 400

    if not any(hold.get("id") == parsed_hold_id for hold in holds):
        return jsonify({"error": "Hold not found"}), 404

    holds = [hold for hold in holds if hold.get("id") != parsed_hold_id]
    logger.info(f"Deleted hold with ID: {parsed_hold_id}")
    return jsonify({"message": "Hold deleted"}), 200


@app.route("/holds", methods=["GET"])
def search_holds() -> Response:
    query = request.args.get("q", "").lower()
    results = [hold for hold in holds if query in str(hold).lower()] if query else holds
    return jsonify(results)


if __name__ == "__main__":
    HOST = "localhost"
    PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 23257
    DEBUG = True

    logger.info(f"Starting MUTANT (N2: delete_loan no-op) server on {HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=DEBUG)
