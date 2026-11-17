import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoFixTest2 {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String script =
                "function identify(x) { return x; }" +
                "var ensemble = [[1,2,3,4,5],[6,7,8,9,10],[11,12,13,14,15]];" +
                "var hit = new Set();" +
                "var outside = new Set();" +
                "function classifyAndRecord(event) {" +
                "  var combo = identify(event);" +
                "  if (combo === null) return;" +
                "  hit.add(combo);" +
                "}" +
                "for (let test of ensemble) for (let event of test) classifyAndRecord(event);" +
                "'hit.size=' + hit.size;";
            System.out.println("Fix (helper-function pattern): " + Context.toString(cx.evaluateString(scope, script, "fixtest", 1, null)));
        } finally {
            Context.exit();
        }
    }
}
