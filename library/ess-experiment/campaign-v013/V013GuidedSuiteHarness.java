import java.io.IOException;
import java.io.PrintStream;
import java.io.PrintWriter;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.FutureTask;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * Adapter around the frozen StrictGuidedRun (v013-patched copy): runs the catalog and/or the v013
 * additions one scenario per fresh runtime, with a verified case boundary before each one.
 *
 *   V013GuidedSuiteHarness <model> <native.jsonl> <caseTimeoutSeconds> [options]
 *     --set <comma list> | all                           catalog, v013-common, v013-contract,
 *                                                        v013-negative, v013-negative-contract
 *                                                        (the default five), v013-negative-original,
 *                                                        v013-gaps
 *     --only <substring>                                 keep scenarios whose name contains it
 *     --boundary observer | direct                       case reset through the observer's
 *                                                        /__campaign__/case (default) or the
 *                                                        SUT's own /reset
 *     --reset-url <url>                                  override the boundary URL
 *     --list                                             print the selection and exit
 *     --smoke                                            run only the transport self-check
 */
/*
 * Adaptation guide (Skill 1 - suite execution and evidence):
 * GENERIC: enumerate a frozen catalog, run each case against a fresh real
 * model runtime, enforce isolation, collect step-level reachability and
 * execution errors independently, and apply bounded timeouts.
 * LIBRARY-SPECIFIC: catalog sets, observer/reset endpoints, Java reflection
 * into the historical runner, and native log strings monitored below.
 * NEW API: supply the independently derived catalog and target matcher;
 * use an authorized clean SUT and a verified isolation mechanism only if
 * actuation is needed. Keep the guided harness separate from sampling and
 * ranking. Never direct the normal generator with this scenario catalog.
 * This adapter has historical reporting limitations documented at the
 * pass calculation below; preserve historical behavior here and enforce
 * the stronger Skill 1 acceptance gate when adapting it.
 */
public class V013GuidedSuiteHarness {

