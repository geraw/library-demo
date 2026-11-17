import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoIsolatedTest {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String script =
                "var CTD_FEASIBLE_COMBINATIONS_BY_ACTION = {" +
                "  createBook: ['A','B','C','D','E']," +
                "  createUser: ['A','B','C','D','E']," +
                "  createLoan: ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V']," +
                "  createHold: ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V']," +
                "  deleteBook: ['A','B','C','D']," +
                "  deleteUser: ['A','B','C','D']," +
                "  deleteHold: ['A','B','C','D']," +
                "  deleteLoan: ['A','B','C','D','E','F']" +
                "};" +
                "var CTD_UNIVERSE = (function () {" +
                "  const units = [];" +
                "  const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);" +
                "  for (let i = 0; i < actions.length; i++) {" +
                "    const action = actions[i];" +
                "    const combos = CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action];" +
                "    for (let j = 0; j < combos.length; j++) units.push(action + ':' + combos[j]);" +
                "  }" +
                "  return units;" +
                "})();" +
                "'length=' + CTD_UNIVERSE.length + ' distinct=' + Array.from(new Set(CTD_UNIVERSE)).length + ' sample=' + JSON.stringify(CTD_UNIVERSE.slice(0,10));";
            Object result = cx.evaluateString(scope, script, "isolated-test", 1, null);
            System.out.println("RHINO RESULT: " + Context.toString(result));
        } finally {
            Context.exit();
        }
    }
}
