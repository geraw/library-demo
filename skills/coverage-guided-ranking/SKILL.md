---
name: coverage-guided-ranking
description: Design and optionally calibrate adaptive coverage-guided ensemble ranking for a new REST API's existing Provengo model, using Library G2 as a fixed transfer baseline rather than a universal winner. Build snapshot states, temporal motifs, CTD and logarithmic aggregation; compare candidate weights using only authorized independent synthetic faults, then freeze the selected ranking. Adapt trace and selection budgets to measured saturation and computational cost using isolated synthetic calibration. Do not generate the underlying behavioral model or inspect hidden evaluation faults.
---

# Adaptive coverage-guided ensemble ranking

## Objective

Given an OpenAPI contract and an existing Provengo behavioral model, produce a
domain-specific `meta-spec/ensemble-code.js` that ranks candidate ensembles by
coverage-based proxies for fault-detection potential. The score is not a bug
count, an oracle, or a guarantee of fault detection.

The Library is a worked example. Transfer its methodology, not its entity
names, detector definitions, parameter classes, fixed universe size, or an
assumed universally optimal weighting. Retain G2 at 50/50 as a fixed transfer
baseline; learn a target-specific configuration only through a separate,
controlled calibration experiment.

## Inputs and boundaries

- Read the Library reference: `library/provengo/meta-spec/ensemble-code.js`
  in `geraw/library-demo` at reviewed commit
  `7f07502049c1f0ee439d0c41b1a1847e05b0d390`, or a supplied immutable equivalent.
  Consult its corresponding interfaces, DAL, stories and business rules only
  when necessary to understand the reference event contract and design.
- Read the exact frozen active OpenAPI from Skill 1 (the approved enriched
  version if used), interface layer, DAL, stories, and configuration. Identify
  versions and the actual event schema. Derive semantic rules only from the
  active contract; record unsupported/unknown semantics without implementing
  assumptions.
- If supplied, read an authorized general bug-family taxonomy as design
  inspiration. It must not contain the target's withheld fault descriptions,
  locations, reproductions, or labels. A family is not evidence of a target
  bug or an undocumented business rule.
- Do not inspect the independent evaluation variants, seeded evaluation fault
  definitions, their detection results, hidden oracles, or other artifacts that
  reveal withheld target faults. The only fault-bearing systems allowed in
  calibration are newly generated, separately authorized synthetic development
  variants described below. If access cannot be isolated, stop and request a
  clean input bundle.
- Do not alter the target's behavioral stories, generator, oracles or sampling
  probabilities to improve ranking. Test budgets may vary only within the
  approved experimental design or a separately documented exploratory sweep;
  compare methods at equivalent budgets. If coverage is unreachable because
  the model is incomplete, report that separately; do not silently change it.
  Use only the authorized clean system for smoke tests, if available.

## Execution setup and handoff gate

Read the target model's `model-handoff.md` produced by openapi-to-provengo.
Verify the frozen active contract and model revision, authorized input set,
trace event schema, supported operations and validation status (including the
Guided ESS gate). Inspect the pending-event audit, Guided ESS regressions
and multi-depth clean-SUT replay/correction history when available. If the handoff is
PROVISIONAL, use fixtures for preliminary observer work; an explicitly
authorized exploratory run on a provisional model must retain that status.
Do not proceed to final calibration or confirmation with unresolved model
defects that undermine ranking inputs or runtime oracles. If live validation
was not authorized or available, report model-only readiness as such.
Require a healthy development copy and actual execution evidence before
making fault-detection calibration claims. Route model inconsistencies back
to Skill 1 rather than changing the generator or weakening assertions.

Keep model files and sampling configuration unchanged. Use a separate
ranking work area or edit only the target meta-spec and ranking tests. Record
the model and candidate-pool identity before comparing selection methods.

Choose the experimental mode before running any calibration:
- **Fixed transfer:** use G2-style 50/50 on the target-derived coverage
  definitions. No synthetic faults or target-specific weight search required.
