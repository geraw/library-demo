# Complete Research Baseline (Phase 1 of the final optimization sequence)

Consolidates and independently re-verifies (against source code and raw data, not report prose)
everything established across the prior read-only audits and the 5 implementation phases on
branch `ranking-framework-improvements`. No new experiments were run this phase; all numbers
below were either read directly from source/raw JSON this phase, or recomputed from raw data via
`scripts/build_unified_dataset.py` and independently cross-checked (see
`data/unified_experimental_dataset.csv`).

## 12 baseline questions, answered with confidence labels

**1. Which Ranking Functions are mathematically distinct?**
At most 7 of 8, not 8. `ws1BalancedRankingFunction` ≡ `combinedCoverageFunctionV3` exactly
(re-derived from source this phase). **CONFIRMED.**

**2. Which functions are empirically redundant?**
`iw2ProfileBRankingFunction` selection-identical to the above two on the one development corpus
tested (Phase 2 audit) — a dataset-specific finding, not a formula identity. **PRELIMINARY.**

**3. Which functions have the strongest fault-detection evidence?**
Only `mink5RankingFunction` has real, independent (n=8) fault-detection evidence, and that
evidence currently shows no feature-configuration effect (see Q11). 6 of 8 functions have **zero**
fault-detection evidence of any kind. **CONFIRMED** (evidence gap, not a performance ranking).

**4. Which original State Features remain informative?**
All 5 should be retained; 2 of them (`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`,
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`) carry essentially all the real discriminating power at
ensemble size 5 — the other 3 are at or near constant saturation there. **CONFIRMED** (re-derived
from Phase 5's raw per-pool feature counts this phase).

**5. Which new State Features passed implementation validation?**
Both of the two ever attempted: `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` and
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (the latter after a real bug was found and fixed, then
re-verified against `dal.js`). The other 8 originally-discovered candidates were never re-opened.
**CONFIRMED** for the 2; **UNKNOWN** for the other 8.

**6. Which new Features have meaningful independent evidence?**
Neither, for fault detection. Both are implementation-correct and carry non-redundant information
by correlation measures, but neither — alone (Approach B) or combined with the originals
(Approach C) — produced a detectable fault-detection improvement over Original on 8 independent
pools. **CONFIRMED null for fault detection; CONFIRMED non-redundant for information content.**
These are two different claims and must not be conflated.

**7. Is the current CTD configuration sufficiently discriminative?**
Likely not at current sample sizes (consistent with the Phase 2 audit's "~4-5 effective units"
finding; not re-derived from scratch this phase). It is, however, confirmed structurally
independent of the state-feature dimension, so it is not distorting the A/B/C comparison.
**PRELIMINARY** (carried forward), **CONFIRMED** (independence).

**8. How much does tie-breaking affect selection?**
A great deal. All 8 ranking functions, independently re-verified this phase from raw
`stability_analysis.json`, select multiple distinct ensembles across repeats despite an exact,
constant score every time, at ensemble size 3. **CONFIRMED**, directly from raw data, this phase.

**9. How many faults can currently be evaluated reliably?**
10 are wired into the generic pipeline (frozen inventory), but only 6 of those 10 actually fire
with any useful regularity on natural traces (F1, F5, F6, F2, F4, C3); B1/F3/B2/C1 are evaluable
but essentially never detected. 4 more (B3,B4,B5,B6) have working oracles but are not wired in.
**CONFIRMED**, re-derived from source and from Phase 5's 24-evaluation tally this phase.

**10. What is the strongest current A/B/C configuration?**
**Original (A) — not Combined.** Phase 4's preliminary lean toward Combined does not replicate
on 8 independent pools (exact null, 0 wins/8 ties/0 losses for C vs A). There is currently no
fault-detection justification for carrying the extra complexity of Combined forward.
**CONFIRMED**, the single most important correction this baseline makes.

**11. What evidence is still too weak to support a conclusion?**
Whether the A/B/C null result depends on the specific ranking function used (H3) — tested on only
3 pools where the second function happened to agree with the first exactly, so this is not real
independent evidence either way. Also: whether the saturation pattern found at ensemble size 5
holds at size 3 or 10; whether any of the 8 untested original candidate features would validate;
whether retrying the 15 REPLAY_ERROR instances would change F2/F3/F4/B2's specific numbers.
**INCONCLUSIVE** on all four, explicitly.

**12. [Combined with 11 above per the brief's own numbering — see Q11.]**

## What we have genuinely achieved (summary)

A real, working, end-to-end research pipeline: fresh independent pool generation with verified
trace-hash uniqueness, a frozen 10-fault generic evaluation pipeline built from unmodified
doctoral oracles, exhaustive-search ensemble selection with a controlled deterministic
tie-breaking policy, and — critically — a genuinely falsifiable experiment that returned a null
result and was *reported as a null result* rather than reframed as a win. The program has also
twice independently confirmed (Phase 3 directly, this phase again from raw data) that ranking-
function tie-breaking materially affects which ensemble gets chosen, which is arguably the single
most actionable finding for anyone building on `provengo ensemble`'s optimizer today, regardless
of which ranking function or feature set is eventually preferred.

## Integrity

Branch `ranking-framework-improvements` @ `b1bf56f` throughout. `git status --short
--untracked-files=no` empty before and after this phase. `git diff` empty on `ensemble-code.js`,
`interfaces.library.js`, `lib_stories.js`, `dal.js`, both `StrictGuidedRun.java` copies,
`fault_oracles.py`, `sut_launcher.py`, `replay_driver.py` — re-verified this phase, not assumed.
No pool was regenerated, no SUT replay was run, nothing was staged, committed, or pushed. Master
(`44adbe9`) and the backup branch (`parameter-coverage-redesign-backup-ece67d7`) untouched.

One operational note for the user, not a research finding: disk usage climbed to 96%/~23GB free
during this session (prior phases' pool data, each ~300-370MB per pool due to Provengo's own
trace serialization overhead, accumulating across Phases 4-5). Cleanup of superseded raw pool
data (not the reports) is worth doing before any Phase 2 run that generates more fresh pools.
