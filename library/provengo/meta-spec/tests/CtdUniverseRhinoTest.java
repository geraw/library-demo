import org.mozilla.javascript.Context;
import org.mozilla.javascript.NativeArray;
import org.mozilla.javascript.Scriptable;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.*;

/**
 * Rhino-environment regression test for the CTD_UNIVERSE fix. A Node-only test is insufficient
 * here because the bug this guards against is specific to Rhino (the engine Provengo's CLI
 * actually embeds) and does not reproduce under Node/V8 - see
 * tests/advisor_ranking_comparison/CLI_RANK_ROOT_CAUSE.md.
 *
 * Loads the REAL ../ensemble-code.js (unmodified, not reimplemented) through the exact Rhino
 * engine bundled in Provengo.uber.jar, then checks CTD_UNIVERSE for real.
 *
 * Compile:
 *   javac -cp "<path-to-Provengo.uber.jar>" CtdUniverseRhinoTest.java
 * Run (from this directory):
 *   java -cp ".;<path-to-Provengo.uber.jar>" CtdUniverseRhinoTest
 * (use ':' instead of ';' on non-Windows)
 */
public class CtdUniverseRhinoTest {
    static int pass = 0, fail = 0;

    static void check(boolean cond, String label) {
        System.out.println((cond ? "PASS" : "FAIL") + " - " + label);
        if (cond) pass++; else fail++;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        File src = new File("../ensemble-code.js");
        if (!src.exists()) src = new File("library/provengo/meta-spec/ensemble-code.js");
        String source = new String(Files.readAllBytes(src.toPath()));

        Context cx = Context.enter();
        Scriptable scope;
        try {
            scope = cx.initStandardObjects();
            cx.evaluateString(scope, source, src.getName(), 1, null);

            // --- 1. CTD_UNIVERSE has exactly 72 entries ---
            NativeArray universe = (NativeArray) scope.get("CTD_UNIVERSE", scope);
            long universeLength = universe.getLength();
            check(universeLength == 72, "CTD_UNIVERSE has exactly 72 entries (got " + universeLength + ")");

            // --- 2. All 72 entries are unique ---
            Set<String> distinct = new HashSet<>();
            List<String> all = new ArrayList<>();
            for (long i = 0; i < universeLength; i++) {
                String v = Context.toString(universe.get((int) i, scope));
                distinct.add(v);
                all.add(v);
            }
            check(distinct.size() == universeLength, "all entries are unique (distinct=" + distinct.size() + ", total=" + universeLength + ")");

            // --- 3. Each action contributes exactly its expected feasible combinations ---
            Map<String, Integer> expectedPerAction = new LinkedHashMap<>();
            expectedPerAction.put("createBook", 5);
            expectedPerAction.put("createUser", 5);
            expectedPerAction.put("createLoan", 22);
            expectedPerAction.put("createHold", 22);
            expectedPerAction.put("deleteBook", 4);
            expectedPerAction.put("deleteUser", 4);
            expectedPerAction.put("deleteHold", 4);
            expectedPerAction.put("deleteLoan", 6);
            for (Map.Entry<String, Integer> e : expectedPerAction.entrySet()) {
                long count = all.stream().filter(v -> v.startsWith(e.getKey() + ":")).count();
                check(count == e.getValue(), "action " + e.getKey() + " contributes " + e.getValue() + " combinations (got " + count + ")");
            }

            // --- 5. All seven pilot ranking functions (plus the production default) remain available ---
            String[] expectedFns = {
                "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction", "mink5RankingFunction",
                "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
                "combinedCoverageFunctionV3"
            };
            for (String fn : expectedFns) {
                Object f = scope.get(fn, scope);
                check(f != Scriptable.NOT_FOUND && f instanceof org.mozilla.javascript.Function,
                    fn + " is defined as a callable function");
            }

            // --- 4. The same universe is produced under Node and Rhino ---
            all.sort(String::compareTo);
            String rhinoSorted = String.join(",", all);

            ProcessBuilder pb = new ProcessBuilder("node", "-e",
                "const fs=require('fs');const vm=require('vm');" +
                "const sandbox={};vm.createContext(sandbox);" +
                "vm.runInContext(fs.readFileSync('../ensemble-code.js','utf8'),sandbox);" +
                "vm.runInContext('var __u=CTD_UNIVERSE;',sandbox);" +
                "console.log(sandbox.__u.slice().sort().join(','));");
            pb.directory(new File("."));
            Process proc = pb.start();
            String nodeOutput = new String(proc.getInputStream().readAllBytes()).trim();
            String nodeErr = new String(proc.getErrorStream().readAllBytes());
            proc.waitFor();
            if (!nodeErr.isEmpty()) System.out.println("(node stderr: " + nodeErr.trim() + ")");
            // Note: entries like "createLoan:VALID,VALID" contain commas themselves, so splitting
            // the joined string on ',' does not recover an element count - compare full strings only.
            check(nodeOutput.equals(rhinoSorted), "Node and Rhino produce the identical sorted, joined CTD_UNIVERSE string (rhino has " + all.size() + " entries)");

            // --- 6. A hand-computable synthetic ensemble scores correctly end-to-end under Rhino
            // itself - guards against the three ADDITIONAL per-iteration-binding bugs found beyond
            // CTD_UNIVERSE (ctdParameterCoverageDetails, pilotObservationRecord,
            // pilotImportanceWeightedPresence/pilotHybridFrequencyImportance all silently "stuck" on
            // the first loop iteration before being fixed - CTD_UNIVERSE alone being 72/72 does not
            // prove any of those are fixed, since they are separate functions/bugs). 2 traces, each
            // hitting one distinct state feature and one distinct CTD-eligible createUser call, so
            // the expected 0-100 scores can be computed by hand, not just asserted non-zero.
            String synthSetup =
                "var synthEnsemble = [" +
                "  [{data:{lib:'Ctrl',verb:'marker',value:'LOAN_BLOCKED'}}," +
                "   {name:'POST',data:{lib:'REST',model:{name:'createUser (valid): 1'},body:'{\"name\":\"a\"}'}}]," +
                "  [{data:{lib:'Ctrl',verb:'marker',value:'BOOK_LOANED_WITH_ACTIVE_HOLD'}}," +
                "   {name:'POST',data:{lib:'REST',model:{name:'createUser (invalid - missing name): 2'},body:'{}'}}]" +
                "];" +
                "var synthRecord = pilotObservationRecord(synthEnsemble);";
            cx.evaluateString(scope, synthSetup, "synth", 1, null);
            double synthState = Context.toNumber(cx.evaluateString(scope, "synthRecord.state", "s1", 1, null));
            double synthCtd = Context.toNumber(cx.evaluateString(scope, "synthRecord.ctd", "s2", 1, null));
            check(Math.abs(synthState - (2.0 / 5)) < 1e-9, "synthetic ensemble: state = 2/5 (two distinct features, one per trace) (got " + synthState + ")");
            check(Math.abs(synthCtd - (2.0 / 72)) < 1e-9, "synthetic ensemble: ctd = 2/72 (createUser:VALID and createUser:MISSING) (got " + synthCtd + ")");

            double ws1Score = Context.toNumber(cx.evaluateString(scope, "ws1BalancedRankingFunction(synthEnsemble)", "s3", 1, null));
            double expectedWs1 = 100 * (0.5 * (2.0 / 5) + 0.5 * (2.0 / 72));
            check(Math.abs(ws1Score - expectedWs1) < 1e-6, "ws1BalancedRankingFunction(synthetic) = " + expectedWs1 + " (got " + ws1Score + ")");

            // perFeatureTraceCount must show exactly 1 for each of the two features hit (one trace
            // each) - a "stuck on trace 0" bug would instead show both features credited twice, or
            // only trace 0's own feature credited at all.
            String pftc = Context.toString(cx.evaluateString(scope, "JSON.stringify(synthRecord.perFeatureTraceCount)", "s4", 1, null));
            check(pftc.contains("\"LOAN_BLOCKED\":1") && pftc.contains("\"BOOK_LOANED_WITH_ACTIVE_HOLD\":1") && !pftc.contains(":2"),
                "perFeatureTraceCount credits each feature exactly once, not stuck on trace 0 (got " + pftc + ")");

            double hy2Score = Context.toNumber(cx.evaluateString(scope, "hy2ProfileBLinearRankingFunction(synthEnsemble)", "s5", 1, null));
            // PILOT_PROFILE_B weights: LOAN_BLOCKED=2, BOOK_LOANED_WITH_ACTIVE_HOLD=1, others=0 hit.
            // HY = (2*(1/2) + 1*(1/2)) / (2+1+2+1+4) = 1.5/10 = 0.15; combined 60/40 with ctd=2/72.
            double expectedHy2 = 100 * (0.6 * (1.5 / 10) + 0.4 * (2.0 / 72));
            check(Math.abs(hy2Score - expectedHy2) < 1e-6, "hy2ProfileBLinearRankingFunction(synthetic) = " + expectedHy2 + " (got " + hy2Score + ") - this exact check failed before the var/let fix");

        } finally {
            Context.exit();
        }

        System.out.println("\n" + pass + " passed, " + fail + " failed");
        if (fail > 0) System.exit(1);
    }
}
