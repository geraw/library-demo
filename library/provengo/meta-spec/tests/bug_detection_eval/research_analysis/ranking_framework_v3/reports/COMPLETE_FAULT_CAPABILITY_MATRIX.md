# Complete Fault Capability Matrix

Resolves the brief's own flagged discrepancy: Phase 2's "remaining faults" list (F3, F4, B2, B4,
B5, B6, C1, C3 — 8 identifiers) does not match `fault_oracles.py`'s actual `ORACLES` dict once
B1/F1/F6/F2/F5 are subtracted. Read directly from source: `ORACLES` has 14 keys
(`B1,F1,F6,F2,F3,F4,F5,B6,C1,C3,B2,B3,B4,B5`); C2 is explicitly not given an oracle at all
(confirmed unreachable under the single-event-actions model, per `fault_oracles.py`'s own
comment). **B3 was missing from Phase 2's list of 9 remaining faults.**

| Fault | Generic pipeline | Own scripted scenario activates? | Natural-trace applicability (this session's scans) | Natural-trace result | Status (CONFIRMED/PRELIMINARY) |
|---|---|---|---|---|---|
| B1 | Wired (status-code, pre-existing) | — | high (original pilot) | DETECTED (prior sessions) | CONFIRMED |
| F1 | Wired (status-code, pre-existing) | — | high | DETECTED (prior sessions) | CONFIRMED |
| F6 | Wired (status-code, pre-existing) | — | moderate | DETECTED (prior sessions) | CONFIRMED |
| F5 | Wired (BODY, Phase 2) | — | 166–175/230 | **DETECTED** (Phase 2) | CONFIRMED |
| F2 | Wired (BODY, Phase 2) | **Yes** (this phase, positive control) | 49/230 (full precondition) | NOT_DETECTED — genuine negative, double-confirmed this phase | CONFIRMED |
| C3 | Wired (BODY+STATE, this phase) | not separately run (natural trace already detected) | 188/210 (~90%) | **DETECTED** (this phase) | CONFIRMED |
| F3 | Wired (STATE, this phase) | **Yes** (this phase) | 12/210 | NOT_DETECTED — genuine negative | CONFIRMED |
| F4 | Wired (STATE, this phase) | **Yes** (this phase) | 38/210 | NOT_DETECTED — genuine negative | CONFIRMED |
| C1 | Wired (STATE, this phase) | **Yes** (this phase) | **0/220** — precondition shape never once occurred naturally | NOT_EVALUATED (no applicable trace found) | CONFIRMED (coverage gap, not an oracle problem) |
| B2 | Wired (STATE, this phase, beyond brief's own list) | **No**, 3/3 repeated runs | 23/210 base-shape applicable | NOT_DETECTED | **Ambiguous — see note below** |
| B3 | Not wired (precondition needs a dedicated scripted sequence) | **No**, 3/3 repeated runs | not checked (no generic finder built) | NOT_EVALUATED | PRELIMINARY (fault may not currently be triggerable at all) |
| B4 | Not wired (9-step precondition dance, needs a dedicated scripted sequence) | **Yes** | not checked | NOT_EVALUATED | CONFIRMED reachable, engineering gap only |
| B5 | Not wired (precondition needs 3 users / 3 books in precise order) | **Yes** | not checked | NOT_EVALUATED | CONFIRMED reachable, engineering gap only |
| B6 | Not wired (precondition needs 2 holders / 2 borrowers / 2 books in precise order) | **Yes** | not checked | NOT_EVALUATED | CONFIRMED reachable, engineering gap only |
| C2 | No oracle exists at all | n/a | n/a | NOT_APPLICABLE (structurally unreachable) | CONFIRMED (pre-existing finding, unchanged) |

## The B2 note

B2's generic adapter was built and real-replayed cleanly (no infra errors, 23/210 natural traces
structurally match its base precondition shape) — but B2's **own** hand-written scripted
scenario, run 3 times directly against the real `B2`-faulty SUT with no adapter involved at all,
also returned `detected=False` every time. This is the same pattern `fault_oracles.py`'s own code
comment already flags for B2 and B3 ("not-yet-reachability-verified"). The honest reading: B2's
NOT_DETECTED on a natural trace most likely reflects that **the fault itself does not currently
activate under this SUT version**, not that the adapter or the natural trace missed it. This is a
materially different, more cautious conclusion than Phase 2's original framing of B2/B3 as merely
"reachable but not yet validated" — reachability of the *precondition shape* is confirmed; whether
the *fault itself* is currently triggerable at all is now in doubt for both.

## What changed from Phase 2's framing

Phase 2 treated "B2/B3/B4/B5/B6/C1/C3 unimplemented" as one undifferentiated bucket of deferred
work. This phase's positive-control pass shows the bucket splits into three genuinely different
situations:
1. **Pure engineering-effort gap** (B4, B5, B6): the fault activates reliably on its own
   documented scripted trigger; only the generic-pipeline precondition-matching logic is missing.
2. **Natural-sampling coverage gap** (C1): the oracle works fine; the specific read-after-read
   shape it needs essentially never occurs in CTD-generated traces (0/220) — a property of how
   traces are generated, not of the oracle or the adapter.
3. **Possibly not currently reachable at all** (B2, B3): the fault does not activate even under
   its own minimal, hand-crafted trigger, repeated 3 times each.

Conflating these three into "not yet implemented" (as both this session's own Phase 2 and the
third audit effectively did) overstates how much is a pure engineering backlog.
