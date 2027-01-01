---
name: openapi-to-provengo
description: Generate a contract-grounded stateful Provengo REST API testing model using only the active target OpenAPI contract for target behavior, with optional human-approved contract enrichment, and the Library model as an architectural reference for domain analysis, interfaces, the Context/DAL, behavioral stories, and model validation. Derive an explicit Coverage Objective Model with mandatory and optional obligations, resolve it through a bounded self-correcting Generate-Measure-Diagnose-Correct-Revalidate loop, and pass a mandatory multi-axis Quality Gate, including oracle sensitivity validation, before handoff. Use before coverage-guided-ranking when building a model for a new system. Do not select ensembles or implement ranking here.
---

# OpenAPI to Provengo

## Objective and scope

Given a target OpenAPI contract, build a runnable, stateful Provengo model
that explores valid interactions and specification-grounded rejection
conditions, and independently checks the system's responses. Use the Library
project as a worked example of separation of concerns, not as a domain to
copy.

This phase is quality-gated and self-correcting. Before writing executable
model code, derive an explicit Coverage Objective Model (COM) from the
active contract, classifying obligations by coverage dimension and by
mandatory/optional status (Section 1). Track each obligation through a
four-stage Coverage Ledger — declared, generated, executed, successfully
verified (Section 5) — and close any gap through a bounded
Generate-Measure-Diagnose-Correct-Revalidate loop (Section 5) within an
agreed budget, never by narrowing the COM or relabeling an unresolved
obligation. Handoff requires passing a mandatory, multi-axis Quality Gate
(semantic correctness, COM-relative behavioral coverage, scenario diversity
and complexity, reachability, and oracle observability and sensitivity,
Deliverables and handoff below); an unresolved mandatory obligation blocks
the gate regardless of how many obligations overall are covered.

This is phase 1. Freeze and validate its outputs before phase 2
(`coverage-guided-ranking`), which designs snapshot states, temporal
motifs, CTD, and ensemble ranking over the generated traces.

## Inputs and research boundaries

Read the original target OpenAPI document, its exact version, and its referenced
schemas and contract components. The active OpenAPI contract is the sole source
of target business semantics: use only rules explicitly stated in it or
necessarily entailed by its formal constraints. The active contract is either
the original or a separately approved enriched version (see below). Never
implement an unapproved assumption or behavior borrowed from the Library. An
incomplete contract limits the model; it is not permission to invent rules.

Read the following
Library reference files in the supplied reference bundle or repository.
The reviewed reference is `geraw/library-demo` at commit
`7f07502049c1f0ee439d0c41b1a1847e05b0d390` (after the model-documentation merge).
Use a supplied immutable equivalent if available; record its revision:

- `library/provengo/README.md`
- `library/provengo/Lib_Rule.MD`
- `library/sut/library_openapi_issta.json`
- `library/provengo/lib/utils.js`
- `library/provengo/spec/js/interfaces.library.js`
- `library/provengo/spec/js/dal.js`
- `library/provengo/spec/js/lib_stories.js`
- `library/provengo/config/provengo.yml`

Use the Library files to understand Provengo conventions and the division
between transport, context state, and behavior. Do not assume every Library
choice applies to the target. The reference has multiple API contract
versions; match the contract explicitly rather than copying status codes.
For example, an OpenAPI DELETE response may be 204 while a reference
interface expects 200. Resolve the authorized target version and evidence;
never silently treat implementation conventions as the target contract.

Derive the target model strictly from the frozen active OpenAPI contract. The Library
is a reference for modeling techniques only, not evidence of target behavior.
Do not read additional target business-rule documentation, target implementation,
mutants, seeded fault definitions, hidden evaluation oracles, prior target
experiment outputs, or fault-detection results. Interact with the clean target
only if authorized, within the prespecified validation budget, to verify
contract-derived requests and assertions, not to discover missing rules or
learn expected behavior. Do not promote observed behavior into a contract rule.
Stop if access to withheld information cannot be isolated.

## Execution setup

Work in a new target project directory, separate from the Library reference
and any evaluation/mutant directories. Before reading target material,
record the authorized input paths and the source revision for each reference.
Do not search the broader research tree for examples involving the target.
Do not use implementation code, an evaluator, a hidden test, or clean SUT
observations to supplement the target contract. General domain knowledge may
inform questions only in the explicitly authorized interactive mode; it is
never evidence for an implemented rule.

Use the reference model as an architectural example:

    Original target OpenAPI contract
        -> preliminary operation / entity mapping
        -> optional human-approved contract enrichment
        -> frozen active OpenAPI contract (sole source of target semantics)
        -> final operation / entity mapping
        -> interfaces.<system>.js
        -> dal.js
        -> lib_stories.js
        -> model validation and immutable handoff

This is a dependency order, not a one-pass recipe. Interfaces and DAL
co-define the semantic event contract. When validation exposes a modeling error,
return to the relevant layer and correct it using the same OpenAPI evidence.
If the active contract is ambiguous or incomplete, record the limitation and
omit or defer that behavior; do not resolve it by guessing. In interactive mode,
clarify gaps through the approval process below before freezing the contract.

Inspect the actual reference configuration before copying helpers. Do not
copy network endpoints, credentials, scenario-metadata function overrides,
entity counts, or coverage requirements unless they are needed and justified
in the target project.

## 1. Domain analysis and optional contract enrichment

### Select the contract mode

Before generating executable model code, establish which mode is authorized:

- **OpenAPI Only (default):** Use the supplied OpenAPI as-is, even if incomplete.
  Record gaps and model only supported behavior. Do not infer missing rules.
- **Interactive Contract Enrichment (opt-in):** After the preliminary domain
  analysis, discuss potentially missing business rules with the contract owner
  or authorized researcher. Ask for explicit approval of exact additions before
  writing an enriched OpenAPI. If no mode is specified, continue in OpenAPI
  Only mode unless the user authorizes enrichment.

Both modes prohibit access to target implementation, mutants, seeded faults,
hidden tests, and evaluation results. Apply the same restriction to the human
conversation: ask about intended contract semantics, never about hidden faults
or how to expose them. If withheld fault information is disclosed, stop and
report a research-boundary violation rather than using it.

### Analyze the contract

Resolve OpenAPI references, request and response schemas, path/query/header
parameters, body media types, required fields, constraints, and documented
status codes. Identify:

- Resources/entities, their stable logical identities and actual SUT ids.
- Creation, retrieval, modification, deletion and other business transitions.
- Dependencies between operations and resources (e.g., one operation needs
  an identifier returned by another).
- Lifecycle and relationship semantics, including cardinality, ownership,
  status changes, and deletion consequences when supported by the contract.
- Positive cases, documented rejections, and observable postconditions.
- Contract-defined initial state and reset semantics, if any. Keep execution
  settings supplied by the experiment separate from business semantics.

Construct an operation-to-model mapping. Use the following schema for each
operation (one row per distinct modeled action/outcome, not just endpoint):

