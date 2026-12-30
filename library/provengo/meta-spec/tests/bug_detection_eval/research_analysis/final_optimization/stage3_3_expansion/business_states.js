"use strict";

// These are supplemental research predicates on eligible model traces.
// Expected HTTP success advances the modeled history, not a live SUT state.
const CANDIDATE_IDS = Object.freeze([16, 18, 19, 20]);

function id(value, kind) {
    if (Number.isInteger(value) && value > 0 && value < 1000000) return value;
    const match = typeof value === "string" && value.match(/^@\{([A-Z]+)([0-9]+)\}$/);
    return match && match[1] === kind ? Number(match[2]) : null;
}

function hasCrossPath(loans, holds) {
    // A length-three alternating path has four distinct vertices.
    function path(outer, middle) {
        return middle.some(({user, book}) => outer.some(a =>
            a.user === user && a.book !== book &&
            outer.some(b => b.book === book && b.user !== user)));
    }
    const loanEdges = [...loans].map(([user, book]) => ({user, book}));
    const holdEdges = [...holds.values()];
    return path(loanEdges, holdEdges) || path(holdEdges, loanEdges);
}

function assessTrace(trace) {
    const witnesses = Object.fromEntries(CANDIDATE_IDS.map(key => [key, null]));
    const loans = new Map();
    const holds = new Map();
    const returned = new Map(); // book -> former borrower, until book deletion or reloan
    const reused = new Map();   // book -> borrower of the current reused loan
    const survivors = new Set(); // hold IDs surviving a cancellation of a different owner's hold
    function mark(key, index) {
        if (witnesses[key] === null) witnesses[key] = index;
    }

    for (const [index, event] of trace.entries()) {
        const d = event.data || {};
        if (d.lib !== "REST") continue;
        const [, route, a, b] = decodeURIComponent(new URL(d.url).pathname).split("/");
        const p = d.parameters || {};
        const expected = d.expectedResponseCodes || [];
        if (expected.length !== 1) continue;
        if (d.method === "GET" && expected[0] === 200) {
            if (route === "loans" && !a) {
                const user = id(p.userId, "USER");
                const book = id(p.bookId, "BOOK");
                if (user && book && returned.get(book) === user &&
                    p.description === `Verify: Loan ${user}/${book} is absent from loans`) {
                    mark(18, index);
                }
                if (user && book && reused.get(book) === user && loans.get(user) === book &&
                    p.description === `Verify: Loan ${user}/${book} is listed in loans`) {
                    mark(20, index);
                }
            }
            if (route === "holds" && !a) {
                const hold = id(p.q, "HOLD");
                if (survivors.has(hold) && holds.has(hold) &&
                    p.description === `Verify: Hold ${hold} is listed in holds`) {
                    mark(19, index);
                }
            }
            continue;
        }
        if (d.method === "POST" && expected[0] === 201) {
            const user = id(p.userId, "USER");
            const book = id(p.bookId, "BOOK");
            const hold = id(p.id, "HOLD");
            if (route === "loans" && user && book) {
                if (returned.has(book)) reused.set(book, user);
                returned.delete(book);
                loans.set(user, book);
            } else if (route === "holds" && user && book && hold) {
                survivors.delete(hold);
                holds.set(hold, {user, book});
            } else {
                continue;
            }
            if (hasCrossPath(loans, holds)) mark(16, index);
        } else if (d.method === "DELETE" && expected[0] === 200) {
            if (route === "loans") {
                const user = id(a, "USER"), book = id(b, "BOOK");
                if (book && loans.get(user) === book) {
                    loans.delete(user);
                    reused.delete(book);
                    returned.set(book, user);
                }
            } else if (route === "holds") {
                const hold = id(a, "HOLD");
                const target = holds.get(hold);
                if (target) {
                    holds.delete(hold);
                    survivors.delete(hold);
                    for (const [key, other] of holds) {
                        if (other.book === target.book && other.user !== target.user) {
                            survivors.add(key);
                        }
                    }
                }
            } else if (route === "books") {
                const book = id(a, "BOOK");
                returned.delete(book);
                reused.delete(book);
            } else if (route === "users") {
                const user = id(a, "USER");
                for (const [book, borrower] of returned) {
                    if (borrower === user) returned.delete(book);
                }
            }
        }
    }
    return witnesses;
}

module.exports = { CANDIDATE_IDS, assessTrace };

