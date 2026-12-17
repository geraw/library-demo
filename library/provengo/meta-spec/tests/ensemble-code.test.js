// Standalone edge-case test harness for library/provengo/meta-spec/ensemble-code.js, run via
// plain Node (not the Provengo CLI), so expected results can be hand-verified exactly.
// Covers G2, the sole ranking implementation in that file: REST-reconstructed Snapshot States
// 4/5/9 + Motif B + Motif C + CTD, exposed as restR50BestMotifSubsetRankingFunction and as the
// default rankingFunction. (The superseded R50 Log ranking function and its legacy State Coverage
// helpers were removed from ensemble-code.js; the tests that regression-locked it were retired
// along with it -- see MERGE_RECONCILIATION_REPORT.md for history.)
// Run with: node ensemble-code.test.js
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "ensemble-code.js");

const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
// top-level const bindings (STATE_FEATURES) don't attach to the sandbox object on their own -
// only function/var declarations do. Re-run inside the same context to read it out, matching the
// pattern tests/advisor_ranking_comparison/*.js already use.
vm.runInContext("var STATE_FEATURES_EXPORTED = STATE_FEATURES;", sandbox);

let pass = 0, fail = 0;
function assertEqual(actual, expected, label) {
  const ok = Math.abs(actual - expected) < 1e-9;
  console.log((ok ? "PASS" : "FAIL") + " - " + label + " (expected " + expected + ", got " + actual + ")");
  if (ok) pass++; else fail++;
}
function assertTrue(cond, label) {
  console.log((cond ? "PASS" : "FAIL") + " - " + label);
  if (cond) pass++; else fail++;
}

// ok=false produces a rejected-request event (expectedResponseCodes outside 2xx), so detectors
// gated by restExpectsSuccess/motifExpectsSuccess correctly ignore it.
function restEvent(verb, url, parameters, ok) {
  return {
    name: verb + " " + url,
    data: { lib: "REST", method: verb, url: "http://localhost:23242" + url, parameters: parameters, expectedResponseCodes: ok === false ? [400] : [200] }
  };
}

// ============================================================
// Part A: retired
// ============================================================
// Previously regression-locked combinedCoverageFunctionV3's legacy 5-marker State Coverage term
// (LEGACY_STATE_FEATURES, distinctStateFeaturesHit, r50LogCoverageBreakdown). That ranking
// function and its supporting helpers were removed from ensemble-code.js per the single-winner
// (G2-only) decision, so these tests no longer have anything to lock against. The original data
// point they protected (LOAN_BLOCKED / LOAN_AND_HOLD_SAME_PAIR were part of R50 Log's State
// Coverage but never part of G2's STATE_FEATURES) is historical only now -- see the archived
// tests/advisor_ranking_comparison data for the record of R50 Log's real behavior while it was
// live.

// ============================================================
// Part B: G2 Snapshot States 4, 5, 9 (REST-reconstructed)
// ============================================================
{
  // State 4 -- BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 2+ concurrently open holds on the same book.
  const s4_positive = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 2, bookId: 1 }),
  ];
  assertTrue(sandbox.restDetectState4(s4_positive) === true, "B1: State 4 positive - two concurrent holds, same book");

  const s4_sequential = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 2, bookId: 1 }),
  ];
  assertTrue(sandbox.restDetectState4(s4_sequential) === false, "B2: State 4 negative - sequential (first released before second opens), never concurrent");

  const s4_rejected = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 2, bookId: 1 }, false), // rejected
  ];
  assertTrue(sandbox.restDetectState4(s4_rejected) === false, "B3: State 4 negative - a rejected (failed) second hold request doesn't open an interval");

  // State 5 -- USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: same user, active loan + active hold on
  // different books at once.
  const s5_positive = [
    restEvent("POST", "/loans", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 2 }),
  ];
  assertTrue(sandbox.restDetectState5(s5_positive) === true, "B4: State 5 positive - loan on book1 + hold on book2, same user");

  const s5_sameBook = [
    restEvent("POST", "/loans", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
  ];
  assertTrue(sandbox.restDetectState5(s5_sameBook) === false, "B5: State 5 negative - loan and hold on the SAME book don't qualify (must be different books)");

  // State 9 -- USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS: same user, 2+ concurrent holds
  // on distinct books. No native Ctrl marker exists for this state (see Part D) - REST
  // reconstruction is its only detection path.
  const s9_positive = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 1, bookId: 2 }),
  ];
  assertTrue(sandbox.restDetectState9(s9_positive) === true, "B6: State 9 positive - two concurrent holds, different books, same user");

  const s9_sameBook = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 1, bookId: 1 }),
  ];
  assertTrue(sandbox.restDetectState9(s9_sameBook) === false, "B7: State 9 negative - two concurrent holds on the SAME book don't qualify (must be distinct books)");

  const s9_differentUsers = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 2, bookId: 2 }),
  ];
  assertTrue(sandbox.restDetectState9(s9_differentUsers) === false, "B8: State 9 negative - different users don't combine into one user's state");
}

