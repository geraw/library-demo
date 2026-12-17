# Stage 3.7: Proposed Sampling-Policy Methodology for B3 (and B2) — PROPOSAL ONLY, NOT EXECUTED

**Status: nothing in this document has been run.** No pool was generated or modified, no
experiment was launched, `pool_1_plus_b3.json` from Stage 3.6 is left exactly as it was (a
disclosed, now-superseded artifact — not deleted, not referenced as part of the methodology going
forward). This is a proposal for the user to approve, reject, or amend before any further action.

## 0. Scope: this applies to B2 as well as B3

The user's instruction named B3 only. But B2 has the **identical** problem: a real, validated,
live-SUT-confirmed trigger (Stage 3's 3-book handoff chain) with **0/620** natural occurrences in
the full corpus (`STAGE_3_5_B2_INTEGRATION.md`). Stage 3.5 resolved B2's *detector* correctness but
never addressed B2's *rarity*, and no ad-hoc pool-splicing was ever done for B2 either (unlike
B3's now-superseded `pool_1_plus_b3.json`). Whatever policy is approved for B3 has an equally
strong case for B2, for the same reason and with the same evidence shape. **This proposal covers
both and asks the user to confirm scope** (see Decision Points at the end).

## 1. The exact mechanism

### 1.1 What "the general candidate-generation process" currently is

Confirmed directly from `phase_4_final_validation/reports/INDEPENDENT_POOL_GENERATION.md`: every
pool in this campaign, without exception, is produced by

```
provengo.bat --batch-mode sample --overwrite --size 10 --max-length 80 -o <path> .
```

run against the real, unmodified Provengo model. There is **no `--seed` flag, no weighting
flag, no guided-sampling mode** in this CLI — trace diversity comes entirely from the Provengo
BThread scheduler's own internal nondeterministic choices. There is no existing lever in the real
tool to bias it toward producing the B3/B2 choreography more often. This is why both chains were
found to occur 0 times across 620–1,573 real traces: they are valid but statistically deep
executions that undirected sampling essentially never reaches.

This means "incorporate B3-triggering behavior into the general candidate-generation process"
cannot mean modifying `provengo sample`'s own behavior (that would mean touching the protected
model, explicitly forbidden). It has to mean: **build a separate, documented, parameterized
generator that produces additional candidate traces satisfying the B3 (or B2) trigger shape, and
mix a known quantity of its output into the same population that natural `provengo sample` traces
are drawn from, before pools are drawn.** This is exactly what the user's 6-step workflow
describes, and it is the only mechanism available that doesn't touch the model.

### 1.2 A critical format problem, confirmed, not hypothesized

I checked how the real feature extractor actually detects the two currently-retained state
features (and the three removed ones, and the two Phase-9 "new" ones) — `extract_pool_features.js`
lines 36/43/71:

```js
if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" &&
    STATE_FEATURES.indexOf(event.data.value) !== -1) hit.add(event.data.value);
```

These are **not** derived from REST call content. They are explicit `Ctrl`/`marker` events the
real Provengo BThread program itself emits internally when it recognizes one of the five original
state-feature conditions becoming true during a live `sample` run. A hand-built REST-only sequence
(which is exactly what both existing B3 and B2 candidate traces are — built via
`fault_oracles.Client`, bypassing the Provengo engine entirely) **cannot** emit these events,
because nothing is running the actual BThread program that would emit them. This is confirmed, not
guessed: Stage 3.6's own splicing report shows the standalone B3 trace scored `false` on **all
five** original state features once run through the real extractor, for exactly this reason.

CTD-unit scoring, by contrast, **is** computed from raw REST call data (`event.data.lib` /
`event.data.verb` directly), so it works correctly on hand-built REST sequences with no
discrepancy — the B3 trace's real `6/26 CTD units hit` is a trustworthy number.