| Operation | Inputs and identity | Preconditions | Expected outcome | Context effect | Independent check | Evidence |
|---|---|---|---|---|---|---|
| Method + path | Schema and parameter classes | Rule or unknown | Status/body or uncertainty | Expected transition or none | Observable postcondition or limitation | Contract location |

For each operation, map its supported positive and negative test cases
separately, including the conditions selecting each expected response. Record
missing or ambiguous cases instead of inventing them. For every implemented
business predicate, transition, expected outcome and verification, record the exact OpenAPI evidence (path, operation, schema,
constraint or description). Identify unsupported operations and explain why.

Classify each item as CONTRACT-SUPPORTED (the contract explicitly establishes
it), CONTRACT-EXCLUDED (the contract explicitly states it is not supported or
not applicable), or UNKNOWN-UNDOCUMENTED (the contract is silent). Contract
silence is evidence of an incomplete contract, never evidence that the
behavior does not exist; never fold UNKNOWN-UNDOCUMENTED into
CONTRACT-EXCLUDED. In OpenAPI Only mode, stop at this distinction and model
only CONTRACT-SUPPORTED items, recording the rest as gaps. In interactive
mode, an UNKNOWN-UNDOCUMENTED item may lead to a clarification question or,
where separately authorized, a bounded healthy-SUT exploration probe (see
Interactive contract review below), but it remains unsupported until
approved and documented in the active contract. An integer field named `customerId` is not proof
of a foreign-key rule or cardinality constraint. A listed 400 response alone
does not specify its triggering business condition. A DELETE endpoint alone
does not establish cascading deletion or a subsequent 404. If multiple
outcomes are documented but their conditions are unspecified, do not choose
one based on a guessed rule. Check only what the contract actually guarantees;
if no defensible expected transition or assertion can be defined, omit or defer
that part and record the gap. The goal is a faithful model of the available
contract, not a complete model of undocumented system behavior.

### Coverage Objective Model

Before writing Interfaces, DAL, or Stories, assemble the above analysis into
an explicit **Coverage Objective Model (COM)**: the complete set of
obligations this model will be measured against, fixed before generation
begins. Derive COM obligations from the active contract across six
dimensions, reusing the analysis already performed rather than duplicating
it:

1. **Operation coverage** — one obligation per row of the operation-to-model
   mapping table above.
2. **Entity lifecycle and relationship coverage** — one obligation per
   documented state, transition, and relationship identified above
   (cardinality, ownership, status change, deletion consequence).
3. **Business-rule precondition/postcondition coverage** — one obligation
   per documented precondition and one per documented postcondition, each
   exercised both satisfied and violated where the contract defines the
   violated case.
4. **Cross-resource dependency coverage** — one obligation per documented
   dependency between operations or resources identified above.
5. **Negative-scenario and recovery-path coverage** — one obligation per
   documented rejection (as already tracked), plus, where the contract
   supports a subsequent corrective or repeat action, a paired recovery-path
   obligation; a rejection obligation without a contract-supported recovery
   path stays rejection-only, not a gap.
6. **Multi-step temporal behavior coverage** — one obligation per documented
   sequence whose correctness depends on accumulated state or ordering
   across more than an immediately adjacent pair of steps.

A dimension with no qualifying contract content yields an empty obligation
set for this system; record that fact, do not pad it to appear non-empty.

Classify every obligation **MANDATORY** or **OPTIONAL** before generation
starts. An obligation grounded in a documented precondition, postcondition,
required field, or declared lifecycle/relationship transition defaults
MANDATORY: failing to exercise it means the model does not reflect
contract-mandated behavior. An obligation in a dimension the contract does
not mark as required (for example, an undeclared multi-step motif) defaults
OPTIONAL unless the contract states otherwise. Record the rationale whenever
an obligation is classified against its dimension's default.

Together with the complexity and diversity objectives declared under Guided
ESS (below), the COM is locked for this generation run once assembled: do
not narrow its scope, reclassify a mandatory obligation as optional, or
delete an obligation to make later coverage figures look better. Any change
to a locked COM is a logged, justified amendment, not a silent edit.
Mandatory/optional classification governs only the behavioral-coverage axis
of the Quality Gate (Section 5); it never lowers the semantic-correctness
requirement, which applies uniformly to every exported trace regardless of
which obligation, mandatory or optional, it targets.

Choose small configurable entity populations and finite input domains within
the contract's constraints. These are test-generation settings, not claims
about the system's business limits. Do not copy the Library's entity counts
or assume every API is CRUD. Record the scope and input-domain choices.

### Interactive contract review (only when authorized)

Before writing Interfaces, DAL, or Stories:

1. Identify gaps using the supplied contract's entities, operation dependencies,
   lifecycle descriptions and relationships. Propose focused clarification
   questions, not inferred requirements. Separate existing evidence from the
   suggested rule and explain why clarification matters for testing. Where a
   gap is UNKNOWN-UNDOCUMENTED and healthy-SUT exploration has been
   separately authorized for this purpose, a bounded, contract-derived probe
   against the clean target may also surface a candidate rule; treat an
   exploration-sourced candidate exactly as a clarification question's
   candidate — it is a proposal, never an adopted rule, until approved below.
   This authorization is distinct from, and does not expand, the
   validation-only clean-SUT access governed under Execution setup and
   Model validation.
2. Present each proposed rule to the user, with its affected operations, exact
   precondition, intended state effect, and observable response or postcondition
   where applicable. Ask whether to approve, reject, amend, or defer it. For
   an exploration-sourced candidate, present also its discovery provenance
   (the exact probe, the clean SUT state it was run against, and when) and an
   explicit uncertainty marker (e.g. observed once vs. confirmed by
   repetition); do not present it with the evidentiary weight of an
   explicitly documented contract rule. Do
   not invent a status code, cardinality, cascade, or rollback guarantee.
   For example (illustrative only): "The contract defines creation and deletion
   of a parent and a related child, but does not say what happens when deleting
   a parent with active children. Should deletion be allowed or rejected?
   If rejected, which response and state effects should the contract specify?"
3. Wait for explicit approval of the precise rule. A partial or ambiguous
   response requires clarification; silence, rejection, or deferral is not
   approval. Do not treat a proposal as a business rule or executable oracle.
   If a proposed addition contradicts the original contract, flag the conflict
   and request an explicitly corrected source contract; do not silently
   override an existing constraint.
4. Preserve the supplied original document byte-for-byte (e.g.
   `openapi-original.json`). Create a separate `openapi-enriched.json` from it
   (use YAML equivalents if the supplied format is YAML). Preserve referenced
   components and reference resolution. Add only explicitly approved rules to
   relevant operation descriptions, schemas, or response descriptions, as
   appropriate. For cross-operation or temporal business rules, use explicit
   descriptions or a documented `x-business-rules` extension when needed.
   Do not imply that an extension alone automatically enforces the rule.
