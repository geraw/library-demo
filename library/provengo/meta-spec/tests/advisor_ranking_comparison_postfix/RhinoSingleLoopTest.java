import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoSingleLoopTest {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String script =
                "function getCount(name) { var m = {a:1,b:2,c:3,d:4,e:5}; return m[name]; }" +
                "var FEATURES = ['a','b','c','d','e'];" +
                "function minK(k) {" +
                "  var sum = 0;" +
                "  for (let i = 0; i < FEATURES.length; i++) {" +
                "    sum += Math.min(getCount(FEATURES[i]), k) / k;" +
                "  }" +
                "  return sum;" +
                "}" +
                "'minK(2)=' + minK(2) + ' expected=' + (1/2 + 2/2 + 2/2 + 2/2 + 2/2);";
            System.out.println(Context.toString(cx.evaluateString(scope, script, "single1", 1, null)));

            String script2 =
                "function getCount2(name) { var m = {a:1,b:2,c:3,d:4,e:5}; return m[name]; }" +
                "var FEATURES2 = ['a','b','c','d','e'];" +
                "function withIntermediate(k) {" +
                "  var sum = 0;" +
                "  for (let i = 0; i < FEATURES2.length; i++) {" +
                "    var f = FEATURES2[i];" +
                "    var w = getCount2(f);" +
                "    sum += w;" +
                "  }" +
                "  return sum;" +
                "}" +
                "'withIntermediate=' + withIntermediate(2) + ' expected=' + (1+2+3+4+5);";
            System.out.println(Context.toString(cx.evaluateString(scope, script2, "single2", 1, null)));
        } finally {
            Context.exit();
        }
    }
}
