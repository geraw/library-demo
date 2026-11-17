"""
Phase 12 Question 5 -- state-reached vs. operation-triggered, using REAL raw event data.

For each mutant, define the "triggering operation" signature: a REST request that,
if sent, would actually exercise the mutated business rule using REAL (placeholder-
backed) entities on BOTH sides -- not a deliberately-nonexistent-id negative test
(confirmed in this investigation to use large literal ids like 1000000004, which test
referential integrity, not the business-rule invariant M1-M4 target).

  M1 (loan exclusivity):      POST /loans, body has @{USER<n>} AND @{BOOK<n>} (both
                               real placeholders), expectedResponseCodes contains 400
                               (model believes this exact attempt should be blocked).
  M2 (delete-user-despite-hold): DELETE /users/@{USER<n>} (real placeholder path).
  M3 (delete-book-despite-hold): DELETE /books/@{BOOK<n>} (real placeholder path).
  M4 (hold-cap):               POST /holds, body has @{USER<n>} AND @{BOOK<n>} (both
                               real placeholders).

For M2/M3/M4 we don't require expectedResponseCodes==400 specifically in the trigger
definition -- we want to know whether the OPERATION TYPE was attempted at all on a
real entity, then separately check its expected code, since what matters for
"opportunity to expose the mutant" is that the request was sent against a real
target, regardless of whether the *model* already expected failure or success at
that moment.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MUTATION_PILOT = os.path.normpath(os.path.join(HERE, "..", "..", "mutation_pilot"))
COVERAGE_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "products", "coverage-experiments"))

PLACEHOLDER_RE = re.compile(r"@\{(USER|BOOK|LOAN|HOLD)(\d+)\}")


def body_has_placeholder(body_str, kind=None):
    if not body_str:
        return False
    for m in PLACEHOLDER_RE.finditer(body_str):
        if kind is None or m.group(1) == kind:
            return True
    return False


def body_both_real(body_str):
    """True iff body references BOTH a @{USER<n>} and a @{BOOK<n>} placeholder (no
    fake/nonexistent literal substituted for either side)."""
    return body_has_placeholder(body_str, "USER") and body_has_placeholder(body_str, "BOOK")


def scan_trace_for_triggers(events):
    """Return dict: mutant -> bool (did this trace ever attempt the real-vs-real
    triggering operation for that mutant)."""
    out = {"M1": False, "M2": False, "M3": False, "M4": False, "M5": False}
    for ev in events:
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        method = data.get("method")
        url = data.get("url", "")
        body = data.get("body")

        if method == "POST" and url.rstrip("/").endswith("/loans"):
            if body_both_real(body):
                out["M1"] = True
            # M5 trigger: real USER placeholder + a NON-placeholder (fake/nonexistent)
            # book literal -- referencing a nonexistent book while the user IS real.
            if body_has_placeholder(body, "USER") and not body_has_placeholder(body, "BOOK") and body:
                try:
                    b = json.loads(body)
                    if isinstance(b.get("bookId"), (int, float)) or (isinstance(b.get("bookId"), str) and not b.get("bookId", "").startswith("@{")):
                        out["M5"] = True
                except Exception:
                    pass

        if method == "DELETE" and "/users/" in url:
            # real placeholder path reference, not a raw literal id
            path_part = url.split("/users/")[-1]
            if path_part.startswith("@{USER"):
                out["M2"] = True

        if method == "DELETE" and "/books/" in url:
            path_part = url.split("/books/")[-1]
            if path_part.startswith("@{BOOK"):
                out["M3"] = True

        if method == "POST" and url.rstrip("/").endswith("/holds"):
            if body_both_real(body):
                out["M4"] = True

    return out


def load_trace_lightweight(path, trace_index):
    """Load one trace's events, but strip the giant `callback` blob immediately
    (we never need it for this static scan) to keep memory/time bounded."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    tr = data[trace_index]
    for ev in tr:
        d = ev.get("data", {})
        if "callback" in d:
            d["callback"] = None
    return tr


DATASETS_11A = {
    "full": ["phase4_full_run1.json", "phase4_full_run2.json", "phase4_full_run3.json"],
    "fix": ["phase4_fix_run1.json", "phase4_fix_run2.json", "phase4_fix_run3.json"],
    "p42": ["phase4_2_run1.json", "phase4_2_run2.json", "phase4_2_run3.json"],
}
FILES_11B = [f"phase11b_fresh_pool{i}.json" for i in range(1, 6)]

trigger_results = {}  # (trace_file, trace_index) -> trigger dict

for files in DATASETS_11A.values():
    for fn in files:
        path = os.path.join(COVERAGE_DIR, fn)
        for idx in range(10):
            tr = load_trace_lightweight(path, idx)
            trigger_results[(fn, idx)] = scan_trace_for_triggers(tr)
        print(f"Scanned {fn} (10 traces)", flush=True)

for fn in FILES_11B:
    path = os.path.join(COVERAGE_DIR, fn)
    for idx in range(10):
        tr = load_trace_lightweight(path, idx)
        trigger_results[(fn, idx)] = scan_trace_for_triggers(tr)
    print(f"Scanned {fn} (10 traces)", flush=True)

with open(os.path.join(HERE, "_q5_triggers.json"), "w") as f:
    json.dump({f"{k[0]}#{k[1]}": v for k, v in trigger_results.items()}, f, indent=2)

print(f"\nTotal traces scanned: {len(trigger_results)}")
for m in ["M1", "M2", "M3", "M4", "M5"]:
    n = sum(1 for v in trigger_results.values() if v[m])
    print(f"  {m}: triggering operation attempted (real-vs-real) in {n}/{len(trigger_results)} traces")
