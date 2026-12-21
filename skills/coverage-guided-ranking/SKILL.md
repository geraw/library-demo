---
name: coverage-guided-ranking
description: Design and implement coverage-guided ensemble ranking for a new REST API's existing Provengo model, using the Library G2 implementation as a reference. Use when adapting snapshot states, temporal motifs, combinatorial parameter coverage (CTD), logarithmic aggregation, or the default ensemble ranking function. Do not use to generate the underlying behavioral model.
---

# Coverage-guided ensemble ranking

## Objective

Given an OpenAPI contract and an existing Provengo behavioral model, produce a
domain-specific `meta-spec/ensemble-code.js` that ranks candidate ensembles by
coverage-based proxies for fault-detection potential. The score is not a bug
count, an oracle, or a guarantee of fault detection.

The Library is a worked example. Transfer its methodology, not its entity
names, detector definitions, parameter classes, or fixed universe size.

## Inputs and boundaries

- Read the Library reference: `library/provengo/meta-spec/ensemble-code.js`
  in `geraw/library-demo` at reviewed commit
  `7f07502049c1f0ee439d0c41b1a1847e05b0d390`, or a supplied immutable equivalent.
  Consult its corresponding interfaces, DAL, stories and business rules only
  when necessary to understand the reference event contract and design.
- Read the target OpenAPI specification and the target's already-created
  interface layer, DAL, stories, and configuration. Identify the exact versions
  and event schema. Treat OpenAPI and documentation as evidence; distinguish
  documented rules, justified inferences, and assumptions.
- Do not inspect target mutants, seeded fault definitions, fault-detection
  results, hidden evaluation oracles, or other experiment outputs that reveal
  the target faults. If access cannot be isolated, stop and request a clean
  input bundle.
- Do not alter the target's behavioral stories, generator, oracles, sampling
  probabilities, or test budget to improve ranking. If coverage is unreachable
  because the model is incomplete, report that separately; do not silently
  change it. Use only the authorized clean system for smoke tests, if available.

## Execution setup and handoff gate

Read the target model's `model-handoff.md` produced by openapi-to-provengo.
Verify the frozen model revision, authorized input set, trace event schema,
supported operations and validation status. If the handoff is provisional,
do not silently claim the model is validated; use only explicitly identified
fixtures for preliminary work, and defer a production-ready ranking claim
until the real sampled event shape has been checked.

Keep model files and sampling configuration unchanged. Use a separate
ranking work area or edit only the target meta-spec and ranking tests. Record
the model and candidate-pool identity before comparing selection methods.

The work is structured as two independent coverage branches that converge
at G2; CTD does not depend on completion of the state/motif design:

    model event schema + domain semantics
        |-- snapshot states + temporal motifs -> logarithmic business score --|
        |-- feasible parameter combinations   -> normalized CTD score ---------|
                                                                             v
                                                                    weighted G2
                                                                             |
                                                                      validation

Freeze features, CTD universe, aggregation, and weights before evaluating
fault-detection potential.

## 1. Establish the event and domain contracts

Identify entity types, resource identities (including composite keys),
relationships, operation preconditions, state transitions, and observable
read actions. Map each modeled operation to its method, route, logical
parameters, body, and expected outcome.

In the Library, one action corresponds to one REST event; mutation identities
are carried in `data.parameters`, wire ids may be late-bound RTVs, read filters
may carry RTV expressions, and `data.expectedResponseCodes` declares expected
outcomes. Derive reference matching from typed operation/field semantics;
identical numeric ids in different resource types do not imply identity.
These are harness conventions, not universal REST assumptions. Adapt to the actual target
interface, including PUT/PATCH, business actions, soft deletion, and other
lifecycle conventions. In pre-execution scoring, use declared expectations
and modeled effects, not observed mutant responses. Do not confuse logical
identity with a raw or server-generated id.

Output a concise domain/event mapping and list unresolved assumptions
before writing detectors.

## 2. Design snapshot states

A snapshot state is a predicate over the reconstructed domain state at one
point in a trace. Prefer states that exercise meaningful interactions or
constraints rather than basic CRUD alone.

- Identify candidates from resource contention, multiple simultaneous
  relationships, cross-entity dependencies, capacity/cardinality, and
  distinct combinations of relevant lifecycle conditions where supported
  by the target specification and model.
- Use the Library's States 4, 5, and 9 as examples of patterns: multiple
  holds on a shared resource, different relationship types involving one
  actor and distinct resources, and multiple active relationships involving
  one actor and distinct resources. Do not copy these labels or force
  analogous entities into a domain where they do not apply.
- Describe each predicate, its relevant transitions, identity keys, and
  why exercising the state is meaningful. Document how it is reachable
  under the existing model.
