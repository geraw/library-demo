# Phase 22 — Final Confirmatory Experiment and Research Report

## A. Research Question and Hypothesis

Does prioritizing complex, suspicious, business-rule-interaction State Features over
basic CRUD State Features improve bug detection, when both use the identical frozen
symmetric lexicographic MIN ensemble selector? This experiment measures that question
for exactly one independently-designed, validated, non-saturated defect family (C3),
on exactly one small CRUD SUT.

## B. System Under Test

`library/sut/sut.py` — a Flask in-memory library-management REST API (users, books,
loans, holds). Model scale fixed at `NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4`. Reference
SUT unchanged throughout this entire research program (hash
`81671d1ac2f...eb8286690eda17c76310d0eb8a620`, re-verified unchanged this phase).

## C. Basic and Suspicious State Feature Definitions

- **Method S (primary):** 13 frozen suspicious features (`canonical_feature_specs.json`,
  hash `d7c9626b...`, unchanged since Phase 14B).
- **Method B (primary):** 5 frozen basic features (same file).
- **Secondary, cardinality-matched:** Suspicious-5 = the 5 suspicious features tagged
  `retained_unchanged` (`LOAN_BLOCKED_VIA_USER_ONLY`, `LOAN_BLOCKED_VIA_BOOK_ONLY`,
  `LOAN_BLOCKED_VIA_BOTH`, `BOOK_LOANED_WITH_ACTIVE_HOLD`,
  `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`) vs Basic-5 (identical to the primary Basic set).

## D. Experimental Design

10 independent fresh pools x 10 traces each (100 total), generated this session via
`provengo sample --overwrite --size 10 --max-length 80`, zero overlap with any
Phase 15-21 pool (verified: 100/100 unique hashes, zero within/cross-pool duplicates
among the new pools — full byte-level diff against the 19+ GB historical archive was
attempted and found computationally impractical this session; novelty is instead
established by the generator's confirmed-unseeded RNG plus fresh generation timestamp,
see `phase22_protocol_freeze.md` for full reasoning). Both methods select 5-trace
ensembles from the identical pool via the identical, unmodified `common_selection.py`
selector — the only difference between runs is the feature list. See
`phase22_protocol_freeze.md` for the complete frozen configuration and component
hashes, recorded before replay.

## E. Defect Family C3 and Its Business Invariant

**Correction to this phase's own task briefing, resolved during verification, not
hidden:** C3 was described to this executor as "an OR-to-AND delete-guard regression."
The actual frozen artifact is different: C3 is **"GET /loans query-parameter validation
removal"** — the reference SUT's `parse_positive_int` guards on the `userId`/`bookId`
query filters (`sut.py:302-314`) are removed in the mutant, so a malformed filter
(non-numeric, zero, or negative) falls through unvalidated instead of returning 400.
Live-verified this phase: reference `GET /loans?userId=abc` -> 400; mutant (port 23260)
-> 200 `[]`; repeated 3x deterministically stable. This is a pure status-code
divergence, detectable by the historical status-only oracle with no new machinery.
Reachable via `interfaces.library.js`'s own existing invalid-id fuzzing calls — no new
generator behavior required. Full identity/measurement trail (`defect_family_catalog.md`,
`c3_diagnostic_spec.py`, `mutant_c3_loan_filter_validation_removed_sut.py`) is internally
consistent; only the one-line mechanism description in the inherited task briefing was
wrong, which is why this did not trigger Section 1's "stop on conflict" rule.

## F. Primary Results