- **Adaptive calibration:** if explicitly authorized, organize the full
  development workflow: create an isolated synthetic development benchmark,
  validate the clean copy and variants, define budgets and splits, select
  and independently evaluate ensembles, consume aggregate tuning feedback,
  and refine the ranking within a predeclared search policy. The researcher
  need not supply a prepared mutant set. Use an isolated builder/evaluator
  role or process; see section 8 for prerequisites and fallback.

Keep the fixed G2 and random selection baselines in both modes for later
independent evaluation. Never claim the adaptive mode is better without results.

    frozen active contract + model event schema + optional family taxonomy
        |-- snapshot states + temporal motifs -> logarithmic business score
        |-- feasible parameter combinations   -> normalized CTD score
        -> fixed G2 baseline + predeclared candidate rankings
        -> correctness validation
        -> optional isolated synthetic benchmark construction
        -> predeclared trace, selection and computational budgets
        -> optional iterative synthetic development calibration
             propose -> validate -> evaluate -> diagnose -> refine -> repeat
             until the predeclared stopping rule or budget is reached
        -> freeze the tuning-selected candidate and confirm separately
        -> freeze final ranking and baselines
        -> independent evaluation (outside this skill)

Freeze the initial feature set, CTD universe, baseline formula, permitted
candidate search space, update policy, data splits, stopping criteria and
budgets before calibration. An adaptive candidate may change within this policy
using tuning evidence only; the fixed baseline must not change. Freeze the
selected configuration, test budget and selection policy before confirmation
or withheld evaluation. Compare ranking methods at matched budgets; improving
the number or length of tests is not itself an improvement in ranking.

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
of all fault-detection outcomes. Use the authorized family taxonomy only to
motivate contract-supported candidates, not to prescribe detectors or weights. Preserve rare meaningful features rather than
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
a match. Distinguish separate incarnations when identities are reusable.
Revalidate observations after authorized model revisions. A feature with
zero hits or variation on one pool is not necessarily globally unreachable;
distinguish semantics, model scope, trace length and finite-sample effects.
Track intervals or a finite-state observer within each trace;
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

## 6. Implement candidate ranking functions

Use the source-validated 50/50 split as a named fixed transfer baseline,
not as a predetermined winner. For the same target feature definitions and
CTD universe, implement the candidate family:

    R_w(E) = 100 * (w * BusinessCoverage(E) + (1-w) * CTD(E))
    G2(E)  = R_0.5(E)

Both components are normalized to [0,1] before combining. If the CTD
implementation returns a percentage, normalize it exactly once. An initial
predeclared grid for adaptive calibration is:

| Candidate | Business weight | CTD weight |
|---|---:|---:|
| CTD only | 0 | 1 |
| R20 | 0.20 | 0.80 |
| R35 | 0.35 | 0.65 |
| G2 baseline | 0.50 | 0.50 |
| R65 | 0.65 | 0.35 |
| R80 | 0.80 | 0.20 |
| Business only | 1 | 0 |

An optional, separately predeclared ablation may compare states-only business
coverage, motifs-only business coverage, and their equal-feature aggregate,
with the same weighting scheme and CTD universe. Do not introduce new
features, weight grids or ablations after seeing confirmation results.
Avoid empty feature groups: report unavailable candidates rather than
inventing scores. The grid is a recommended starting design, not a universal
parameter search. Subsequent rounds may refine the grid within the authorized
search space, without consulting confirmation or withheld evaluation outcomes.

Expose `rankingFunction(ensemble)` as the default Provengo entry point,
following the target project's convention. For fixed transfer use G2; for
adaptive calibration the entry point delegates to the selected frozen
configuration. Keep experimental variants and score breakdowns in the
separate comparison harness or clearly isolated experiment code. Keep event processing, the
target-specific feature and CTD definitions, aggregation, and final formula
clearly separated. Preserve the reference's Rhino compatibility constraints
when applicable: use single-pass local state and avoid per-event snapshot
cloning with Object.assign (a documented Rhino hang). Check loop bindings,
state isolation, supported syntax and actual Provengo execution. Make ranking
deterministic and side-effect free: no file writes, SUT calls, random choices,
or generator changes during scoring.

## 7. Validate ranking correctness

