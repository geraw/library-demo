import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoFuncCallTest {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String script =
                "function identify(x) { return x; }" +
                "var ensemble = [[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit = new Set();" +
                "for (let test of ensemble) {" +
                "  for (let event of test) {" +
                "    const combo = identify(event);" +
                "    if (combo === null) continue;" +
                "    hit.add(combo);" +
                "  }" +
                "}" +
                "'hit.size=' + hit.size + ' values=' + JSON.stringify(Array.from(hit));";
            System.out.println("Func call with intermediate const, continue present: " + Context.toString(cx.evaluateString(scope, script, "t1", 1, null)));

            String script2 =
                "function identify2(x) { return x; }" +
                "var ensemble2 = [[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit2 = new Set();" +
                "for (let test of ensemble2) {" +
                "  for (let event of test) {" +
                "    hit2.add(identify2(event));" +
                "  }" +
                "}" +
                "'hit2.size=' + hit2.size;";
            System.out.println("Func call, no intermediate const, no continue: " + Context.toString(cx.evaluateString(scope, script2, "t2", 1, null)));

            String script3 =
                "function identify3(x) { return x; }" +
                "var ensemble3 = [[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit3 = new Set();" +
                "for (let test of ensemble3) {" +
                "  for (let event of test) {" +
                "    const combo = identify3(event);" +
                "    hit3.add(combo);" +
                "  }" +
                "}" +
                "'hit3.size=' + hit3.size;";
            System.out.println("Func call with intermediate const, no continue: " + Context.toString(cx.evaluateString(scope, script3, "t3", 1, null)));
        } finally {
            Context.exit();
        }
    }
}