5. Write `contract-enrichment.md` recording each question, original evidence
   or gap, the user's response and approval status, exact approved text, and
   affected OpenAPI locations (e.g. JSON Pointers). For an exploration-sourced
   entry, also record its provenance and uncertainty marker alongside the
   approval status; an approved exploration-sourced rule is written into the
   enriched contract exactly like any other approved rule, and its
   uncertainty marker is retained in the record even after approval, since
   approval authorizes using it as a model rule, not a claim of contractual
   certainty. Record the original and enriched document versions/hashes, and
   retain unresolved gaps.
6. Validate the enriched OpenAPI structure and reference resolution. Review
   its diff against the original to ensure every semantic addition has an
   explicit approval and no unrelated change was introduced. Freeze the
   resulting active contract, then revise the operation mapping with evidence
   pointing to it. If no rules were approved, use the original contract.

Continue using only the frozen active contract for all executable predicates,
effects, requests, expected outcomes and verification. Unapproved proposals
must not affect the model or later ranking. If approval is unavailable, omit
unsupported behavior; if the gap blocks meaningful model validation, report
the limitation and mark the handoff provisional as appropriate. Do not claim
that enrichment establishes completeness of the entire API contract.

## 2. Build the interface layer

Identity management is cross-cutting: settle identity keys, wire values,
reference resolution, and re-creation rules together with DAL and stories.
A logical id, a server-generated id, and an RTV key are not interchangeable.

Create `spec/js/interfaces.<system>.js` as the only layer responsible for
concrete REST transport. Follow the target project's naming/load conventions.

- Configure a RESTSession using the target base URL, protocol, port and
  authorized authentication. Do not hardcode secrets.
- Design public interface functions around **test intent and expected
  behavior**, not a one-function-per-OpenAPI-operation mapping. For each
  operation, examine its contract-supported positive (valid/success) and
  negative (invalid/rejected) cases. Provide distinct, clearly named actions
  for those cases wherever specified, including multiple rejection variants
  when their preconditions, request data, expected responses, or independent
  checks differ. Shared private transport helpers may avoid duplication.
  Do not accept success and rejection interchangeably merely because both
  response codes are listed in OpenAPI; each action must check the outcome
  justified by its particular precondition. If the contract has no defined
  negative case or no defined positive case, record the gap and do not invent
  one. A documented set of allowable outcomes may be checked as a set only
  when the contract genuinely permits all of them for that test intent.
- Follow the Library's separation of test intents as an architectural example:
  `deleteBook` expects 200, `tryToDeleteBookAndExpectError` expects 400,
  and `tryToDeleteDeletedBookAndExpectError` and
  `tryToDeleteNonexistingBookAndExpectError` both expect 404 but exercise
  different entity histories and identifier handling. These are reference
  examples, not required target operations or universal response codes.
- Use the exact contract-defined HTTP method/path, body, parameters, expected
  status and response assertions for each test intent. The single-event rule
  applies to each individual action call, not to how many functions may
  represent an endpoint: one call produces one REST request/event. Keep
  independent verification requests explicit and separately selectable by
  stories; distinguish even same-status checks with different expected content
  (e.g. membership versus absence).
- Attach semantic parameters and a readable description to every relevant
  event, including rejection checks. Keep stable logical identifiers
  available for the DAL and subsequent ranking. In the updated Library
  reference, mutation events expose logical ids but GET filters may contain
  late-bound SUT ids. Document this distinction and ensure consumers can
  resolve the relevant semantic identity; do not equate raw filter values
  with logical ids. Retain enough information
  to distinguish parameter classes and lifecycle intent.
- The Library uses REST `parameters` both as event metadata and as query
  parameters. Ensure the target accepts the actual query string sent;
  do not introduce unsupported query parameters. If necessary adapt the
  event-metadata convention consistently and document the real event shape.
- Handle SUT-assigned identifiers with RTV (run-time variables) or the
  target harness's equivalent late-binding mechanism. Capture ids from the
  documented create response (body/header/other contract-defined source).
  Keep logical ids independent of SUT ids, and handle composite identities,
  deletion, and re-creation explicitly. Avoid RTV lookup for deliberately
  never-created ids; choose nonexistent values only when the contract establishes the relevant
  invalid-reference behavior and the test can establish nonexistence.
- Ensure the request body is valid JSON while sampling and has the correct
  declared types after runtime substitution. The Library's acceptance of
  numeric-string ids is domain-specific, not a general assumption.
- Implement event sets that distinguish intended successful mutations,
  expected rejections, and read events. Match method, route, semantic identity,
  and expected response conditions as needed; avoid ambiguous substring
  matching of overlapping routes.
- Expose `extractEventData(event)` (or an equivalent boundary adapter) to
  translate REST events to semantic data consumed by the model.
- Implement response checks using callbacks: validate status, expected
  response schema, identity, membership/absence, or field values only when
  the assertion is supported by the target OpenAPI contract. A correct status alone is not sufficient for a contract that
  also specifies response contents. A 204 response has no body to parse.
  Where the contract supports it, also implement: cross-entity consistency
  checks (a change to one entity reflected in a related entity's exposed
  state, checked via a further API call, never via internal inspection);
  follow-up observations of persistent state (a later, separate read
  confirming a mutation actually persisted, not only that the immediate
  response looked right); contract-grounded metamorphic properties (a
  relation that must hold between two operations' results without needing a
  fully specified expected value, e.g. a count relationship, an idempotency
  relationship, an order-independence relationship); and normalized
  differential response comparisons (body/header comparison with genuinely
  nondeterministic fields masked, as a signal alongside status matching,
  never replacing it). Every assertion implemented this way is subject to
  Oracle Sensitivity Validation before it is trusted as a coverage signal
  (Section 5).
  Callbacks run at actuation time and must use only the supported runtime
  facilities, self-contained code and serializable captured values.

The actual observed response must be checked independently of the planned
expectation; a mutant response must not define its own oracle.

## 3. Build the Context model (DAL)

Create `spec/js/dal.js`. Keep the DAL transport-independent except for
registering effects on concrete event names where required by Provengo.

- Define Context entities and stable logical identifiers. Represent relevant
  attributes, relationships, lifecycle states, and incarnation history.
- Register effects for all modeled mutation event types (POST, DELETE,
  PUT/PATCH or other relevant actions). Use interface EventSets and extracted
  semantic data to recognize effects. Apply only contract-supported expected successful transitions. Do not model
  a successful transition for a rejection. Do not assert actual SUT state
  preservation or rollback on rejection unless the contract guarantees it;
  omit dependent behaviors if relevant state effects are unspecified.
- The Context represents intended state during model sampling, not
  authoritative runtime SUT state. Maintain it without relying on live
  response data that is unavailable during sampling. Let interface callbacks
  independently detect discrepancies at actuation.
- Update related entities and Context relationships according to documented
  effects, including cascades, invalidations, or soft-deleted statuses when
  applicable. Do not assume every delete is a cascade or every POST creates
  a new resource.
- Register pure queries for current entities and contract-supported valid/invalid
  operation preconditions. Do not invent eligibility or blocking conditions. Keep domain rules in this query/effect layer so stories
  do not reimplement the same predicates.
