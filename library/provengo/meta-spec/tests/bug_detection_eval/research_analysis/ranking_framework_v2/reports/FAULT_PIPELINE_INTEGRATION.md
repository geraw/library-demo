# Fault-Detection Pipeline Integration

## Why "wire F2–F5/B4–B6 into the generic pipeline" is not a simple wiring task

Reading `fault_oracles.py` directly (not re-citing the prior audits' framing of it) shows every
one of the 14 `check_*` functions — including `check_B1`, `check_F1`, `check_F6` — is a
**self-contained scripted scenario**: each calls `c.reset()` and then runs its OWN hand-written
sequence via the `Client` wrapper. None of them accepts an externally-generated candidate trace
as input. There is no single "generic oracle interface" that B1/F1/F6 implement and the rest
don't; at the `fault_oracles.py` layer, all 14 are equally sequence-specific.

What actually makes B1/F1/F6 "generically evaluable" lives one layer up, in
`evaluate_candidate_3fault.py`: it replays an arbitrary candidate trace's real REST events
against the healthy and faulty SUT and looks for a **status-code** mismatch against the trace's
own recorded `expectedResponseCodes` — `replay_driver.py`'s `ExpectationCheck.match` is exactly
`result.status in expected_codes`. It works for B1/F1/F6 specifically because their documented
assertion type (`fault_oracles.py`'s own docstrings) is **STATUS**. It is structurally blind to
anything else, confirmed exhaustively by grepping every fault's "Assertion type" line:

| Fault | Assertion type | Generically detectable via status-mismatch? |
|---|---|---|
| B1, F1, F6 | STATUS | **Yes** — already wired, unchanged |
| F2, F5 | BODY (entity-identifier field) | No as-is — **built in this pass** |
| F3, F4, B2, B4, B5 | STATE (a follow-up read's content) | No — not attempted |
| B6 | STATE (search result content) | No — not attempted |
| C1 | STATE (list shrinks after unrelated read) | No — not attempted |
| C3 | BODY+STATE | No — not attempted |

This table, not "integration gap vs. research gap," is the accurate characterization: closing it
for a BODY-type fault means adding a new body-field comparison (this pass did that, for F2 and
F5); closing it for a STATE-type fault means adding a new *second, later, read* to the replay and
comparing *that* response's content against a filter the original write established — a
materially bigger mechanism than reusing data already captured, and not attempted here.

## What was built: generic BODY-type detection for F2 and F5

`research_analysis/ranking_framework_v2/src/fault_pipeline_adapter.py`. Mechanism:

1. Reuses `replay_driver.py`'s `replay_full_trace()` completely unmodified — it already captures
   each event's full `actual_body` in its returned log; the existing generic pipeline just never
   reads that field.
2. Scans the candidate trace for the two-POST structural precondition each fault's own docstring
   describes (same book, different users for F5; same user, different books **both already
   on loan to someone else** for F2 — the second clause was a correctness bug caught and fixed
   mid-task, see `IMPLEMENTATION_CHANGELOG.md`).
3. If and only if found, replays the full trace once per arm (fresh SUT subprocess each, same
   pattern as the existing pipeline) and compares the relevant body field between arms.
4. Classifies NOT_APPLICABLE (no precondition pair), REPLAY_INCOMPLETE (an arm's replay failed
   outright), DETECTED, or NOT_DETECTED — never conflating the first two with a real negative.

## Applicability, measured directly against real trace data (not assumed)

Across 230 traces pooled from every existing candidate file in this research line
(`ranking_pilot_3fault/pools/**`, `ranking_pilot/pools/*`, the sprint's own fresh pool):

- **F5**: applicable in 175/230 traces (76%) — common; its precondition is exactly "two
  different users hold the same book," nothing more.
- **F2**: applicable in 49/230 traces (21%) once the full precondition (both books already
  loaned by someone else) is correctly enforced — real, but notably rarer, and specifically
  **0/10** in the sprint's own `fresh_pool.json` (plausible sampling variance at a ~21% base
  rate: P(zero hits in 10 draws) ≈ 9.5%, not anomalous).

## Live validation (small sample, per the brief's "validate before scaling" rule)

- **F5, fresh_pool.json trace 0**: DETECTED. Faulty arm's second hold response body returned
  the first holder's real id (908878); healthy arm correctly returned the second holder's id.
  Exactly matches `check_F5`'s documented bug. 12.5s, 0 infra errors.
- **F2, `ranking_pilot_3fault/pools/track1_natural/size3_pool1.json` trace 4** (satisfies the
  full, corrected precondition): NOT_DETECTED. Faulty arm's second hold body correctly returned
  the second book's real id — a genuine negative, not a mechanism failure (the F5 positive and
  this F2 negative use the identical comparison logic, so the mechanism is shown to discriminate
  correctly, not to always report one verdict).

**Open question, correctly left as HYPOTHESIS**: why F2's documented bug didn't manifest on a
trace that satisfies its structural precondition. One plausible, untested explanation: the
hand-scripted trigger in `check_F2` is 4 calls total with nothing else happening; a natural
75–80-event trace has many additional interleaved operations between the two loans and the two
holds that `check_F2`'s own minimal scenario never exercises, and one of them may reset or
mask whatever internal state the bug depends on. Resolving this needs either reading
`doctoral_sut_copies/library_sut_netbox_gitea.py`'s F2 fault-injection code directly, or running
more positive/negative examples — both deferred.

## Explicitly deferred (not silently skipped)

F3, F4, B2, B4, B5, B6, C1, C3 — all STATE or BODY+STATE. A generic adapter for these needs: (a)
recognizing which later event in the trace is the "follow-up read" the fault's docstring
describes (a GET with specific filter parameters, not just any GET), (b) capturing *that* read's
full response content (already technically available the same way — `replay_driver.py`'s log has
it for every event, not just POSTs), and (c) a per-fault comparison of that content against what
the precondition write established. None of this touches `fault_oracles.py`, `sut_launcher.py`,
or `replay_driver.py` — it is more of the same pattern this pass already used for F2/F5 — but it
is a materially larger per-fault design-and-validate effort than this pass's time budget
supported, and attempting all 6 under time pressure risked shipping untested, silently-wrong
detectors rather than a smaller number of validated ones. Recommended as the next concrete
increment in `UPDATED_EXPERIMENT_PROTOCOL.md`.
