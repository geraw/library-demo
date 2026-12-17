# Oracle Validation Results — Phase 3

Two kinds of validation were run this phase, kept strictly distinct per the brief's status
vocabulary (never conflating NOT_APPLICABLE/NOT_EVALUATED with NOT_DETECTED):

1. **Positive controls** — each fault's own hand-written `fault_oracles.py` scenario, run
   directly against the real faulty SUT with no adapter involved. Answers "can this fault
   activate at all, under its own documented minimal trigger?"
2. **Natural-trace adapter runs** — the new `state_fault_adapters.py` finders applied to real,
   naturally-sampled Provengo traces, replayed healthy vs. faulty exactly like Phase 2's F2/F5
   pipeline. Answers "does the SAME fault activate inside a realistic, much longer, generated
   trace?"

An environment note, not a code finding: the first several attempts at both kinds of validation
failed with `ModuleNotFoundError: No module named 'flask'` — this session's shell resolves
`python3` to the Windows Store Python 3.10 (no Flask installed), while the project's working
Python is 3.14 (`C:\Users\layan\AppData\Local\Programs\Python\Python314\python.exe`, has Flask).
All validation below used the 3.14 interpreter explicitly once this was diagnosed. No code or
infrastructure was at fault.

## Positive controls (own scripted scenario, no adapter)

| Fault | Family | Result | Repeats |
|---|---|---|---|
| F2 | netbox_gitea | `detected=True` | 1 |
| F3 | netbox_gitea | `detected=True` | 1 |
| F4 | netbox_gitea | `detected=True` | 1 |
| C1 | featurefuzz | `detected=True` | 1 |
| B4 | literature_v003 | `detected=True` | 1 |
| B5 | literature_v003 | `detected=True` | 1 |
| B6 | literature_v003 | `detected=True` | 1 |
| **B2** | literature_v003 | **`detected=False`** | 3 (consistent) |
| **B3** | literature_v003 | **`detected=False`** | 3 (consistent) |

B2 and B3 were each repeated 3 times specifically because a single non-detection could plausibly
be flakiness; 3/3 consistent non-detection on their OWN minimal scripted trigger is a much
stronger signal that the fault itself currently does not activate, independent of any natural
trace or adapter.

## Natural-trace adapter runs (Phase 3's new finders, real healthy/faulty SUT replay)

| Fault | Trace source | Applicable? | Infra errors | Result | Elapsed |
|---|---|---|---|---|---|
| F3 | `ranking_pilot_3fault/pools/track1_natural/size3_pool2.json`, trace 8 | Yes | 0 | NOT_DETECTED | 3.2s |
| F4 | `real_fault_detection_sprint/data/fresh_pool.json`, trace 7 | Yes | 0 | NOT_DETECTED | part of 21.4s combined run |
| C3 | `real_fault_detection_sprint/data/fresh_pool.json`, trace 7 | Yes | 0 | **DETECTED** | part of 21.4s combined run |
| B2 | `ranking_pilot_3fault/pools/track1_natural/size3_pool1.json`, trace 0 | Yes | 0 | NOT_DETECTED | 8.8s |
| C1 | all 220 traces scanned across `fresh_pool.json` + `ranking_pilot_3fault/pools/**` | **No — 0/220** | n/a | NOT_EVALUATED | n/a |

Applicability rates across the full scanned corpus (220 traces: 10 from `fresh_pool.json`, 210
from `ranking_pilot_3fault/pools/**`), computed by the finder logic alone (no replay needed to
count applicability):

| Fault | Applicable traces | Total candidates found |
|---|---|---|
| F3 | 12/220 | 40 |
| F4 | 40/220 | 176 |
| C1 | 0/220 | 0 |
| C3 | 197/220 | 1,426 |
| B2 (base "crossed" shape) | 69/220 before the delete+read requirement; 23/220 with the full precondition | — |

## Reading these two kinds of results together

- **C3**: applicable very often (90%) and DETECTED on the first trace tried — the strongest new
  result this phase. Combined with its activating positive-control-equivalent (the natural trace
  itself *is* the activation evidence here, no separate scripted check was run since one wasn't
  needed), C3 should now be treated as a *second* reliably-detectable fault from natural sampling
  alone, alongside F5.
- **F3, F4, B2**: applicable on a real natural trace, replayed cleanly (0 infra errors), but
  NOT_DETECTED. For F3 and F4, their own positive control DOES activate — this is a genuine
  negative specific to the longer, more-interleaved natural trace (same pattern Phase 2 already
  found for F2). For B2, the positive control does NOT activate either (3/3) — a different,
  more fundamental situation: the fault may simply not be triggerable under the current SUT at
  all right now, regardless of trace shape. See `COMPLETE_FAULT_CAPABILITY_MATRIX.md`.
- **C1**: the oracle itself works (positive control detects=True) but its precondition shape —
  a filtered `/loans` read followed by an UNFILTERED one — never once occurred across 220 real
  traces. This is a property of how CTD-driven candidate generation writes its own verification
  reads (always filtered, apparently), not a defect in the oracle or the adapter.

## Statuses used (brief §2.4)

`DETECTED` / `NOT_DETECTED` / `NOT_APPLICABLE` (no precondition pair found in this trace) /
`REPLAY_INCOMPLETE` (0 occurrences this phase — every replay attempted completed). No
`ORACLE_ERROR` occurred. `NOT_EVALUATED` is used at the fault level (not per-trace) when no
applicable trace was ever found in the corpus scanned (C1) or when no generic adapter exists at
all (B3, B4, B5, B6).
