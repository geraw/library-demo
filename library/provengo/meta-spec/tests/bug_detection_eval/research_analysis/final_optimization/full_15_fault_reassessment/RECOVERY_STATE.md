# Master Campaign — Recovery / State Document

**Stage: 3.7 (independent preparation: parameterized generators, population seeding,
state-feature observability) — COMPLETE.**
**Readiness: still 14/15 wired; C2 remains untouched and unresolved, pending the user's
discussion with Gera/Yehoshua. Status: paused, awaiting user go-ahead before Stage 4 begins.**

## STAGE 3.7 SUMMARY (see `STAGE_3_7_STATE_FEATURE_OBSERVABILITY.md`,
`STAGE_3_7_GENERATOR_VALIDATION.md`, `STAGE_3_7_SAMPLING_STATISTICS.md`,
`STAGE_3_7_INTEGRITY_REPORT.md` for full detail)

The user approved the prior sampling-policy proposal with 11 explicit decisions: generalize both
B2 and B3 into parameterized generators; validate (don't just assert) the 10% seeding ratio;
never manually splice a trace into an individual pool (mix into the shared population instead,
and draw pools by plain random sampling); mandatorily investigate whether the 5 original state
features can be faithfully reconstructed from REST events; don't silently default to `false` when
unavailable; stop after this stage without starting Stage 4 or any Ranking/State/CTD comparison.

**State-feature observability — the proposal's earlier pessimism was WRONG.** All 5 original
features ARE faithfully reconstructable from REST events alone (`scripts/reconstruct_original5_from_rest.py`),
validated at 100% agreement against real marker ground truth on 4 of 5 features across 110 real
traces from 4 different generation campaigns, with the 5th at 98.2% and the only 2 disagreements
explained (not hand-waved) as a real trace-length-truncation edge case where the REST
reconstruction is actually MORE complete than the production marker detector, not less. Three real
bugs were found and fixed before trusting this result: an exact-pair-duplicate-attempt
misclassification, an unguarded-DELETE state-corruption bug, and a missed passive/reactive trigger
path for `LOAN_BLOCKED` (it fires on ANY new user/book creation while a loan is active, not only on
explicit rejected attempts). Applied honestly to the real candidates: B3 hits 4/5 original features,
B2 hits 2/5 — neither is "worth zero" as the old marker-based reading falsely implied.

**A second, unplanned finding: B2 never actually had a replayable trace.** The only existing B2
artifact (`test_b2_generalized.py::build_trace()`) was a finder-unit-test fixture with no
`POST /users`/`/books` events at all — caught immediately when the generator's diversity check
showed 30/30 identical outputs. Built the missing real trace,
`data/b2_three_book_chain_candidate_trace.json`, directly transcribing the already-live-SUT-
validated 17-action sequence; independently re-confirmed it finds exactly 1 real candidate via the
unmodified `b2_generalized_adapter.py`.

**Generators validated**: `scripts/parameterized_trigger_generator.py` (conservative,
filler-GET-only design, inert to every write-based tracker in this campaign) produces 26/30
genuinely distinct variants for both B2 and B3 at the tested settings, with **100% (30/30)
preservation of the validated trigger shape** for both — confirmed via the real, unmodified
finders, not just this stage's own reconstruction code.

**Sampling ratio validated, not just proposed**: built a real 188-trace shared population (150
real natural traces reused from existing pools + 19 generated B2-seeded + 19 generated
B3-seeded), drew 500 independent pools of size 10 by plain random sampling (never hand-edited a
pool), and measured empirical P(pool has ≥1 opportunity) = 65.8% (B2) / 69.2% (B3), closely
matching the exact hypergeometric prediction (66.5%) and the original proposal's binomial
approximation (~65%). **10% per fault family is retained, now as a validated design point.**
Also disclosed precisely: 42.9% of drawn pool-pairs share at least one trace — "independent" here
means independently-drawn, not mutually disjoint, which must be stated precisely in any future
report.

**Integrity**: branch unchanged, all protected files byte-identical (confirmed via diff),
`pool_1_plus_b3.json` preserved untouched as disclosed development-evidence-only (per decision 9),
C2 untouched (confirmed via file timestamps, all from before this session), nothing
staged/committed, disk steady at 27GB free. No Stage 4 work, no Ranking/State/CTD/Ensemble
comparison was run this stage.

**Recommended Stage 4 scope, once the user is ready**: freeze the new experimental baseline using
the now-validated population-mixing/pool-drawing mechanism for B2/B3 opportunity, the
REST-reconstruction fix for generator-produced traces' state-feature scoring, and the still-open
C2 decision kept separate as previously agreed.

---

## PRIOR: Stage 3.6 record (superseded in part by Stage 3.7 above; kept for history)

**Stage: 3.6 + B3 pool-splicing prerequisite — COMPLETE (superseded: the pool-splicing approach
described below was explicitly rejected by the user in favor of population-seeding, see Stage 3.7
above — kept here for history, not as current methodology).**

## B3 POOL-SPLICING PREREQUISITE (see `STAGE_3_6_B3_POOL_SPLICING.md` for full detail)

Per the user's explicit fairness principle ("every fault must have at least one valid triggering
Trace available in the shared candidate universe... all Ranking Functions must receive identical
candidate pools... do not force selection"), the validated B3 trace
(`data/b3_deferred_repair_candidate_trace.json`) was spliced into a NEW augmented copy of one
real development pool (`ranking_framework_v4/data/pools_v4/pool_1.json`, 10→11 traces). The real,
unmodified `extract_pool_features.js` extractor was rerun on the augmented pool: the original 10
traces' scores came back byte-identical (zero corruption), and the new trace got real, honestly
computed values (all 5 original state features `false` — this trace has no model-generated
marker events, which is a true fact, not a defect — one new feature `true`, 6/26 CTD units hit).
The B3 finder still recognizes the trigger pattern when read from inside the pool. Every real
selection script was confirmed (by reading its source) to derive candidate-universe size
dynamically from `extraction["poolSize"]`, never hard-coded — so this is a structural fairness
guarantee, not merely asserted. C2 was not touched by this task. Only one of the 11 standing
development pools was augmented (disk/scope-bounded); the same script can be re-run per pool if
Stage 4 wants broader coverage. Branch/protected-files/disk all re-confirmed unchanged.

## STAGE 3.6 SUMMARY (see `STAGE_3_6_B3_LEGITIMATE_TRACE_INVESTIGATION.md`,
`STAGE_3_6_C2_LEGITIMATE_TRACE_INVESTIGATION.md`, `STAGE_3_6_INTEGRITY_REPORT.md`, updated
`FULL_15_FAULT_VALIDATION.csv` and `06_FULL_15_FAULT_READINESS.md`)