// ============================================================
// Part C: Motif B -- DEFERRED_EFFECT_ON_LAST_RELEASE
// ============================================================
// All four conditions (multi-blocked window on a book, a captured reference during that window,
// every blocking relationship on the book released, and an observation strictly after that final
// release) must hold on the same book.
{
  const positive = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),       // multi-window opens (2nd interval below)
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }),       // capture: this open event itself references book1 while blocked
    restEvent("DELETE", "/loans/2/1", { userId: 2, bookId: 1 }),         // first release
    restEvent("DELETE", "/holds/1", { id: 1 }),                          // final release (open count -> 0)
    restEvent("GET", "/books/1", { id: 1, bookId: 1, q: 1 }),           // observed strictly after final release
  ];
  assertTrue(sandbox.motifBPresent(positive) === true, "C1: Motif B positive - block, capture, full release, then a later observation");

  const neverConcurrent = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }),
    restEvent("DELETE", "/loans/2/1", { userId: 2, bookId: 1 }),
    restEvent("GET", "/books/1", { id: 1, bookId: 1, q: 1 }),
  ];
  assertTrue(sandbox.motifBPresent(neverConcurrent) === false, "C2: Motif B negative - hold and loan never overlap, so no multi-blocked window ever forms");

  const neverFullyReleased = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }),
    restEvent("DELETE", "/loans/2/1", { userId: 2, bookId: 1 }), // only the loan releases; hold stays open
    restEvent("GET", "/books/1", { id: 1, bookId: 1, q: 1 }),
  ];
  assertTrue(sandbox.motifBPresent(neverFullyReleased) === false, "C3: Motif B negative - deletion is incomplete (hold never closes), so the book is never fully released");

  const rejectedSecondOpen = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }, false), // failed HTTP operation - rejected
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("GET", "/books/1", { id: 1, bookId: 1, q: 1 }),
  ];
  assertTrue(sandbox.motifBPresent(rejectedSecondOpen) === false, "C4: Motif B negative - a rejected second open never creates a multi-blocked window (tests failed vs successful HTTP operations)");

  const noObservationAfterFinalRelease = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }),
    restEvent("DELETE", "/loans/2/1", { userId: 2, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
  ];
  assertTrue(sandbox.motifBPresent(noObservationAfterFinalRelease) === false, "C5: Motif B negative - trace ends at the final release, no later observation");

  const observationBetweenReleasesNotAfterFinal = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/loans", { id: 1, userId: 2, bookId: 1 }),
    restEvent("DELETE", "/loans/2/1", { userId: 2, bookId: 1 }),      // first release
    restEvent("GET", "/books/1", { id: 1, bookId: 1, q: 1 }),        // observed too early - between releases
    restEvent("DELETE", "/holds/1", { id: 1 }),                       // final release happens AFTER the observation
  ];
  assertTrue(sandbox.motifBPresent(observationBetweenReleasesNotAfterFinal) === false, "C6: Motif B negative - temporal ordering matters: an observation before the FINAL release doesn't count, even though one exists in the trace");
}