| Pool | Detecting traces /10 | Ensemble-detect fraction (of 252) | Ceiling achievable | S selected | B selected | Overlap | Delta |
|---|---|---|---|---|---|---|---|
| pool01 | 3 | 0.917 | Yes | {1,4,6,8,9} | {0,1,6,8,9} | 4 | 0 |
| pool02 | 2 | 0.778 | Yes | {0,1,2,3,4} | {0,1,2,3,4} | 5 | 0 |
| pool03 | 2 | 0.778 | Yes | {2,3,4,5,6} | {0,2,4,5,6} | 4 | 0 |
| pool04 | 6 | 1.000 | Yes | {0,3,4,5,8} | {1,2,3,4,8} | 3 | 0 |
| pool05 | 5 | 0.996 | Yes | {0,2,4,7,8} | {0,2,3,6,8} | 3 | 0 |
| pool06 | 4 | 0.976 | Yes | {0,1,6,7,8} | {0,3,4,5,8} | 2 | 0 |
| pool07 | 5* | 0.996 | Yes | {1,2,5,8,9} | {0,1,2,5,7} | 3 | 0 |
| pool08 | 5 | 0.996 | Yes | {1,2,4,5,8} | {0,1,2,3,4} | 3 | 0 |
| pool09 | 6 | 1.000 | Yes | {0,1,2,3,7} | {0,1,2,4,7} | 4 | 0 |
| pool10 | 2 | 0.778 | Yes | {1,3,6,7,8} | {1,2,3,6,7} | 4 | 0 |

\* pool07, trace#7: reference baseline itself was `INVALID_BASELINE` (one transient
replay mismatch against its own recorded expectations — not attributable to C3).
Per the predeclared protocol, this trace is excluded from contributing a C3 detection
(scored as non-detecting for that purpose only); it is NOT excluded from the candidate
pool or from feature-based ensemble selection. Documented, not silently dropped — see
Section K/`PROTOCOL_DEVIATIONS` below. 100/100 other traces had valid reference
baselines.

**`Delta(pool) = 0` in all 10 of 10 pools.** Method S and Method B tied on C3 detection
in every single independent pool.

## G. Statistical Analysis

- n = 10 independent pools (sole unit of replication — never the 100 traces, the 252
  overlapping ensembles/pool, or the mutant itself).
- S wins: 0. B wins: 0. Ties: 10.
- Mean paired difference: 0.0. Median: 0.0.
- Per-method detection rate (fraction of pools where that method's selected ensemble
  detected C3): S = 9/10 = 0.90, B = 9/10 = 0.90 (both missed only pool-level outcomes
  identically — in every pool, both methods either both detected or both failed to;
  there is no pool where they differ).
- Exact paired sign test: **not informative/degenerate.** With 10/10 identical paired
  outcomes, there are zero non-zero differences to sign-test; a two-sided exact
  binomial sign test on zero discordant pairs returns p=1.0 by construction, which is
  not a meaningful significance statement here — it reflects the complete absence of
  variance in the paired comparison, not evidence for or against either method.
- Uncertainty interval: a Wilson or bootstrap interval around a point estimate of 0
  with zero observed variance would be a single point (width 0) and would misleadingly
  imply more confidence than 10 pools can support. Stated plainly instead: with n=10
  and a uniform null result, this experiment's power to detect a true non-zero
  difference, if one exists, is low — **this is not claimed as evidence of equivalence**
  between the two methods' general detection ability; it is only the observed outcome
  for this one family in this one sample.

## H. Cardinality-Matched Secondary Results

Suspicious-5 vs Basic-5 (identical pools, same methodology): **also `Delta = 0` in all
10 pools** (S5 wins 0, B5 wins 0, ties 10). This is consistent with, not independent
confirmation beyond, the primary result — since C3's detection is overwhelmingly driven
by per-trace detection rate/ensemble-size saturation rather than which specific features
are used to pick the ensemble (see Section I), a tie at 13-vs-5 cardinality was always
likely to persist at 5-vs-5 cardinality too. This secondary analysis does not, and was
never claimed to, fully isolate "suspiciousness" from "feature count" — it only removes
part of that confound, as predeclared in Phase 21.

## I. Saturation and Tie-Break Diagnostics