- Reconstruct local abstract state in a single forward pass over each trace,
  updating only on modeled successful transitions and respecting cascades,
  reset semantics, and entity-specific lifecycles. Evaluate the predicate
  after each relevant transition. Rejected mutations must not accidentally
  update the model. The current Library G2 does not depend on native Ctrl
  markers; existing marker instrumentation is historical. Prefer independent
  REST reconstruction from the frozen target event contract, without adding
  generator instrumentation.
- Return a Boolean per feature per trace. Do not count repeated visits to
  the same state within a trace as separate hits.

Screen redundant, trivial, impossible, or saturated candidates using
semantics and, if permitted, a fixed clean development sample independent
of target fault detection. Preserve rare meaningful features rather than
discarding them solely for low reachability. Document selection decisions
and missing coverage rather than manipulating the generator.

## 3. Design temporal motifs

A temporal motif is a predicate over an ordered sequence of events, not
merely a simultaneous snapshot. Choose patterns justified by the target's
lifecycle and dependency semantics.

Use these Library examples as design inspiration, not fixed requirements:

- Motif B: shared-resource contention, a reference during the blocked
  period, release of the final blocker, then an observation of the resource.
  Adapt blocker definitions, semantics of reference/observation, and
  expected outcomes to the target. A planned read or rejected request is not
  evidence of an actual observed SUT response; require only the intended
  event semantics and use runtime oracles separately. Distinguish the intended temporal
  predicate from the exact predicates of the historical Library code.
- Motif C: a logical relationship closes and subsequently reopens.
  Track a stable business key, not merely a reused raw entity id. For a
  new target explicitly enforce closure before reopening unless a different
  sequence is intended and documented. Do not assume overlap is impossible.
  Check whether the target supports separate incarnations and concurrent
  relationships.

For each motif specify all necessary events, their ordering, identity
constraints, whether references may be rejected, and what disqualifies
a match. Track intervals or a finite-state observer within each trace;
do not combine partial sequences from different traces. Apply expected
outcome gating to lifecycle transitions. Test a valid sequence, an
out-of-order sequence, a different-identity sequence, and missing steps.

Allow other meaningful temporal patterns, such as update-after-dependency
change, if supported by the contract. Do not invent hidden business rules.
Do not force a fixed number of states or motifs.

## 4. Build combinatorial parameter coverage (CTD)

Define an operation-specific coverage universe of feasible combinations
of parameter equivalence classes. The Library's 26-unit universe and its
integer-id conventions are examples, not constants to transfer.

1. Identify the modeled operations and relevant input factors from the
   contract and generators. Include relevant query/path/body inputs and
   transitions, not only POST and DELETE where the target differs.
2. Define classes using schema constraints and domain semantics: e.g.,
   valid existing reference, never-created reference, deleted reference,
   missing, null, wrong type, boundary/out-of-range, enum class. Include
   only supported classes; add target-specific classes when justified.
   Classify planned/submitted input or semantic intent, not whether a mutant
   returned an expected response. Do not assume arbitrary large ids are
   nonexistent, or use Library-specific description strings without evidence.
3. Determine jointly feasible combinations from the existing model's actual
   generators and preconditions. Distinguish infeasible, unsupported, and
   unknown combinations. Do not limit the universe to what happened to appear
   in the current candidate pool. If the model cannot produce an important
   class, report the limitation rather than changing stories or shrinking
   the denominator without justification.
4. Use stable canonical keys (operation + ordered class tuple) to avoid
   double-counting equivalent input values. Fix and document the universe
   before selection and evaluation.
5. Classify every applicable event; count distinct in-universe keys across
   the complete ensemble, including expected rejection requests. Record
   out-of-universe classifications separately for diagnostics.

For a nonempty feasible universe U, normalized CTD is:

    CTD(E) = |distinct in-universe keys hit by E| / |U|

Do not reuse 26 as the denominator. If no defensible nonempty universe
exists, report the blocker instead of claiming that G2 is implemented.

## 5. Aggregate business coverage logarithmically

Let E be the ensemble and F the fixed, nonempty set of selected snapshot
states and temporal motifs. For each f, count the number of distinct trace
positions in E whose trace satisfies f at least once: n_f(E).

    g_f(E) = log(1 + n_f(E)) / log(1 + |E|)
    BusinessCoverage(E) = sum(g_f(E) for f in F) / |F|

Define the score as zero for an empty ensemble. Each feature has equal
weight; repeated hits in one trace contribute only one to its count.
A feature present in more traces gains diminishing marginal credit for
a fixed ensemble size. Use detector registries or equivalent dispatch
that supports the target's arbitrary feature names; do not hardcode the
Library motif names. Require a fixed nonempty feature set. Report feature
hits and per-feature trace counts.

