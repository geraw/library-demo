# Strict Guided ESS — reference and adaptation guide

This is the companion documentation to [StrictGuidedRun.java](StrictGuidedRun.java).
The Java file is deliberately left byte-for-byte unchanged: historical
campaigns v010-v013 pin its normalized SHA-256 and patch exact text anchors.
Even a comment edit would invalidate those checks. The guide explains the
existing implementation and the additional requirements for a new API.

## Purpose

Validate that a behavioral model can produce independently specified legal
sequences and correctly suppress forbidden success-intended sequences.
Guided ESS selects from the real model's selectable events; it neither
generates arbitrary REST calls nor overrides b-thread blocks. It is a
validation harness, not G2 ranking, random sampling, or a proof of all
possible traces. A legal sequence missing from a random sample is not
necessarily unreachable; a strict guided failure identifies an unavailable
step along the prescribed prefix within the chosen configuration.

## Code map

| Component in the frozen runner | Generic principle | Adaptation for a new API |
|---|---|---|
| Step, Scenario, expectBlocked | An ordered list of required action intents and identity constraints, with an expected final reachability outcome | Derive cases and expected blocked step from the frozen approved OpenAPI, not from sampled traces or withheld faults. |
| bind, require, bindDistinctFrom, matchesIdentity, applyBinds | Reuse symbolic identities across dependent operations and distinguish independent resources | Map actual semantic fields; the historical numeric Double bindings and missing-value behavior are not sufficient for all string/composite ids. Reject unresolved required bindings. |
| chooserNameMatches, chooserName, extractParameters, expectsRejection | Recognize an offered operation and its intended outcome and identity | Adapt to the actual current event schema; do not copy Library routes, legacy naming or numeric sentinel. See V013Match for its single-event adapter. |
| isTwoPhaseChooser, isRawRestSend, awaitingConfirmation | Count a multi-stage action only when its concrete action is selected | The base runner was written for an older event shape. Single-event or different multi-stage systems need an appropriate matcher and confirmation rule. |
| runScenario, selectableEvents, select | Instantiate the actual model, get the selectable set from the underlying SimpleEventSelectionStrategy, intersect with the next required action, choose one matching event or stop | Keep model constraints intact; do not synthesize an absent event, force a blocked action, or choose unrelated fallback actions. |
| eventSelected, RunResult | Advance the step and capture the prefix reached, first missing action and full-sequence indicator | Keep event reachability separate from actuation and oracle correctness; report runtime errors/timeouts independently. |

## Reading the core selector

For each step, the historical code obtains the real selectable set from
the base ESS. It looks for events satisfying action matching and identity
constraints. When no matching event exists, selection returns empty and the
run stops. When several match, the historical selector chooses randomly
among them. The historical catalog is fixed, but this does not guarantee
deterministic executions; a failed binding choice may not disprove another
instantiation. For a new API record the selected identities, seed if
available and test bounds; distinguish exact prescribed sequences from
claims of global unreachability.

The base runner also actuates selected events. The v013 patch applies runtime
value resolution, actuation-summary checking and cleanup from v011 and
uses V013Match to name the modern single-event REST actions. Read
[patch_runtime_v013.py](../campaign-v013/patch_runtime_v013.py) for these
anchored edits. Its historic source hash and scenario definitions are not
templates to rewrite.

## Build the target validation catalog

1. Read the frozen active OpenAPI and Skill 1 operation mapping. Enumerate
   several hundred distinct cases if the contract and budget justify this.
   Include alternative legal operation orders, independence/interleavings,
   shared resources, lifecycle reuse, meaningful boundary cases and independent
   reads. Include documented rejection actions and recovery after rejection.
2. Identify each action's precondition, intended outcome, identity binding,
   and evidence. A reachable rejection action (e.g. a permitted negative test)
   is a different concept from a blocked success-intended action.
   Do not infer unspecified rules or copy Library's catalog or bug labels.
3. Freeze the catalog and expected outcomes before trying the model. Adapt
   the event matcher to the actual event format and run a fresh instance for
   each case, with verified clean isolation if live actuation is authorized.
4. Require the exact full legal prefix before an expected block. A block
   at an earlier step fails that case. Report timeout or matcher/runtime
   errors as inconclusive rather than as evidence of blocking.
5. Diagnose a legal STUCK case in the relevant model layer (queries, effects,
   b-thread guards, identity matching, configured bounds or harness). Correct
   only using active contract evidence, preserve the failed case, rerun the
   frozen catalog, and independently check normal sampling diversity.

## Historical versus required reporting

The frozen runner's expected-blocked result and v013's native_pass compare
only the full-sequence reached flag (v013 also checks errors). They do not
themselves require the entire legal prefix to have executed before the block.
The v013 result exposes reachedSteps and failedAction, so an adapted
validator must enforce the exact blocked step separately. Likewise,
reaching a modeled request does not by itself prove an actual HTTP response
or oracle passed. A list-read selection may match only the action kind and
not the precise filter unless the matcher constrains it.

The suggested target gate is REACHED for legal cases; BLOCKED_AS_EXPECTED
only at the specified forbidden step; STUCK or UNEXPECTEDLY_REACHED for
mismatches; INCONCLUSIVE for runtime/fixture/isolation/budget failures.
These stronger criteria are adaptation guidance, not a claim that the
historical implementation already implements them.

Keep the guided harness and results separate from random trace generation and
coverage-guided ranking. Do not access hidden evaluation variants or tune
the generator based on fault outcomes. Passing a finite suite is evidence
within its tested scope, not proof that every legal behavior is reachable.

See also the inline adaptation notes in
[V013Scenarios.java](../campaign-v013/V013Scenarios.java),
[V013Match.java](../campaign-v013/V013Match.java) and
[V013GuidedSuiteHarness.java](../campaign-v013/V013GuidedSuiteHarness.java).
