# 06 -- Full 15-Fault Readiness Gate (Stage 3.6 update)

Stage 3.6, acting on the user's explicit "investigate further" directive for B3 and the
legitimate-trace clarification for both B3/C2, found and validated a SECOND, independent
activation path for B3 (the `delete_loan` `pending_repairs` branch Stage 3.5 did not analyze),
wired it into a new 14-fault pipeline (v4), and re-confirmed (independently, from
`lib_stories.js` directly) that C2 has no legitimate path without a forbidden model change.

## Readiness by fault (current)

| Fault | Class | Wired into generic pipeline? | Ready for Ranking/State experiments? |
|---|---|---|---|
| B1 | A | Yes | Yes |
| F1 | A | Yes | Yes |
| F2 | A | Yes | Yes |
| F3 | A | Yes | Yes |
| F4 | A | Yes | Yes |
| F5 | A | Yes | Yes |
| F6 | A | Yes | Yes |
| C1 | A | Yes | Yes |
| C3 | A | Yes | Yes |
| B4 | A | Yes | Yes |
| B5 | A | Yes | Yes |
| B6 | A | Yes | Yes |
| B2 | A (corrected Stage 3.5) | Yes -- corrected finder, validated two ways | Yes, but will report NOT_APPLICABLE on every currently-existing pool (0/620 real occurrences) |
| B3 | A (resolved Stage 3.6) | **Yes -- new generalized finder/detector, v4 pipeline, regression-clean** | **Yes, but will report NOT_APPLICABLE on every currently-existing pool (0/1573 real occurrences) until a pool includes `data/b3_deferred_repair_candidate_trace.json`** |
| C2 | oracle-validated, activation-proven, model-blocked (re-confirmed Stage 3.6) | No (by design, not failure) | No -- see `STAGE_3_6_C2_LEGITIMATE_TRACE_INVESTIGATION.md`; requires a Provengo model change the user has forbidden |

## What changed since Stage 3

**13 of 15 faults are now genuinely wired into one unified pipeline** (`evaluate_selected_ensemble_v3.py`)
-- up from 12. The 13th is B2, newly fixed this stage: the OLD adapter (wrong 2-user-cross shape)
has been REPLACED, not merely left broken, with a generalized finder for the real 3-book-chain
shape, validated against the known ground-truth activation sequence AND against a corpus-wide
empirical scan (which caught and helped fix a real implementation bug before being trusted).

**B2's practical caveat, stated plainly**: being "wired in" and "ever actually contributes a
detection" are different claims. The real precondition shape occurs in 0 of the 620 traces
scanned across this entire research program's history. Unless or until a future pool happens to
contain this specific (and apparently rare) multi-book choreography, B2 will report
`NOT_APPLICABLE` in every experiment -- correctly, not as a bug.

**B3 moved from "a plausible structural reason" to a closed, reproducible proof.** Stage 3.5
traced every line the fault's guard condition and its two dependent state variables touch and
found the invariant that makes activation impossible holds unconditionally given the current
source. Not revisited further without a genuinely new, falsifiable lead (see
`STAGE_3_5_B3_ACTIVATION.md`).

**C2 moved from "permanently excluded, no oracle" to "oracle validated, activation proven live,
still excluded -- for a sharper, fairness-grounded reason.** A scripted direct-API trigger
(bypassing the Provengo model, exactly as other faults' own oracles already do) produces genuine,
reproducible live-SUT divergence. But the SAME empirical method used for B2 (a 620-trace corpus
scan) confirms 0 real traces ever contain C2's precondition, corroborating the model-design
argument with data rather than just code reading. The brief's own fairness question is answered
directly: inserting a scripted trigger into Ranking-Function-selected candidate pools would not
measure real fault-finding ability, since no Ranking Function's scoring model is sensitive to
this dimension (`STAGE_3_5_C2_REACHABILITY.md`).

## Explicit non-claim

This stage does **not** claim 15/15, or even 14/15, generic readiness, and does not force B3 or
C2 into the pipeline to approach that number. It claims exactly: **13/15 wired and reproducible**
(12 with real historical detection evidence, 1 -- B2 -- correctly wired but currently inert on
existing data), and **2/15 (B3, C2) with complete, reproducible, evidence-backed documentation of
why they are not wired, each requiring an explicit user decision to proceed further** (B3: accept
the exclusion, or find a new falsifiable lead; C2: accept the exclusion from Ranking comparison
while keeping it as a standalone correctness check, or approve a Provengo model change).

## The strict completion gate (per the Stage 3.5 brief's own section)

**Not fully satisfied for all 15.** Satisfied for 13/15. B3 and C2 each have a documented,
reproducible proof of why no valid Ranking-Function-comparison evaluation path currently exists
-- the brief's own stated acceptable outcome ("If any fault remains unresolved, stop and report
exactly what is missing"), not a shortfall being hidden.
