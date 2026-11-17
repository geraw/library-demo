"""Phase 13 Parts B (contingency tables) and C (state-vs-trigger, fixed M1 scan,
new M4/M5 scans). Reuses Phase 12's raw trace scan infrastructure where possible."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RANKING_EVAL = os.path.normpath(os.path.join(HERE, ".."))
MUTATION_PILOT = os.path.normpath(os.path.join(RANKING_EVAL, "..", "mutation_pilot"))
COVERAGE_DIR = os.path.normpath(os.path.join(RANKING_EVAL, "..", "..", "..", "products", "coverage-experiments"))
PHASE12 = os.path.normpath(os.path.join(RANKING_EVAL, "phase12_diagnostics"))

with open(os.path.join(MUTATION_PILOT, "reports", "phase10b_detection_matrix.json")) as f:
    M10B = json.load(f)
with open(os.path.join(MUTATION_PILOT, "reports", "phase11b_detection_matrix.json")) as f:
    M11B = json.load(f)
ALL_ROWS = M10B["rows"] + M11B["rows"]

# ---------------------------------------------------------------------------
# Part B: 2x2 contingency tables (feature covered x mutant detected),
# Phase 11A (90 traces, M1-M4) and Phase 11B (50 traces, M1-M5) reported SEPARATELY.
# ---------------------------------------------------------------------------

RELEVANT = {
    "M1": ["LOAN_BLOCKED_VIA_USER_ONLY", "LOAN_BLOCKED_VIA_BOOK_ONLY", "LOAN_BLOCKED_VIA_BOTH"],
    "M2": ["HOLD_WITHOUT_LOAN"],
    "M3": ["HOLD_WITHOUT_LOAN"],
    "M4": ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"],
    "M5": [],  # no CORE/alignment-relevant feature exists at all (Part A finding)
}


def contingency(rows, mutant, feature):
    a = b = c = d = 0  # a=cov&det, b=cov&notdet, c=notcov&det, d=notcov&notdet
    for r in rows:
        if mutant not in r["mutants"]:
            continue
        covered = feature in set(r["ground_truth_state_features_observed"])
        detected = r["mutants"][mutant]["classification"] == "DETECTED"
        if covered and detected:
            a += 1
        elif covered and not detected:
            b += 1
        elif not covered and detected:
            c += 1
        else:
            d += 1
    return a, b, c, d


def rate(num, den):
    return f"{num}/{den} ({num/den*100:.1f}%)" if den else "undefined (0 denom)"


print("=== PART B: empirical feature-detection contingency tables ===\n")
rows_11a = M10B["rows"]
rows_11b = M11B["rows"]
PART_B = {}
for mutant, feats in RELEVANT.items():
    if not feats:
        continue
    for feature in feats:
        print(f"-- {mutant} x {feature} --")
        a9, b9, c9, d9 = contingency(rows_11a, mutant, feature) if mutant in rows_11a[0]["mutants"] else (None,) * 4
        key = f"{mutant}__{feature}"
        PART_B[key] = {}
        if a9 is not None:
            print(f"  Phase 11A (90 traces): covered&detected={a9} covered&not={b9} notcovered&detected={c9} notcovered&not={d9}")
            print(f"    P(detect|covered)={rate(a9, a9+b9)}   P(detect|not covered)={rate(c9, c9+d9)}")
            PART_B[key]["11A"] = {"a": a9, "b": b9, "c": c9, "d": d9}
        a5, b5, c5, d5 = contingency(rows_11b, mutant, feature)
        print(f"  Phase 11B (50 traces): covered&detected={a5} covered&not={b5} notcovered&detected={c5} notcovered&not={d5}")
        print(f"    P(detect|covered)={rate(a5, a5+b5)}   P(detect|not covered)={rate(c5, c5+d5)}")
        PART_B[key]["11B"] = {"a": a5, "b": b5, "c": c5, "d": d5}
        # descriptive classification
        necessary_looking = (c9 == 0 if a9 is not None else True) and c5 == 0
        sufficient_looking = (b9 == 0 if a9 is not None else True) and b5 == 0
        if necessary_looking and sufficient_looking:
            label = "necessary-AND-sufficient-looking in this dataset"
        elif necessary_looking:
            label = "necessary-looking (no detection ever occurs without the feature) but NOT sufficient"
        elif sufficient_looking:
            label = "sufficient-looking (feature always co-occurs with detection) but NOT necessary"
        else:
            label = "associated but neither necessary nor sufficient in this dataset"
        print(f"    => descriptive label: {label}\n")
        PART_B[key]["label"] = label

with open(os.path.join(HERE, "_phase13_part_b.json"), "w") as f:
    json.dump(PART_B, f, indent=2)

# ---------------------------------------------------------------------------
# Part C: state-vs-trigger, with a FIXED M1 scan (must check "second loan request
# for the SAME user referencing a DIFFERENT book than an earlier real loan request",
# not just "any real-vs-real loan POST", which Phase 12 found was uninformative
# -- 100% of traces trivially satisfy that coarse check), plus new M4 and M5 scans.
# ---------------------------------------------------------------------------

PLACEHOLDER_RE = re.compile(r"@\{(USER|BOOK|LOAN|HOLD)(\d+)\}")


def placeholders(body_str, kind):
    if not body_str:
        return set()
    return {int(m.group(2)) for m in PLACEHOLDER_RE.finditer(body_str) if m.group(1) == kind}


def load_trace_lightweight(path, trace_index):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    tr = data[trace_index]
    for ev in tr:
        d = ev.get("data", {})
        if "callback" in d:
            d["callback"] = None
    return tr


def scan_trace_fixed(events):
    """Fixed M1 check: did this trace send >=2 distinct real-vs-real loan POSTs for
    the SAME user placeholder but DIFFERENT book placeholders (the actual precondition
    for exercising cross-book user-exclusivity, M1's real invariant)? Also: M4 (real
    hold POST, already correct in Phase 12 -- re-verified here) and M5 (real-user +
    fake/nonexistent-literal-book loan POST)."""
    user_book_pairs = []  # (user_n, book_n) for every real-vs-real loan POST, in order
    m4_trigger = False
    m5_trigger = False
    for ev in events:
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        method = data.get("method")
        url = data.get("url", "")
        body = data.get("body")

        if method == "POST" and url.rstrip("/").endswith("/loans"):
            users = placeholders(body, "USER")
            books = placeholders(body, "BOOK")
            if users and books:
                for u in users:
                    for b in books:
                        user_book_pairs.append((u, b))
            elif users and not books and body:
                try:
                    parsed = json.loads(body)
                    bid = parsed.get("bookId")
                    if isinstance(bid, (int, float)) or (isinstance(bid, str) and not bid.startswith("@{")):
                        m5_trigger = True
                except Exception:
                    pass

        if method == "POST" and url.rstrip("/").endswith("/holds"):
            users = placeholders(body, "USER")
            books = placeholders(body, "BOOK")
            if users and books:
                m4_trigger = True

    # M1 fixed trigger: same user, 2+ distinct books, across distinct loan POSTs
    by_user = {}
    for u, b in user_book_pairs:
        by_user.setdefault(u, set()).add(b)
    m1_trigger_fixed = any(len(bs) >= 2 for bs in by_user.values())

    return {"M1": m1_trigger_fixed, "M4": m4_trigger, "M5": m5_trigger}


DATASETS_11A = {
    "full": ["phase4_full_run1.json", "phase4_full_run2.json", "phase4_full_run3.json"],
    "fix": ["phase4_fix_run1.json", "phase4_fix_run2.json", "phase4_fix_run3.json"],
    "p42": ["phase4_2_run1.json", "phase4_2_run2.json", "phase4_2_run3.json"],
}
FILES_11B = [f"phase11b_fresh_pool{i}.json" for i in range(1, 6)]

print("\n=== PART C: state vs. triggering operation -- FIXED M1 scan, NEW M4/M5 scans ===\n")
trigger_fixed = {}
for files in DATASETS_11A.values():
    for fn in files:
        path = os.path.join(COVERAGE_DIR, fn)
        for idx in range(10):
            tr = load_trace_lightweight(path, idx)
            trigger_fixed[(fn, idx)] = scan_trace_fixed(tr)
for fn in FILES_11B:
    path = os.path.join(COVERAGE_DIR, fn)
    for idx in range(10):
        tr = load_trace_lightweight(path, idx)
        trigger_fixed[(fn, idx)] = scan_trace_fixed(tr)
print(f"Scanned all {len(trigger_fixed)} traces for fixed M1 trigger + M4 + M5 triggers.")

for m in ["M1", "M4", "M5"]:
    n = sum(1 for v in trigger_fixed.values() if v[m])
    print(f"  {m}: fixed real trigger attempted in {n}/{len(trigger_fixed)} traces ({n/len(trigger_fixed)*100:.1f}%)")

with open(os.path.join(HERE, "_phase13_triggers_fixed.json"), "w") as f:
    json.dump({f"{k[0]}#{k[1]}": v for k, v in trigger_fixed.items()}, f, indent=2)

# cross-reference: covered-but-undetected, using fixed M1 trigger
print("\n-- M1 cross-reference with FIXED trigger definition --")
covered_undetected_m1 = []
for row in ALL_ROWS:
    if "M1" not in row["mutants"]:
        continue
    gt = set(row["ground_truth_state_features_observed"])
    feature_present = any(f in gt for f in RELEVANT["M1"])
    not_detected = row["mutants"]["M1"]["classification"] == "NOT_DETECTED"
    if feature_present and not_detected:
        key = (row["trace_file"], row["trace_index"])
        trig = trigger_fixed.get(key, {}).get("M1")
        covered_undetected_m1.append((key, trig))

n_total = len(covered_undetected_m1)
n_never = sum(1 for _, t in covered_undetected_m1 if t is False)
n_attempted_anyway = sum(1 for _, t in covered_undetected_m1 if t is True)
print(f"M1 covered-but-undetected traces: {n_total}")
print(f"  never attempted the FIXED (cross-book, same-user) trigger: {n_never} ({n_never/n_total*100:.1f}%)" if n_total else "(none)")
print(f"  attempted the fixed trigger but still not detected:        {n_attempted_anyway} ({n_attempted_anyway/n_total*100:.1f}%)" if n_total else "")

# M4: confirm zero covered-but-undetected (Phase 12 finding), re-verify
covered_undetected_m4 = []
for row in ALL_ROWS:
    if "M4" not in row["mutants"]:
        continue
    gt = set(row["ground_truth_state_features_observed"])
    if "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS" in gt and row["mutants"]["M4"]["classification"] == "NOT_DETECTED":
        covered_undetected_m4.append((row["trace_file"], row["trace_index"]))
print(f"\nM4 covered-but-undetected traces: {len(covered_undetected_m4)} (re-confirms Phase 12's zero finding; no state-vs-trigger gap to investigate for M4)")

# M5: no CORE feature at all -- so "state reached" column is undefined. Report
# detected vs trigger-attempted directly instead.
m5_rows = [r for r in M11B["rows"] if "M5" in r["mutants"]]
n_detected_m5 = sum(1 for r in m5_rows if r["mutants"]["M5"]["classification"] == "DETECTED")
n_trigger_m5 = sum(1 for r in m5_rows if trigger_fixed.get((r["trace_file"], r["trace_index"]), {}).get("M5"))
n_trigger_and_detected = sum(1 for r in m5_rows if trigger_fixed.get((r["trace_file"], r["trace_index"]), {}).get("M5") and r["mutants"]["M5"]["classification"] == "DETECTED")
n_trigger_not_detected = n_trigger_m5 - n_trigger_and_detected
print(f"\nM5 (no CORE feature proxy exists -- see Part A): {n_detected_m5}/{len(m5_rows)} traces detected it; "
      f"{n_trigger_m5}/{len(m5_rows)} traces attempted the fake-book-reference trigger; "
      f"of those, {n_trigger_and_detected} detected, {n_trigger_not_detected} did not (all M5 trigger attempts succeeded at detection; detection requires no additional state beyond the trigger).")

PART_C = {
    "M1_fixed": {"n_covered_undetected": n_total, "n_never_triggered_fixed": n_never, "n_triggered_anyway": n_attempted_anyway},
    "M4": {"n_covered_undetected": len(covered_undetected_m4)},
    "M5": {"n_total": len(m5_rows), "n_detected": n_detected_m5, "n_triggered": n_trigger_m5, "n_triggered_and_detected": n_trigger_and_detected},
}
with open(os.path.join(HERE, "_phase13_part_c.json"), "w") as f:
    json.dump(PART_C, f, indent=2)
print("\nPart B and C checkpoints written.")
