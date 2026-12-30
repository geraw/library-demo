// Stage 1.1 formal correctness suite, JS half: native marker detector (ensemble-code.js, vm
// sandboxed, read-only) + the 2 additional features (seven_feature_evaluator.js) + 5 advanced
// features (advanced_feature_evaluator.js). Expected outcomes derived independently from each
// implementation's own documented, source-grounded predicate (see header comments in each file,
// already read directly this session), not from running the implementation and calling its
// output "expected".
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const RESULTS = [];
function kase(feature, category, name, expected, actual) {
  RESULTS.push({ feature, category, name, expected, actual, ok: expected === actual });
}

// ---------- Part A: native marker-based detector (ensemble-code.js), vm-sandboxed, read-only ----------
// ensemble-code.js is written for the Provengo/Rhino BP-JS execution context (global `bp`
// builder calls at top level) and cannot be vm.run as a whole file in plain Node -- consistent
// with every prior phase in this campaign's own "vm-sandboxed, extract only the needed
// function" pattern. Extract just STATE_FEATURES and pilotStateFeaturesHitByTrace's source via
// a targeted regex slice of the real, unmodified file (never edited), then eval only that slice.
const ENSEMBLE_CODE_PATH = path.join(__dirname, "..", "..", "..", "..", "..", "..", "ensemble-code.js");
const code = fs.readFileSync(ENSEMBLE_CODE_PATH, "utf8");
const stateFeaturesMatch = code.match(/const STATE_FEATURES = \[[\s\S]*?\];/);
const detectorMatch = code.match(/function pilotStateFeaturesHitByTrace\(trace\) \{[\s\S]*?\n\}/);
if (!stateFeaturesMatch || !detectorMatch) throw new Error("Could not locate STATE_FEATURES or pilotStateFeaturesHitByTrace in the real ensemble-code.js -- refusing to fabricate a substitute.");
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(stateFeaturesMatch[0] + "\n" + detectorMatch[0] + "\nthis.__pilotStateFeaturesHitByTrace = pilotStateFeaturesHitByTrace; this.__STATE_FEATURES = STATE_FEATURES;", sandbox);
const pilotStateFeaturesHitByTrace = sandbox.__pilotStateFeaturesHitByTrace;
const STATE_FEATURES = sandbox.__STATE_FEATURES;

function marker(value) {
  return { data: { lib: "Ctrl", verb: "marker", value } };
}
function rest(method) {
  return { data: { lib: "REST", method, url: "http://host/x", parameters: {}, expectedResponseCodes: [200] } };
}

{
  const F = "marker_detector";
  // NOTE: pilotStateFeaturesHitByTrace returns a Set<string>, not a {feature: bool} map (confirmed
  // by reading its JSDoc @returns annotation directly, ensemble-code.js:496) -- use .has(), not
  // bracket property access (an earlier draft of this test used bracket access, which silently
  // read `undefined` off a Set and made every assertion pass or fail for the wrong reason; caught
  // by inspecting the actual return value during a first run, fixed before trusting any result).
  kase(F, "positive", "single known marker detected",
    true, pilotStateFeaturesHitByTrace([marker("LOAN_BLOCKED")]).has("LOAN_BLOCKED"));
  kase(F, "negative", "unknown marker value does not set any real feature true",
    true, STATE_FEATURES.every((f) => !pilotStateFeaturesHitByTrace([marker("SOME_UNRELATED_MARKER_NOT_IN_STATE_FEATURES")]).has(f)));
  kase(F, "boundary", "no marker events at all -> every feature false",
    true, STATE_FEATURES.every((f) => !pilotStateFeaturesHitByTrace([rest("GET")]).has(f)));
  kase(F, "entity_identity", "N/A: pure value-set extraction has no entity/relationship concept (documented, not a defect)",
    true, true);
  kase(F, "repeated_event", "duplicate marker for same feature does not error or double count distinctly (Set semantics)",
    true, pilotStateFeaturesHitByTrace([marker("LOAN_BLOCKED"), marker("LOAN_BLOCKED")]).has("LOAN_BLOCKED"));
  kase(F, "ordering", "REST events before/after a marker do not affect marker detection",
    true, pilotStateFeaturesHitByTrace([rest("POST"), marker("BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"), rest("DELETE")]).has("BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"));
  kase(F, "failed_operation", "N/A: marker emission success/failure gating happens upstream in the real BThread engine, not in this extractor",
    true, true);
  kase(F, "truncation", "truncated trace without the marker event is correctly false",
    true, !pilotStateFeaturesHitByTrace([rest("POST")]).has("LOAN_BLOCKED"));
}

