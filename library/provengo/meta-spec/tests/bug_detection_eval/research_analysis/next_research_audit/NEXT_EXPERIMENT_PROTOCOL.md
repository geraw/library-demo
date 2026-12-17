# Next Experiment Protocol — Research Directions, Design, and Prioritized Roadmap

No experiment described here was run. This is a design document only, per the brief's explicit
instruction for Parts 5-8.

## Part A — Research opportunities (new ranking concepts, as hypotheses)

Each addresses a specific weakness found in the audit, not a predetermined solution.

1. **Tie-breaking-aware selection.** Problem: `RANKING_FUNCTION_AUDIT.md` §3 shows the genetic
   optimizer reaches the *exact* global optimum for all 8 functions at small configurations —
   meaning once several candidates tie at the maximum achievable score, which one is actually
   returned is an optimizer/tie-breaking decision, not a ranking-formula decision. Existing
   functions do not address this because none of them specify a tie-breaking rule; the CLI's
   genetic optimizer does, implicitly. **Validation**: repeated runs (≥3) per function per
   pool/size, checking whether the *specific ensemble returned* varies across repeats when the
   score is saturated. Disadvantage: may require CLI-level changes outside this research program's
   control if the optimizer's own tie-breaking is opaque.
2. **Repetition-sensitive scoring beyond MIN-k.** Problem: `mink5` only saturates at ensemble size
   ≥5 by construction (declared limitation). A size-normalized repetition term (e.g. `min(count,
   ensembleSize)/ensembleSize` instead of a fixed k) would remain meaningful at any size.
   **Validation**: compare against `mink2/3/5` at sizes 3/5/10 on the same pools.
3. **Interaction-aware state term.** Problem: all 5 original features and the discovered
   candidates are evaluated independently; none reward an ensemble for covering *combinations* of
   features together (e.g., hitting both `LOAN_BLOCKED` and `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`
   in the same trace vs. in different traces). **Validation**: requires defining what
   "interaction" means operationally first (co-occurrence within one trace vs. within one
   ensemble) — this is itself a research question, not just an implementation detail.
4. **Evidence-weighted importance profiles.** Problem: `PILOT_PROFILE_A`/`PROFILE_B` are
   source-documented as subjective (`RANKING_FUNCTION_AUDIT.md` §1,5). Replacing them with weights
   derived from the phi-coefficient fault-association data in `FEATURE_INFORMATION_VALUE.md`
   (`STATE_FEATURE_AUDIT.md` §5) would make `iw2`/`hy2`/`hy3`-style functions evidence-based rather
   than judgment calls. Disadvantage: the only fault-association data that exists so far covers
   B1/F1/F6 only, so the weights would be tuned to 3 of 15 faults — a real overfitting risk that
   must be disclosed if this is tried.

## Part B — Three competing State Feature strategies (brief's Part 6)