- Derive logical identifiers deterministically from the selected events
  and modeled entities. Avoid shared counters or mutable globals whose
  value depends on concurrent b-thread scheduling.
- Check that entity/query identities and the interface metadata agree,
  including composite keys and repeated lifecycles.

The Library's `UserBook.CanCreateLoan` query illustrates how a derived
relationship and its preconditions enable a story. Its user/book pair is a
candidate relation, not necessarily an active loan. It is not a rule
to copy into a different target.

Before implementing stories, map the dependencies of each action and predicate:
its subject, referenced identities, relevant fields and lifecycle conditions,
and the events/effects that can invalidate them. Audit the actual field-level
write surface (including creates, updates, deletes and cascades); do not add
a watch for a hypothesized field change that no modeled action can produce.
If a contract-supported change is missing from the model, treat it as a scope
or coverage gap rather than silently assuming it cannot occur.

## 4. Build behavioral stories

Create `spec/js/lib_stories.js` (or the target project's stories file).
The stories control what is requested, waited for, or blocked. Use DAL
queries and public interface functions; do not parse REST paths, mutate
Context directly, or duplicate domain rules within stories.

- Generate independent resources using bounded creation b-threads.
- Use context-managed b-threads for operations enabled by existing entities,
  relationships, or lifecycle conditions.
- Offer valid creates/updates/deletes and other business operations according
  to their preconditions. Keep independent actions independently selectable;
  do not force a single fixed valid sequence when the contract permits
  several interleavings.
- Add meaningful positive and negative checks only when the target contract
  establishes the expected behavior:
  read-after-create/update, absence-after-delete, invalid references,
  documented conflict/rejection conditions, and surviving relationships
  after another relationship changes, where applicable.
- Negative cases must exercise the intended class, not accidentally fail
  for another reason (e.g., ensure that the other required reference is
  valid). Exercise malformed/null/missing/wrong-type or boundary inputs only
  when included in the experimental scope and supported by an explicit or
  necessarily entailed contract oracle; do not automatically inherit the Library's choice to
  restrict negative tests to business-rule rejections.
- Use independent verification b-threads where appropriate, so a second
  verification is not reachable only after an unrelated first one.
  Re-evaluate a persistent rule after relevant changes if it remains valid.
- Guard pending verification events when their entity is deleted, replaced,
  or changes identity/incarnation. Use context-managed lifetime or suitable
  waits/guards. Prevent stale checks, self-triggered loops, unbounded
  duplicate pending b-threads, and unjustified blocking.
- Keep the sampler free to choose among valid model events. Do not add
  priority/weighting or forced sequences simply to target known faults
  or improve a later ranking score.

### Pending-event validity and b-thread lifecycle

In behavioral programming, a request can be constructed from current Context
and remain pending while other events are selected. Eligibility at offer
time does not establish eligibility at selection time. Audit both positive
and negative actions against the following rules, adapting the mechanisms
to the actual Provengo/COBP runtime and the approved contract.

1. **Guard all dependencies, not only the gating entity.** COBP's automatic
   termination applies to the context-managed live copy when its own query
   membership ends. It does not, by itself, protect references to other
   entities or prove that captured fields and predicates are still valid.
   For a create, update, recreation, verification or transition, identify
   every subject and referenced entity, its required existence/incarnation,
   and the relevant relationship or field conditions. For negative tests,
   guard the intended invalidity (e.g. absence of a deliberately missing
   reference), not a requirement that every reference exists. Race the
   pending request against any modeled event that invalidates its premise.
   Re-resolve references from current Context when necessary; do not assume
   all targets use foreign keys, deletion or reusable identifiers.

2. **Protect checks across identity reuse.** When the contract permits
   deleting and recreating the same identity, a post-delete absence check
   and recreation may be independently selectable. Race absence checks,
   expected rejected reads and expected rejected repeat deletions against
   recreation of that identity. Withdraw a check if its premise is no
   longer true; do not assert absence of the new incarnation. Keep legal
   recreation and independent verification reachable. Apply the analogous
   protection to presence/field checks when a relevant change invalidates
   their premise. Do not impose a global fixed ordering merely to avoid a race.

3. **Guard the offer itself against predicate changes.** A cross-entity
   eligibility or rejection predicate may change while an action is pending.
   Where appropriate, track the directly managed entity or blocking relation
   and re-evaluate the full contract-derived predicate after relevant
   changes. Race the actual offered action against those changes, including
   relevant creation, deletion, update, transition and cascade effects.
   A precondition check followed by an unguarded request and a separate wait
   does not close this window. Account for multiple independent reasons for
   the same rejection: recompute all relevant conditions, including when
   one blocker disappears but another remains.

4. **Retry preempted coverage-producing actions when still applicable.**
   When an invalidation event wins the race before a positive action is
   selected, withdraw the old offer, re-derive its arguments and preconditions
   from fresh Context, and offer the action again once enabled, if it remains
   part of the intended workload. If currently disabled, wait for a relevant
   change or end the work when its lifecycle truly ends. Avoid busy loops,
   duplicate success, and retry after the intended action was already
   selected. The selected modeled mutation updates intended Context; actual
   HTTP success is checked separately at actuation. For a negative check,
   abandon the stale expectation; if the negative test intent becomes valid
   again, regenerate it rather than retaining the old request. A single-shot
   guard that silently abandons required positive work can underapproximate
   the contract.

5. **Own each pending work item explicitly.** A plain `bthread()` spawned
   inside a `ctx.bthread(...)` callback does not inherit the parent's
   auto-kill lifecycle. Audit nested and inline creation paths alike for
   orphaned offers, duplicate workers and conflicting offers for the same
   logical identity. Guard a child's own subject and dependencies, including
   the parent's gating identity if referenced. Establish an explicit
   ownership/cancellation policy per logical work key so a respawned parent
   cannot introduce a second live worker for the same intended action.
   A once-per-run spawn flag is appropriate only when a persistent worker
   retains responsibility for all applicable future lifecycles and retries;
   alternatively use incarnation-aware ownership or cancellation. Never
   interpret such a flag as a general one-create-per-identity rule. For a
   contract that allows reuse, verify repeated create-delete-recreate cycles
   and separately exercise documented duplicate-create rejections. Even
   inline context-managed stories may retain stale offers: test them rather
   than assuming they are safe.

Use the Library's wait/event-matching and context idioms as implementation
examples. Verify the installed runtime's actual synchronization semantics
(including any callback overload of `waitFor`) before relying on them;
syntax or a successful dry run alone does not establish withdrawal, retry
or cancellation. Keep matching and domain predicates consistent with DAL
and Interfaces. Do not introduce a guard that suppresses an otherwise legal
contract-supported interaction just to make replay pass.

If the contract does not establish a behavior or its expected result, leave
it unspecified; do not implement a hypothesis, guessed rule, or arbitrary
expectation. Document the missing information and continue with supported
behavior. Never weaken a documented check to make a particular SUT pass.

When an assertion must change, its direction matters: narrowing the set of
outcomes it accepts generally strengthens it and needs no special
justification beyond remaining contract-grounded (a narrowed assertion that
rejects behavior the contract actually permits is a correctness bug, not a
strengthening); widening the set of outcomes it accepts generally weakens it
and is treated as a regression unless logged with an explicit,
contract-grounded justification for why the wider set is correct. Evaluate
either direction against the Quality Gate's oracle axes (Section 5); never
assume either is automatically safe.

## 5. Model validation

Separate three questions: (A) does the model load, sample, and maintain the
intended Context? (B) can the model actually produce diverse contract-supported
sequences without unjustified blocking? (C) do live requests and assertions
match the authorized clean SUT contract? A successful sample proves neither
sequence reachability, HTTP execution, nor oracle correctness. Before handing
the model to ranking:

### Coverage Ledger

Track every COM obligation (Section 1) through four distinct stages; never
collapse them into a single coverage percentage:

- **Declared** — the obligation exists in the locked COM.
- **Generated** — at least one sampled trace (step 4 below) attempts it.
- **Executed** — a Guided ESS run or an authorized clean-replay run actually
  exercised it to a definitive outcome (REACHED/BLOCKED_AS_EXPECTED, or an
  executed/checkable replay event), not lost to a reset, matcher, or
  infrastructure failure before reaching it.
- **Successfully verified** — execution produced a signal that passed Oracle
  Sensitivity Validation for this obligation (below), i.e. an assertion
  actually capable of distinguishing correct from incorrect behavior here,
  not merely a status match.

Record all four counts per obligation and per dimension in the handoff
record; an aggregate "covered" figure that conflates these stages is not
acceptable reporting.

1. Audit operation mappings against the frozen active OpenAPI version. In
   interactive mode, also verify the approval log and original-to-enriched diff. Check required
   fields, parameter placement and types, status codes, and response schemas.
   Verify that each supported positive and negative test intent has an appropriate
   interface action and independent expectation; report unsupported cases and
   ensure no action accepts arbitrary success/rejection alternatives.
   Verify that EventSets, effect registrations, query names, argument order,
   identities and RTV references agree across all layers. Include asymmetric
   identity fixtures (different ids for each entity type) to expose swapped
   argument order that equal ids could mask. Do not copy a source call site
   merely because it occurs in the reference.
2. Check the project layout, JavaScript syntax, Provengo load order and
   compatibility with the available engine (including Rhino limitations
   if relevant). Preserve supported syntax, serialization and load order;
   a Node-only check does not establish Provengo/Rhino compatibility. Use a bounded model analysis if needed; a timeout or
   incomplete state-space exploration is not proof of full reachability.
3. Test representative state transitions, query preconditions and guards,
   including successful and rejected requests, repeated lifecycles and
   independent checks where contract-supported. Verify that no rejection is
   treated as a successful Context transition; any other effect must have
   contract evidence.
4. Run a small Provengo sample without actuation. Check that sampled traces
   contain the intended operations and interactions, that event bodies
   parse, and that logical identities/expected response codes are correct.
   Record reached and unreached operation/behavior candidates; do not claim
   complete coverage based on a limited sample.
5. Run the independent Guided ESS reachability suite described below. Do not
   substitute random sampling for this check.
6. If authorized, validate against the clean SUT only, including bounded
   smoke tests and unguided trace replay at several relevant depths (see
   below). Confirm both status and contract-derived content assertions,
   identity substitution, and state-dependent expectations. Distinguish model
   defects, contract gaps, SUT behavior, and infrastructure failures. Do not
   use live observations to invent rules, change documented expectations,
   or silently relabel failures.
7. Record model version, allowed inputs, CLI version, configuration, sample
   budget, available seed information, runtime results, and skipped tests.
   Do not infer target fault-detection effectiveness from successful
   validation.

### Guided ESS: reachability and overconstraint validation

A syntactically correct model can still be degenerate: stories or Context
queries may accidentally prohibit legal sequences, prevent independent actions,
or terminate the workload too early. Validate the model's expressive capacity
before ranking, using a separate Guided Event Selection Strategy (ESS).

Declare measurable complexity and diversity objectives for this system
before building the catalog, derived from the COM and the contract's own
structure — for example the size of the documented lifecycle-transition
graph, the branching factor among documented business rules, or the size of
the cross-resource dependency graph identified above — rather than adopting
a fixed figure unrelated to this contract. Treat depth (how many steps a
scenario chains), breadth (how many distinct obligations are covered), and
diversity (how structurally distinct the scenarios are from one another) as
independently adjustable when building the catalog; do not assume that
adjusting one necessarily moves the others independently, and report any
interaction you observe between them (e.g. that deepening scenarios
incidentally increased or decreased their structural diversity) rather than
discarding the observation.

**Build an independent scenario catalog from the frozen active OpenAPI.**
Before inspecting which sequences the generated model offers, enumerate
reasonable contract-supported interactions and their expected reachability.
Aim for several hundred distinct scenarios (a starting budget of 300-600,
adjusted to the domain and agreed execution budget). For a small contract,
report why fewer meaningful cases suffice. Do not inflate the count by merely
renaming identifiers, copy Library scenarios, use target fault knowledge, or
derive the entire catalog from traces already reachable in the model.
Cover each supported operation and outcome, and where the contract permits:

- Legal creation, read, update, deletion, and other lifecycle sequences.
- Different operation orders and independent entity interleavings.
- Multiple relationships, shared resources, independent resources, and
  distinct identities; relevant boundary cardinalities within the test scope.
- Repeated actions, release and reuse, deletion/re-creation, and recovery
  when applicable.
- Independent follow-up reads and content checks; valid operations following
  an expected rejection or a relevant state change.
- Contract-defined forbidden successful transitions, paired with reachable
  rejection-test actions when the contract specifies the rejection.
  Do not confuse an expected HTTP error with an event that should be blocked
  by the model.

Write a versioned `guided-scenarios.json` or equivalent executable catalog.
For each case record the ID, ordered actions with logical identity bindings
and expected outcome, contract evidence, test bounds, and expected reachability
(REACHABLE or BLOCKED at a specified step after a reachable prefix).
Unknown semantics are not labeled legal or forbidden; record them as gaps.
Freeze the catalog and scope before execution; do not delete failed cases or
change expectations to match the model. Record any justified contract or scope
corrections as revisions.

**Execute the actual model with strict ESS.** Read the companion guide
`library/ess-experiment/src/StrictGuidedRun.md` from the supplied annotated
reference revision (if available); the historical Java source is hash-pinned
and must remain unchanged. Reference the Library's
`library/ess-experiment/src/StrictGuidedRun.java` (Step/Scenario representation,
identity binding and strict selection in runScenario), and the single-event
adapter in `library/ess-experiment/campaign-v013/V013Match.java` and isolation/
result handling in `V013GuidedSuiteHarness.java`, from the authorized
reference bundle or an immutable revision. Reuse only mechanisms, not
Library's action catalog, rule profiles, mutant or evaluation machinery.
Adapt the matcher to the actual target event schema and installed Provengo
runtime; the historical base runner's event format is not universal.

- Start a fresh instance of the real generated model for each scenario. Obtain
  the selectable events from the model's underlying selection strategy at
  each step (requested and not blocked). Restrict selection to events matching
  the required action, outcome and bound identities; select only among those.
  Do not inject events, bypass blocks, modify stories/queries, change the
  generation policy, or select unrelated fallback actions to make a case pass.
- Bind and reuse semantic identities consistently, including distinct ids
  where required. Match success separately from expected rejection; an
  expected-4xx action must not count as a successful mutation. For a multi-stage
  action, count it only after the actual modeled action is selected, not a
  preliminary chooser. Log the selectable event set when the required step is
  absent, completed prefix, and first missing action.
- Prefer reachability without external actuation when the runtime supports it.
  If the harness needs live actuation, use only the explicitly authorized clean
  SUT with verified isolation/reset between cases and a prespecified budget.
  Record HTTP/assertion failures separately from event reachability. Do not
  use a mutant or infer undocumented business rules from its responses.
- Report REACHED, STUCK (expected legal sequence cannot continue),
  BLOCKED_AS_EXPECTED (the whole required prefix reached and the precise
  forbidden action is not selectable), UNEXPECTEDLY_REACHED, or
  INCONCLUSIVE (timeout, reset/runtime/matcher failure, insufficient scope).
  A block at an earlier step cannot pass a negative reachability test.
  A strict failure establishes that the prescribed sequence did not reach
  under the tested configuration, not that no longer alternative path exists.
  Include essential contract-supported prerequisites explicitly. Neither
  STUCK nor INCONCLUSIVE by itself supports classifying the underlying COM
  obligation as an unreachable contract obligation (Section 5); that
  classification requires a positive showing that no available call sequence
  can reach or observe it, not merely that this generation attempt did not.
  Absent that showing, carry the obligation as unresolved and continue the
  correction loop within budget.

**Targeted concurrency and lifecycle regression cases.** Include the
following in the independent catalog only when the contract declares or
necessarily entails the relevant capability and it falls within the model's
declared scope; contract silence here is UNKNOWN-UNDOCUMENTED, not a basis
for inclusion, and not a basis for silently excluding an otherwise-mandatory
lifecycle obligation elsewhere in the COM. Use concrete identities and a
reachable setup prefix; pair forbidden stale actions with reachable legal
alternatives.

- A pending positive create/update/recreate whose referenced entity becomes
  invalid before selection: the stale offer must not be selectable; after
  a valid dependency is available, the intended positive action must be
  reachable again.
- A deletion followed by a same-id recreation before a pending absence or
  rejected-operation check: the obsolete check must not be selectable.
  Also check the valid absence case before recreation and repeated legal
  recreation after deletion.
- A pending rejection or success offer whose cross-entity condition changes:
  the obsolete action must withdraw, and the newly justified outcome must
  be reachable. Isolate each independent blocking condition and test cases
  with multiple blockers when supported.
- A context-managed parent disappearing and re-entering its query, where it
  owns or spawns work: no stale reference or duplicate unintended positive
  offer; a legal subsequent lifecycle remains reachable. Include equivalent
  duplicate-offer checks for inline stories.

Confirm that the intended prerequisite combination can actually be constructed
by the model. Do not confuse a schema-legal combination omitted by a story
with a contract-forbidden one. If a legitimate in-scope combination is
missing, investigate the model's expressive capacity; do not drop that case
because the current stories cannot produce it. When isolating a blocker,
explicitly establish that no independent alternative blocker explains the
result.

Disambiguate every scenario binding where multiple offers could match an
action: constrain semantic identity and distinguishing fields/relationships
using the harness's supported matching mechanism (e.g. a `require`
constraint where available). Inspect actual bound values and selectable
events, or force the prescribed prefix and inspect the available next
events. Do not rely on the harness's iteration order or step reordering to
choose the intended instance. A wrong binding can produce a false pass or
failure. Diagnose catalog/matcher errors independently of model defects.

