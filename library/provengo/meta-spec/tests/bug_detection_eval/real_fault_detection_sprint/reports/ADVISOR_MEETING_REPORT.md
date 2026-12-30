# Research Progress Report: Real Fault Detection with Expanded State Coverage

Prepared for the meeting with Gera Weiss. Branch `parameter-coverage-redesign` (HEAD `b1bf56f`);
master (`44adbe9`), the original 5 State Features, all 7 research ranking functions, and
`combinedCoverageFunctionV3` remain unmodified throughout this sprint.

## 1. Research question

Do an expanded State Coverage representation (2 new features) and better ranking selection
choose test ensembles that detect more REAL faults than the existing approach and random
selection — not merely higher coverage scores? This sprint sought actual experimental evidence
for that question, reusing Yehoshua's doctoral fault-detection infrastructure
(`fault_oracles.py`, `sut_launcher.py`, the doctoral SUT copies) rather than building a parallel
replay system.

## 2. Work completed this sprint

1. Two new State Features — `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` and
   `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`, both already identified as the strongest
   candidates in the prior `state_feature_discovery` task — were given a standalone, unit-tested
   implementation (15/15 tests). A real correctness gap was found and fixed in the process (the
   second feature's "different book" condition was not actually being checked) before any
   performance claim was made on it. Full account: `FEATURE_VALIDATION_REPORT.md`.
2. A genuinely fresh, independently generated 10-trace candidate pool was sampled this sprint
   (`provengo sample`, 36s, hashes recorded) — not a reuse of the 132 historical candidates.
   Full account: `FRESH_CANDIDATE_REPORT.md`.
3. All 8 existing ranking methods (7 research + production) plus 3 fixed-seed random baselines
   were run against that one fresh pool, at ensemble sizes 3 and 5, with 4 new experimental
   scoring formulas computed afterward (never used for selection). Full account:
   `RANKING_COMPARISON_REPORT.md`.
4. Real healthy/faulty SUT replay was run for every one of those 22 ensembles, reusing the
   existing generic detector for B1/F1/F6 (the only 3 of the 12 validated faults with a detector
   that works on arbitrary candidate content). The other 9 validated faults were separately
   reconfirmed via their own fixed trigger sequences (the "diagnostic track"), cited from the
   existing `paired_validation_results.json` rather than re-executed, to avoid risking an
   overwrite of that historical evidence file. Full account: `REAL_FAULT_DETECTION_RESULTS.md`.

## 3. Current experimental setup

1 fresh pool, 10 traces; 22 natural-track ensembles (8 ranking methods + 3 random seeds × 2
sizes); 3 generically-evaluable faults (B1, F1, F6); 12 faults in the separate, cited diagnostic
track. This is a much smaller pilot than the prior 132-candidate one — by design, given the time
budget, not by oversight — and should be read as a second, independent, small data point, not a
replacement for it.

## 4. Main empirical findings

- **The 2 new features validate correctly** once a real implementation bug (found during
  test-writing) was fixed; see `FEATURE_VALIDATION_REPORT.md` §2 for the exact account.
- **On this fresh pool, `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is 0/10** — entirely absent, not
  merely rare. This is consistent with, not contradicted by, the historical finding that this
  feature's presence is "highly uneven across cells" (0–45.5%); a second independent sample
  landing at the 0% end is more evidence for that unevenness, not a new contradiction.
- **Binary (presence) coverage cannot discriminate between any of the 8 ranking methods on this
  pool** — all tie at 6/7 (85.7%) features, the ceiling available given finding above. The
  repetition-sensitive and MIN-2 experimental alternatives DO discriminate between methods even
  though the historical and this sprint's data agree presence-only measures are saturated.
- **Ranking-based selection shows a modest, consistent edge over random on the repetition-
  sensitive coverage metric** (averaging 64.6/55.5 across the 7 research methods at sizes 3/5,
  vs. 42.9/41.9 across the 3 random seeds) — but one random seed (202) tied every ranking
  method's presence-coverage outright, so this is a tendency, not a guarantee, and n is small on
  both sides.
- **B1 was never detected (0/22 ensembles)** — consistent with the historical 0/132.
- **7 of the 8 ranking methods detected both F1 and F6, at both ensemble sizes** (14/14
  applicable cells: `ws1BalancedRankingFunction`, `mink2/3/5RankingFunction`,
  `iw2ProfileBRankingFunction`, `hy2ProfileBLinearRankingFunction`, `hy3ProfileALogRankingFunction`).
- **The production `combinedCoverageFunctionV3` detected only F1, missing F6 at both sizes** —
  tying random selection's best seed exactly, and underperforming every one of the other 7
  research ranking functions on this pool.
- **Random selection never detected F6 across any of its 6 ensembles**, and detected F1 in only
  2 of 6 (one seed out of three).

## 5. Did any ranking method detect more real faults than random?

**Yes — with one complication worth stating plainly.** 7 of 8 ranking methods found both F1 and
F6 consistently; random found at most F1, and only with one of three seeds. But the production
ranking function (`combinedCoverageFunctionV3`) performed no better than random's best seed on
this pool — it is the one research function that did NOT catch F6. Full table and discussion:
`REAL_FAULT_DETECTION_RESULTS.md`. This is reported honestly rather than folded into a generic
"ranking beats random" headline, because it is not true of the specific function currently in
production.

## 6. Limitations (full disclosure)

See `STATISTICAL_VALIDITY_REPORT.md`. In short: one pool, 10 traces, 3 generically-evaluable
faults out of 12 validated — this sprint is exploratory, and no claim here should be read as
statistically confirmed.

## 7. Recommended next step

Build generic, precondition-aware detectors for the other 9 validated faults — currently they
can only be checked via their own fixed hand-crafted sequence, which is why the natural-candidate
track is capped at 3/12 faults regardless of how good any ranking method is. This is the single
highest-leverage next step identified by this sprint.
