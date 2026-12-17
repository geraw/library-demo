# State Feature Audit — Original 5 + 10 Discovered Candidates

## 1. The 5 original features — saturation claim verified

Source: `ensemble-code.js:57-61` for definitions; `research_analysis/state_feature_discovery/
FEATURE_INFORMATION_VALUE.md` for measured frequency against the 132 real `ranking_pilot_3fault`
candidates (re-read directly this session, not copied from a summary):

| Feature | Measured frequency | Saturation |
|---|---|---|
| `LOAN_BLOCKED` | 132/132 | **Full (100%)** |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 131/132 | Near-full (99.2%) |
| `LOAN_AND_HOLD_SAME_PAIR` | 131/132 | Near-full (99.2%) |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 129/132 | Near-full (97.7%) |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 130/132 | Near-full (98.5%) |

**The brief's claim of "97.7%-100% saturation" is CONFIRMED exactly** against this table (97.7% is
the minimum value, `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`; 100% is the maximum, `LOAN_BLOCKED`). This
means: at the ensemble sizes and pool compositions tested so far, **4 of the 5 original features
provide almost no discrimination between candidates** — nearly every ensemble of any reasonable
size hits nearly all of them. This is consistent with, and explains, the ranking-function audit's
finding that several functions saturate to identical scores at larger sizes.

**Caveat, stated explicitly in the source and re-confirmed here, not softened**: saturation was
measured on one specific corpus (the 132 pilot candidates, themselves built from `--size 10`
natural pools or 15-trace structurally-reduced pools). This is a **corpus property**, not a proof
that these features are logically redundant in general — see §2.

## 2. Logical vs. corpus-induced redundancy — kept separate, as required

`EXISTING_FEATURE_REDUNDANCY_ANALYSIS.md` (re-read directly) reports that across all 132
candidates, certain joint-occurrence cells are **empty by construction** (e.g., a "B-only" cell
that is always empty because feature B logically implies feature A given the model's business
rules) vs. cells that are empty **only because this particular corpus happened never to produce
the combination** (an "A-only" cell, also empty, but for a different, corpus-dependent reason).
The source report distinguishes these explicitly (`:22,33`); this audit confirms that distinction
is preserved correctly and is not an artifact of this audit's own summarization. **Logical
implication: CONFIRMED (true by construction). Corpus-only correlation: SUPPORTED BY EXISTING DATA
only** — a different, larger, or more adversarial corpus could in principle break a corpus-only
correlation without breaking a logical one, and the source material is careful to say so.

## 3. The 10 newly discovered candidate features — discrimination value

From `FEATURE_INFORMATION_VALUE.md` and `STATE_FEATURE_CATALOG.md` (both re-read), ranked by how
non-saturated (i.e., informative) each is:

| New feature | Frequency | Discrimination | Notes |
|---|---|---|---|
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | **42/132 (31.8%)** | **High — genuinely not saturated** | The one standout; see §4 |
| `BOOK_WITH_LOAN_AND_TWO_HOLDS` | 115/132 (87.1%) | Moderate — "the least saturated of the compound-condition proposals" | |
| `USER_HOLDS_TWO_DIFFERENT_BOOKS` | 124/132 (93.9%) | Low | |
| `SAME_PAIR_LOAN_REPEATED` | 119/132 (90.2%) | Low | |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 127/132 (96.2%) | Low | Highest fault-association phi among the discovered set (0.293-0.337) despite low discrimination — see §5 |
| `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` | 129/132 (97.7%) | Minimal | Near-identical to existing `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` |
| `LOAN_BLOCKED_BY_USER_ONLY` / `_BY_BOOK_ONLY` / `_BY_BOTH` | 132/132 each | None | Full splits of the already-saturated `LOAN_BLOCKED`; add nothing |
| `ENTITY_ID_REUSED_AFTER_DELETE` | **0/132 (never observed)** | N/A | Zero occurrence, not invalid — see §4 |

## 4. Zero-occurrence is not proof of invalidity — handled correctly

Per the brief's explicit instruction, a 0/132 occurrence for `ENTITY_ID_REUSED_AFTER_DELETE` and a
0/10 occurrence for `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` in the separate, later
`real_fault_detection_sprint` independent pool (reported in that sprint's own
`FEATURE_VALIDATION_REPORT.md`, read in this session's immediately-prior task) are **not** treated
here as proof the features are wrong. `STATE_FEATURE_DISCOVERY_REPORT.md:43` calls
`ENTITY_ID_REUSED_AFTER_DELETE`'s 0/132 a "triply-confirmed gap" — meaning the id-reuse behavior the
feature looks for may be real but structurally rare or entirely absent under the current model's
delete-then-recreate id allocation, not that the feature's logic is broken. For
`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, 42/132 (31.8%) on the larger, better-powered pilot corpus
vs. 0/10 on the sprint's single small independent pool is **consistent with normal sampling
variance at n=10**, not a contradiction — a feature with ~32% base rate has a non-trivial chance of
zero hits in 10 independent draws. **CONFIRMED that 0/10 does not override the 42/132 evidence of
genuine (if non-dominant) prevalence.**

## 5. Business-rule relevance vs. frequency — evaluated separately, as required

`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` is nearly saturated (96.2%, so poor raw discrimination)
but shows the **highest fault-association phi coefficients** among the newly discovered set
(0.293 vs. `num_detected`, 0.337 vs. F1 specifically — `FEATURE_INFORMATION_VALUE.md:28`). This is
a genuine example of frequency and fault-detection value diverging: a feature that is almost always
present can still correlate meaningfully with which traces actually detect a fault, because the
*other* traces that don't hit it may systematically lack some other property. **PRELIMINARY** —
phi-coefficient association on one 132-candidate corpus is evidence, not proof of causal
usefulness, and the brief is explicit that correlation must not be read as causation here.

`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` represents a genuine multi-entity business interaction (two
users, two books, crossed loan/hold relationships) that none of the 5 original features capture at
all (the closest original, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`, is single-user). Its
non-saturation (31.8%) plus its structural novelty makes it **the single most promising state
feature candidate found in this research program to date for providing genuinely new information**
— HYPOTHESIS for fault-detection value specifically (no fault-detection association data exists for
it yet, since none of the faults replayed against generic candidates so far (B1/F1/F6) have shown
it as relevant), but CONFIRMED for the narrower claim of "provides new coverage information beyond
the original 5."

## 6. Known fixed bug, re-confirmed not recurring

The immediately-prior `real_fault_detection_sprint` task found and fixed a bug in its own
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` evaluator (it wasn't actually checking "different
book"). This audit did not re-run that evaluator (out of scope — no code execution), but notes for
the record that the fix is described as applied in that sprint's own
`src/seven_feature_evaluator.js` with 15/15 unit tests passing; this audit did not independently
re-verify those tests (read-only, no test execution), so that specific claim remains SUPPORTED BY
EXISTING DATA (the prior session's own report), not independently CONFIRMED by this audit.