**Fix and revalidate.** Investigate every STUCK legal case and unexpected
reachability; check DAL predicates/effects, stale b-threads, unintended blocks,
forced ordering, identity matching, and configured entity/trace bounds.
Correct the model or validation harness using contract evidence, then rerun
the entire frozen catalog and unguided sample. Do not remove legitimate guards
just to make a scenario pass. Report reachability counts and rates separately
for legal and expected-blocked cases, inconclusive cases and reasons. Require
all in-scope legal cases to reach and all expected blocks to occur at their
specified step for this validation gate; unresolved failures or an unexecuted
suite make the handoff PROVISIONAL. Passing a finite catalog is evidence of
non-degeneracy within the tested scope, not proof of complete state-space
coverage. Unguided sampling remains independently necessary to assess whether
legal interactions occur naturally and with useful diversity.

For a reproduced model defect, add a minimal regression scenario with a
reachable prefix and precise expected verdict. Where practical, run the
same case against the pre-fix and corrected models to demonstrate failure
before and success after. Retain both outcomes and the original catalog;
revision is allowed only for a documented, justified scenario/matcher or
contract/scope error, not to hide a model failure. Check that the fix does
not merely block the entire action family. A dry-run SUCCESS establishes
only that the tested execution completed without a reported engine failure;
it does not prove guard semantics, absence of livelock on all paths, or
agreement with the clean SUT.