The user reviewed Stage 3.5's B3/C2 findings and, instead of approving either exclusion, gave an
explicit clarification: the campaign does not need every Ranking Function to detect all 15
faults, but every fault must have "a valid and fair opportunity to be detected," achieved if
necessary via legitimate, research-layer-generated candidate traces added to shared pools
(never via forced selection, manually-inserted results, or per-Ranking-Function favoritism). B3
was separately flagged "investigate further" rather than excluded.

**B3 — RESOLVED, now fully wired.** Stage 3.5's proof was correct but incomplete: it analyzed
only the `delete_hold`-branch `mode=='B3'` check (still correctly proven self-defeating). A
SECOND, independent `mode=='B3'` branch inside `delete_loan`'s `pending_repairs`/`superseded`
mechanism (lines 143-155) was found, hand-derived into a legitimate 23-event, pure-REST,
multi-user sequence, and empirically confirmed live against the real healthy/B3 SUT (target hold
survives, wrong hold deleted instead) with a clean negative control. Generalized into a real
finder/detector (`b3_deferred_repair_adapter.py`) that independently predicts the exact same
divergence via its own simulation of `mutants.py`'s bookkeeping -- simulator and live SUT agree.
Corpus-scanned (1,573 traces): 0 natural occurrences, same situation as B2's 3-book chain.
Wired into a new `evaluate_selected_ensemble_v4.py` (14 faults); regression-clean, 0/13
mismatches against v3's saved results on 2 real ensembles. Validated candidate trace saved at
`data/b3_deferred_repair_candidate_trace.json` for a future pool-generation stage to use --
actually splicing it into a real 366MB production pool file was judged out of this
investigation's safe scope (separate raw-recording + extraction-index format not reverse-
engineered here) and left as a Stage 4 pool-generation task.

