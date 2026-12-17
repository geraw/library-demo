# Entity-Relationship Analysis — Phase 7

Grounded entirely in `library/provengo/spec/js/dal.js`; cardinalities below are derived from the actual
query predicates (`UserBook.CanCreateLoan`, `UserBook.CanCreateHold`, `Book.CanDelete`, `User.CanDelete`),
not assumed from the entity names.

## Relationship cardinalities (as actually enforced)

| Relationship | Cardinality enforced by the DAL | Evidence |
|---|---|---|
| user → loan | **0 or 1** (a user can have at most one active loan, over all books, at any time) | `hasLoanForUser` used in `UserBook.CanCreateLoan` (dal.js:247) |
| book → loan | **0 or 1** (symmetric: a book can have at most one active loan, over all users) | `hasLoanForBook` (dal.js:247) |
| user → hold | **0 or many**, unbounded | no predicate restricts hold creation by user (dal.js:242-244) |
| book → hold | **0 or many**, unbounded | same; this is exactly what makes `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` reachable |
| (user,book) pair → hold | **0 or many, including possibly 2+ simultaneously on the identical pair** | nothing in `createHoldEntity`/`Hold.All` keys on the pair — only on the hold's own assigned id (dal.js:158-165) |
| (user,book) pair → loan | **0 or 1** (the loan's identity IS the pair) | `loanId(userId,bookId)` as primary key (dal.js:19-21, 132-139) |
| user-book pair existence | **always 1**, for the lifetime of both sides | created eagerly for every existing user×book combination the moment either side is created (dal.js:94-98, 117-120); not removed individually, only cascaded on delete |

## Entity lifecycle diagrams (textual)

**Book / User** (symmetric):
```
[not created] --createBookEntity--> [exists, 0 loans, 0 holds]
   [exists] --deleteBookEntity (requires 0 loans AND 0 holds)--> [not created]
   (no path back to [exists] after deletion in this model's story layer)
```

**Loan** (identity = pair):
```
[no loan for pair] --createLoanEntity (requires user has 0 loans AND book has 0 loans)--> [loan active]
[loan active] --deleteLoanEntity--> [no loan for pair]   (fully re-enterable: pair, user, or book may loan again)
```

**Hold** (identity = assigned id, independent of pair uniqueness):
```
[pair exists] --createHoldEntity (no precondition beyond pair existing)--> [hold N active for pair]
[hold N active] --deleteHoldEntity(N)--> [hold N gone]           (pair may hold again, new id; DAL does not
                                                                   forbid a second concurrently-active hold
                                                                   on the same pair before the first is
                                                                   cancelled — see BUSINESS_LOGIC_MAP.md rule 6)
```

## Multi-entity interaction map

Three relation types connect the `user` and `book` populations: **loan** (≤1 per user, ≤1 per book — a
near-bijection restricted to the active subset), **hold** (unrestricted many-to-many), and the ever-present
**user-book** pairing (complete bipartite graph, not itself a business relation). The two currently-retained
State Features (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) each capture one
specific shape in this graph:

- `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` = in-degree ≥2 on the **hold** edge set, from the book side.
- `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` = a user with one **loan** edge and ≥1 **hold** edge landing on a
  different book than the loan edge.

This graph view directly motivates several catalog candidates (see `STATE_FEATURE_CANDIDATE_CATALOG.md`):
the **symmetric dual** of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` is out-degree ≥2 on the hold edge set from the
**user** side (candidate #1, `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` — never implemented); the
2-user crossed-loan-hold feature (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, already implemented, found zero
incremental value in Phase 6) is a length-2 alternating cycle in the loan/hold multigraph, which generalizes
naturally to a length-3 cycle (candidate #12) — though Phase 6's finding on the 2-cycle is a strong prior
against the 3-cycle adding value, and the 3-cycle is markedly harder to reach given only 4 users and 4 books.

## Where this graph view does *not* apply

Deletion eligibility (`Book.CanDelete`/`User.CanDelete`) is not a relationship between two populated
entities — it is a property of one entity's local relation count (zero loans, zero holds). It is a genuine
business rule but not a new edge type in the graph above; its interesting boundary (the OR of two
independent blocking relations — candidate #5) is a condition on an entity's own edges, not a new edge
between entities.