Guided ESS is a validation-only harness; it must not replace or influence
the random trace generation used by Skill 2 or become part of the G2 ranking
function. Do not claim fault-detection performance from reachability.

### Oracle Sensitivity Validation

Guided ESS and a successful sample show the model can select and reach
sequences; they do not show its assertions can actually tell correct
behavior from incorrect behavior. Before relying on any implemented
assertion as a coverage signal (Section 2), validate it independently:

- For each implemented assertion, construct a **contract-derived synthetic
  violation**: a deliberate mutation of the exact precondition,
  postcondition, field constraint, or status expectation that assertion
  checks (e.g. if an assertion checks that a deletion yields 404 on a
  following read, construct a synthetic expectation that the entity still
  exists). Derive the mutation from the active contract alone; never from
  the target's actual implementation, mutants, seeded faults, hidden tests,
  or evaluation results, which remain out of scope throughout this skill.
- Where a targeted mutation cannot be constructed for a given assertion, use
  a suitable generic negative control (a malformed, boundary, or wrong-type
  input) only as a supplementary check, and record explicitly that a generic
  negative input passing or failing does not by itself establish that an
  unrelated semantic assertion is sensitive. A generic negative control is
  never a substitute for the targeted, assertion-specific check above; it
  only supplements it where a targeted mutation is impractical, and this
  substitution must be recorded as a limitation, not presented as equivalent
  coverage.