    static String quote(Object value) {
        if (value == null) return "null";
        String s = value.toString();
        StringBuilder b = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 32) b.append(String.format("\\u%04x", (int) c));
            else b.append(c);
        }
        return b.append('"').toString();
    }

    static volatile int actuatorErrors, listenerErrors;

    static class Monitor extends PrintStream {
        Monitor(PrintStream out) { super(out, true); }
        @Override public void println(String s) {
            if (s != null && s.contains("[actuate exception]")) actuatorErrors++;
            if (s != null && s.contains("[ERROR]")) listenerErrors++;
            super.println(s);
        }
    }

    static class Selected {
        final String set;
        final StrictGuidedRun.Scenario scenario;
        Selected(String set, StrictGuidedRun.Scenario scenario) { this.set = set; this.scenario = scenario; }
    }

    @SuppressWarnings("unchecked")
    static List<StrictGuidedRun.Scenario> catalog() throws Exception {
        Field field = StrictGuidedRun.class.getDeclaredField("SCENARIOS");
        field.setAccessible(true);
        return (List<StrictGuidedRun.Scenario>) field.get(null);
    }

    public static void main(String[] args) throws Exception {
        String model = args[0], output = args[1];
        int caseTimeout = Integer.parseInt(args[2]);
        List<String> sets = List.of("catalog", "v013-common", "v013-contract", "v013-negative", "v013-negative-contract", "v013-gaps");
        String only = null, boundary = "observer", resetUrl = null;
        boolean list = false, smoke = false;
        for (int i = 3; i < args.length; i++) {
            switch (args[i]) {
                case "--set": sets = args[++i].equals("all") ? sets : Arrays.asList(args[i].split(",")); break;
                case "--only": only = args[++i]; break;
                case "--boundary": boundary = args[++i]; break;
                case "--reset-url": resetUrl = args[++i]; break;
                case "--list": list = true; break;
                case "--smoke": smoke = true; break;
                default: throw new IllegalArgumentException("Unknown option " + args[i]);
            }
        }
        if (resetUrl == null) {
            resetUrl = boundary.equals("direct") ? "http://localhost:23242/reset" : "http://127.0.0.1:23243/__campaign__/case";
        }

        List<Selected> selected = new ArrayList<>();
        if (smoke) {
            selected.add(new Selected("smoke", V013Scenarios.smoke()));
        } else {
            for (String set : sets) {
                List<StrictGuidedRun.Scenario> source;
                switch (set) {
                    case "catalog": source = catalog(); break;
                    case "v013-common": source = V013Scenarios.COMMON; break;
                    case "v013-contract": source = V013Scenarios.CONTRACT; break;
                    case "v013-negative": source = V013Scenarios.NEGATIVE; break;
                    case "v013-negative-contract": source = V013Scenarios.NEGATIVE_CONTRACT; break;
                    case "v013-negative-original": source = V013Scenarios.NEGATIVE_ORIGINAL; break;
                    case "v013-gaps": source = V013Scenarios.GAPS; break;
                    default: throw new IllegalArgumentException("Unknown scenario set " + set);
                }
                for (StrictGuidedRun.Scenario s : source) {
                    if (only == null || s.name.contains(only)) selected.add(new Selected(set, s));
                }
            }
        }
        if (list) {
            System.out.println("SCENARIO_COUNT=" + selected.size());
            for (Selected s : selected) System.out.println(s.set + "\t" + s.scenario.steps.size() + "\t" + s.scenario.expectReached + "\t" + s.scenario.name);
            return;
        }

        System.setOut(new Monitor(System.out));
        System.setErr(new Monitor(System.err));
        HttpClient client = HttpClient.newBuilder().connectTimeout(java.time.Duration.ofSeconds(10)).build();
        Method run = StrictGuidedRun.class.getDeclaredMethod("runScenario", String.class, StrictGuidedRun.Scenario.class);
        run.setAccessible(true);

        try (PrintWriter results = new PrintWriter(Files.newBufferedWriter(Path.of(output)))) {
            int index = 0;
            for (Selected item : selected) {
                index++;
                final int caseIndex = index;
                StrictGuidedRun.Scenario scenario = item.scenario;
                // A clean boundary is required before each case; HTTP 200
                // confirms this historical reset request's status only.
                // For another API verify the intended initial state, or
                // use a fresh isolated instance if reset is unavailable.
                String body = boundary.equals("direct") ? "{}" : "{\"case\":" + index + "}";
                HttpResponse<String> reset = client.send(HttpRequest.newBuilder(URI.create(resetUrl))
                        .timeout(java.time.Duration.ofSeconds(20)).header("Content-Type", "application/json")
                        .POST(HttpRequest.BodyPublishers.ofString(body)).build(), HttpResponse.BodyHandlers.ofString());
                if (reset.statusCode() != 200) throw new IOException("Case reset failed: " + reset.body());

                actuatorErrors = 0; listenerErrors = 0;
                long start = System.nanoTime();
                // Each runScenario invocation constructs a fresh program.
                // A timeout is inconclusive, not evidence of a model block.
                FutureTask<Object> task = new FutureTask<>(() -> run.invoke(null, model, scenario));
                Thread thread = new Thread(task, "scenario-" + caseIndex);
                thread.setDaemon(true);
                thread.start();
                Object result = null; String error = null; boolean timeout = false;
                try { result = task.get(caseTimeout, TimeUnit.SECONDS); }
                catch (TimeoutException e) { error = "CASE_TIMEOUT"; timeout = true; }
                catch (Exception e) { error = e.toString(); if (e.getCause() != null) error += "; " + e.getCause(); }

                boolean reached = false; int reachedSteps = 0; Object failedAction = null;
                if (result != null) {
                    Field f = result.getClass().getDeclaredField("reached"); f.setAccessible(true); reached = (boolean) f.get(result);
                    f = result.getClass().getDeclaredField("reachedSteps"); f.setAccessible(true); reachedSteps = (int) f.get(result);
                    f = result.getClass().getDeclaredField("failedAction"); f.setAccessible(true); failedAction = f.get(result);
                }
                // Historical native_pass compares only the final reached
                // flag and errors; for expected-blocked cases it does not
                // require the full legal prefix to have reached. A model
                // that stalls too early can therefore appear to pass.
                // In an adapted validator explicitly require reachedSteps
                // to equal the declared blocked-step index minus one and
                // verify the exact absent action. Treat errors/timeouts as
                // inconclusive; distinguish event reachability from actual
                // HTTP status/content checks and fault detection.
                boolean pass = result != null && reached == scenario.expectReached && actuatorErrors == 0 && listenerErrors == 0;
                results.println("{\"case\":" + index + ",\"set\":" + quote(item.set) + ",\"name\":" + quote(scenario.name)
                        + ",\"steps\":" + scenario.steps.size() + ",\"expectReached\":" + scenario.expectReached
                        + ",\"reached\":" + reached + ",\"reachedSteps\":" + reachedSteps
                        + ",\"failedAction\":" + quote(failedAction)
                        + ",\"actuator_errors\":" + actuatorErrors + ",\"listener_errors\":" + listenerErrors
                        + ",\"exception\":" + quote(error) + ",\"native_pass\":" + pass
                        + ",\"wall_seconds\":" + ((System.nanoTime() - start) / 1e9) + "}");
                results.flush();
                System.out.println("V013_CASE " + index + "/" + selected.size() + " PASS=" + pass);
                if (timeout) System.exit(124); // Never reset while an unfinished scenario can still issue requests.
            }
        }
        System.exit(0);
    }
}