Separate ranking correctness (detectors, coverage math, actual CLI execution),
synthetic development calibration (optional, section 8), and independent
predictive evaluation on the withheld target faults (outside this skill).
Validate all predeclared candidates before calibration.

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
  Test the candidate weight endpoints (CTD-only and business-only), the
  50/50 baseline, and intermediate weights against hand-calculated scores.
  With fixed nonempty feature/universe definitions, verify scores in [0,100].
- Verify state isolation between traces and repeatable results for the same
  ensemble. Check that the model's real sampled event schema matches the
  detector assumptions.
- Run syntax/unit tests and a small Provengo sample/ensemble smoke test using
  the authorized clean model only. Do not use withheld evaluation fault outcomes
  for correctness validation, feature selection, or calibration. Report any skipped tests honestly.
### Scalable selection and score parity

Estimate the search space before selecting an optimizer: a pool of N
distinct trace positions and ensemble size k has C(N,k) possible subsets.
Use exact enumeration when feasible; for larger spaces use a supported
Provengo optimizer or a justified bounded approximate search. Document
algorithm, score-evaluation count, stopping rule, runtime, seeds if
supported and any lack of optimality guarantees. Compare candidates with
the same selection policy and equivalent computational budgets. Fix the
tie-breaking rule before evaluation, independently of fault outcomes
(e.g. deterministic order or predeclared seeded repetitions).

An offline scorer may avoid expensive CLI calls if it implements the
same ranking objective on the actual sampled event schema. Where possible,
precompute each trace's Boolean feature hits and distinct CTD keys and
aggregate them for candidate subsets. Preserve trace-position multiplicity,
feature/universe versions, normalization and state isolation. Verify the
optimized scorer against the direct implementation on independent fixtures
and actual sampled subsets at full precision within a justified numerical
tolerance. Run a feasible small-scale real-CLI comparison, allowing for
different equally optimal subsets. Reuse previous parity evidence only
for an equivalent algorithm, unchanged scoring implementation and event
contract; record tested scale and limitations. Rounded-score agreement
alone does not prove an untested large search is exact. Never report a
large-scale CLI run that was not executed.

## 8. Optional adaptive calibration using synthetic development faults

The objective is to estimate which coverage ranking is useful for this
domain without learning from the actual hidden evaluation faults. Synthetic
fault performance is a development proxy, not evidence of real target
fault-detection effectiveness.

### Build the independent synthetic benchmark

Use only an authorized general taxonomy and the frozen active target contract.
Select applicable families, e.g. parameter/validation, relationship and
cardinality constraints, incorrect lifecycle transitions, collateral state
changes, or incorrect response content. These are example families, not
mandatory faults or proof of actual bugs. Map families to the supported
operations and expected behaviors. CTD may help cover input-class faults;
snapshot states may expose relationship constraints; motifs may expose
lifecycle/order-dependent faults. Treat such associations as hypotheses to
test, not prescribed weights.

With explicit authorization, create a separate clean development copy or
a contract-faithful executable mock with the same externally observable API.
An isolated builder may use an explicitly authorized clean implementation;
without such access, construct a mock from the frozen contract only. The
ranking agent must not learn undocumented target behavior from implementation
access or from mock design choices.
A mock must implement enough of the contract's state and response semantics
for the unchanged model and oracles to run; validate the healthy version
first. Do not inspect withheld target mutants to construct it.
For a large API, map supported operation groups, relationships and lifecycle
dependencies to applicable fault families. Choose a documented, diverse
synthetic benchmark within budget; do not inflate the count by generating
near-duplicates or prefer only easy-to-detect fault operators. The benchmark
is a finite development proxy, not a sample known to represent all real faults. If no clean
development copy or adequate mock is available, use the fixed-transfer mode
and report why adaptation could not be performed.

Create independently specified synthetic variants, preferably one meaningful
fault per variant. Derive fault operators from the applicable families and
contract-supported effects (e.g. omit a documented validation, allow a
forbidden relationship, incorrectly preserve or remove state). Document fault
id, family, contract evidence, intended semantic deviation, creation seed or
revision, and whether the variant builds and starts. Keep code and artifacts
separate from the clean and evaluation SUTs; never change the frozen model
or its oracles to make a synthetic fault detectable. Exclude only proven
invalid/equivalent variants or infrastructure failures under a predeclared
rule; retain undetected, viable variants in the denominator. Avoid constructing
faults expressly from the ranking detectors or known trace hits.