// ============================================================
// Part D: Motif C -- REUSE_AFTER_RELEASE
// ============================================================
// The SAME logical (userId, bookId) pair is released and later reopens. Entity identity is the
// pair, not the hold/loan id (ids can be reused by the generator for unrelated pairs).
{
  const holdReuse = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 1, bookId: 1 }), // same (user,book) pair reopened
  ];
  assertTrue(sandbox.motifCPresent(holdReuse) === true, "D1: Motif C positive - the same (user,book) hold pair is released then reopened");

  const loanReuse = [
    restEvent("POST", "/loans", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/loans/1/1", { userId: 1, bookId: 1 }),
    restEvent("POST", "/loans", { id: 2, userId: 1, bookId: 1 }),
  ];
  assertTrue(sandbox.motifCPresent(loanReuse) === true, "D2: Motif C positive - the same (user,book) loan pair is released then reopened");

  const differentBook = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 1, bookId: 2 }), // different book - not a reuse
  ];
  assertTrue(sandbox.motifCPresent(differentBook) === false, "D3: Motif C negative - releasing one pair then opening a DIFFERENT book for the same user isn't reuse");

  const differentUserSameBook = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("DELETE", "/holds/1", { id: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 2, bookId: 1 }), // same book, different user - a different pair
  ];
  assertTrue(sandbox.motifCPresent(differentUserSameBook) === false, "D4: Motif C negative - entity identity is the (user,book) PAIR, not the book alone: a different user on the same book is a different pair");

  const neverReleased = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
  ];
  assertTrue(sandbox.motifCPresent(neverReleased) === false, "D5: Motif C negative - a single interval that's never released has nothing to reuse");
}

// ============================================================
// Part E: synthetic REST-only traces (no native Ctrl marker events at all)
// ============================================================
// This is the reason Section 5's REST reconstruction exists: a hand-built or REST-only trace
// never carries a native marker event, so native-marker detection must not be the only path -
// and State 9 in particular has no native marker defined in lib_stories.js at all.
{
  const restOnlyTrace = [
    restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 }),
    restEvent("POST", "/holds", { id: 2, userId: 1, bookId: 2 }),
  ];
  assertTrue(sandbox.traceHasStateFeatureREST(restOnlyTrace, "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS") === true, "E1: REST-only trace - State 9 detected purely from REST events");
  assertTrue(sandbox.traceHasStateFeature(restOnlyTrace, "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS") === false, "E2: the same REST-only trace carries no native Ctrl marker, so native-marker detection correctly reports false");

  const restOnlyEnsemble = [restOnlyTrace];
  assertTrue(sandbox.restR50BestMotifSubsetRankingFunction(restOnlyEnsemble) > 0, "E3: G2 scores a REST-only ensemble above zero (not silently zeroed out for lacking native markers)");
}

// ============================================================
// Part F: G2 integration sanity
// ============================================================
{
  const signals = sandbox.STATE_FEATURES_EXPORTED.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]);
  assertEqual(signals.length, 5, "F1: G2's Business Coverage is built from exactly 5 signals (3 states + 2 motifs)");
  assertEqual(sandbox.STATE_FEATURES_EXPORTED.length, 3, "F2: G2's own STATE_FEATURES is the 3-entry Snapshot-State set (4, 5, 9)");
  assertEqual(sandbox.CTD_UNIVERSE_SIZE, 26, "F3: CTD universe is 26 feasible combinations");

  const sample = [[restEvent("POST", "/holds", { id: 1, userId: 1, bookId: 1 })]];
  assertEqual(sandbox.rankingFunction(sample), sandbox.restR50BestMotifSubsetRankingFunction(sample), "F4: the default rankingFunction entry point delegates to G2");
}

console.log("\n" + pass + " passed, " + fail + " failed");
process.exit(fail === 0 ? 0 : 1);
