# CTD and ESS Audit

## 1. CTD universe, re-verified from source

`ensemble-code.js:328-349`: `CTD_UNIVERSE` is built from `CTD_FEASIBLE_COMBINATIONS_BY_ACTION`
(`:293-326`), enumerated directly from the actual generator functions in
`interfaces.library.js` (per the source's own comment, `:293-295`), not a theoretical
cross-product. **`CTD_UNIVERSE_SIZE` = 26, CONFIRMED** by counting the enumerated array at
runtime-equivalent logic (8 actions; createLoan/createHold each contribute 6 feasible
combinations, the other 6 actions contribute 1-3 each — sums to 26). This matches the brief's and
every prior report's stated figure.

## 2. Is 26 informative, or effectively smaller? — re-confirmed from the prior audit, cross-checked

The immediately-prior `ranking_audit` fork concluded the 26-unit universe "behaves like ~4-5
informative units in practice." This audit did not re-run that specific statistical breakdown (out
of scope — no new computation beyond what's needed to verify claims), but it is consistent with
independently-observed evidence in `ranking_eval_post_fuzzing`: the CTD term reaches 100 for most
functions on most pools at this scale (saturation, `CORRECTION_hy2_optimizer_finding.md`'s table
shows CTD-inclusive scores of 96.1-99.8 mean, 100.0 max across 3 pools for the saturating
functions). A 26-unit nominal universe that is routinely ~96-100% covered by small ensembles is,
by definition, providing little per-unit discrimination at this configuration — **SUPPORTED BY
EXISTING DATA**, not re-derived with new per-unit statistics in this session.

## 3. Missing ID-reuse-after-delete category — still relevant

`ensemble-code.js`'s CTD classification distinguishes `VALID`/`VALID_NONEXISTENT`/`DELETED`
per id field (`:117-145`, `:273-326`), but **does not have a category for an id that was deleted
and then reused by a newly-created entity** — the same gap the `ENTITY_ID_REUSED_AFTER_DELETE`
state-feature candidate was built to probe, and which showed 0/132 (`STATE_FEATURE_AUDIT.md` §4).
Since the state-feature probe for this exact scenario found zero occurrences across 132 real
candidates, **the missing CTD category is likely not costing this research program any measurable
coverage right now** — PRELIMINARY, since 0/132 could reflect either "the scenario is genuinely
rare/absent under the current model" or "neither the state feature nor natural/structural
candidate generation happens to construct it," and this audit cannot distinguish those two from
existing data alone.

## 4. State and CTD — overlapping or complementary?

Both are **set-union, binary-presence metrics by construction** (state: 5 markers;
CTD: 26 combination units), and both saturate on the same corpus
(`ranking_eval_post_fuzzing` shows both terms reaching high values together for the same
functions on the same pools). This is suggestive of partial overlap in *behavior* (both reward
"did this ensemble do a lot of different things"), but they measure **structurally different
things** — state tracks business-rule-level SUT conditions via markers; CTD tracks
parameter-equivalence-class combinations at the request level — so the overlap found so far is
better described as "both are currently easy to saturate at this scale" rather than "they measure
the same information." **PRELIMINARY** — no direct state-vs-CTD correlation coefficient was
computed in this audit (that computation, if wanted, belongs in a follow-up, not re-derived here
to stay within the read-only, no-new-experiment scope).

## 5. ESS (`StrictGuidedRun.java`) — exact role, re-read from source

`library/ess-experiment/src/StrictGuidedRun.java:28-40` (read directly this session): its
documented purpose is **"Checks whether specific event sequences... are reachable in the real
library/provengo model, using a real Provengo EventSelectionStrategy — not a reimplementation of
dal.js/lib_stories.js/interfaces.library.js."** It is explicitly a **single-pass, no-retry,
no-fallback** checker: at each step it offers only the exact next hand-written target action, and
either it's selectable or it isn't. This is wrapped by `GuidedReachabilityProbe.java` (in
`bug_detection_eval/`) to produce the PROVEN_REACHED/BLOCKED_BY_MODEL_CONSTRAINT verdicts cited
throughout `ALL_FAULTS_REACHABILITY_REPORT.md`.

**ESS does not participate in candidate generation, ensemble selection, or ranking.** It is a
*proof tool*: given a hand-written target sequence, it proves (or disproves) that the real model
can produce it, independent of whether any natural/structural/random candidate-generation process
would ever actually produce it in practice. This is precisely why B1 can be simultaneously
"PROVEN_REACHED 16/16" via ESS and "0/132 detected" via generic natural candidates
(`ORACLE_CAPABILITY_AUDIT.md` §1) — these are two different questions (can the model do this at
all, vs. does naturally/structurally-generated test generation happen to do this) and the existing
reports never conflate them. **CONFIRMED**, re-derived from the source file and cross-checked
against how the reachability reports actually use it.

## 6. No changes suggested or made

Per the brief's explicit instruction for this section, no change to either CTD or ESS is proposed
here; candidate directions (a "reused-after-delete" CTD category, generic triggers for the 9
non-generically-evaluated faults) are deferred to `NEW_RANKING_RESEARCH_PROPOSALS`-equivalent
discussion in `NEXT_EXPERIMENT_PROTOCOL.md`, as hypotheses only.