## 6. Implement final G2 ranking

Use the source-validated 50/50 split as the initial transfer configuration:

    G2(E) = 100 * (0.5 * BusinessCoverage(E) + 0.5 * CTD(E))

Both components are normalized to [0,1] before combining. If the CTD
implementation returns a percentage, normalize it exactly once. Treat
different feature weights, ablation, or target-specific tuning as separate
experiments; do not optimize against target faults or assume 50/50 is
universally optimal.

Expose `rankingFunction(ensemble)` as the default Provengo entry point,
following the target project's convention. Keep event processing, the
target-specific feature and CTD definitions, aggregation, and final formula
clearly separated. Preserve the reference's Rhino compatibility constraints
when applicable: use single-pass local state and avoid per-event snapshot
cloning with Object.assign (a documented Rhino hang). Check loop bindings,
state isolation, supported syntax and actual Provengo execution. Make ranking
deterministic and side-effect free: no file writes, SUT calls, random choices,
or generator changes during scoring.

## 7. Validate and deliver

Separate ranking correctness (detectors, coverage math, actual CLI execution)
from predictive validity (whether higher-ranked ensembles detect more faults
than a comparator). Only the first belongs to this skill. Independent
evaluation on held-out faults must follow a frozen protocol.

Use explicit fixtures with independently calculated expected detector
results and scores. Example for a hypothetical two-feature set, a 4-unit CTD
universe, and a 3-trace ensemble (not a target-system claim):

- Feature A occurs in 2 traces; feature B in 1 trace. Repetitions within
  either trace do not change its count.
- BusinessCoverage = (log(3)/log(4) + log(2)/log(4))/2.
- Three unique CTD units hit; CTD = 3/4.
- G2 = 100 * (0.5 * BusinessCoverage + 0.5 * CTD).
- Removing a duplicate CTD occurrence leaves CTD unchanged. Reordering the
  traces leaves the score unchanged, whereas reordering events *within* a
  trace may change a temporal motif.

Test only the ranking observer on these planned events; do not query the
SUT while scoring.

- Validate each detector on explicit positive, negative, malformed,
  identity, repeated-event, and lifecycle cases where applicable.
- Test CTD classification and universe membership for all supported classes;
  confirm unique coverage, expected rejections, and diagnostics.
- Test aggregation and score for an empty ensemble, no hits, partial hits,
  full coverage, repeated hits, multiple traces, and equal feature weights.
  With fixed nonempty feature/universe definitions, verify scores in [0,100].
- Verify state isolation between traces and repeatable results for the same
  ensemble. Check that the model's real sampled event schema matches the
  detector assumptions.
- Run syntax/unit tests and a small Provengo sample/ensemble smoke test using
  the authorized clean model only. Do not use target fault-detection outcomes
  for validation or feature selection. Report any skipped tests honestly.
- Deliver the target `meta-spec/ensemble-code.js`, its tests, and a concise
  feature/CTD design record containing predicate definitions, universe,
  assumptions, reachability, selection reasons, and validation results.
  Do not commit, push, or merge unless requested.

### Required ranking-design record

Write `ranking-design.md` with the following information before evaluation:

| Field | Required information |
|---|---|
| Provenance | Frozen model revision, allowed reference revision, candidate-pool identity, budget, and seed if available |
| Snapshot features | Name, domain predicate, relevant event transitions, logical keys, rationale, reachable example, rejection/negative example |
| Temporal motifs | Name, ordered events, identity constraints, expected-outcome requirements, valid and invalid examples |
| CTD | For each operation: factors, classes, feasible combinations, classifier key, excluded/unknown combinations and rationale; fixed universe size |
| Aggregation | Feature set, counts per trace, normalization, equal feature weights, 50/50 starting weights and empty-ensemble behavior |
| Validation | Unit and CLI results, sampled-event evidence, repeatability, skipped checks and known limitations |
| Boundary | Verification of unchanged model/generator; no target mutants or detection results used in feature selection or weight tuning |

Report real execution results separately from fixture-only checks. If the
CLI is unavailable, return a provisional implementation and identify the
remaining runtime verification. Do not generate synthetic evidence while
claiming it came from the real model.

The independent evaluation phase will replay selected tests against the
seeded variants and measure detected faults. Freeze the ranking design
before that evaluation; record the version, model, pool, and test budget.
For a fair ranking comparison, use the same frozen candidate pools, ensemble
size, replay/oracle protocol and comparable selection budget; keep random
selection as an independent baseline when the experiment specifies it.
No fault labels may flow back into feature design or tuning in this transfer
experiment.
