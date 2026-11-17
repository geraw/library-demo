import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

/**
 * Rhino-environment regression test for the ctdIdentifyAction / ctdParameterCoverageBreakdown
 * per-iteration-const-caching fix (2026-11-17). A Node-only test is insufficient here: the bug
 * is specific to this Rhino build (a const initialized inside a loop body from arr[loopVar] is
 * evaluated once and reused for every later iteration, even with no nesting or callback involved)
 * and does not reproduce under Node/V8 - see
 * tests/discrepancy_investigation/DISCREPANCY_INVESTIGATION.md.
 *
 * Before the fix, every event was tested only against CTD_ACTION_ROUTES[0] (createBook), so
 * ctdIdentifyAction returned null for every other action, and ctdParameterCoverageBreakdown's
 * perAction collapsed to a single "createBook" key. This test asserts multiple distinct,
 * non-createBook actions are correctly identified and classified through the real Rhino engine.
 *
 * Loads the REAL ../ensemble-code.js (unmodified, not reimplemented) through the exact Rhino
 * engine bundled in Provengo.uber.jar.
 *
 * Compile:
 *   javac -cp "<path-to-Provengo.uber.jar>" CtdIdentifyActionRhinoTest.java
 * Run (from this directory):
 *   java -cp ".;<path-to-Provengo.uber.jar>" CtdIdentifyActionRhinoTest
 * (use ':' instead of ';' on non-Windows)
 */
public class CtdIdentifyActionRhinoTest {
    static int pass = 0, fail = 0;

    static void check(boolean cond, String label) {
        System.out.println((cond ? "PASS" : "FAIL") + " - " + label);
        if (cond) pass++; else fail++;
    }