Validate each eligible synthetic fault independently of ranking using a
directed contract witness or equivalent check: the healthy copy should
pass and the variant should exhibit the intended contract violation.
Use basic unrelated smoke tests to check viability. Keep witnesses,
sources/diffs and exact fault descriptions private; never insert witnesses
into random candidate pools. A missing hit in generated traces is not
evidence that a fault is equivalent. Apply predeclared exclusions and
document undecidable cases without silently dropping difficult faults.

### Autonomous workflow with isolated roles

When adaptive calibration is authorized, initiate independent benchmark
construction and evaluation rather than requiring prepared mutants from
the researcher. Maintain demonstrable information boundaries:

- The builder creates and validates synthetic variants without ranking
  outcomes, candidate selection or access to withheld target faults.
- The evaluator holds the private manifest, witnesses, tuning/confirmation
  split and per-fault records; runs supplied frozen ensembles with the
  independent oracle and returns only authorized aggregates. Confirmation
  outcomes are sealed until the candidate and evaluation policy are frozen.
- The ranking agent receives counts, eligible denominators, clean-control
  and replay diagnostics and uncertainty, not individual fault identities,
  source, witnesses or raw per-mutant traces. Family-level results are
  optional only when authorized and sufficiently aggregated to avoid
  exposing individual synthetic fault signatures.

Where supported, orchestrate the builder/evaluator through isolated agents,
processes or restricted interfaces with narrowly scoped input/output
bundles. Do not claim blindness or isolation if roles share unrestricted
access to private artifacts or a conversation containing exact fault
details. If isolation, permissions or automatic handoff are unavailable,
request a researcher-run evaluator and exchange aggregate-only results.
If credible calibration cannot be completed, retain fixed transfer;
never bypass an approval or reveal hidden evaluation information to
automate the loop.

Define a machine-readable evaluation request/result contract before
execution. The request identifies the frozen model, pool and subset/trace
hashes, candidate, budget, partition label, oracle protocol and run ID.
The response echoes those identifiers and gives eligible fault count,
distinct confirmed contract violations, differential/prefix sensitivity
counts if applicable, clean matched/checkable events, assertion scope,
replay failures/incomplete runs, and actual cost. Validate response
completeness and identifiers before consuming it; do not treat missing
results as zero or expose private fault-level records. Preserve the
exchange history for audit and restart. Report skipped or unverified
metrics rather than fabricating them.

Before any ranking run, partition synthetic variants into tuning and
confirmation sets, separating near-duplicate operators and scenarios
(and families when feasible). Use multiple independent candidate-pool
replicates; keep confirmation pools separate from development pools when
possible. Record the split, pool revisions, and permissions. Do not expose
confirmation outcomes during tuning or repeatedly reuse them to select
features. If the available synthetic benchmark is too small for a credible
split, report the limitation and retain G2 as the default.

### Design a scalable trace and selection budget

Choose budgets from the target's supported interactions and measured
runtime/storage costs, not a fixed number learned from a pilot system.
For a large API, run a bounded feasibility sample to inspect actual event
size, generation time, replay cost, operation/relationship groups, rare
lifecycle paths, coverage variability and missing reachability. Do not
change generation to favor a ranking.

Before fault feedback, predeclare:
- Several relevant trace depths (short interactions and longer dependency
  or lifecycle sequences where justified). Record actual trace lengths and
  REST request counts, not only nominal maximum depth.
- Independent random candidate-pool replicates per depth, pool sizes,
  supported seed information, generation limits and stored trace hashes.
  Reserve separate confirmation pools and confirmation faults.
- Several ensemble sizes or request budgets, including a constrained
  budget and a larger reference budget. Compare all methods at identical
  sizes, depths and pools; if actual request costs vary materially, use an
  explicitly matched request-budget comparison with equivalent constraints.