- Run both the unmutated (clean) case and the mutated/negative-control case
  through the same assertion, using the same authorized clean-SUT access
  already governed under Execution setup and the Clean-SUT replay budget
  below (this is not an additional access mode). Confirm the assertion
  accepts the clean case and rejects the mutated case. An assertion that
  accepts both, or rejects both, fails sensitivity validation for that
  obligation and is an **oracle gap** (Clean-SUT replay, below), regardless
  of whether it happened to pass during ordinary sample or replay execution.
- This end-to-end question — whether a specific synthetic or negative-control
  run is actually detected — is distinct from, and does not substitute for,
  assertion-level sensitivity: passing one generic negative-input run does
  not establish that every other, semantically unrelated assertion in the
  model is sensitive. Validate each assertion against a violation that
  targets what that specific assertion checks.
- Record, per assertion: the targeted mutation or negative control used,
  clean-case outcome, mutated-case outcome, and the resulting sensitivity
  verdict. An obligation is not Successfully verified in the Coverage Ledger
  until its assertion has passed the **targeted**, assertion-specific check
  above. A verdict resting only on a generic negative control, with no
  targeted mutation attempted or recorded, never promotes the obligation to
  Successfully verified, however the clean/mutated outcomes came out; record
  it as an oracle gap with the limitation disclosed (above), and name it
  explicitly in the handoff rather than counting it toward coverage.

Oracle Sensitivity Validation is a validation-only procedure, like Guided
ESS; it must not influence trace generation, become part of the G2 ranking
function, or be confused with target fault-detection evaluation, which
remains out of scope for this skill.

### Clean-SUT replay: semantic consistency and correction loop

This is one instance of the general bounded correction loop this skill uses
for every COM obligation, not only clean-replay mismatches: **Generate**
(produce or extend traces targeting currently unresolved obligations) →
**Measure** (run Guided ESS, clean replay, and Oracle Sensitivity
Validation as applicable) → **Diagnose** (classify each unresolved
obligation, below) → **Correct** (apply the fix matching the diagnosis) →
**Revalidate** (re-run the relevant checks). Checkpoint the Coverage Ledger
and this section's diagnosis/correction history after every iteration of
the loop, so no completed work is lost and the trajectory remains
inspectable if the run is interrupted or resumed.

Guided ESS tests what the model can select. It does not establish that
the generated requests and expected outcomes agree with the actual clean
system. When clean-SUT access is authorized, agree on an isolated replay
budget and use unguided pools at short and longer trace depths relevant to
the target's lifecycle and relationship complexity. Longer traces are
important because stale offers and cascading errors may accumulate. Do not
take a short successful sample as evidence of long-trace consistency.
Preserve original pools, model/configuration revisions, exact commands and
trace hashes. Record seeds only when the runtime supports them; do not claim
regenerated unseeded samples are identical or that frequency changes alone
prove improved reachability. Use multiple independent pools where feasible.

- Start each trace from the required isolated initial state (verified reset
  or equivalent setup when supported). Replay in order using the real
  transport/identity substitution and the same contract-derived assertions
  as the model. Check expected status and content/invariants where specified;
  normalize only genuinely nondeterministic fields as justified by the
  contract. Do not silently replace expected values with observed ones.
  If an external replay harness cannot preserve callbacks or assertion
  semantics, document what it actually checks and what remains unverified.
- Report attempted/executed events, checkable events, matched and mismatched
  events and the mismatch rate per pool/depth (mismatched / checkable
  executed events), assertion failures and missing checks; report
  infrastructure/reset/replay failures and skipped events separately.
  Record the first divergence in each affected trace, with the modeled
  precondition, intended effect, expected response, actual response and
  relevant prefix. Keep primary causes distinct from downstream cascades.
- Diagnose systematically, assigning each unresolved obligation to exactly
  one category: **generator limitation** (story/DAL/interface logic failed
  to produce or reach a trace attempting the obligation — check event shape
  and matcher, DAL effects, actual field-writing events, stale pending
  offers, expired dependencies, identity reuse and orphaned/duplicate
  workers); **fixture or clean-control problem** (the isolated initial state
  or reset did not establish what the obligation needs, independent of
  model logic); **oracle gap** (the obligation is reached and exercised but
  its assertion failed or has not passed Oracle Sensitivity Validation,
  above); or **unreachable contract obligation**, assigned only on a
  positive showing that no available call sequence can reach or observe it —
  never merely because repeated attempts have not yet succeeded (see Guided
  ESS, above). A later missing-entity failure may be a cascade from an
  earlier unexpected response, not a new root cause; fix the earliest
  independently reproduced root cause first. If the discrepancy instead
  reflects an unspecified rule or a conflict with the active contract,
  report it and refer it to the contract owner; do not learn an oracle from
  the clean SUT. If a rule changes, use the authorized contract enrichment
  process (Section 1) and create a new versioned run. When the available
  evidence does not yet support any of the four categories, leave the
  obligation **unresolved-unknown** rather than forcing a classification;
  continue the loop within budget.
- Re-run targeted regressions, the entire frozen Guided ESS catalog,
  unguided sampling and authorized clean replay after corrections. Compare
  coverage of supported action/intent categories, including positive
  operations, valid rejections, postconditions, dependency changes and reuse
  where applicable. Use targeted reachability evidence as well as frequencies
  to check that a lower mismatch rate was not bought by suppressing legal
  behaviors. Preserve before/after artifacts and document residual issues.
- Repeat within the agreed budget until the completion gate (Deliverables
  and handoff, below) is satisfied. Set any quantitative acceptance criteria
  before observing results; do not adopt a universal mismatch tolerance. A
  mandatory obligation left deferred or unresolved-unknown when the budget
  expires keeps the handoff below the completion gate regardless of the
  aggregate mismatch rate or how many obligations overall are covered; mark
  the handoff PROVISIONAL and name every such obligation explicitly, rather
  than closing the loop by relabeling it. If the budget expires with the
  gate unmet, report the limitation and stop the correction loop; this is an
  honest INCOMPLETE-WITHIN-BUDGET outcome, not a failure to document. A
  structural problem that prevents the loop from proceeding at all (for
  example, clean-SUT access becoming unavailable mid-run) is reported as
  BLOCKED, distinct from an ordinary budget expiry. A user may authorize a
  separate exploratory ranking run with a clearly provisional model, but
  this is not a successful validation or a final freeze for fault-detection
  evaluation.

Clean replay is contract verification, not business-rule discovery or
mutant evaluation. No clean access is implied by this section. If not
authorized or unavailable, record that live agreement was not tested.

## Validation commands and completion criteria

From the target Provengo project directory, inspect the installed CLI version
and supported options before running. The Library README demonstrates the
following workflows (adapt the budget and use the available CLI):

    provengo sample --size 10 .
    provengo analyze -f pdf .
    provengo run .

Run sample without live execution; analysis is optional/bounded because
state-space exploration can be expensive. Run only against the explicitly
authorized clean SUT, with reset/isolation and budget specified in advance.
Do not assume a successful CLI exit means all behavior is covered. Record
actual commands, exit codes, sample counts and limitations. If Provengo or
the clean service is unavailable, report which validation steps remain
unexecuted; do not label the model as runtime validated.

