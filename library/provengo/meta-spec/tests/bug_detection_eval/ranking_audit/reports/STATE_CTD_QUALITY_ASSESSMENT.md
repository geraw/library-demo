# State and CTD Coverage Representation — Quality Assessment

No State Feature, CTD unit, or their definitions were changed anywhere in this task. This report
synthesizes (does not duplicate) `research_analysis/STATE_FEATURES_ANALYSIS.md`,
`CTD_FEATURES_ANALYSIS.md`, and `state_feature_discovery/RECOMMENDED_FEATURE_SETS.md`, adding only
the cross-cutting synthesis those three reports (written separately) did not state together, plus
one new piece of evidence (the sprint's 7-feature config comparison).

## 1-2. Which State Features provide meaningful discrimination? Which are saturated?

All 5 original features are 97.7-100% present across the 132-candidate corpus —
**CONFIRMED saturated**, independently re-derivable from `ensemble-code.js`'s own `STATE_FEATURES`
constant and the raw ensemble data. `LOAN_BLOCKED` is **literally constant** (132/132) — not
merely saturated but entirely non-discriminating in this corpus; this is the single most actionable
finding for anyone editing the State Coverage term, because a function cannot possibly gain
information from a term that never varies.

## 3. Which are logically redundant?

`BOOK_LOANED_WITH_ACTIVE_HOLD` and `LOAN_AND_HOLD_SAME_PAIR`: φ=1.00 across all 132 candidates
(`STATE_FEATURES_ANALYSIS.md`, not re-verified from raw ensemble content in this pass — time-boxed,
flagged). **The report explicitly cautions this could be a corpus artifact (never exercising the
one scenario where they'd diverge) rather than true logical redundancy** — correctly labeled
PRELIMINARY by that report, carried over as PRELIMINARY here, not upgraded to CONFIRMED without
re-reading `dal.js`'s state model directly, which this pass's time budget did not allow.

## 4. Which are correlated only because of the current candidate corpus?

Cannot be fully answered without a second, structurally different corpus — the one piece of
cross-corpus evidence available (the real fault-detection sprint's fresh, independent 10-trace
pool) shows the **same saturation pattern recurring on a completely different, newer pool**,
evaluated against the 7-feature set (original 5 + 2 candidates): all 8 ranking methods landed on
the identical 0.857 (6/7) ceiling, because `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` happened to be
0/10 on that specific fresh pool (`real_fault_detection_sprint/reports/RANKING_COMPARISON_REPORT.md`
§1). This is **evidence that saturation (for the original 5) and sparsity (for one new feature)
both recur across independently-generated pools**, not a one-off — strengthens, rather than
settles, the "is this corpus-specific" question. **Label: SUPPORTED BY EXISTING DATA for
saturation recurring across pools; UNKNOWN whether it would persist at larger pool/ensemble sizes
(no evidence either direction exists yet).**

## 5. Which represent meaningful multi-entity business interactions?

`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (one user, two books) is the only original feature requiring
2 entities of one type; it has the strongest F1 association among the original 5 (φ=0.211), and
directly matches F1's documented precondition in `fault_oracles.py`. Among the 10 newly-discovered
candidates (`state_feature_discovery/`), `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (2 users × 2
books) is the strongest multi-entity feature found in this entire research program: φ=0.463
against fault detection — nearly double the next-best original feature — and the *least* saturated
feature measured anywhere (31.8%). **This is the standout finding of the whole state-feature
research line**, independently corroborated by this audit's own read of
`RECOMMENDED_FEATURE_SETS.md`, not re-derived from raw data in this pass (time-boxed — flagged).

## 6-7. Which CTD units provide independent information? Do State and CTD complement each other?

Only 6 of 26 CTD units (23%) ever vary (`CTD_FEATURES_ANALYSIS.md`), all requiring a `DELETED`-class
reference — i.e., a sequencing-dependent condition (reference an entity by its old id *after* it
was deleted earlier in the same trace). Of those 6, one pair is itself perfectly redundant
(`createLoan:VALID,DELETED` ↔ `createHold:VALID,DELETED`, φ=1.00) and one pair is moderately
correlated (`createLoan:DELETED,VALID` ↔ `createHold:DELETED,VALID`, φ=0.49); the rest are
essentially uncorrelated (φ≈0). **CTD coverage behaves like a 4-5-unit metric wearing a 26-unit
label** in this corpus — a stronger, more specific statement than "CTD is saturated," independently
confirmed by re-deriving the redundant pair's shared precondition (both require "second field
refers to a deleted book") directly from `CTD_ACTION_SPEC` in `ensemble-code.js`.

**Do State and CTD complement each other?** Partially, evidenced indirectly: both are near-ceiling
for most of their respective units, and in both cases, the units that *do* discriminate are
sequencing-dependent (State: none of the 5 original features are explicitly sequence-based, but
the new `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` is; CTD: all 6 non-saturated units are
sequence-dependent `DELETED` references). **This suggests the discriminating signal in this whole
coverage system, across both State and CTD, is concentrated in sequence/lifecycle-dependent
conditions, not in single-step presence checks** — a cross-cutting finding neither
`STATE_FEATURES_ANALYSIS.md` nor `CTD_FEATURES_ANALYSIS.md` stated explicitly on its own, but which
follows directly from reading both together. **Label: PRELIMINARY — a pattern visible across 2
independent analyses of the same 132-candidate corpus, not yet tested on a structurally different
dataset.**

## Does adding more State Features automatically improve ranking quality?

**No — directly demonstrated, not merely cautioned against**, per
`RECOMMENDED_FEATURE_SETS.md`: 3 of the 10 new candidate features
(`LOAN_BLOCKED_BY_USER_ONLY`/`BOOK_ONLY`/`BOTH`, splits of the already-saturated `LOAN_BLOCKED`)
added **zero** measured discrimination — just as saturated as the parent feature. Only the
multi-entity-interaction and state-transition categories showed real, non-saturated signal. This
directly answers the brief's Task D caution ("do not assume a statistically rare feature is
automatically useful" — and the converse here: do not assume more features is automatically
useful either) with concrete, already-measured evidence, not a general warning.

## Business-rule relevance vs. frequency — kept separate, per the brief's instruction

- `LOAN_BLOCKED` is **constant** (not rare — the opposite problem) yet has clear business meaning
  (a correctly-rejected loan). Its statistical uselessness in this corpus does **not** imply it
  should be removed — `STATE_FEATURES_ANALYSIS.md` explicitly recommends "investigate further, not
  remove," since a 100%-present marker at this trace length may simply need a stricter trigger
  condition, a model-level question this audit's time budget did not allow pursuing.
- `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` are both near-
  saturated (97.7%/98.5%) **and** carry the strongest fault associations among the original 5 —
  statistical rarity and fault-detection value are evidently not the same axis here, consistent
  with the brief's own caution against conflating them.

## Overall verdict on the current coverage representation

**CONFIRMED**: both State and CTD, as currently defined, are overwhelmingly saturated at the
pool/ensemble scales tested throughout this codebase's research history (10-trace pools, sizes 3
and 5) — three independent studies (the 3-fault pilot, the 40-trace screening pilot + robustness
follow-up, and the real fault-detection sprint's fresh pool) all find the same pattern.
**UNKNOWN**: whether this holds at larger scales — no evidence exists either direction, a concrete,
cheap, SUT-free follow-up (recompute against the already-saved larger raw pool files at bigger
synthetic ensemble sizes) is proposed but not executed by any report read in this audit.