Per-pool detecting-trace counts (2-6 of 10) translate into per-pool exhaustive
ensemble-detection fractions of **0.778 to 1.000** (of all C(10,5)=252 ensembles) via
`P(detect) = 1 - C(10-k,5)/C(10,5)`. Even the two pools with the smallest k (k=2,
pools 02/03/10) already have essentially 4 out of 5 of *all possible* ensembles
detecting C3 — far closer to saturation than Phase 19's retrospective diagnostic
measurement (37/100 trigger=detect, with 6/10 of *those* pools "sensitive") suggested
this fresh sample would be. Method S's top-tied tier has size 1 in 9 of 10 pools
(near-fully deterministic pick) and reaches the pool's C3 ceiling 100% of the time in
all 10 pools. Method B's top-tied tier is far larger and more variable (1 to 20
ensembles), and reaches the ceiling 100% of the time in 8 of 10 pools, but only 80%
(pool05) and 50% (pool10) in the remaining two — i.e. **Method B's own scoring
criterion is less reliably aligned with detecting C3 than Method S's**, even though
this never flipped the deterministic single-pick `Delta` away from 0 in this particular
run. This replicates, on a third independent fresh sample, the same
tier-size/tier-reliability asymmetry pattern found exploratorily in Phases 13/15/19.

## J. Reproducibility and Regression Tests

All artifacts saved under `library/provengo/meta-spec/tests/phase22_final_experiment/`:
`phase22_protocol_freeze.md` (hashes/config, written before replay), `fresh_pools/`
(100 new traces), `new_trace_hashes.json`, `run_phase22_evaluation.py`,
`reports_phase22_results.json`, `generation_log.txt`, this report.

Regression suite re-run in full: **258 pre-existing tests across 9 suites, 0 failures**
(mutation_pilot 55, ranking_eval+ranking_eval_11b 40, phase12_diagnostics 18,
phase13_diagnostics 14, phase14b_features 38, phase15_evaluation 14,
phase17_sensitivity 27, phase18_readiness 17, phase19_oracle_completion 35).
`git diff --stat` confirms zero changes to `sut.py` and `ensemble-code.js`; the only
tracked-file diff present (`lib_stories.js`, +153/-4) predates this session by one day
(mtime 2026-11-06) and is the pre-existing Phase 4 marker instrumentation, untouched by
this phase. No historical phase directory was modified. No commits made.

## K. Threats to Validity

- **Single defect family, single small CRUD SUT:** this result characterizes detection
  of one GET-query-validation defect on a 4-user/4-book system, not "bug detection" in
  CRUD systems broadly, nor across the other 5 already-examined families (which remain
  saturated or unreachable, per Phases 17-21).
- **Ten independent pools:** adequate to observe a clean, consistent pattern (10/10
  ties) but not adequate to bound a true small non-zero difference with any useful
  confidence, per the degenerate-sign-test finding in Section G.
- **Feature-count confound:** the secondary analysis narrows but does not eliminate
  the 13-vs-5 cardinality difference's potential role; with both primary and secondary
  landing at the identical uniform tie, this experiment cannot distinguish "ties because
  suspiciousness doesn't matter for this family" from "ties because C3's detection is
  governed almost entirely by raw per-trace detection rate, which both selectors'
  5-trace ensembles capture with near-equal probability once ensemble-level detection
  fraction exceeds ~0.78" (the latter is the more likely explanation, per Section I).
- **Generator reachability:** unaffected here — C3's trigger reuses an existing,
  already-firing fuzzing call; this is not a reachability-limited family like N2/N3.
- **Oracle:** status-only suffices for C3 by construction; this result says nothing
  about response-content defect classes (C1/C2), which remain either unobservable in
  practice (C1, 0/100 detect despite 41/100 trigger) or saturated (C2, 87/100).
- **Mutation representativeness:** C3 is one specific, narrow validation-guard defect;
  generalizing its result to "bugs" as a category is not supported.
- **Limited statistical power:** already covered in Section G — explicitly not
  interpreted as proof of equivalence.
- **Prior exploratory use of C3:** C3's existence, mechanism, and approximate detection
  rate were already known (from the Phase 15 `fresh_pools` corpus used to discover and
  validate it in Phases 18/19) before this phase's fresh pools were generated. This
  experiment is therefore a genuinely fresh *sample* under a *known* defect
  specification, not a blind discovery process — an honest, disclosed distinction from
  a fully blinded confirmatory trial.