**C2 — RE-CONFIRMED EXCLUDED, no model path exists.** Re-examined with fresh eyes per the user's
directive. Independently verified from `lib_stories.js:282` that `createHold` is a
`ctx.bthread` spawned once per `UserBook.CanCreateHold` incarnation, consistent with the
one-bthread-per-incarnation convention documented at lines 200-203 of the same file -- the model
structurally cannot re-spawn hold creation for an already-held pair without a code change to
that query/bthread. Since the user's directive is an unconditional "do not modify the original
Provengo model under any circumstances," no legitimate-trace path exists to attempt. No model
file was touched. Decision unchanged from Stage 3.5: exclude from Ranking comparison, keep the
existing scripted oracle as a standalone correctness check.

**Net result:** 14/15 faults now wired and evaluable (B1, B2, B3, B4, B5, B6, F1-F6, C1, C3).
Only C2 remains excluded, for a reason now confirmed twice, independently, from the actual model
source -- not merely re-asserted.

---

## PRIOR: Stage 3.5 record (superseded in part by Stage 3.6 above; kept for history)

## STAGE 3.5 SUMMARY (see `STAGE_3_5_B2_INTEGRATION.md`, `STAGE_3_5_B3_ACTIVATION.md`,
`STAGE_3_5_C2_REACHABILITY.md`, `STAGE_3_5_UNIFIED_PIPELINE.md`, `STAGE_3_5_FULL_15_VALIDATION.md`,
`STAGE_3_5_REGRESSION_RESULTS.md`, `STAGE_3_5_INTEGRITY_REPORT.md`, updated
`06_FULL_15_FAULT_READINESS.md`, `FULL_15_FAULT_VALIDATION.csv` for full detail)

**Readiness classification across all 15 faults, final for this stage**: 13 wired into the
unified `evaluate_selected_ensemble_v3.py` pipeline (B1,F1,F2,F3,F4,F5,F6,C1,C3,B4,B5,B6, and
now B2 with a CORRECTED finder), 2 (B3, C2) with reproducible, documented, evidence-backed
exclusions, not silent gaps. Up from Stage 3's 12 wired + 1 (B2) proven-but-non-functional + 1
(B3) undecided + 1 (C2) excluded.

**Task 1 (B2) — DONE, with a real caveat.** Built `scripts/b2_generalized_adapter.py`, a
generalized finder/detector for the real 3-book-chain shape, replacing the old wrong-shape
adapter in a COPY of `state_fault_adapters.py`'s dicts (original untouched). Validated two ways:
a unit test against the known hand-derived activation sequence, and an empirical scan of the
full 620-trace corpus -- BOTH caught the same real bug (a missing `successor.bookId != b` guard)
before the fix was trusted. After the fix: unit test passes; corpus scan finds **0/620 real
occurrences** -- B2 is now correctly wired but will report `NOT_APPLICABLE` on every existing
pool until a pool happens to contain this rare choreography.

**Task 2 (B3) — DONE: reproducible proof of unreachability, not a hypothesis.** Traced
`rebuild_positions()`'s self-healing invariant line-by-line: a non-pinned user's hold positions
are unconditionally refreshed every request, and the pinned-to-non-pinned transition always
self-heals in the SAME request that causes it -- so the fault's gate (`u not in st['pins']` AND
a stale `pos`) can never both hold. Recommendation: exclude, pending user approval (brief's own
requirement).

