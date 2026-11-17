import org.mozilla.javascript.Context;
import org.mozilla.javascript.Scriptable;

public class RhinoFixTest {
    public static void main(String[] args) {
        Context cx = Context.enter();
        try {
            Scriptable scope = cx.initStandardObjects();
            String setup =
                "var CTD_FEASIBLE_COMBINATIONS_BY_ACTION = {" +
                "  createBook: ['A','B','C','D','E']," +
                "  createUser: ['A','B','C','D','E']," +
                "  createLoan: ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V']," +
                "  createHold: ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V']," +
                "  deleteBook: ['A','B','C','D']," +
                "  deleteUser: ['A','B','C','D']," +
                "  deleteHold: ['A','B','C','D']," +
                "  deleteLoan: ['A','B','C','D','E','F']" +
                "};";
            cx.evaluateString(scope, setup, "setup", 1, null);

            // Candidate fix 1: var instead of let for the outer loop index.
            String fix1 =
                "var u1 = (function(){ var units=[]; var actions=Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);" +
                "for (var i=0;i<actions.length;i++){ var action=actions[i]; var combos=CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action];" +
                "for (var j=0;j<combos.length;j++) units.push(action+':'+combos[j]); } return units; })();" +
                "'fix1(var): length='+u1.length+' distinct='+Array.from(new Set(u1)).length;";
            System.out.println(Context.toString(cx.evaluateString(scope, fix1, "fix1", 1, null)));

            // Candidate fix 2: forEach instead of indexed for loops.
            String fix2 =
                "var u2 = (function(){ var units=[]; Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION).forEach(function(action){" +
                "CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action].forEach(function(c){ units.push(action+':'+c); }); }); return units; })();" +
                "'fix2(forEach): length='+u2.length+' distinct='+Array.from(new Set(u2)).length;";
            System.out.println(Context.toString(cx.evaluateString(scope, fix2, "fix2", 1, null)));

            // Candidate fix 3: flatMap-style without an intermediate per-iteration const for combos.
            String fix3 =
                "var u3 = (function(){ var units=[]; var actions=Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);" +
                "for (let i=0;i<actions.length;i++){ for (let j=0;j<CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]].length;j++)" +
                "units.push(actions[i]+':'+CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j]); } return units; })();" +
                "'fix3(no inner const, let kept): length='+u3.length+' distinct='+Array.from(new Set(u3)).length;";
            System.out.println(Context.toString(cx.evaluateString(scope, fix3, "fix3", 1, null)));
        } finally {
            Context.exit();
        }
    }
}