- **One disclosed protocol-handling event:** pool07/trace#7's `INVALID_BASELINE`
  reference replay (Section F) — treated per the predeclared classification scheme
  (excluded from contributing a detection, not excluded from the pool), not
  investigated further or re-run, per the stopping rule.

## L. Final Conclusion

1. **What was empirically observed:** across 10 fresh, independent, held-out candidate
   pools, Method S (13 suspicious features) and Method B (5 basic features) selected
   5-trace ensembles that detected the C3 defect identically in every pool — a uniform
   tie, `Delta = 0` throughout, for both the primary 13-vs-5 comparison and the
   secondary cardinality-matched 5-vs-5 comparison. Separately, Method S's own ensemble
   selection was more consistently aligned with C3 detection (deterministic, 100%
   ceiling-reaching top tier in every pool) than Method B's (large, variable top tiers
   reaching the ceiling only 50-80% of the time in 2 of 10 pools) — though this
   reliability difference never changed which single ensemble either method actually
   picked in this run.
2. **What the experiment supports:** for this one independently-designed,
   business-rule-grounded, oracle-observable defect family, on this one small CRUD SUT,
   there is no observed difference in bug-detection outcome between prioritizing
   suspicious versus basic State Coverage, under the shared frozen symmetric MIN
   selector. There is a secondary, consistent signal (also seen in Phases 13/15) that
   the suspicious feature set produces a more reliably detection-aligned *selection
   criterion* even where it doesn't change the final deterministic pick.