## Deliverables and handoff

Deliver a target Provengo project with:

- `spec/js/interfaces.<system>.js`
- `spec/js/dal.js`
- `spec/js/lib_stories.js`
- `lib/utils.js`, if needed, and the minimal justified project configuration
- The frozen active OpenAPI contract and a concise operation/domain mapping
  and event-schema contract
- In interactive mode: the preserved original OpenAPI, the enriched OpenAPI
  if additions were approved, and `contract-enrichment.md`
- Independent guided reachability catalog, adapted ESS harness, per-scenario
  results and a summary of unresolved reachability gaps
- Validation results, supported/unsupported behavior, contract gaps and
  remaining limitations
- When authorized and executed: clean-replay pool manifests, per-depth
  mismatch and infrastructure statistics, representative first-divergence
  evidence, and correction/regression history
- The Coverage Objective Model: obligations by dimension, mandatory/optional
  classification and rationale, and declared complexity/diversity objectives
- The Coverage Ledger: per-obligation stage status (declared/generated/
  executed/successfully verified) and, for any not successfully verified,
  its diagnosis category or unresolved-unknown status
- Oracle Sensitivity Validation results: per-assertion targeted mutation or
  negative control used, clean/mutated outcomes, and sensitivity verdict
- Correction-loop history: iteration checkpoints, diagnosis/correction
  actions taken, and the final loop status (`COMPLETE`,
  `INCOMPLETE-WITHIN-BUDGET`, or `BLOCKED`)

Reuse generic helpers only where their assumptions apply. Do not copy
Library-specific REST paths, business predicates, ids, or hardcoded status
codes into the new project.

### Required handoff record

Write `model-handoff.md` in the generated target project root. Keep this
record concise but concrete, so the ranking phase can operate without
reinterpreting the interface or discovering hidden target artifacts.

| Field | Required information |
|---|---|
| Authorized inputs | Exact paths, original OpenAPI version/hash, Library reference revision, and referenced OpenAPI components |
| Contract mode | OpenAPI Only or Interactive Contract Enrichment; exact active OpenAPI path/version/hash; approval log path and original-to-enriched diff if applicable |
| Operation mapping | Each supported method/path, input fields, entity identity, preconditions, expected outcomes, expected effects, independent checks; unsupported operations and reasons |
| Identity contract | Logical keys, runtime ID mapping, identity reuse and composite keys |
| Trace event schema | Concrete JSON field locations for method, path, semantic parameters, body, expected outcomes, and at least one actual sampled event if available |
| Model files | Interface, DAL, stories, config, helper files; file hashes or immutable model revision |
| Validation | Syntax, sample, state-transition, Guided ESS, live smoke and multi-depth clean replay separately; include commands, pool hashes, depth, actual assertions checked, counts, mismatch rates, replay failures, skipped steps, and unresolved contract gaps |
| Pending-event audit | Subject/reference dependencies and invalidating effects, offer withdrawal and retry policy, identity reuse and worker ownership; targeted before/after regressions and remaining limitations |
| Correction history | First-divergence root causes vs. cascades, versioned fixes, frozen-catalog reruns, supporting coverage comparisons, unresolved mismatches, iteration checkpoints, and the final loop status (COMPLETE, INCOMPLETE-WITHIN-BUDGET, or BLOCKED) |
| Guided reachability | Catalog/harness revisions, scope and case counts, per-case results, legal reached/stuck, expected blocks and their step, unexpected reaches, inconclusive cases, fixes and regression rerun |
| Coverage Objective Model | Obligations per dimension, mandatory/optional classification and rationale, declared complexity/diversity objectives, lock timestamp and any logged amendment |
| Coverage Ledger | Per-obligation stage (declared/generated/executed/successfully verified); for each not successfully verified, its diagnosis category (generator limitation, fixture/clean-control problem, oracle gap, unreachable-via-interface) or unresolved-unknown status, with supporting evidence |
| Oracle sensitivity validation | Per-assertion targeted mutation or negative control, clean/mutated outcomes, sensitivity verdict, and any assertion relying solely on a generic negative control rather than a targeted mutation |
| Boundary | No unapproved target semantics, invented business rules, or target fault information used; active contract, model and generation configuration frozen before ranking; the Coverage Objective Model locked before generation, with any amendment logged and justified |

Do not represent a sample event as observed if it is a constructed fixture.
Audit the evidence mapping before handoff: remove any implemented rule,
assertion or transition without evidence in the frozen active contract.
Ensure any enrichment has explicit approval. Unknowns may remain only as
limitations, not executable assumptions.
Mark a handoff `READY_FOR_RANKING` only after all of the following pass;
none may be skipped by counting obligations or by relabeling a missing one:

1. **Semantic correctness** — model load/sampling, representative transition
   and query checks, and actual sampled event-schema verification, uniformly
   across every exported trace regardless of which COM obligation it
   targets.
2. **Behavioral coverage against the locked COM** — every MANDATORY
   obligation (Section 1) has reached Successfully verified,
   Contract-excluded, or Unreachable-via-interface in the Coverage Ledger
   (Section 5); none remains Deferred or Unresolved-unknown. OPTIONAL
   obligations may remain Deferred, but must be disclosed, not omitted.
3. **Scenario diversity and complexity** against the objectives declared
   before generation (Guided ESS, above).
4. **Reachability** — the Guided ESS gate (above) succeeds with no
   unresolved issue affecting the ranking inputs.
5. **Oracle observability and sensitivity** — every assertion backing a
   Successfully-verified obligation has passed Oracle Sensitivity
   Validation (above).
6. **Live-SUT agreement**, reported separately as `PASSED`, `FAILED`,
   `NOT AUTHORIZED`, or `UNAVAILABLE`; do not claim live correctness without
   evidence.

A high aggregate coverage count does not substitute for any one of these six
passing individually, and none of the six is satisfied by narrowing the COM,
deleting a difficult trace, or weakening an assertion after the fact
(Section 4) rather than genuinely resolving the obligation. An authorized
failed live check, an unresolved systematic mismatch that undermines model
semantics, or any unresolved mandatory obligation blocks the handoff, even
if the other axes pass. Do not erase errors
or change thresholds to pass. When live validation is unavailable or not
authorized, any model-only readiness must explicitly identify that limitation;
it is not evidence of live correctness. If any axis is not met, use
`PROVISIONAL` and name every missing verification and every unresolved
mandatory obligation, together with the correction-loop status
(`INCOMPLETE-WITHIN-BUDGET` or `BLOCKED`, above) that produced it. A
separately authorized exploratory ranking run must preserve that status and
distinguish its results from a validated model's results.

Freeze the validated model and its tests before invoking
`coverage-guided-ranking`. The ranking phase may read this model and its
exact frozen active OpenAPI contract (not the original if enrichment was
approved), but must not tune the underlying generator using hidden target
faults. Leave rank implementation, trace selection, and independent mutant
evaluation to their respective phases.

Do not modify the Library reference, commit, push, or merge without
authorization.
