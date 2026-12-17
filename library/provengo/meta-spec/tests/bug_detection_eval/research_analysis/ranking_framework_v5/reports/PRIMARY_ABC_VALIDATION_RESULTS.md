# Primary A/B/C Validation Results (mink5RankingFunction, 8 fresh independent pools)

## Headline result: Phase 4's preliminary signal for Combined features does NOT replicate

Phase 4 (n=3 pools): mean distinct faults detected A=3.67, B=3.67, C=4.00 — "Combined never worse
than Original, strictly better once."

**Phase 5 (n=8 fresh, independent pools, more than double the sample):**

| Pool | A detected | n | B detected | n | C detected | n |
|---|---|---|---|---|---|---|
| pool_0 | F4,F5,F6 | 3 | F4,F5,F6 | 3 | F4,F5,F6 | 3 |
| pool_1 | F2,F5,F6 | 3 | F2,F5,F6 | 3 | F2,F5,F6 | 3 |
| pool_2 | F1,F2,F5,F6 | 4 | F1,F2,F5,F6 | 4 | F1,F2,F5,F6 | 4 |
| pool_3 | F1,F4,F5,F6 | 4 | F1,F4,F5 | 3 | F1,F4,F5,F6 | 4 |
| pool_4 | F5,F6 | 2 | C3,F5,F6 | 3 | F5,F6 | 2 |
| pool_5 | F1,F4,F5,F6 | 4 | F1,F5,F6 | 3 | F1,F4,F5,F6 | 4 |
| pool_6 | C3,F1,F5,F6 | 4 | C3,F1,F5,F6 | 4 | C3,F1,F5,F6 | 4 |
| pool_7 | C3,F1,F2,F4,F5,F6 | 6 | C3,F1,F2,F4,F5,F6 | 6 | C3,F1,F2,F4,F5,F6 | 6 |

**Mean: A=3.75, B=3.625, C=3.75. Median: A=4.0, B=3.0, C=4.0.**

**C vs. A: 0 wins / 8 ties / 0 losses — Combined is EXACTLY identical to Original in every single
one of the 8 pools, both in which faults get detected and (in 7/8 pools) in which ensemble gets
selected at all.** This is a complete, clean null result for H1 ("Combined Features improve
distinct fault detection compared with Original Features") on independent data — CONFIRMED null,
not merely "inconclusive": the paired difference is exactly zero in every pool, not just small or
noisy.

**B vs. A: 1 win / 5 ties / 2 losses** (mean −0.125, essentially noise-level). H2 ("Replacing
Original Features with New Features alone does not necessarily improve fault detection") is
CONFIRMED — if anything the point estimate leans slightly negative, but the effect is tiny
relative to n=8 and should not be read as "New-only is worse," only as "New-only shows no
detectable benefit and plausibly a small cost here."

## The one pool where selection changed (pool_2) is also the cleanest test of outcome 3→4

`FEATURE_LEVEL_ANALYSIS.md` found Approach A and C select the identical ensemble in 7/8 pools,
diverging only in `pool_2` (A picked trace 9, C picked trace 5 instead — `[0,1,4,8,9]` vs.
`[0,1,4,5,8]`). **Even there, the detected-fault set is byte-identical: `{F1,F2,F5,F6}` either
way.** This is the single cleanest demonstration available from this phase's data that adding the
new features can change the *selection decision* (outcome 3) without changing the *fault-detection
outcome* (outcome 4) — the two are not the same thing, and this phase's data shows a case where
they diverge in the "no effect" direction.

## F3: Phase 4's one natural-sampling detection does not repeat

Phase 4 flagged F3 as detected on a natural trace for the first time ever (PRELIMINARY, n=1,
explicitly not attributed to a specific feature). **Across all 8 of this phase's pools and all 3
approaches, F3 was never DETECTED once** — it was NOT_APPLICABLE in most evaluations and
NOT_DETECTED in the few where it was applicable (see `PER_FAULT_DETECTION_ANALYSIS.md`). This is
exactly the kind of non-replication the brief's "do not use historical discovery results as
independent confirmation" rule anticipates — Phase 4's F3 detection stands as a genuine one-off
observation, not a reproducible capability, until/unless it recurs again.

## Applicability-adjusted detection rate (secondary metric, reported separately per brief section 13)

| | A | B | C |
|---|---|---|---|
| Mean rate | 50.7% | 50.9% | 50.7% |

Essentially identical across all three — unlike Phase 4 (where A's higher rate diverged
noticeably from its raw count ranking), this phase's rate and raw-count rankings agree with each
other and both say the same thing: no meaningful difference between A, B, and C.
