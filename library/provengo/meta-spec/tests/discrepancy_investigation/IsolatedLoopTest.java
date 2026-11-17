import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

// Diagnostic-only: single-threaded, no GeneticOptimizer, no concurrency. Tests whether
// ctdIdentifyAction's "for (let i = 0; i < CTD_ACTION_ROUTES.length; i++)" loop correctly
// advances past i=0 in complete isolation, to check whether the loop-stuck-at-0 symptom found
// during real CLI execution needs concurrency to reproduce, or happens even single-threaded.
public class IsolatedLoopTest {
    public static void main(String[] args) throws IOException {
        File src = new File("../../ensemble-code.js");
        String source = new String(Files.readAllBytes(src.toPath()));

        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            cx.evaluateString(scope,
                "var bp = { EventSet: function(name, fn) { return { contains: fn }; } };",
                "stub", 1, null);
            cx.evaluateString(scope, source, src.getName(), 1, null);

            String setup =
                "var evUser = {data:{method:'POST', url:'http://localhost:23242/users', parameters:{description:'Create: User 1', id:1}}};" +
                "var evLoan = {data:{method:'POST', url:'http://localhost:23242/loans', parameters:{description:'x', userId:1, bookId:2}}};" +
                "var evDelUser = {data:{method:'DELETE', url:'http://localhost:23242/users/1', parameters:{description:'x', id:1}}};" +
                "var evBook = {data:{method:'POST', url:'http://localhost:23242/books', body:'{\"title\":\"t\"}'}};";
            cx.evaluateString(scope, setup, "setup", 1, null);

            for (String[] call : new String[][]{
                {"ctdIdentifyAction(evBook)", "createBook (route index 0)"},
                {"ctdIdentifyAction(evUser)", "createUser (route index 1)"},
                {"ctdIdentifyAction(evLoan)", "createLoan (route index 2)"},
                {"ctdIdentifyAction(evDelUser)", "deleteUser (route index 5)"}
            }) {
                Object result = cx.evaluateString(scope, call[0], "t", 1, null);
                System.out.println(call[1] + " -> " + call[0] + " = " + Context.toString(result));
            }

            // Isolated repeated single-threaded calls - does repetition alone (no concurrency)
            // ever cause it to get stuck, e.g. via some stateful memoization?
            System.out.println("\n--- 5x repeated single-threaded calls ---");
            for (int r = 0; r < 5; r++) {
                Object ru = cx.evaluateString(scope, "ctdIdentifyAction(evUser)", "t2", 1, null);
                Object rl = cx.evaluateString(scope, "ctdIdentifyAction(evLoan)", "t3", 1, null);
                System.out.println("round " + r + ": user=" + Context.toString(ru) + " loan=" + Context.toString(rl));
            }
            System.out.println("\n--- minimal repro attempts (not touching ensemble-code.js at all) ---");
            String[][] minimal = {
                {"function f1(a){ for (let i=0;i<a.length;i++){ if(a[i]===2) return i; } return -1; } f1([1,2,3])", "C-style for + early return, numbers"},
                {"function f2(a){ var out=[]; for (let i=0;i<a.length;i++){ out.push(a[i]); } return out.join(','); } f2([1,2,3])", "C-style for, no return, numbers"},
                {"function f3(a){ for (let i=0;i<a.length;i++){ const r=a[i]; if(r.m===2) return r.m; } return -1; } f3([{m:1},{m:2},{m:3}])", "C-style for + const + early return, objects"},
                {"function f4(a){ for (let i=0;i<a.length;i++){ const r=a[i]; if(r.p.test('x')) return i; } return -1; } f4([{p:/y/},{p:/x/},{p:/z/}])", "C-style for + const + regex .test() + early return"}
            };
            String[][] minimal2 = {
                {"function f5(a){ var out=[]; for (let i=0;i<a.length;i++){ const r=a[i]; out.push(i+':'+r.m); } return out.join(','); } f5([{m:1},{m:2},{m:3}])", "collect i and r.m each iteration, no return"},
                {"function f6(a){ var out=[]; for (let i=0;i<a.length;i++){ out.push(i+':'+a[i].m); } return out.join(','); } f6([{m:1},{m:2},{m:3}])", "same but a[i].m directly, no intermediate const"},
                {"function f7(a){ var out=[]; for (var i=0;i<a.length;i++){ const r=a[i]; out.push(i+':'+r.m); } return out.join(','); } f7([{m:1},{m:2},{m:3}])", "var i instead of let i, with const r"}
            };
            for (String[] m : minimal2) {
                try {
                    Object r = cx.evaluateString(scope, m[0], "min2", 1, null);
                    System.out.println(m[1] + " -> " + Context.toString(r));
                } catch (Exception ex) {
                    System.out.println(m[1] + " -> THREW " + ex);
                }
            }
            String[][] minimal3 = {
                {"function f8(a){ var out=[]; for (const r of a){ out.push(r.m); } return out.join(','); } f8([{m:1},{m:2},{m:3}])", "for-of over array-of-objects directly (candidate fix style)"},
                {"function f9(a){ for (let i=0;i<a.length;i++){ if(a[i].m===2) return a[i].m; } return -1; } f9([{m:1},{m:2},{m:3}])", "direct a[i].m indexing, no intermediate const (candidate fix style)"}
            };
            for (String[] m : minimal3) {
                try {
                    Object r = cx.evaluateString(scope, m[0], "min3", 1, null);
                    System.out.println(m[1] + " -> " + Context.toString(r));
                } catch (Exception ex) {
                    System.out.println(m[1] + " -> THREW " + ex);
                }
            }
            // classifyCtdCombination also calls spec.fields.map(function(f){...}) for non-joint
            // actions (createLoan/createHold/delete*) - currently masked by the ctdIdentifyAction
            // bug (classifyCtdCombination returns null before ever reaching this), but worth
            // checking directly so a fix to ctdIdentifyAction doesn't just uncover a second bug.
            String mapTest =
                "function classifierFor(v){ return 'cls-' + v; }" +
                "var fields = [{name:'userId'},{name:'bookId'}];" +
                "var raws = [111, 222];" +
                "var classes = raws.map(function(v, i){ var fieldSpec = fields[i]; return fieldSpec.name + '=' + classifierFor(v); });" +
                "classes.join(',')";
            try {
                Object r = cx.evaluateString(scope, mapTest, "maptest", 1, null);
                System.out.println("\n.map(function(v,i){ fields[i] }) pattern -> " + Context.toString(r) + " (expected userId=cls-111,bookId=cls-222)");
            } catch (Exception ex) {
                System.out.println(".map pattern THREW " + ex);
            }

            // Also test the actual production function directly, now that we know ctdIdentifyAction
            // is broken: call ctdExtractRawValues directly against a 2-field spec to see if THIS
            // part is independently fine or also broken.
            String directSpecTest =
                "var spec2 = CTD_ACTION_SPEC['createLoan'];" +
                "var evLoan2 = {data:{method:'POST', url:'http://localhost:23242/loans', parameters:{description:'x', userId:1, bookId:1000000002}}};" +
                "JSON.stringify(ctdExtractRawValues(evLoan2, spec2))";
            try {
                Object r = cx.evaluateString(scope, directSpecTest, "directspec", 1, null);
                System.out.println("ctdExtractRawValues(createLoan spec) directly -> " + Context.toString(r) + " (expected [1,1000000002])");
            } catch (Exception ex) {
                System.out.println("ctdExtractRawValues direct THREW " + ex);
            }

            for (String[] m : minimal) {
                try {
                    Object r = cx.evaluateString(scope, m[0], "min", 1, null);
                    System.out.println(m[1] + " -> " + Context.toString(r));
                } catch (Exception ex) {
                    System.out.println(m[1] + " -> THREW " + ex);
                }
            }
        } finally {
            Context.exit();
        }
    }
}
