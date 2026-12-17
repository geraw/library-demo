# Opportunity Evidence Summary (Job B)

Full machine-readable detail: `opportunity_evidence.json` in this same directory. Full naming
resolution for the Stage 4 brief's ranking/configuration names: `ranking_name_resolution.md`.

Read-only recovery pass over existing reports only — no replay run, no file outside
`research/stage4_diagnosis/` touched.

## Headline, in one paragraph

Of the 14 evaluable faults, **9 (B1, F1, F2, F3\*, F4, F5, F6, C3, and structurally C1) have a
real, model-reachable, oracle-validated natural opportunity** with historical DETECTED evidence
somewhere in this program's history (F3 carries one documented caveat, below; C1 carries a much
bigger one). **B2 and B3 have correct, control-validated detectors but a confirmed-zero natural
occurrence rate** (0/620 and 0/1573 traces respectively) — their blocker is squarely a
**generation/population** problem, not an oracle or pipeline problem. **B4, B5, B6** have
control-validated detectors too, but their natural-corpus occurrence rate was **never scanned at
corpus scale** (only 2 ensembles checked, both NOT_APPLICABLE) — unlike B2/B3, this is an
**unknown**, not a confirmed zero. **C2** is permanently, structurally excluded (confirmed by a
live Provengo-model probe reaching natural program termination).

## B1–B6 in detail

- **B1**: clean. PROVEN_REACHED 16/16, status-code-only oracle, no precondition-shape finder, no
  documented gap of any kind.
- **B2**: fault genuinely activates (hand-built 17-step 3-book handoff-cycle script, real
  divergence on live SUT) — but the ORIGINAL generic finder matched the wrong (2-user-cross) shape,
  which structurally can never trigger the mutation (an `add_loan` guard forbids the same user
  closing their own cycle). The corrected finder (`b2_generalized_adapter.py`) is unit-tested and
  corpus-scan-validated correct, but found **zero** of the real shape in **620** existing traces.
  Classification: generation limitation (the shape is too rare/specific for undirected sampling),
  not an oracle or selection problem — selection cannot pick traces that don't exist in the pool.
- **B3**: two textually separate `mode=='B3'` mechanisms exist in `mutants.py`. The first
  (originally assumed) is empirically **dead** — `rebuild_positions()` self-heals every time, so
  "stale pos" can never occur through that path. The second (found later, Stage 3.6) is real:
  confirmed on a live healthy/faulty SUT pair with a hand-built 23-event sequence, generalized into
  a unit-tested finder/detector, wired into v4 with 0/13 regression mismatches. Corpus-wide: **zero
  of 1,573** traces contain the shape. Same classification as B2: generation limitation. See the
  dedicated B3-discrepancy item below for what's still open.
- **B4/B5/B6**: all three are oracle-validated AND activated (real divergence, live SUT, with
  dedicated positive/negative/applicability controls — the most rigorously controlled validation of
  any fault group in this program) and wired into the generic pipeline. But their corpus-wide
  natural occurrence rate was **never scanned** the way B2/B3's was — the only evidence available is
  2 regression-check ensembles, both `NOT_APPLICABLE`. Report this as **unknown at scale**, not as a
  confirmed generation gap like B2/B3 — conflating "2/2 ensembles missed it" with "0/corpus" would
  overstate the evidence.

## F3 (user-flagged)

F3 is mostly clean (PROVEN_REACHED 9/9, historically detected), but is the **one fault in this
entire pass with a clearly documented complete-vs-partial-match split**: the production finder
(`find_f3_candidates`) matches on a superficial shape (book with ≥2 holds while a loan was active,
loan deleted, one hold deleted, later `GET /holds`). A separate, stricter diagnostic-layer guard
(`f3_trigger_deletions`, in `stage1_6_recovery/scripts/diagnostic_evaluator.py`) additionally
checks that the deletion genuinely precedes the read at the right index — when the finder matches
but the guard doesn't confirm, the result is `NOT_EVALUATED`, not `NOT_DETECTED` and not a clean
absence of opportunity. **Preserve this distinction** — folding an F3 finder-hit/guard-miss into
either DETECTED-adjacent or NOT_DETECTED-adjacent bucket would misrepresent what's actually known.

## C1 (user-flagged) — the most interesting single finding in Job B

C1's precondition (two independent concurrent loans; an unfiltered `GET /loans` must return ≥2)
is cheap and structurally common — `PROVEN_REACHED` 6/6, oracle validated by direct positive
control. And yet: **`C1_COUNTING_RECONCILIATION.md` documents that C1 was never once recorded
`DETECTED` in any of Phase 6's 110 real-replay result cells** (0/110) — a bookkeeping bug had even
hidden C1 from the "applicable faults" count for a while, but correcting the bug changed nothing
numerically, precisely because C1 never contributed a single detection anyway. **No report read in
this pass explains why** a structurally-common, oracle-validated precondition produces zero real
detections across 110 cells. This is flagged as a genuine open question — a strong candidate for a
**selection or observation** limitation (the right precondition may be common, but perhaps rarely
co-occurs with the right ensemble membership or the right follow-up read in the SAME small
ensemble), not guessed at further here.

## F1, F2, F4, F5, F6, C3 (briefly)

All PROVEN_REACHED, all oracle-validated, all historically detected at least once per
`05_FAULT_ACTIVATION_ANALYSIS.md`'s carried-forward claim (not independently re-verified cell-by-
cell in this pass). One caveat: **F4** carries a separate, already-diagnosed `UnmappedIdError`
trace-generation defect that produces spurious `REPLAY_ERROR` on some generated traces — this is
an **evaluation-reliability** issue, distinct from and not to be confused with its (otherwise
clean) activation opportunity.

## C2

Out of scope per instruction. Confirmed (not re-investigated beyond that confirmation) permanently
`NOT_APPLICABLE`: a live Provengo-model probe reached **natural program termination** (not a
budget cutoff) — `STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE`, the strongest reachability classification
used anywhere in this corpus.

## The B3 discrepancy, explicitly

See `opportunity_evidence.json`'s `"b3_discrepancy"` key for the full writeup. Short version: the
*first* hypothesized B3 mechanism is proven dead; a *second*, different mechanism is proven real
and is now correctly wired in; but (a) its validated candidate trace has never been spliced into
any real shared pool (format-reverse-engineering explicitly deferred to Stage 4), so B3 is
structurally unable to report anything but `NOT_APPLICABLE` on every pool that exists today, and
(b) unlike B2/B4/B5/B6, this second mechanism's trigger sequence was validated as legitimate
SUT-level REST usage but was **never independently re-confirmed as generatable by the real
Provengo model's own event-selection** — the existing `PROVEN_REACHED` evidence for B3 tested only
the now-dead first mechanism. This is a previously-undisclosed gap surfaced here, not resolved.