    public static void main(String[] args) throws IOException {
        File src = new File("../ensemble-code.js");
        if (!src.exists()) src = new File("library/provengo/meta-spec/ensemble-code.js");
        String source = new String(Files.readAllBytes(src.toPath()));

        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            // ensemble-code.js's top-level GOALS array calls bp.EventSet(...) eagerly - stub it,
            // same minimal stub already used by the Node-side test harnesses.
            cx.evaluateString(scope, "var bp = { EventSet: function(name, fn) { return { contains: fn }; } };", "stub", 1, null);
            cx.evaluateString(scope, source, src.getName(), 1, null);

            // --- 1. CTD_ACTION_ROUTES still has all 8 routes (unchanged by the fix) ---
            double routeCount = Context.toNumber(cx.evaluateString(scope, "CTD_ACTION_ROUTES.length", "s0", 1, null));
            check(routeCount == 8, "CTD_ACTION_ROUTES still has 8 entries (got " + routeCount + ")");

            // --- 2. Each of the 8 routes is independently reachable via ctdIdentifyAction, not
            // just route index 0 (createBook) - this is the exact failure mode found live. ---
            String setup =
                "var evBook = {data:{method:'POST', url:'http://localhost:23242/books', parameters:{description:'x'}, body:'{\"title\":\"t\"}'}};" +
                "var evUser = {data:{method:'POST', url:'http://localhost:23242/users', parameters:{description:'Create: User 1'}, body:'{\"name\":\"a\"}'}};" +
                "var evLoan = {data:{method:'POST', url:'http://localhost:23242/loans', parameters:{description:'x', userId:1, bookId:2}}};" +
                "var evHold = {data:{method:'POST', url:'http://localhost:23242/holds', parameters:{description:'x', userId:1, bookId:2}}};" +
                "var evDelBook = {data:{method:'DELETE', url:'http://localhost:23242/books/1', parameters:{description:'x', id:1}}};" +
                "var evDelUser = {data:{method:'DELETE', url:'http://localhost:23242/users/1', parameters:{description:'x', id:1}}};" +
                "var evDelHold = {data:{method:'DELETE', url:'http://localhost:23242/holds/1', parameters:{description:'x', id:1}}};" +
                "var evDelLoan = {data:{method:'DELETE', url:'http://localhost:23242/loans/1/2', parameters:{description:'x', userId:1, bookId:2}}};";
            cx.evaluateString(scope, setup, "setup", 1, null);

            String[][] actionChecks = {
                {"evBook", "createBook"}, {"evUser", "createUser"}, {"evLoan", "createLoan"}, {"evHold", "createHold"},
                {"evDelBook", "deleteBook"}, {"evDelUser", "deleteUser"}, {"evDelHold", "deleteHold"}, {"evDelLoan", "deleteLoan"}
            };
            int distinctIdentified = 0;
            for (String[] ac : actionChecks) {
                Object result = cx.evaluateString(scope, "ctdIdentifyAction(" + ac[0] + ")", "t", 1, null);
                String got = (result == null) ? "null" : Context.toString(result);
                boolean ok = ac[1].equals(got);
                check(ok, "ctdIdentifyAction(" + ac[0] + ") = " + ac[1] + " (got " + got + ")");
                if (ok) distinctIdentified++;
            }
            check(distinctIdentified >= 2, "at least 2 distinct, non-createBook-only action types correctly identified (got " + distinctIdentified + "/8)");

            // --- 3. classifyCtdCombination end-to-end for a non-createBook action ---
            Object userClass = cx.evaluateString(scope, "classifyCtdCombination(evUser)", "t2", 1, null);
            check("createUser:VALID".equals(Context.toString(userClass)), "classifyCtdCombination(evUser) = createUser:VALID (got " + userClass + ")");
            Object loanClass = cx.evaluateString(scope, "classifyCtdCombination(evLoan)", "t3", 1, null);
            check("createLoan:VALID,VALID".equals(Context.toString(loanClass)), "classifyCtdCombination(evLoan) = createLoan:VALID,VALID (got " + loanClass + ")");

            // --- 4. ctdParameterCoverageBreakdown.perAction has all 8 action keys, not just
            // createBook (the exact symptom of the diagnostic-only sibling bug). ---
            String multiEnsemble = "var multiEnsemble = [[evBook, evUser, evLoan, evHold, evDelBook, evDelUser, evDelHold, evDelLoan]];";
            cx.evaluateString(scope, multiEnsemble, "me", 1, null);
            double perActionKeyCount = Context.toNumber(cx.evaluateString(scope, "Object.keys(ctdParameterCoverageBreakdown(multiEnsemble).perAction).length", "t4", 1, null));
            check(perActionKeyCount == 8, "ctdParameterCoverageBreakdown.perAction has all 8 action keys, not collapsed to 1 (got " + perActionKeyCount + ")");

            // --- 5. The same 8-action ensemble hits 8 distinct CTD units (one per action), not 1 ---
            double unitsHit = Context.toNumber(cx.evaluateString(scope, "ctdParameterCoverageBreakdown(multiEnsemble).unitsHit", "t5", 1, null));
            check(unitsHit == 8, "8-distinct-action ensemble hits 8 distinct CTD units, not capped at 1 (got " + unitsHit + ")");

            // --- 6. CTD_UNIVERSE_SIZE is still 26 - the fix must not have touched the universe
            // definition itself, only the loop-indexing bug. ---
            double universeSize = Context.toNumber(cx.evaluateString(scope, "CTD_UNIVERSE_SIZE", "t6", 1, null));
            check(universeSize == 26, "CTD_UNIVERSE_SIZE is unchanged at 26 (got " + universeSize + ")");

            // --- 7. Repeated single-threaded calls stay consistent (guards against the fix
            // reintroducing a cached/stuck value under repetition). ---
            boolean allConsistent = true;
            for (int r = 0; r < 5; r++) {
                Object ru = cx.evaluateString(scope, "ctdIdentifyAction(evUser)", "r" + r, 1, null);
                if (!"createUser".equals(Context.toString(ru))) allConsistent = false;
            }
            check(allConsistent, "ctdIdentifyAction(evUser) is consistently correct across 5 repeated calls");

        } finally {
            Context.exit();
        }

        System.out.println("\n" + pass + " passed, " + fail + " failed");
        if (fail > 0) System.exit(1);
    }
}