**Consequence for the generator design:** if the B3/B2 generator keeps producing bare-REST
traces (as the two existing hand-built scripts do), every seeded candidate will *always* read
`false` on all five original state features (and both Phase-9 state features, which are also
`Ctrl`/`marker`-based — need to verify, flagged as an open check below) **regardless of its true
business content**, for a generation-format reason that has nothing to do with the fault itself.
That is not a fairness problem between Ranking Functions (every function sees the same honestly-
computed, if structurally depressed, feature vector) — but it **is** a systematic handicap against
*any* Ranking Function that weights the currently-retained State Features heavily, independent of
that function's actual skill at finding real faults. A Ranking Function that is otherwise strong
could under-select the seeded trace purely because its state-feature channel is artifactually
zeroed, not because the trace is genuinely low-value.

**Recommendation:** before generating any seeded candidates for real, verify whether the two
Phase-9 features are also `Ctrl`/`marker`-gated (quick check of `advanced_feature_evaluator.js`'s
detection logic, not done in this read-only pass) and, if so, either (a) accept and disclose the
state-feature-zeroing as a known, bounded artifact of the generation method — defensible, since
CTD scoring still works and the trace is not "worth zero" overall — or (b) invest in a harder but
cleaner generator that drives the real Provengo model through a **constrained/guided** sample
(if the CLI or model supports directing specific bthread choices at all — not yet investigated,
would need its own scoping) so seeded traces emit genuine markers like natural traces do. Option
(a) is far cheaper and is what this proposal assumes by default; option (b) is flagged as a
possible higher-fidelity alternative if the user wants it investigated before approving.

### 1.3 Concrete generator design (assuming option 1.2(a) — REST-built, CTD-only-scored)

Generalize the two existing hand-built scripts (`b3_deferred_repair_chain.py`,
`b2_three_book_chain.py`) from "one fixed sequence" into parameterized families:

