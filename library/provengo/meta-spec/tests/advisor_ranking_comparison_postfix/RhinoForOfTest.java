import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoForOfTest {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String script =
                "var ensemble = [[1,2,null,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit = new Set();" +
                "for (let test of ensemble) {" +
                "  for (let event of test) {" +
                "    if (event === null) continue;" +
                "    hit.add(event);" +
                "  }" +
                "}" +
                "'hit.size=' + hit.size + ' values=' + JSON.stringify(Array.from(hit));";
            System.out.println("Nested for-of with a continue: " + Context.toString(cx.evaluateString(scope, script, "t1", 1, null)));

            String script2 =
                "var ensemble2 = [[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit2 = new Set();" +
                "for (let test of ensemble2) {" +
                "  for (let event of test) {" +
                "    hit2.add(event);" +
                "  }" +
                "}" +
                "'hit2.size=' + hit2.size;";
            System.out.println("Nested for-of, no continue: " + Context.toString(cx.evaluateString(scope, script2, "t2", 1, null)));

            String script3 =
                "var ensemble3 = [[1,2,null,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit3 = new Set();" +
                "for (let test of ensemble3) {" +
                "  for (let event of test) {" +
                "    if (event === null) { continue; }" +
                "    hit3.add(event);" +
                "  }" +
                "}" +
                "'hit3.size=' + hit3.size + ' values=' + JSON.stringify(Array.from(hit3));";
            System.out.println("Nested for-of, braced continue: " + Context.toString(cx.evaluateString(scope, script3, "t3", 1, null)));

            // Mirrors the real code even more closely: single-statement (no braces) inner for body.
            String script4 =
                "var ensemble4 = [[1,2,null,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit4 = new Set();" +
                "for (let test of ensemble4)" +
                "  for (let event of test)" +
                "    if (event !== null) hit4.add(event);" +
                "'hit4.size=' + hit4.size;";
            System.out.println("Nested for-of, no-brace single statement (distinctStateFeaturesHit style): " + Context.toString(cx.evaluateString(scope, script4, "t4", 1, null)));
        } finally {
            Context.exit();
        }
    }
}
