# Skill 1 acceptance tests

Lightweight, system-independent acceptance tests for the Quality Gate, Coverage
Ledger, diagnosis taxonomy, and anti-gaming rules defined in
[`../SKILL.md`](../SKILL.md). These exercise the *decision logic* the skill
describes against synthetic, toy fixtures (none reference any real target,
contract, or benchmark) — they are not a substitute for an end-to-end model
generation run against a real OpenAPI contract.

## Contents

- `qualityGate.js` — a pure, dependency-free reference implementation of the
  Quality Gate decision rules (six axes, Coverage Ledger stages, evidentiary
  standard for terminal classifications, Oracle Sensitivity Validation
  targeted-vs-generic distinction, anti-gaming checks) as specified in
  `SKILL.md`.
- `fixtures.js` — 11 synthetic cases, each a small toy system, covering: a
  behaviorally shallow model; missing mandatory business-rule coverage; high
  endpoint coverage with insufficient state-transition/cross-resource
  coverage; an insensitive assertion; assertions lost in trace export/replay;
  a stale-reference lifecycle race; an undocumented business rule; unresolved
  obligations at budget exhaustion; a metric-gaming attempt (deletion and
  assertion-widening); a genuinely validated model; and an additional probe
  for assertions validated only by a generic negative control.
- `runAcceptanceTests.js` — runs every fixture through `qualityGate.js` and
  asserts the result against each fixture's declared `expected` outcome.

## Running

```
node skills/openapi-to-provengo/acceptance-tests/runAcceptanceTests.js
```

Prints a PASS/FAIL line per case plus a summary line, and exits non-zero on
any failure.

## Status

All 11 cases pass as of this directory's introduction. This suite discovered
one real ambiguity in an earlier draft of the Oracle Sensitivity Validation
text in `SKILL.md` (a generic-negative-control-only result could be
misread as sufficient to mark an obligation "Successfully verified"), which
was fixed in `SKILL.md` before this commit.