- Candidate and feature search space, exact or approximate optimizer,
  random baseline replicate count, and maximum time, disk/memory, replay
  requests, score evaluations and rounds. Estimate computational cost in
  advance. Preserve candidate pools and results before releasing verified
  disposable temporary files.

Choose the primary test budget and metric beforehand, or predeclare a
budget-selection policy and report stratified results. Do not adopt a
universal ensemble size, depth, pool size, synthetic fault count or weight.
An additional budget sweep prompted by tuning results must be within the
approved policy or separately approved and recorded as exploratory before
execution. Never retrospectively describe its selected budget as
prespecified. Keep confirmation sealed. Different subset sizes drawn from
one pool are not independent pool replicates.

### Compare consistently on the development partition

- Fix the common random trace pools generated by the unchanged Skill 1 model,
  ensemble size, candidate-selection algorithm and search budget, replay
  budget, clean reset/isolation protocol, and fault oracle. Compare all
  candidates and random selection on identical pools and equivalent budgets;
  repeat stochastic selection with prespecified seeds/replicates. Do not
  insert Guided ESS sequences into the random candidate pools.
- Replay selected ensembles on the healthy development copy first; verify
  contract-derived checks, then replay the same unchanged ensembles on
  synthetic variants, resetting each independent trace/run as specified.
  Use the same independent runtime oracles for all candidates. A variant
  detection is a contract violation with a passing corresponding clean
  control, not merely a high score, arbitrary HTTP error or any raw
  clean-versus-mutant response difference. Treat unspecified response
  differences as a separate differential metric. Normalize nondeterministic
  values only according to a justified, predeclared rule.
- Record executed/checkable events, assertion scope, first clean-control
  expectation mismatch per trace, infrastructure failures and root causes.
  A clean-control mismatch can invalidate subsequent expectations. Do not
  credit downstream divergences as confirmed contract violations merely
  because a mutant differs. Route systematic model inconsistencies to
  Skill 1. For an explicitly authorized provisional analysis, predeclare
  a prefix sensitivity metric: differences strictly before the first clean
  mismatch (or in traces without a mismatch) versus those at/after it.
  This is a differential sensitivity result, not necessarily a contract
  violation or a valid full trace. Report full-clean-trace outcomes and
  prefix sensitivity separately. Do not drop poorly performing ensembles,
  silently exclude invalid paths, or change eligible fault denominators
  inconsistently. Handle incomplete replays using the same predeclared
  policy for every candidate. No final readiness claim when unresolved
  defects undermine model semantics or oracle validity.
- Predeclare the primary metric (e.g. mean distinct eligible synthetic
  faults detected per ensemble, with the denominator and replication count)
  and tie-breakers (prefer the simpler G2 baseline for ties). Record per-family
  counts, variance across replicates, incomplete runs and uncertainty.
  Select weights using tuning outcomes only; selection must not depend on
  confirmation or hidden evaluation outcomes. Report paired per-pool
  differences against fixed G2 and Random, strata by depth and budget,
  and uncertainty across independent pools. Do not treat overlapping
  random subsets or repeated sizes on one pool as independent replications.
  Report detection efficiency as distinct faults detected per trace and
  per actual REST request, alongside matched-budget detection counts.
  A mean difference or pooled standard deviation alone does not establish
  statistical significance.
### Random baseline and saturation diagnostics

At each matched depth, budget and pool, use randomly selected ensembles
with predeclared replicate counts and recorded subset identities/seeds.
Full enumeration of structural coverage does not give an exact random
fault-detection baseline. Exact subset detection averages from cached
per-trace outcomes are valid only if every needed trace was independently
replayed under the same reset/oracle protocol, ensemble detection is the
union of trace detections, and the same eligibility/clean-control policy
applies. Verify the assumption and cache against direct replay. Otherwise
evaluate random ensembles directly. Distinguish exact finite-pool
distribution from sampled estimates and uncertainty across independent
pools.

Inspect score variation (business/CTD), eligible fault detections and
random baseline differences at matched test budgets. Suspect saturation
if candidates and random ensembles detect nearly the same faults despite
structural score differences, or additional tests find few new faults.
A local plateau is not proof that no other faults are reachable. Diagnose
benchmark diversity and size, oracle limitations, model reachability,
trace depth, budget and non-discriminating features separately.