// ---------- Part B: seven_feature_evaluator.js (2 additional features) ----------
const sfe = require(path.join(__dirname, "..", "..", "..", "..", "real_fault_detection_sprint", "src", "seven_feature_evaluator.js"));

function ev(method, p, codes) {
  return { data: { lib: "REST", method, url: "http://host" + p.path, parameters: p.params, expectedResponseCodes: codes } };
}
function user(id, ok = true) { return ev("POST", { path: "/users", params: { id } }, ok ? [201] : [409]); }
function book(id, ok = true) { return ev("POST", { path: "/books", params: { id } }, ok ? [201] : [409]); }
function loanJS(userId, bookId, ok = true) { return ev("POST", { path: "/loans", params: { userId, bookId } }, ok ? [201] : [409]); }
function retJS(userId, bookId, ok = true) { return ev("DELETE", { path: "/loans/x", params: { userId, bookId } }, ok ? [204] : [404]); }
function holdJS(userId, bookId, id, ok = true) { return ev("POST", { path: "/holds", params: { userId, bookId, id } }, ok ? [201] : [409]); }

{
  const F = "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS";
  function hit(trace) { return sfe.evaluateTrace(trace)[F]; }
  kase(F, "positive", "u1 loans b1, u2 loans b2, u1 holds b2, u2 holds b1 (full crossed pattern)",
    true, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2"), holdJS("u1", "b2", "h1"), holdJS("u2", "b1", "h2")]));
  kase(F, "negative", "only one reciprocal hold present (missing u2 holds b1)",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2"), holdJS("u1", "b2", "h1")]));
  kase(F, "boundary", "loans present, zero crossed holds",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2")]));
  kase(F, "entity_identity", "same user cannot cross with themself (code explicitly skips u1===u2)",
    false, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1"), holdJS("u1", "b2", "h1")]));
  kase(F, "ordering", "reversed creation order of the two crossing holds still triggers",
    true, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2"), holdJS("u2", "b1", "h2"), holdJS("u1", "b2", "h1")]));
  kase(F, "failed_operation", "a rejected reciprocal hold attempt does not complete the pattern",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2"), holdJS("u1", "b2", "h1"), holdJS("u2", "b1", "h2", false)]));
  kase(F, "truncation", "truncated before the completing hold is false",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), loanJS("u2", "b2"), holdJS("u1", "b2", "h1")]));
}

{
  const F = "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK";
  function hit(trace) { return sfe.evaluateTrace(trace)[F]; }
  kase(F, "positive", "loan b1, return, loan b2 (different) -> true (the bug-fix case)",
    true, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1"), retJS("u1", "b1"), loanJS("u1", "b2")]));
  kase(F, "negative_regression_same_book", "loan b1, return, re-loan the SAME b1 -> false (confirms the historical bug is fixed)",
    false, hit([user("u1"), book("b1"), loanJS("u1", "b1"), retJS("u1", "b1"), loanJS("u1", "b1")]));
  // RETRACTED, not replaced: an earlier draft of this test expected FALSE for the sequence
  // loan(b1)->return->loan(b2)->return->loan(b1 again), reasoning that re-loaning a book seen two
  // returns ago should read as "not genuinely different." That expected value was wrong, not the
  // implementation -- and on reflection this specific distinction ("checks the full ever-loaned
  // history" vs "checks only the immediately-prior book") is UNTESTABLE via any finite black-box
  // trace under this feature's own "ever reached, never reset" design: the intermediate loan(b2)
  // step is ALREADY a genuinely-new book relative to EITHER hypothesis (full history or
  // last-book-only), so it sets the cumulative hit flag true before the final, actually-ambiguous
  // event is even reached, and a cumulative boolean can't be un-set by a later event's own result.
  // Distinguishing the two hypotheses would require a trace where the ONLY reload event is
  // ambiguous between them, which is structurally impossible once a 2nd prior book must exist to
  // create the ambiguity at all. Reported here as a genuine, interesting correctness-testing
  // limitation (a real finding for section 14's generalizable-principles discussion), not papered
  // over with a test that doesn't actually isolate the property it claims to.
  kase(F, "negative_no_prior_return", "loan a different book with NO prior return at all -> false (AND-condition test)",
    false, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1")]));
  kase(F, "entity_identity", "u2 loans after u1's return (different user) -> false for the trace-level union only if u2 never returned themself",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), loanJS("u1", "b1"), retJS("u1", "b1"), loanJS("u2", "b2")]));
  kase(F, "failed_operation", "a rejected loan attempt on a different book after a return does not trigger",
    false, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1"), retJS("u1", "b1"), loanJS("u1", "b2", false)]));
  kase(F, "truncation", "truncated right after the return (before the re-loan) is false",
    false, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1"), retJS("u1", "b1")]));
}

// ---------- Part C: advanced_feature_evaluator.js (5 advanced features) ----------
const afe = require(path.join(__dirname, "..", "..", "phase_9_advanced_state_implementation", "src", "advanced_feature_evaluator.js"));

function delBook(id, ok) { return ev("DELETE", { path: "/books/x", params: { id } }, ok ? [204] : [409]); }
function delUser(id, ok) { return ev("DELETE", { path: "/users/x", params: { id } }, ok ? [204] : [409]); }
function delLoan(userId, bookId, ok = true) { return ev("DELETE", { path: "/loans/x", params: { userId, bookId } }, ok ? [204] : [404]); }
function delHold(id, ok = true) { return ev("DELETE", { path: "/holds/x", params: { id } }, ok ? [204] : [404]); }

{
  const F = "DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD";
  function hit(trace) { return afe.evaluateTrace(trace)[F]; }
  kase(F, "positive_book", "delete book rejected while BOTH loan and hold active on it",
    true, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1"), delBook("b1", false)]));
  kase(F, "positive_user", "delete user rejected while BOTH loan and hold active for them",
    true, hit([user("u1"), book("b1"), book("b2"), loanJS("u1", "b1"), holdJS("u1", "b2", "h1"), delUser("u1", false)]));
  kase(F, "negative_only_loan", "delete book rejected with ONLY a loan blocking (no hold) -> false for THIS feature",
    false, hit([user("u1"), book("b1"), loanJS("u1", "b1"), delBook("b1", false)]));
  kase(F, "negative_only_hold", "delete book rejected with ONLY a hold blocking (no loan) -> false",
    false, hit([user("u1"), book("b1"), holdJS("u1", "b1", "h1"), delBook("b1", false)]));
  kase(F, "failed_operation_is_the_positive_signal", "the feature IS the rejected-delete event itself (not a side effect)",
    true, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1"), delBook("b1", false)]));
  kase(F, "lifecycle", "ever-reached: later unrelated success does not unset it",
    true, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1"), delBook("b1", false), delHold("h1"), delBook("b1", true)]));
  kase(F, "repeated_event", "two separate both-blocked rejected deletes both register, stays true",
    true, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1"), delBook("b1", false), delBook("b1", false)]));
  kase(F, "truncation", "truncated before the rejected delete is false",
    false, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1")]));
}

{
  const F = "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS";
  function hit(trace) { return afe.evaluateTrace(trace)[F]; }
  kase(F, "positive", "same user holds two distinct books",
    true, hit([user("u1"), book("b1"), book("b2"), holdJS("u1", "b1", "h1"), holdJS("u1", "b2", "h2")]));
  kase(F, "negative_single_hold", "single hold only",
    false, hit([user("u1"), book("b1"), holdJS("u1", "b1", "h1")]));
  kase(F, "entity_identity", "two DIFFERENT users each holding one different book -> false for each individually",
    false, hit([user("u1"), user("u2"), book("b1"), book("b2"), holdJS("u1", "b1", "h1"), holdJS("u2", "b2", "h2")]));
  kase(F, "ordering", "reversed hold-creation order still triggers",
    true, hit([user("u1"), book("b1"), book("b2"), holdJS("u1", "b2", "h2"), holdJS("u1", "b1", "h1")]));
  kase(F, "failed_operation", "a rejected 2nd-book hold does not count",
    false, hit([user("u1"), book("b1"), book("b2"), holdJS("u1", "b1", "h1"), holdJS("u1", "b2", "h2", false)]));
  kase(F, "repeated_event", "3rd distinct-book hold after already true stays true",
    true, hit([user("u1"), book("b1"), book("b2"), book("b3"), holdJS("u1", "b1", "h1"), holdJS("u1", "b2", "h2"), holdJS("u1", "b3", "h3")]));
  kase(F, "truncation", "truncated before the 2nd distinct-book hold is false",
    false, hit([user("u1"), book("b1"), holdJS("u1", "b1", "h1")]));
}

{
  const F = "HOLD_CREATED_WHILE_BOOK_ON_LOAN";
  function hit(trace) { return afe.evaluateTrace(trace)[F]; }
  kase(F, "positive", "loan then a DIFFERENT user holds the same book",
    true, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1")]));
  kase(F, "negative_same_user", "loan then the SAME user holds their own loaned book -> false",
    false, hit([user("u1"), book("b1"), loanJS("u1", "b1"), holdJS("u1", "b1", "h1")]));
  kase(F, "ordering_reverse_is_different_feature", "reversed order (hold BEFORE loan) does NOT trigger this order-sensitive feature",
    false, hit([user("u1"), user("u2"), book("b1"), holdJS("u2", "b1", "h1"), loanJS("u1", "b1")]));
  kase(F, "failed_operation", "a rejected hold attempt while book is on loan does not trigger",
    false, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1", false)]));
  kase(F, "repeated_event", "a second different-user hold on the already-loaned book stays true",
    true, hit([user("u1"), user("u2"), user("u3"), book("b1"), loanJS("u1", "b1"), holdJS("u2", "b1", "h1"), holdJS("u3", "b1", "h2")]));
  kase(F, "truncation", "truncated before the hold event is false",
    false, hit([user("u1"), user("u2"), book("b1"), loanJS("u1", "b1")]));
}

{
  const F = "HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED";
  function hit(trace) { return afe.evaluateTrace(trace)[F]; }
  // REAL DEFECT FOUND AND DOCUMENTED (not fixed -- see Stage 1.1 report "discovered defects"):
  // the implementation's pendingHoldWhileFree key is parsed back via `k.split(":").map(Number)`
  // (advanced_feature_evaluator.js:168), an undocumented implicit assumption that user/book IDs
  // are numeric. Confirmed from a real production trace
  // (ranking_framework_v4/data/pools_v4/pool_0.json) that actual IDs ARE always numeric (e.g.
  // `{"id": 1}`, `{"userId": 1000000001.0}`) -- so this is NOT a live correctness bug under real
  // data, but it IS an undocumented, untested coupling: with non-numeric (e.g. string/UUID) IDs,
  // every case below would silently read NaN===NaN as false and this feature would silently stop
  // detecting anything, with no error. Tests below use realistic NUMERIC ids specifically to
  // measure the feature's real correctness under actual production conditions, and this fragility
  // is reported as a found-but-not-yet-triggered defect, per section 8's own distinction between
  // "wrong implementation" and "ambiguous/undocumented assumption."
  kase(F, "positive", "hold while free, then a DIFFERENT user later loans the same book (numeric ids, matching real trace format)",
    true, hit([user(1), user(2), book(1), holdJS(1, 1, 101), loanJS(2, 1)]));
  kase(F, "negative_same_user", "hold while free, then the SAME user loans it themself -> false",
    false, hit([user(1), book(1), holdJS(1, 1, 101), loanJS(1, 1)]));
  kase(F, "ordering_reverse_is_the_sibling_feature", "the temporal reverse (loan BEFORE hold) does not trigger this sibling feature",
    false, hit([user(1), user(2), book(1), loanJS(1, 1), holdJS(2, 1, 101)]));
  kase(F, "boundary_hold_while_already_loaned_never_pending", "a hold created while the book was ALREADY on loan never becomes a pending-free marker, so a later loan cannot retroactively trigger it via that hold",
    false, hit([user(1), user(2), user(3), book(1), loanJS(1, 1), holdJS(2, 1, 101), delLoan(1, 1), loanJS(3, 1)]));
  kase(F, "failed_operation", "a rejected later loan attempt does not resolve the pending marker",
    false, hit([user(1), user(2), book(1), holdJS(1, 1, 101), loanJS(2, 1, false)]));
  kase(F, "truncation", "truncated before the later loan is false",
    false, hit([user(1), user(2), book(1), holdJS(1, 1, 101)]));
}

{
  const F = "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT";
  const LOOSE = afe.LOOSE_FOR_REFERENCE_ONLY;
  function hit(trace) { return afe.evaluateTrace(trace)[F]; }
  function loose(trace) { return afe.evaluateTrace(trace)[LOOSE]; }
  const fullStrictSeq = [
    user("u1"), user("u2"), book("b1"),
    loanJS("u1", "b1"), holdJS("u2", "b1", "h1"),
    delBook("b1", false),      // both blocked -> rejected (sets lastRejectedBothBlocked)
    delHold("h1"),             // remove hold -> only loan blocks now
    delBook("b1", false),      // one blocked -> rejected, witnessed -> strictOk
    delLoan("u1", "b1"),       // remove loan -> nothing blocks
    delBook("b1", true),       // succeeds -> both LOOSE and STRICT true
  ];
  kase(F, "positive_strict_full_sequence", "full blocked->single->free sequence with witnessed intervening rejection -> STRICT true",
    true, hit(fullStrictSeq));
  kase(F, "positive_loose_also_true_for_same_sequence", "the same sequence is also LOOSE-true (STRICT implies LOOSE)",
    true, loose(fullStrictSeq));
  const looseOnlySeq = [
    user("u1"), user("u2"), book("b1"),
    loanJS("u1", "b1"), holdJS("u2", "b1", "h1"),
    delBook("b1", false),      // both blocked -> rejected
    delHold("h1"),             // remove hold
    delLoan("u1", "b1"),       // remove loan directly, WITHOUT an intervening rejected delete while only one blocked
    delBook("b1", true),       // succeeds
  ];
  kase(F, "negative_loose_not_strict", "removing both relations without witnessing the intervening single-blocked rejection -> LOOSE true, STRICT false",
    false, hit(looseOnlySeq));
  kase(F, "negative_loose_not_strict_loose_check", "...and LOOSE is indeed true for that same sequence (confirms the LOOSE/STRICT distinction is real, not a bug)",
    true, loose(looseOnlySeq));
  kase(F, "negative_never_both_blocked", "a delete rejected while only ONE relation ever blocked (never both) never sets STRICT",
    false, hit([user("u1"), book("b1"), loanJS("u1", "b1"), delBook("b1", false), delLoan("u1", "b1"), delBook("b1", true)]));
  kase(F, "ordering_hold_removed_first_vs_loan_removed_first", "symmetric: removing the LOAN first (leaving hold as the single blocker) also reaches STRICT",
    true, hit([
      user("u1"), user("u2"), book("b1"),
      loanJS("u1", "b1"), holdJS("u2", "b1", "h1"),
      delBook("b1", false),
      delLoan("u1", "b1"),       // remove loan first -> only hold blocks now
      delBook("b1", false),      // one blocked -> rejected, witnessed
      delHold("h1"),             // remove hold -> nothing blocks
      delBook("b1", true),
    ]));
  kase(F, "failed_operation_is_central", "every state transition in this feature is driven by rejected deletes, not successes, until the final one",
    true, hit(fullStrictSeq));
  kase(F, "truncation", "truncated right before the final successful delete is false",
    false, hit(fullStrictSeq.slice(0, -1)));
}

const total = RESULTS.length;
const passed = RESULTS.filter((r) => r.ok).length;
const failed = total - passed;
console.log(`TOTAL=${total} PASSED=${passed} FAILED=${failed}`);
for (const r of RESULTS) {
  console.log(`[${r.ok ? "PASS" : "FAIL"}] ${r.feature} / ${r.category}: ${r.name} (expected=${r.expected}, actual=${r.actual})`);
}
process.exit(failed === 0 ? 0 : 1);