- **B3 generator**: re-run the same validated choreography (shim-hold deletion while a user is
  pinned → unpin → repin → unpin again → delete the stale-repaired hold) with randomized entity
  identities (different user/book id assignments drawn from the pool's own id space) and randomized
  placement/count of *harmless filler* REST calls interspersed between the structurally-required
  steps (e.g., an uninvolved third user creating/returning unrelated books), so that generated
  candidates are not byte-identical copies of each other and exercise somewhat different CTD-unit
  combinations.
- **B2 generator**: same approach applied to the validated 3-book handoff-chain shape (randomize
  which books/users fill the roles, vary filler-action placement).
- Both generators must preserve every `expectedResponseCodes` constraint exactly as the existing
  validated scripts already do (confirmed legitimate, non-rejected API usage) — this is a hard
  requirement carried over unchanged, not something this proposal is relaxing.
- Output format: identical bare `{"data": {...}}` event array already used by the two existing
  standalone trace files — already confirmed compatible with every real downstream consumer
  (extractor, v3/v4 evaluator, all fault adapters) in Stage 3.6's own verification.

This is a bounded, scoped engineering task (extend 2 existing ~100-line scripts into parameterized
generators with a documented random-parameter space), not a new research direction.

## 2. The documented sampling policy — a concrete proposed ratio

### 2.1 The actual design this maps to

The user's step 5 ("mix into the general population" then "generate fresh independent pools
randomly from that shared population") describes a **two-stage sampling design**:

1. Build one shared **candidate population** `P` per experimental run, consisting of
   `N_natural` traces produced by ordinary `provengo sample` plus `N_seeded` traces produced by
   the new generators (split between B3-seeded and B2-seeded, if both are in scope).
2. Draw each of the pre-registered fresh pools (10 traces each, per the existing convention) as an
   independent random sample **without replacement** from `P`.

This is a real, standard two-stage design (stratified population → simple random sampling of
fixed-size pools) and is straightforward to implement and freeze.

### 2.2 Recommended seeding fraction, with the trade-off made explicit

Let `r` = the fraction of the shared population `P` that is seeded (B3+B2 combined, or per-fault
if split). For a pool of size 10 drawn without replacement from a large population, the
probability that a given pool contains **at least one** seeded-B3 trace is approximately
`1 - (1-r_B3)^10` (binomial approximation, accurate when `P` is large relative to 10, which it will
be — the natural-trace side alone already has 1,573+ traces across this campaign's history, and
this proposal is about the shared population feeding *fresh* pools specifically, so the exact
`N_natural` for that batch is a Stage-4 parameter, not decided here).

| `r` (seeded fraction) | P(pool of 10 has ≥1 seeded trace) |
|---|---|
| 2% | ~18% |
| 5% | ~40% |
| 10% | ~65% |
| 20% | ~89% |
| 50% | ~99.9% |

**Recommendation: `r = 10%` per fault family (so 10% B3-seeded + 10% B2-seeded if both are in
scope, i.e. 20% of the shared population is seeded in total, 80% purely natural).** Reasoning:

- At `r=10%`, roughly 65% of fresh pools will contain at least one genuine opportunity for that
  fault, and ~35% will not — detection becomes a real, variable, informative random outcome across
  pools rather than either "always available" (which would make every pool read DETECTED or
  NOT_DETECTED and never NOT_APPLICABLE again — a change in the outcome distribution's character
  that itself needs disclosing) or "essentially never available" (back to the original problem).
- A rate below ~5% keeps "opportunity" rare enough that a modest pool count (10–15, this
  campaign's standing convention) might draw mostly pools with zero opportunity, reproducing the
  original problem with extra engineering effort and no real benefit.
- A rate above ~20-30% starts to make the *presence* of the opportunity close to guaranteed every
  run, which shifts the scientific question away from "can this Ranking Function's candidate
  population even contain this fault's trigger" (closer to true today) toward "does this Ranking
  Function prefer this trace when it's basically always there" — a different, narrower question
  the user did not ask for, and one that risks being read as giving the fault an inflated
  importance relative to its real rarity in the business-logic's natural behavior.

This is a judgment call, not a derived optimum — the user should treat `10%` as a concrete
starting proposal to approve, lower, or raise, not a proven-correct number.

## 3. Statistical implications

1. **Per-pool "opportunity" becomes a disclosed random variable, not a constant.** Future
   per-fault reports must add a column distinguishing, for each pool, whether a seeded-B3 (or
   -B2) trace was actually present in that pool's drawn population — "NOT_APPLICABLE because the
   fault's precondition genuinely wasn't in this pool's candidates" must remain distinguishable
   from "NOT_APPLICABLE despite a seeded candidate being present but not selected" versus
   "NOT_DETECTED after being selected." This is a genuine addition to the six-status bookkeeping
   this campaign already tracks carefully — not a replacement of it.

2. **Ranking-Function comparisons on B3/B2 specifically inherit a confound the other 13 faults
   don't have**: a function's apparent skill at detecting B3/B2 now partly reflects how well that
   function's scoring formula happens to align with the *one engineered trace shape* the generator
   produces (e.g., its specific CTD-unit profile, and its structurally-zeroed state-feature
   vector per §1.2), not a function's general fault-finding ability. This is not an unfairness
   between functions (all functions see the identical candidate set, computed by the identical
   unmodified scoring code) — but it is a real interpretive caveat that should be stated
   explicitly wherever B3/B2 results are reported standalone, and arguably argues for **not**
   over-weighting B3/B2's specific detection counts in any aggregate "best Ranking Function"
   verdict, relative to the 13 faults with purely natural opportunity.

3. **The existing paired-pool methodology is not broken by this** — pools remain the same shared,
   identical unit across all Ranking Functions (this was already true structurally before and
   remains true), so paired comparisons, confidence intervals, and the whole statistical
   machinery this campaign has used throughout still apply unchanged. What changes is only the
   *composition* of the candidate population feeding the pools, which must be disclosed as a
   methodology detail, the same way pool count and generation command are already disclosed in
   every phase's reports.

4. **A specific new disclosure requirement**: any future report presenting an overall "N of 14/15
   faults detected" headline number should footnote which of those N faults had seeded vs.
   purely-natural detection opportunity in the specific pools used, so a reader (Gera, Yehoshua, a
   future reviewer) isn't misled into reading "14/15" as 14 faults under identical natural-rarity
   conditions.

## 4. Fairness verification plan (before trusting any resulting experiment)

Building directly on the structural check already done in Stage 3.6's (now-superseded)
pool-splicing work:

1. Re-confirm (already true, verified in Stage 3.6): every real selection script
   (`select_ensemble*.py`, `ctd_sensitivity.py`) reads candidate-universe size dynamically from
   `extraction["poolSize"]`, never hard-codes `10` — so a pool with `poolSize: 10` drawn from the
   mixed population is structurally indistinguishable, at the code level, from a pool drawn
   entirely from natural traces. This guarantee carries over unchanged to the two-stage design.
2. **New check needed** (not yet done, proposed for Stage 4 or whichever stage executes this):
   confirm the pool-drawing script itself does not leak any seeded/natural label to the selection
   or scoring step — the mixed-population sampler should write out ordinary pool JSON files
   indistinguishable in structure from a pure-`provengo sample` pool, with the seeded/natural
   origin tracked only in a side-channel manifest used for later analysis, never consumed by
   the Ranking Functions or their scoring code.
3. **New check needed**: verify every Ranking Function is run against the *same drawn pools* (not
   independently re-drawn per function) — this has been this campaign's standing practice
   throughout (shared pools, multiple functions evaluated against each), so this is a
   re-confirmation, not a new requirement, but should be explicitly re-asserted in whichever
   stage's integrity report executes this.
4. **New check needed**: spot-check a handful of drawn pools to confirm seeded traces, when
   present, are selectable (pass whatever validity gating the selection scripts apply, e.g. trace
   well-formedness) with the same success rate as natural traces — i.e. the generator's output
   isn't accidentally excluded by some existing validity filter in a way that would make the
   seeded fraction `r` a dead letter in practice.

## 5. Reproducibility and documentation requirements

Consistent with this campaign's established "freeze before observing results" discipline
(`frozen_config.json` pattern used in Phase 4/6), the following must be fixed and hashed **before**
any fresh pool is drawn or any outcome observed:

- Generator script version/hash for both the B3 and B2 generators (if both in scope).
- The generator's random-parameter space definition (which entity-id ranges, which filler-action
  templates, how many variants are pre-generated into the seeded pool before population-mixing).
- `N_natural` and `N_seeded` (or equivalently `r`) for the shared population, and whether `r` is
  applied per-fault (separate B3 pool + B2 pool at `r` each) or jointly.
- The random seed / process used for (a) generating the `N_seeded` variants and (b) drawing each
  fresh pool from the shared population — note the real `provengo sample` CLI itself still has no
  seed flag (confirmed in §1.1), so "independence" for the natural-trace side continues to rely on
  post-hoc hash-based verification exactly as Phase 4 already does; only the *population-mixing
  and pool-drawing* step (which is new research-layer code, not the Provengo CLI) can and should
  use an explicit, documented seed.
- Final pool count for this experiment and the stopping rule, exactly as every prior phase's
  protocol has specified.

## 6. Alternative if seeding is rejected

If the user prefers not to approve any seeding mechanism at all: B2 and B3 remain exactly where
Stage 3.5/3.6 left them — correctly wired, oracle-validated, regression-clean, but will report
`NOT_APPLICABLE` on essentially every pool drawn from purely natural `provengo sample` traces,
since both are confirmed to occur at a real rate of 0 in the 620–1,573-trace corpus observed so
far. This is a fully valid, honest, if less informative, outcome — a true statement about how
rare these specific exploitable choreographies are under the model's natural behavior, and it
would mean B2/B3's practical contribution to any future Ranking-Function comparison is "always
available in principle, essentially never available in practice; cannot currently be used to
discriminate between Ranking Functions." That is itself a defensible scientific conclusion, just a
narrower one than seeding would allow.

## Decision points for the user

1. **Scope**: apply this methodology to B3 only (as literally requested), or to both B3 and B2
   (since they have identical evidence shapes)?
2. **Seeding fraction `r`**: approve the proposed `10%` per fault family, or specify a different
   value?
3. **Format trade-off (§1.2)**: accept the cheaper REST-only generator with disclosed,
   structurally-zeroed state-feature scores for seeded traces (default assumption of this
   proposal), or request investigation into a harder, higher-fidelity guided-sample mechanism
   that would let seeded traces emit genuine state-feature markers?
4. **Timing**: should this be built and executed as part of Stage 4 (freezing the new baseline),
   or as its own explicit sub-stage before Stage 4 is declared frozen?

Nothing below this line has been executed. Awaiting approval.