When the approved budget policy permits, test smaller ensembles or matched
request budgets to reveal ranking differences hidden by saturation; if
reachability is insufficient, evaluate justified deeper pools within
budget. If not predeclared, seek approval for an exploratory budget sweep.
Keep identical pools for matched subset-size comparisons and independent
pools for replication. Report detection-versus-cost curves and the minimum
tested budget reaching a prespecified target where applicable. Do not
assume that greater depth or larger ensembles always improve ranking.
Do not force a winner when all candidates match; structural score
improvement is not evidence of predictive validity.

### Iterative ranking validation and refinement loop

This is a development feedback loop, not a single grid search. Before round
one, specify a primary metric (such as mean distinct synthetic faults found
per ensemble), the minimum useful improvement over fixed G2, desired
performance if justified, stability across repeated pools/seeds, and a maximum
number of rounds, candidate evaluations or replay/time budget. Define a
plateau rule (e.g. no meaningful improvement over a prespecified number of
rounds). Ask the researcher to approve these settings or explicitly record
the proposed defaults; do not assert a universal "good enough" threshold.

For each round, on the tuning split only:

1. Propose candidate configurations. Start with the fixed G2 and random
   baselines and the initial weight grid. In later rounds explore refinements
   (e.g. intermediate weights near promising candidates, or preauthorized
   states/motifs ablations). Optional feature changes must be contract-grounded
   and within the predeclared policy; never encode a synthetic fault signature
   as a detector. Keep the original G2 baseline, feature definitions and
   CTD universe for the baseline unchanged. If the adaptive candidate changes
   feature sets, versions and denominators must be explicit, and distinguish
   weight-only gains from joint feature/weight search.
2. Validate each new configuration's detector/classifier, normalization,
   determinism, and range. Reuse the frozen actual model, pools and oracles.
3. Select ensembles and replay them against the same eligible synthetic
   tuning variants using the same clean-control and per-candidate budgets.
   Measure actual detection, not only ranking scores. Record candidates,
   selected traces, seeds, complete and incomplete runs and results.
4. Diagnose weak performance from tuning results (authorized aggregate
   family evidence, missing reachable interactions, redundant/rare coverage,
   weight trade-offs, budget saturation and test-cost efficiency). If
   saturation obscures differences, apply the predeclared budget policy or
   propose a separately approved exploratory sweep before changing weights.
   If coverage scores vary but detection does not, do not search weights
   indefinitely: consider preauthorized contract-grounded feature
   ablations/refinements, or stop under the plateau rule. Refine the ranking
   only, not the model or oracle. If the
   model prevents a needed contract-supported interaction, report this to
   Skill 1; do not silently modify it during calibration. Any authorized
   revised model requires a fresh versioned comparison and pool generation.
5. Keep the best supported incumbent under the predeclared primary metric,
   stability and tie-breaking rule; retain unsuccessful rounds as well.
   Continue if the result is not yet good enough and budget remains.
   Automate the next proposal, validation, selection, isolated evaluation
   and aggregate analysis where permissions and role separation allow.
   Keep a versioned experiment log; checkpoint model/pool hashes, candidate
   settings, results and decisions to resume safely after interruptions.
   Stop when the predeclared performance/stability criterion is satisfied,
   when the plateau criterion is met, or when any budget limit is reached.
   Do not keep searching until a lucky run passes; if data are too noisy or
   no candidate is convincingly better, report that and retain fixed G2
   as the default unless the prespecified selection rule supports another.

Record the iteration history and exact reason for stopping. Do not expose the
synthetic confirmation partition or any independent evaluation faults during
this loop. Repeated tuning can overfit even synthetic faults, so confirmation
is required to assess whether a candidate generalizes beyond the tuning set.

### Confirm once and freeze

