"""Stage 3.7, decisions 1/8: parameterized, varied candidate generators for the B2 (3-book
handoff chain) and B3 (deferred-repair) triggers -- generalizing the two existing ONE-OFF hand-
built traces (test_b2_generalized.py::build_trace(), data/b3_deferred_repair_candidate_trace.json)
into families that produce genuinely different (non-byte-identical) trace instances while
PRESERVING the validated trigger shape exactly.

Design choice, deliberately conservative: only insert harmless, read-only GET filler events at
random gap positions, with randomized choice of which already-existing entity to query and which
GET-style template to use. GET events are observationally inert to every write-based relationship
tracker in this campaign (b2_generalized_adapter.py, b3_deferred_repair_adapter.py,
reconstruct_original5_from_rest.py, advanced_feature_evaluator.js, seven_feature_evaluator.js --
all key off `data.method in (POST, DELETE)`), so this cannot alter the real trigger logic or any
feature's true value, only adds CTD/length diversity and candidate non-identity. A stronger design
(varying entity role assignment, or interleaving new filler entities) was considered and rejected
for this stage: entity roles are fixed by raw numeric id matching inside both finders'
`write_param_key`-based RTV tracking, and interleaving real new entities risks accidentally
colliding with the chain's own bookkeeping (handoffs/retired dicts keyed by those exact ids) --
flagged in the validation report as a possible follow-up for a future stage, not attempted here.
"""
from __future__ import annotations
import copy
import random


def _get_event(method_desc, url, params):
    return {"data": {"lib": "REST", "method": "GET", "url": "http://x" + url,
                      "parameters": params, "expectedResponseCodes": [200]}}


def _filler_templates(known_users, known_books):
    out = []
    for u in known_users:
        out.append(_get_event("verify_user_loans", "/loans", {"userId": f"@{{USER{u}}}",
                                                                "description": f"Verify: User {u} loan state (filler)"}))
        out.append(_get_event("verify_user_holds", "/holds", {"q": f"@{{USER{u}}}",
                                                                "description": f"Verify: User {u} hold state (filler)"}))
    for b in known_books:
        out.append(_get_event("verify_book_loans", "/loans", {"bookId": f"@{{BOOK{b}}}",
                                                                "description": f"Verify: Book {b} loan state (filler)"}))
    return out


def _known_entities_up_to(base_trace, idx):
    """Scan base_trace[:idx] for POST /users and /books with a numeric 'id' param, return the
    (user_ids_seen, book_ids_seen) RTV-label numbers actually usable as @{USERn}/@{BOOKn} filler
    targets -- i.e. only entities that are genuinely creatable/queryable at this point."""
    users, books = [], []
    for ev in base_trace[:idx]:
        d = ev.get("data", {})
        if d.get("method") != "POST":
            continue
        url = d.get("url", "")
        p = d.get("parameters", {})
        if url.endswith("/users") and "id" in p:
            users.append(len(users) + 1)
        elif url.endswith("/books") and "id" in p:
            books.append(len(books) + 1)
    return users, books


def generate_variant(base_trace, seed, max_fillers=4):
    """Returns a new trace (list of events) = base_trace with 0..max_fillers harmless GET filler
    events inserted at random gap positions, deterministic given `seed`. Preserves every original
    event's order and content exactly."""
    rng = random.Random(seed)
    n_fillers = rng.randint(0, max_fillers)
    variant = list(base_trace)
    for _ in range(n_fillers):
        gap = rng.randint(0, len(variant))
        users, books = _known_entities_up_to(variant, gap)
        templates = _filler_templates(users, books)
        if not templates:
            continue
        variant.insert(gap, copy.deepcopy(rng.choice(templates)))
    return variant


def generate_batch(base_trace, n, seed_offset=0, max_fillers=4):
    return [generate_variant(base_trace, seed_offset + i, max_fillers=max_fillers) for i in range(n)]