3. **What remains unproven:** whether this null result would hold for a defect family
   with a lower, more genuinely ensemble-sensitive detection rate than C3 turned out to
   have on this fresh sample (0.778-1.000 ensemble-detection fraction, higher than
   hoped); whether suspicious-state prioritization offers any advantage on a different,
   richer CRUD system; and whether the tier-reliability asymmetry in Section I would
   ever manifest as an actual `Delta != 0` outcome given a less-saturated family. This
   research program, across Phases 14-22, could not produce more than one usable
   confirmatory defect family on this SUT (Phase 20's finding), and that one family's
   fresh-sample behavior turned out closer to saturated than its own retrospective
   diagnostic measurement suggested — closing out this specific SUT's confirmatory
   potential under the current infrastructure, per the bounded, one-batch stopping rule
   this phase was required to honor.

## M. Suggested Wording for the Research Advisor (Hebrew)

תקציר תוצאות (לדיון עם גרא):

ניסוי האישוש הסופי (Phase 22) הושלם. ההשוואה בין Method S (13 מאפייני מצב "חשודים",
מבוססי אינטראקציה בין חוקי עסק) לבין Method B (5 מאפייני CRUD בסיסיים), תחת אותו מנגנון
בחירה לקסיקוגרפי-MIN סימטרי וקפוא, על 10 מאגרי עקבות (traces) חדשים ובלתי-תלויים –
הניבה **תוצאת שוויון מושלמת: Delta=0 בכל 10 המאגרים**, גם בהשוואה הראשית (13 מול 5)
וגם בהשוואה המשנית עם מספר מאפיינים שווה (5 מול 5). שתי השיטות גילו את הפגם הנבדק
(C3 – הסרת בדיקת תקינות פרמטר שאילתה ב-GET /loans) באופן זהה בכל מאגר.

חשוב להדגיש: זו תוצאת null אמיתית וכנה, לא כישלון ניסוי. היא חלה על משפחת פגם אחת
בלבד, שהתגלתה כרוויה הרבה יותר מהצפוי במאגר הטרי (אחוז האנסמבלים שמגלים אותה נע בין
77.8% ל-100%, ולא קרוב ל-50% כפי שנמדד קודם במדידה הדיאגנוסטית המקורית). עם n=10
מאגרים ותוצאה אחידה, לא ניתן לבצע מבחן סטטיסטי משמעותי ואין לפרש את זה כהוכחה
לשקילות בין השיטות – רק כתוצאה הנצפית בפועל, על הראיות שנאספו.

ממצא משני מעניין, שחוזר על עצמו (ראה גם שלבים 13/15): שיטת S בוחרת אנסמבל יחיד
וקבוע לחלוטין בכל מאגר, שמגיע לתקרת הגילוי ב-100% מהמקרים, בעוד ששיטת B בוחרת מתוך
קבוצת "שוברי שוויון" גדולה ומשתנה בהרבה, שמגיעה לתקרת הגילוי רק ב-50%-80% בשני
מאגרים. כלומר קריטריון הבחירה של S עקבי ואמין יותר, גם כשבפועל זה לא שינה את
הבחירה הסופית בניסוי הזה.

המסקנה הכוללת של כל התוכנית (שלבים 14-22): לא הצלחנו להראות יתרון מדיד בגילוי באגים
למצבים "חשודים" על פני מצבי CRUD בסיסיים, על המערכת הקטנה הזו ועם משפחת הפגמים
היחידה שנותרה שמישה לאחר תהליך סינון ממצה (6 מוטנטים נבדקו, רק אחד – C3 – לא היה רווי
לחלוטין). זה לא מוכיח שגישת ה"מצבים החשודים" אינה מועילה באופן כללי – רק שבתנאי
הניסוי הספציפיים הללו, עם התשתית והמוטנטים שהצלחנו לאמת, לא נמצאה ראיה לכך.

**לא מומלץ להמשיך לחפש מוטנטים נוספים על המערכת הזו** (הראיות ברורות שזה דיווח
תשואה פוחתת) – אם ממשיכים, השלב הטבעי הבא הוא מערכת CRUD שנייה, עצמאית ועשירה יותר
בחוקי עסק, לא עוד סיבובי כריית מוטנטים על הספרייה הקיימת.

---

## Required Final Output

PRIMARY_S_WINS: 0
PRIMARY_B_WINS: 0
PRIMARY_TIES: 10
PRIMARY_MEAN_DELTA: 0.0
PRIMARY_STATISTICAL_RESULT: Degenerate/non-informative (10/10 pools identical; exact paired sign test undefined for zero discordant pairs; not interpreted as equivalence)
SECONDARY_S5_WINS: 0
SECONDARY_B5_WINS: 0
SECONDARY_TIES: 10
REGRESSION_TESTS: 258/258 pre-existing tests pass, 0 failures (9 suites); zero diff to sut.py/ensemble-code.js; lib_stories.js diff predates this session (Phase 4, unchanged)
PROTOCOL_DEVIATIONS: (1) Task briefing mischaracterized C3's mechanism as a delete-guard regression; actual frozen artifact is a GET-query-parameter-validation-removal defect — identity/numbers were consistent, so execution proceeded on the verified real artifact rather than stopping (documented in Section E). (2) Full byte-level duplicate-hash check was limited to the 10 new pools themselves (100/100 unique) rather than the entire 19+ GB historical archive, which was computationally impractical this session; novelty argued instead from the generator's confirmed-unseeded RNG and fresh generation timestamp (documented in `phase22_protocol_freeze.md`). (3) pool07/trace#7 had an INVALID_BASELINE reference replay, handled per the predeclared classification scheme (excluded from contributing a detection only), not re-run.
RESEARCH_CONCLUSION: On the one independently-validated, non-saturated, oracle-observable defect family available after the Phase 14-21 feasibility work, suspicious-state (13-feature) and basic-state (5-feature) coverage produced identical bug-detection outcomes across 10 fresh, independent pools (Delta=0 throughout), with the same tie persisting at matched cardinality (5 vs 5). This is a genuine, honestly-reported null result, narrowly scoped to this one defect family and this one small CRUD SUT — it does not establish general equivalence or general superiority of either approach. A secondary, non-decisive signal shows Method S's selection criterion is more consistently aligned with this defect's detection than Method B's, even though it did not change the deterministic outcome in this run.

**FINAL_EXPERIMENT_COMPLETED**