- Freeze the candidate selected on tuning, including its features, weights,
  ensemble/request budget, optimizer and tie rule. Evaluate it, G2 and
  Random once on the separate synthetic confirmation partition and reserved
  pools with identical budgets and the prespecified protocol. Disclose any
  exploratory budget selection and its implications for interpretation.
  Before running, define a conservative acceptance rule, e.g. retain the adaptive candidate only if its confirmation result
  improves the primary metric over G2 and the data support the conclusion;
  otherwise retain G2 and report uncertainty. Do not use confirmation to
  search for a second winner. Retain the tuning-selected configuration and
  all results for audit regardless of final acceptance.
- Record the final ranking, exact weights, chosen feature set, CTD universe,
  code/version, development and confirmation results, and unchanged model
  and candidate-pool revisions. Freeze before independent evaluation. If
  calibration is not authorized, incomplete, or unreliable, explicitly
  report fixed G2 transfer rather than claiming a target-specific winner.

## 9. Deliver and hand off

Deliver the target `meta-spec/ensemble-code.js`, its tests, a concise
feature/CTD design record, and when applicable the isolated synthetic
calibration harness, benchmark summary, frozen split record, round-by-round
comparison metrics, stopping and selection decisions. Keep the detailed
fault manifest, source, identities, witnesses and private replay results in
the evaluator's restricted deliverables, not the ranker's output bundle.
Keep the production entry point clean and deterministic; do not include
mutant code or replay procedures in scoring. Do not commit,
push, or merge unless requested.

### Required ranking-design record

Write `ranking-design.md` with the following information before evaluation:

| Field | Required information |
|---|---|
| Provenance | Frozen model revision, allowed reference revision, candidate-pool identity, budget, and seed if available |
| Snapshot features | Name, domain predicate, relevant event transitions, logical keys, rationale, reachable example, rejection/negative example |
| Temporal motifs | Name, ordered events, identity constraints, expected-outcome requirements, valid and invalid examples |
| CTD | For each operation: factors, classes, feasible combinations, classifier key, excluded/unknown combinations and rationale; fixed universe size |
| Aggregation | Feature set, counts per trace, normalization, equal feature weights, fixed 50/50 baseline, selected weights and empty-ensemble behavior |
| Calibration | Fixed transfer or adaptive; authorized taxonomy, eligible benchmark and exclusion summary, healthy-control checks, tuning/confirmation split, initial grid and allowed refinements, per-round candidate configurations and metrics, incumbent history, budget and stop criteria/reason, selection/acceptance rule, confirmation results and limitations; private fault manifest stays with evaluator |
| Experimental budgets | Actual depths and REST request counts, pool sizes/hashes and independent replicates, ensemble/request budget grid, prespecified versus exploratory decisions, exact/sampled random baselines, search/generation/replay costs and seed support |
| Selection implementation | Exact or approximate optimizer, search-space estimate, tie policy, evaluation budget, real CLI/offline parity evidence and limitations |
| Detection validity and efficiency | Clean assertion scope and first mismatches, contract violations versus differential/prefix-only metrics, eligible denominator and failures, paired G2/Random comparisons, budget/depth strata, detection-versus-cost and saturation evidence |
| Automation boundary | Authorized builder/evaluator/ranker roles and verified isolation, independent witness validation, aggregate-only feedback, sealed confirmation, checkpoints and manual handoffs where needed |
| Validation | Unit and CLI results, sampled-event evidence, repeatability, skipped checks and known limitations |
| Boundary | Verification of unchanged model/generator and oracles; synthetic development isolated from withheld evaluation variants, no hidden fault information used; freeze ranking before evaluation |

Report real execution results separately from fixture-only checks. If the
CLI is unavailable, return a provisional implementation and identify the
remaining runtime verification. Do not generate synthetic evidence while
claiming it came from the real model.

The independent evaluation phase will replay selected tests against the
seeded variants and measure detected faults. Freeze the ranking design
before that evaluation; record the version, model, pool, and test budget.
For a fair ranking comparison, use the same frozen candidate pools, ensemble
size, replay/oracle protocol and comparable selection budget; keep random
selection and fixed G2 as independent baselines alongside the selected adaptive
ranking. No withheld evaluation fault labels or results may flow back into
feature design, tuning, synthetic fault creation, or selection. Report whether
adaptation improves independent fault detection only after that evaluation.
