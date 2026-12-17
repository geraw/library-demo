# Does Tie-Breaking Affect Actual Fault Detection? (brief §5)

## The question

Can two ensembles — same pool, same size, same ranking function, the EXACT same primary score,
but different trace composition — detect different faults when actually replayed against the
faulty SUTs?

## Method

Took 2 pairs of tied-but-different ensembles directly from the stability data (brief §3):
`ws1BalancedRankingFunction`'s variant A ([0,5,6]) vs. variant B ([3,6,7]), and
`mink2RankingFunction`'s variant A ([0,2,6]) vs. variant B ([2,6,7]) — all four at the exact same
score (100.000) for their respective function. Ran the full currently-available detector set
against each: B1/F1/F6 (generic status-mismatch, reused unmodified from
`evaluate_candidate_3fault.py`), F2/F5 (BODY, Phase 2), F3/F4/C3/B2 (STATE, this phase). C1 was
excluded (0/220 applicable on any pool checked — see `ORACLE_VALIDATION_RESULTS.md`).

## Results

| Ensemble | Detected faults | Infra notes |
|---|---|---|
| `ws1Balanced` variant A `[0,5,6]` | F1, F5 | none |
| `ws1Balanced` variant B `[3,6,7]` | F1, F5, **C3** | none |
| `mink2` variant A `[0,2,6]` | F1, F5, F6, **C3** | none |
| `mink2` variant B `[2,6,7]` | F5, C3 | **B1/F1/F6 family: `TimeoutError` starting the SUT (one transient infra hiccup under heavy concurrent load) — NOT_EVALUATED for B1/F1/F6, not confirmed absent** |

## Answer: YES — confirmed with real data, not merely plausible

`ws1Balanced` variant A detects {F1, F5}; variant B — same function, same exact score, same pool,
same size, ONE different trace — detects {F1, F5, **C3**}. This is an unconfounded, clean
comparison (zero infra errors on either side) and it directly answers the brief's question: two
ensembles tied on primary ranking score can have substantially different actual fault-detection
capability. **Which ensemble the optimizer happens to return on a given run therefore matters for
fault detection outcomes, independent of which ranking function was used** — exactly the risk
tie-breaking strategies (brief §4) exist to manage.

The `mink2` pair reinforces this (variant A additionally confirms F6 that variant B does not), but
**variant B's comparison is NOT clean**: its B1/F1/F6 family hit a transient SUT-startup timeout
(under concurrent system load from the stability batch running at the same time), so its F1/F6
status is `NOT_EVALUATED`, not confirmed absent. Per the brief's own rule, this is reported as
such rather than silently counted as "mink2 variant B doesn't detect F6" — it might, this
particular run simply couldn't check.

## What this does NOT establish

- Sample size is 2 pairs, 1 pool, 2 functions. This is direct evidence the *effect exists*,
  not a measurement of how LARGE or how common it is across functions/pools/sizes.
- C3 appearing in 3 of the 4 ensembles checked here is consistent with — but does not by itself
  re-confirm beyond — `ORACLE_VALIDATION_RESULTS.md`'s finding that C3's precondition is
  applicable in ~90% of natural traces; it was expected to appear often.
- This does not identify WHICH tie-breaking strategy (B, C, or D) would reliably pick the
  higher-detecting variant — only that the choice matters. Strategy D (complementary diversity)
  is the most plausible candidate to investigate first, since C3's extra detection coincided with
  a trace-composition change, but this was not tested here.