| | Approach A: Original 5 only | Approach B: New candidates only | Approach C: Combined |
|---|---|---|---|
| Hypothesis | Better ranking formulas can extract more from the existing 5 despite their saturation | The non-saturated new features (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` especially) provide discrimination the original 5 cannot | Combining captures both the original features' validated fault-association (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s phi) and the new features' discrimination |
| Independent variable | Ranking formula only | Ranking formula only, over new feature set | Ranking formula + feature-set composition |
| Dependent variables | Fault-detection rate on B1/F1/F6 (only generically-evaluable faults currently) | Same | Same |
| Controls | Same pools, same sizes, same budget as Approach A | Same | Same |
| Required dataset | Existing 132-candidate corpus is sufficient for a first pass | Needs a corpus the new features actually fire on at a useful rate — the sprint's 10-trace pool showed 0/10 for the cross-loan feature, so a larger pool is needed before this approach can even be tested meaningfully | Needs both |
| Threat to validity | Saturation ceiling means differences may be undetectable regardless of formula (already observed) | Small-sample zero-occurrence risk (§ STATE_FEATURE_AUDIT.md §4) if pool stays small | Confounding which component (new feature vs. formula change) drives any observed difference |

**Do not choose a winner before running this** — per the brief's instruction, and because the
existing data does not yet support it: no fault-association evidence exists for the new features
at all (only state-presence frequency), so Approach B's core premise is PRELIMINARY at best.

## Part C — Ensemble size as a variable

See `ENSEMBLE_SIZE_RESEARCH.md` for the full design; summarized here as one axis of the combined
protocol below.

## Part D — The smallest scientifically valid next experiment (prioritized)

**Priority 1 — Repeated-run tie-breaking check.** Research question: is the production
function's apparent weakness in the single-pool sprint explained by optimizer tie-breaking at
saturation, or by the formula? Hypothesis: repeated runs on the same pool/size will show the
*specific ensemble* returned varying across runs when the score is saturated, for the
saturating functions (`ws1Balanced`, `iw2ProfileB`, production) but not for the
non-saturating ones (`mink5`, `hy2`, `hy3`). Comparison groups: all 8 functions × ≥3 repeated CLI
invocations, same pool, same size, no new pool generation needed (can reuse an existing pool if
one is still valid, or generate exactly 1 new pool — minimal cost). Measurements: ensemble
identity (trace-id set) per repeat, score per repeat. Success criterion: variance in ensemble
identity at constant score, specifically for the 3 saturating functions. Expected output: a
short report settling exactly the question the immediately-prior sprint's headline finding left
open. **This should run first** — it is the cheapest experiment (no new SUT replay needed, no new
pools needed) that directly resolves the single most consequential open question from this
session's own prior work.

**Priority 2 — Size-sensitivity on existing data, extended to size 10.** Research question: per
`ENSEMBLE_SIZE_RESEARCH.md`. Requires generating pools ≥15-20 traces (to leave a real selection
problem at size 10) — a real but modest cost (comparable to the sprint's single-pool generation).
Comparison groups: 8 functions × 3 sizes (3/5/10) × same pools. Measurements: per-size ranking
stability (Spearman ρ of function-ranking across sizes), fault detection where applicable
(B1/F1/F6). Success criterion: stable top-2-function ranking across sizes, or an honest report
that it is not stable.

**Priority 3 — Generic-candidate wiring for the 7 already-validated-but-not-generically-tested
faults (F2-F5, B4-B6).** Research question: do these faults, whose oracles are already validated
via dedicated sequences, ever occur in generically-sampled candidates at a nonzero rate (unlike
B1), making them usable the way F1/F6 already are? This requires no new oracle work — only wiring
existing, validated `check_F2`...`check_B6` calls into the same generic-candidate replay harness
`ranking_pilot_3fault` already built for B1/F1/F6. Expected output: either a nonzero generic
detection rate for some subset (expanding the usable generic fault set beyond 3) or a confirmed
negative result (consistent with B1's pattern) — both are valuable and neither should be hidden.

**Priority 4 — Approach A/B/C state-feature comparison (Part B above).** Deferred behind
Priorities 1-3 because its prerequisite (a pool large enough for the new features to fire at a
non-degenerate rate) is itself unverified, and because Priority 1's tie-breaking question
confounds any ranking-formula comparison until resolved.

**Explicitly deferred**: B2/B3 trigger-sequence discovery (requires exploratory engineering effort
with an unknown payoff, not a small controlled experiment); the full 12-15-fault generic campaign
(requires Priority 3's result first, plus B1/B2/B3/C2 handling decided explicitly per
`ORACLE_CAPABILITY_AUDIT.md` §4).

## Reproducibility and dataset-tier discipline for all of the above

Per the brief's requirement to distinguish development/validation/confirmatory datasets: **every
dataset referenced in this audit (`ranking_pilot_3fault`, `real_fault_detection_sprint`,
`ranking_eval_post_fuzzing`/`ensemble3`/`harder_pilot`) is development-tier** — used to form the
hypotheses above, none of it held out or pre-registered. **Any of the 4 priority experiments above
must use freshly-generated pools, generated before any ranking/selection step, exactly as the
immediately-prior sprint correctly did for its own fresh pool** — reusing any existing pool as if
it were independent validation data would repeat the exact mistake this research program has
consistently and correctly avoided so far (every report reviewed in this audit discloses this
distinction honestly). No dataset in this program has yet reached confirmatory tier; none of the
4 priorities above should be described as "confirming" anything until a result survives a second,
independently-generated pool.
