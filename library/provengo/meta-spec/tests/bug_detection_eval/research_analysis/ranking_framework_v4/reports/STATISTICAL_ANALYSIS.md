# Statistical Analysis

## Sample size and unit of analysis

n = 3 independent pools, paired within pool (A/B/C share the same pool, size, formula, tie-break
policy, fault inventory — only the feature set varies). This is explicitly too small for any
formal hypothesis test to be meaningful; **no significance test is attempted**, per the brief's
explicit instruction not to manufacture statistical significance from a small sample.

## Paired differences (primary metric: distinct faults detected)

| Comparison | Pool 0 | Pool 1 | Pool 2 | Mean | Direction consistent across pools? |
|---|---|---|---|---|---|
| B − A | −1 | 0 | +1 | 0.0 | **No** — sign changes (loss, tie, win) |
| C − A | 0 | 0 | +1 | +0.33 | **Partially** — never negative, one positive, two ties |

With only 3 paired observations, a mean of 0.0 (B−A) is uninformative — it could reflect "no
real effect" or "a real effect that happens to average to zero over 3 draws" equally well; the
data cannot distinguish these. C−A's "never negative" pattern is the only directionally
consistent signal in this dataset, and even that rests on 2 ties + 1 win out of 3 — far too few
observations to compute a meaningful confidence interval (a 3-observation binomial/sign-test
would have essentially no power here, so none is reported).

## Effect size

Not reported as a standardized effect size (e.g. Cohen's d) — with n=3 and integer-count outcome
data bounded by a small fault inventory (≤10 faults, realistically ≤4 ever applicable-and-
detected per ensemble in this data), a standardized effect size would convey false precision.
The raw paired differences above are the honest unit.

## Confidence intervals

Not computed. A valid interval at n=3 would be so wide as to be uninformative (and several
reasonable nonparametric methods are simply undefined or degenerate at this sample size). Stating
"not computed, because n=3 cannot support it" is itself the correct statistical disclosure here,
per the brief's explicit instruction to use CIs "where the sample supports them" — it does not.

## What WOULD be needed to support a real statistical claim

Per `NEXT_RESEARCH_STAGE.md`'s proposal to expand to ~10 pools: even at n=10 paired
observations, a nonparametric sign test or Wilcoxon signed-rank test on the B−A / C−A
differences would have modest but real power to detect a consistent directional effect (not
a "no effect vs. large effect" test, but enough to distinguish "mean 0, no consistent sign" from
"always positive, even if small"). This is the smallest expansion that would let a future phase
move any of this phase's PRELIMINARY labels toward CONFIRMED or definitively UNSUPPORTED.

## Threats to validity specific to this phase's design

1. **Trace-selection confound**: where A and C selections differ (pool_2), both the state term
   AND the CTD term (computed over a different trace subset) changed simultaneously. This design
   cannot attribute pool_2's F3 detection to the new state features specifically versus the
   particular CTD coverage of the traces C's larger feature set happened to select.
2. **Single ranking formula**: all findings are specific to `mink5`'s MIN-k structure. Brief
   section 6.1 permits, but this phase did not reach, a second mathematically distinct function
   to check whether the A/B/C pattern generalizes or is an artifact of MIN-k specifically.
3. **Single ensemble size (5)**: no claim here extends to size 3 or 10.
4. **Exhaustive-search selection, not the real optimizer**: necessary to remove tie-breaking
   noise from this specific comparison (see `EXPERIMENTAL_PROTOCOL.md`), but means these
   findings have not yet been confirmed through the actual `provengo ensemble` CLI path.
5. **Fault inventory coverage**: 6 of the 10 faults in the frozen inventory (B1, F2, F4, C1, B2,
   and functionally F3 outside pool_2) contributed zero or near-zero discriminating signal this
   phase — the comparison's real information content rests on F1, F5 (uninformative — maximal
   on all 9) minus F6, C3, F3 (informative — vary across approach/pool). Effectively 3 faults
   carried this entire comparison's evidence.