**Task 3 (C2) — DONE: real scripted Oracle built and run live; fairness problem resolved
analytically with real data.** `scripts/c2_direct_api_oracle.py` drives the SUT directly (same
pattern as B2/B3's own oracles), bypassing the Provengo model's one-shot-bthread-per-pair
restriction: confirmed genuine live divergence (healthy correctly removes only the targeted hold;
faulty removes both). But a corpus-wide scan (same method as B2) confirms 0/620 real traces ever
contain this precondition -- corroborating the "model can never generate this" diagnosis with
data, not just code reading. Answered the brief's explicit fairness question: inserting a
scripted trigger into Ranking-Function-selected pools would not measure real fault-finding
ability, since no Ranking Function's own scoring model is sensitive to this dimension. No
Provengo model file was touched; the decision (exclude from Ranking comparison vs. approve a
model change) is left to the user.

**Task 4 (Unified pipeline) — DONE.** `scripts/evaluate_selected_ensemble_v3.py`: 13/15 faults,
full six-status vocabulary preserved, fault activation recorded independently of detection
outcome in every per-trace record.

**Task 5 (Full validation) — DONE.** `FULL_15_FAULT_VALIDATION.csv` + `STAGE_3_5_FULL_15_VALIDATION.md`:
every wired fault's SUT/Oracle identity, activation, controls, and reproducibility verified; the
2 excluded faults' status is also fully documented, not left blank.

**Task 6 (Integrity) — DONE.** Branch unchanged, protected files byte-identical (including
`mutants.py`/`original.py`, newly read closely this stage but never written to), nothing
staged/committed, disk stable at 28GB free throughout. Full detail: `STAGE_3_5_INTEGRITY_REPORT.md`.

**A second real bug was caught and fixed mid-stage, fully disclosed**: an early draft of the v3
pipeline's own ensemble-status rollup silently downgraded a genuine `REPLAY_ERROR` to
`NOT_APPLICABLE` when the two coexisted for the same fault. Caught by comparing this stage's own
regression run against Stage 3's saved results (a mismatch on `F3`), root-caused, and fixed by
reusing the existing, already-correct `_ensemble_status_from_adapter_result` instead of a
reimplementation. See `STAGE_3_5_REGRESSION_RESULTS.md`.

**Recommended Stage 4 scope, pending the user's B3/C2 decision**: proceed to the master
campaign's Stage 4 (freeze a new experimental baseline) using the 13-fault inventory as the
working set; B3/C2 can be added later if the user approves further work on either (a new
falsifiable B3 lead, or a Provengo model change for C2) without blocking Stage 4 in the meantime.

---

## STAGE 3 SUMMARY (preserved below, superseded only by Stage 3.5's corrections above)

**Stage: 3 (Complete missing fault pipeline integration) — COMPLETE.**
**Status: paused, awaiting user go-ahead before Stage 4 begins**, per the master brief's
own explicit stage-review process (Part 15: "The user will review milestone results
between stages").

Unlike Stages 1-2 (read-only), Stage 3 DID write new research-layer code and DID run real
live-SUT replays -- all additive, in this Stage's own `scripts/`/`data/` directories, with
zero modification to any protected file and zero staging/committing/pushing. Full detail
below and in the per-task report files this Stage produced.

## STAGE 3 SUMMARY (see `B4_B5_B6_INTEGRATION_REPORT.md`, `C1_COUNTING_RECONCILIATION.md`,
`B2_ACTIVATION_INVESTIGATION.md`, `B3_INVESTIGATION_DECISION.md`, `REGRESSION_RESULTS.md`,
updated `02_FAULT_INVENTORY_15.md`/`.csv` and `06_FULL_15_FAULT_READINESS.md`,
`STAGE_3_INTEGRITY_REPORT.md` for full detail)

**Readiness classification across all 15 faults, updated**: A=12 (B1,B4,B5,B6,F1,F2,F3,F4,F5,
F6,C1,C3), C=1 (B3), D=1 (B2 — activation now proven, generic adapter still wrong-shaped),
F=1 (C2). Up from Stage 2's 9-10/2/3/1.

**Task 1 (B4/B5/B6 integration) — done.** New `scripts/b456_fault_adapters.py` ports each
fault's already-validated precondition shape into a generic `TraceObserver`-based
FINDER/DETECTOR (same architecture as `state_fault_adapters.py`), wired into a new
`scripts/evaluate_selected_ensemble_v2.py` (original `evaluate_selected_ensemble.py` left
byte-identical). All 3 faults passed real positive+negative+applicability controls against
the live SUT. Regression-confirmed zero change to the original 10 faults' results across 2
real cached ensembles (0/10 mismatches each, including non-trivial `REPLAY_ERROR`/
`NOT_DETECTED` statuses).

**Task 2 (C1 counting) — reconciled.** C1's status was present in all 110 of Phase 6's
result cells but excluded from the counted `APPLICABLE_FAULTS` metric. Recomputing with C1
included (new script, Phase 6's own files untouched) shows C1 was never actually `DETECTED`
in any cell — the gap was real but had zero numerical effect on any reported mean.

**Task 3 (B2 3-book chain) — real positive finding, not forced.** Hand-derived a 3-book
handoff-chain sequence directly from `mutants.py`'s cascade logic and ran it against the live
healthy/faulty SUT: genuine divergence observed (faulty arm silently drops the loan; healthy
arm doesn't). Resolves Stage 2's open research question. Important caveat, not glossed over:
the EXISTING generic pipeline adapter for B2 checks the old, now-proven-incapable 2-book
shape and will never fire — B2 is activation-proven but still pipeline-non-functional.

**Task 4 (B3 limited review) — decision: do not invest further without new evidence.**
Source-level reading of `rebuild_positions()`'s self-healing design suggests the fault's own
guard condition (`u not in pins` + stale `pos`) may be mutually exclusive by construction —
sharper than Stage 2's "disproven, no replacement hypothesis," but still not a resolution.
No expensive investigation launched, per the brief's explicit instruction.

**Task 5 (C2) — untouched, as instructed.**

**Recommended Stage 4 scope**: (1) write a generalized FINDER for B2's real 3-book shape and
wire it in (same pattern as Task 1) — the single highest-value remaining item; (2) if the
user wants it, a fresh B3 investigation specifically targeting whether any handler reorders
`m.holds` without calling `rebuild_positions()`; (3) otherwise proceed to whatever Stage 4 of
the master brief specifies (joint ranking/state reassessment on the now-12-fault inventory).

---

## STAGE 2 SUMMARY (preserved below, superseded only by the counts/classes above)

## STAGE 2 SUMMARY (see `02_FAULT_INVENTORY_15.md`/`.csv`, `03_ORACLE_VALIDATION_REPORT.md`,
`03_ORACLE_CONTROL_RESULTS.csv`, `05_FAULT_ACTIVATION_ANALYSIS.md`,
`06_FULL_15_FAULT_READINESS.md`, `STAGE_2_SOURCE_EVIDENCE.md`, `STAGE_2_INTEGRITY_REPORT.md`,
`STAGE_2_NEXT_ACTIONS.md` for full detail)

**Readiness classification across all 15 faults**: A=10 (B1,F1,F2,F3,F4,F5,F6,C1,C3 — note
C1 carries a disclosed counting inconsistency), C=2 (B2, B3 — oracle-validated but never
activated), D=3 (B4, B5, B6 — oracle-validated AND activated AND model-reachable, but never
wired into the generic per-trace pipeline), F=1 (C2 — structurally unreachable with real
evidence). **No fault forced into category A without evidence.**

**Most important finding**: the generic per-trace pipeline actually used by every real
ranking/state experiment in Phases 2-9 only ever scored 9-10 of the 15 faults
(`evaluate_selected_ensemble.py`'s `FROZEN_FAULT_INVENTORY` = B1,F1,F6,F2,F5,F3,F4,C1,C3,B2).
B4/B5/B6 have fully validated, activated, model-reachable oracles that were simply never
wired in — a bounded engineering gap, not a reachability or correctness problem. C1 has a
working adapter but was excluded from Phase 6's counted `APPLICABLE_FAULTS` metric — a
bookkeeping inconsistency.

**Historical diagnoses checked against source and found stale**: the master brief's own
framing ("B4, B5 and B6: previously identified as requiring additional precondition-matching
and integration work") is half right, half stale — precondition-matching was already fixed
in a prior round of this campaign (visible in `fault_oracles.py`'s current code and
`ORACLE_VALIDATION_REPORT.md`'s "fixed this round" notes); only pipeline integration remains
open. B2's blocker is now more specific than before (a 3-book chain needed to avoid an
id-reuse tension, not just "a longer sequence"). B3's originally-suspected mechanism (index
desync from 2 prior deletions) is empirically disproven; the real trigger is unidentified.
C2's unreachability is now backed by direct `BProgramRunner` evidence, not just code reading.

**Recommended Stage 3 scope** (full detail in `STAGE_2_NEXT_ACTIONS.md`): (1) write generic
adapters for B4/B5/B6 and wire them in — highest value, lowest risk, porting not inventing;
(2) reconcile C1's counting inconsistency; (3) attempt a 3-book chain for B2 as a secondary
goal; (4) defer fresh B3 root-cause analysis unless the user wants it folded in; (5) do not
prioritize further C2 work.

---

## STAGE 1 SUMMARY (original, preserved below)

## 1. Verified environment state

- **Branch**: `ranking-framework-improvements` (confirmed via `git branch --show-current`).
- **Git status**: clean with respect to this research work — the entire
  `library/provengo/meta-spec/tests/bug_detection_eval/` tree is a single untracked (`??`)
  directory; nothing from prior phases is staged or committed.
- **Disk space**: 28GB free / 476GB on `C:` (95% used) at time of this audit.
- **Master/backup branches present and untouched**: `master`,
  `parameter-coverage-redesign-backup-ece837c` (not checked out, not modified).

## 2. Protected files — confirmed untouched

`git diff --stat` against HEAD is **empty** (byte-identical) for:
- `library/provengo/spec/js/dal.js`
- `library/provengo/spec/js/interfaces.library.js`
- `library/provengo/spec/js/lib_stories.js`
- `library/provengo/meta-spec/ensemble-code.js`
- `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py`
- `library/provengo/meta-spec/tests/bug_detection_eval/sut_launcher.py`
- `library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`

`StrictGuidedRun.java` exists in two locations (`library/benchmark-v001/java/` and
`library/ess-experiment/src/`) — neither is under git diff scope issues; both are outside
this session's write activity.

`doctoral_sut_copies/` (under `bug_detection_eval/`) is itself untracked, so git diff does
not apply directly — confirmed instead that no phase or tool call in this session has
written into that directory; its contents (`library_sut_featurefuzz.py`,
`library_sut_literature_v003.py`, `library_sut_netbox_gitea.py`, `verify_netbox_gitea.py`,
`BUG_README.MD`, `PROVENANCE.md`) are presumed stable copies from the original doctoral
handoff.

**Note on scope**: a second, unrelated model tree (`library/booking_provengo/`) exists in
the repo but is not referenced by any phase in this campaign — all phase work correctly
targets `library/provengo/`. Not a blocker, just disambiguated for the record (this
ambiguity was flagged as open in Phase 7 and is now resolved: `library/provengo/` is the
active tree).

## 3. Phase directory inventory (phase_1 through phase_10)

| Phase | Status | .md deliverables found |
|---|---|---|
| phase_1_baseline | EXISTS | 10 |
| phase_2_ranking_comparison | EXISTS | 12 |
| phase_3_joint_optimization | EXISTS | 11 |
| phase_4_final_validation | EXISTS | 12 |
| phase_5_state_ablation | EXISTS | 13 |
| phase_6_final_state_validation | EXISTS | 13 |
| phase_7_state_feature_discovery | EXISTS | 10 |
| phase_8_reachability_triage | EXISTS | 7 |
| phase_9_advanced_state_implementation | EXISTS | 11 |
| phase_10_fault_level_analysis | EXISTS | 9 |

**Phase 10 specifically confirmed genuinely complete** (the master brief flagged it as
possibly incomplete due to prior API failures): all 9 required reports exist on disk right
now — `CONFIGURATION_DIFFERENCES.md`, `FAULT_BLIND_SPOTS.md`, `FAULT_DETECTION_MATRIX.md`,
`FEATURE_LEVEL_IMPACT.md`, `HEBREW_ADVISOR_REPORT.md`, `INTEGRITY_REPORT.md`,
`NEXT_RESEARCH_DIRECTION.md`, `PER_FAULT_COMPARISON.md`, `RANKING_SELECTION_ANALYSIS.md`.
No recovery needed.

## 4. CORRECTION — Phase 4 frozen ensemble size

Read directly from `phase_4_final_validation/reports/FROZEN_FINAL_CONFIGURATION.md`:

> **The frozen primary ensemble size is 5, not 10.**

Exact frozen winner configuration (unchanged regardless of this campaign's outcome):
- Ranking: `hy3ProfileALogRankingFunction`
- State features (as frozen at Phase 4): Approach A, the **5 original** `STATE_FEATURES`
  — note this predates Phase 6's later 2-feature reduction; Part 0 of the master brief's
  "current recommended baseline" (2 features) is the *post-Phase-6* baseline, while Phase
  4's own frozen winner record still shows the original 5. Both facts are real and not in
  conflict — Phase 4 froze the ranking/CTD/weight/size/tie-break choice; Phase 6 later
  re-optimized the state-feature *set* on top of that frozen scaffold. Any Stage 2+ work
  should cite this distinction precisely rather than conflating "Phase 4's frozen config"
  with "today's current baseline."
- CTD: full 26-unit, unmodified
- State/CTD weight: 50/50
- Tie-break: deterministic, lowest lexicographic trace-index tuple among exact (1e-12) ties
- Pools contain exactly 10 traces each. Size-10 selection is degenerate (`C(10,10)=1`,
  zero selection freedom) — this was already correctly declared and not run in Phase 4.
  Size-3 was a secondary track (pools 0-4 only), not the primary.

**Action for Stage 2+**: use ensemble size **5** as "the exact primary size used in Phase
4," per every later part of the master brief that references it. Earlier phases in this
session (Phase 6 and Phase 9 prompts) described size-10 as "the frozen primary size" — that
was an error carried forward; it should have read "size-10 was evaluated as a secondary
track and found degenerate; the frozen *primary* size is 5." This is now corrected for the
record. (No retroactive fix to Phase 6/9's own reports was made in this stage — flagging
here is in-scope for Stage 1; deciding whether to amend those phases' prose is a judgment
call for the user/next stage, since their actual replay experiments used whatever size
their own scripts implemented, which should be separately verified against raw config in
Stage 2 rather than assumed from this note either.)

## 5. Current live baseline (post-Phase-6/9, confirmed unmodified)

- Ranking: `hy3ProfileALogRankingFunction`
- State features: exactly 2 — `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`,
  `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`
- CTD: full 26-unit
- Weight: 50/50 State/CTD
- Tie-break: deterministic
- Confirmed via protected-file byte-identity (section 2) that nothing has silently drifted
  from what Phase 6/9 left in place.

## 6. Raw materials for Stage 2 (15-fault inventory) — located, not yet processed

All 15 expected identifiers (`B1`-`B6`, `F1`-`F6`, `C1`-`C3`) are present and grep-confirmed
in both:
- `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py`
- `library/provengo/meta-spec/tests/bug_detection_eval/doctoral_sut_copies/BUG_README.MD`

The doctoral SUT copies (`library_sut_featurefuzz.py`, `library_sut_literature_v003.py`,
`library_sut_netbox_gitea.py`) and `PROVENANCE.md` are present and available for Stage 2's
oracle-by-oracle audit. No gap in raw materials was found that would block starting Stage 2.
This is a presence check only — no oracle logic, activation status, or wiring was evaluated
in this stage; that is explicitly Stage 2's job.

## 7. Blockers

None found that would prevent starting Stage 2. The one substantive correction (ensemble
size, section 4) should be carried into Stage 2/3 planning. Disk (28GB free) and git/branch
state are clean and ready.

## 8. Next step (superseded — see top of document)

~~Stage 1 is complete. Per the master brief's own process, the campaign is now paused for
user review before Stage 2 (complete 15-fault inventory and Oracle validation) begins.~~

~~Superseded: Stage 2 is now also complete. The campaign is paused awaiting user review
before Stage 3 (research-layer pipeline integration and regression tests) begins.~~

~~Superseded again: Stage 3 is now also complete. The campaign is paused awaiting user review
before Stage 4 begins.~~

**Superseded again: Stage 3.5 is now also complete (see summary at top of this document). 13/15
faults are wired into the unified pipeline; B3 and C2 have reproducible, documented exclusions
requiring an explicit user decision (accept exclusion, or authorize further work -- a new
falsifiable B3 lead, or a Provengo model change for C2). The campaign is paused awaiting that
decision and user review before Stage 4 (freeze a new experimental baseline) begins.**
