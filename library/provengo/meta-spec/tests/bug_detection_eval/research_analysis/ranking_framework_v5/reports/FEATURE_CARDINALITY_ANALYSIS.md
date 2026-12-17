# Feature Cardinality Analysis

Brief section 9: investigate whether C's apparent benefit (if any — see
`PRIMARY_ABC_VALIDATION_RESULTS.md`) is caused by better semantics, complementary information, a
larger feature universe, different normalization, or changed score discrimination — rather than
assumed to be semantic improvement.

## The cardinality asymmetry is structural, not a design choice of this phase

Approach A has 5 features, B has 2, C has 7. This asymmetry exists because only 2 of the 10
originally-discovered candidate features have ever passed correctness/implementation validation
(`FINAL_FEATURE_SET_DEFINITIONS.md`, carried over unchanged from Phase 4) — there is no validated
third new feature to draw on, and inventing one purely to balance cardinality would violate the
brief's own instruction ("do not invent three additional Features merely to create a
five-versus-five comparison").

## Can a scientifically meaningful 5-vs-5 subset be constructed?

The brief's suggested example — "original five Features" vs. "a predefined five-Feature subset
containing original and new Features" — would require dropping exactly 2 of the 5 original
features to make room for both new ones at a matched cardinality of 5. This phase's own
`FEATURE_LEVEL_ANALYSIS.md` found that **3 of the 5 original features
(`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`) are saturated at
`count=5/5` in literally every one of this phase's 8 pools' selected ensembles** — meaning any
principled "which 2 to drop" choice would almost certainly drop two of these three (since they
contribute a constant 1.0 regardless of selection, dropping them changes nothing about which
ensemble gets picked, only the averaging denominator). That is not a neutral, semantically
justified choice — it is choosing to drop the features our own data says matter least, which is
functionally equivalent to picking the subset most likely to make C/C-like configurations look
good. Making that choice *before* seeing the independent evaluation pools' fault outcomes would
still be legitimate under the brief's "use development data and business-rule reasoning only"
rule — but it was only derived from inspecting the saturation pattern in the SAME 8 pools used for
the main independent evaluation, which this phase considers close enough to outcome-informed
selection to be worth disclosing as a real limitation rather than silently presenting a 5-vs-5
subset as if it were an independent construction.

**Conclusion, per the brief's own explicit fallback ("if no scientifically meaningful
equal-cardinality configuration exists, document this limitation rather than forcing an artificial
comparison"): no equal-cardinality comparison is attempted this phase.** This is a genuine,
disclosed limitation of the current A/B/C design, not a gap this phase could close without either
(a) a third validated new feature that does not yet exist, or (b) an arbitrary/outcome-adjacent
drop-2-of-5 rule.

## What CAN be said about cardinality vs. semantics from the data that does exist

- `PHASE_4_METHODOLOGICAL_VERIFICATION.md` §3.1 already established, independent of any
  fault-detection outcome, that **the CTD term and the 0.5/0.5 weighting are identical regardless
  of cardinality** — only the state term's averaging denominator (5 vs. 2 vs. 7) changes. So any
  score-magnitude difference between A/B/C is attributable ENTIRELY to the state term's changed
  denominator and changed feature membership, never to a hidden reweighting of State vs. CTD.
- Because 3/5 of A's features are saturated constants (see above), **A's effective
  discriminating feature count at ensemble size 5 is closer to 2 (the two non-saturated
  originals) than to 5.** C's effective discriminating count is closer to 4 (those same 2, plus
  the 2 new ones, since neither new feature saturates in this phase's data — see
  `FEATURE_LEVEL_ANALYSIS.md`). **This means the real contest in this experiment is closer to "2
  effective discriminating features vs. 4", not "5 vs. 7" as the raw cardinality numbers
  suggest** — a materially different, and more favorable-to-C-if-C-wins, framing that must be
  stated plainly rather than left for raw cardinality to imply the opposite.
- Whether C's larger *effective* discriminating set actually translates into more faults detected
  is the separate, outcome-dependent question answered in `PRIMARY_ABC_VALIDATION_RESULTS.md` —
  cardinality analysis alone cannot answer it, by design (brief section 9's own distinction
  between "better discrimination" and "better fault detection", echoing H4).
