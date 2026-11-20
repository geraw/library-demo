import il.ac.bgu.cs.bp.bpjs.model.BEvent;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Regression test for StrictGuidedRun's single-event-actions migration (chooserName/
 * expectsRejection), added 2026-11-20. Exercises the private static matching helpers directly via
 * reflection against hand-built single-event-actions-shaped BEvents (method/url/lib/parameters/
 * expectedResponseCodes, no data.model block) -- the same event shape the real Provengo runtime
 * now produces, confirmed against the live model separately by running StrictGuidedRun itself.
 *
 * Compile:
 *   javac -cp "<path-to-Provengo.uber.jar>" -d out src/StrictGuidedRun.java src/ChooserNameMigrationTest.java
 * Run (from this directory):
 *   java -cp "out;<path-to-Provengo.uber.jar>" ChooserNameMigrationTest
 * (use ':' instead of ';' on non-Windows)
 */
public class ChooserNameMigrationTest {
    static int pass = 0, fail = 0;

    static void check(boolean cond, String label) {
        System.out.println((cond ? "PASS" : "FAIL") + " - " + label);
        if (cond) pass++; else fail++;
    }

    private static Method chooserName, expectsRejection, chooserNameMatches, extractParameters;

    public static void main(String[] args) throws Exception {
        Class<?> cls = Class.forName("StrictGuidedRun");
        chooserName = cls.getDeclaredMethod("chooserName", BEvent.class);
        chooserName.setAccessible(true);
        expectsRejection = cls.getDeclaredMethod("expectsRejection", BEvent.class);
        expectsRejection.setAccessible(true);
        chooserNameMatches = cls.getDeclaredMethod("chooserNameMatches", String.class, String.class);
        chooserNameMatches.setAccessible(true);
        extractParameters = cls.getDeclaredMethod("extractParameters", BEvent.class);
        extractParameters.setAccessible(true);

        // --- POST action identification --------------------------------------------------
        BEvent createBook = restEvent("POST", "http://localhost:23242/books", List.of(200), params("description", "x"));
        String createBookName = name(createBook);
        check(createBookName.startsWith("createBook") && createBookName.contains("valid") && !createBookName.contains("invalid"),
                "POST /books (200) -> createBook (valid) name: " + createBookName);
        check(matches(createBookName, "createBook"), "createBook name matches action createBook");
        check(!matches(createBookName, "createUser"), "createBook name does NOT match unrelated action createUser");

        BEvent createLoan = restEvent("POST", "http://localhost:23242/loans", List.of(201),
                paramsNum("description", "x", "userId", 1, "bookId", 2));
        String createLoanName = name(createLoan);
        check(createLoanName.startsWith("createLoan") && createLoanName.contains("1/2"),
                "POST /loans (201) -> createLoan (valid): 1/2 name: " + createLoanName);

        // --- DELETE action identification + endpoint matching -----------------------------
        BEvent deleteBook = restEvent("DELETE", "http://localhost:23242/books/5", List.of(200), paramsNum("id", 5));
        String deleteBookName = name(deleteBook);
        check(deleteBookName.startsWith("deleteBook") && deleteBookName.contains("5"),
                "DELETE /books/5 -> deleteBook (valid): 5 name: " + deleteBookName);

        // deleteLoan uses a two-segment identity path (/loans/{userId}/{bookId}), not a single id.
        BEvent deleteLoan = restEvent("DELETE", "http://localhost:23242/loans/1/2", List.of(200),
                paramsNum("description", 0, "userId", 1, "bookId", 2));
        String deleteLoanName = name(deleteLoan);
        check(deleteLoanName.startsWith("deleteLoan") && deleteLoanName.contains("1/2"),
                "DELETE /loans/1/2 -> deleteLoan (valid): 1/2 name: " + deleteLoanName);

        // Query string and trailing slash must not break path/entity extraction.
        BEvent withQuery = restEvent("DELETE", "http://localhost:23242/holds/9?foo=bar", List.of(200), paramsNum("id", 9));
        check(name(withQuery).startsWith("deleteHold"), "query string stripped before entity/path matching");

        // --- Parameter extraction ----------------------------------------------------------
        Map<String, Object> extracted = (Map<String, Object>) extractParameters.invoke(null, createLoan);
        check(extracted != null && Double.valueOf(1).equals(extracted.get("userId")) && Double.valueOf(2).equals(extracted.get("bookId")),
                "extractParameters reads event.data.parameters directly: " + extracted);

        // --- Exact target matching (no fuzzy matching) -------------------------------------
        check(!matches("CreateBook (valid): 1", "createBook"), "case mismatch must NOT match (exact target matching only)");
        BEvent missingId = restEvent("DELETE", "http://localhost:23242/books/1000000005", List.of(200), paramsNum("id", 1000000005));
        check(!matches(name(missingId), "deleteBook"),
                "a 10-digit nonexistent-id success name is excluded by NONEXISTENT_ID, never matches as a real target");

        // --- HTTP 400 and 404 rejection handling, successful responses never rejections ----
        BEvent rejected400 = restEvent("POST", "http://localhost:23242/loans", List.of(400),
                paramsNum("description", 0, "userId", 1, "bookId", 2));
        check((Boolean) expectsRejection.invoke(null, rejected400), "expectsRejection true for HTTP 400");
        BEvent rejected404 = restEvent("DELETE", "http://localhost:23242/books/999", List.of(404), paramsNum("id", 999));
        check((Boolean) expectsRejection.invoke(null, rejected404), "expectsRejection true for HTTP 404");
        check(!(Boolean) expectsRejection.invoke(null, createBook), "expectsRejection false for a 2xx success event");
        check(!(Boolean) expectsRejection.invoke(null, createLoan), "expectsRejection false for a 2xx success event (201)");

        // A rejection must never be mistaken for its action's own success chooser name, even
        // though both share the same "valid"-labeled request shape.
        String rejected400Name = name(rejected400);
        check(!matches(rejected400Name, "createLoan"),
                "400-rejected createLoan attempt does NOT match action createLoan: " + rejected400Name);
        String rejected404Name = name(rejected404);
        check(!matches(rejected404Name, "deleteBook"),
                "404-rejected deleteBook attempt does NOT match action deleteBook: " + rejected404Name);

        // --- Non-REST / unrecognized-path events fall back to the raw event name -----------
        BEvent nonRest = new BEvent("SomeInternalSync", new HashMap<>());
        check(name(nonRest).equals("SomeInternalSync"), "non-REST event falls back to event.getName()");

        // --- expectsRejection() whitelist: only 400/404 are business-rule rejections -------
        // 5xx, 3xx, and other non-2xx codes must NOT be treated as an expected business
        // rejection just because they aren't 2xx -- they're never actually declared by this
        // model's own spec code (confirmed by exhaustive reading of interfaces.library.js/
        // lib_stories.js/utils.js), but the check must stay a whitelist, not a blacklist, so a
        // future non-business non-2xx "expectation" is never silently misclassified.
        BEvent serverError = restEvent("POST", "http://localhost:23242/loans", List.of(500),
                paramsNum("description", 0, "userId", 1, "bookId", 2));
        check(!(Boolean) expectsRejection.invoke(null, serverError),
                "expectsRejection false for HTTP 500 (server error, not a business-rule rejection)");

        BEvent serviceUnavailable = restEvent("DELETE", "http://localhost:23242/books/1", List.of(503), paramsNum("id", 1));
        check(!(Boolean) expectsRejection.invoke(null, serviceUnavailable),
                "expectsRejection false for HTTP 503 (server error, not a business-rule rejection)");

        BEvent redirect = restEvent("GET", "http://localhost:23242/books/1", List.of(301), paramsNum("id", 1));
        check(!(Boolean) expectsRejection.invoke(null, redirect),
                "expectsRejection false for HTTP 301 (redirect, not a business-rule rejection)");

        BEvent rateLimited = restEvent("POST", "http://localhost:23242/holds", List.of(429),
                paramsNum("description", 0, "userId", 1, "bookId", 2));
        check(!(Boolean) expectsRejection.invoke(null, rateLimited),
                "expectsRejection false for HTTP 429 (not one of this model's two business-rule rejection codes)");

        // A transport failure (connection refused/timeout) never produces an expectedResponseCodes
        // value at all -- it's the request's own pre-declared expectation, set before the request
        // is even sent, not an observed outcome -- so an event with no such field, or a null/
        // empty one, must resolve to "not a rejection" rather than fail or default to true.
        Map<String, Object> noCodesData = new HashMap<>();
        noCodesData.put("lib", "REST");
        noCodesData.put("method", "POST");
        noCodesData.put("url", "http://localhost:23242/loans");
        noCodesData.put("parameters", paramsNum("description", 0, "userId", 1, "bookId", 2));
        BEvent transportFailureShaped = new BEvent("POST", noCodesData);
        check(!(Boolean) expectsRejection.invoke(null, transportFailureShaped),
                "expectsRejection false when expectedResponseCodes is absent (transport-failure-shaped event)");

        // The two real business-rule codes still work after the whitelist tightening.
        check((Boolean) expectsRejection.invoke(null, rejected400), "expectsRejection still true for HTTP 400 after whitelist fix");
        check((Boolean) expectsRejection.invoke(null, rejected404), "expectsRejection still true for HTTP 404 after whitelist fix");

        System.out.println();
        System.out.println(pass + " passed, " + fail + " failed");
        if (fail > 0) System.exit(1);
    }

    private static String name(BEvent e) throws Exception {
        return (String) chooserName.invoke(null, e);
    }

    private static boolean matches(String eventName, String action) throws Exception {
        return (Boolean) chooserNameMatches.invoke(null, eventName, action);
    }

    private static BEvent restEvent(String method, String url, List<Integer> expectedCodes, Map<String, Object> parameters) {
        Map<String, Object> data = new HashMap<>();
        data.put("lib", "REST");
        data.put("method", method);
        data.put("url", url);
        data.put("expectedResponseCodes", new ArrayList<Object>(expectedCodes));
        data.put("parameters", parameters);
        return new BEvent(method, data);
    }

    private static Map<String, Object> params(Object... kv) {
        Map<String, Object> m = new HashMap<>();
        for (int i = 0; i < kv.length; i += 2) m.put((String) kv[i], kv[i + 1]);
        return m;
    }

    private static Map<String, Object> paramsNum(Object... kv) {
        Map<String, Object> m = new HashMap<>();
        for (int i = 0; i < kv.length; i += 2) {
            Object v = kv[i + 1];
            m.put((String) kv[i], v instanceof Integer ? Double.valueOf((Integer) v) : v);
        }
        return m;
    }
}
