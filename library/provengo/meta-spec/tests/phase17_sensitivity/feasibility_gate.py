"""
Phase 17 Section 12 -- objective, predeclared feasibility-gate calculator.

Formula exactly as specified by the task:
    P(detection) = 1 - C(10-k,5) / C(10,5)
using the convention C(n, r) = 0 when n < r. Generalized here to arbitrary pool size
`n` and ensemble size `m` (both default to the task's own 10/5), since Section 9 also
requires evaluating pool-size changes -- the n=10,m=5 case is simply
`feasibility(10, k, 5)`.

This module computes feasibility; it does NOT decide which families to use in a future
confirmatory run and does NOT look at Method S/Method B outcomes anywhere. It is applied
BELOW to the three already-measured families (N1/N2/N3) and the catalog candidates
using their OWN already-measured/assumed trace-level rates, exactly as a predeclared,
non-post-hoc criterion -- the thresholds (what counts as "too saturating" or "too rare")
are fixed here, before being applied, not tuned afterward to produce a desired verdict.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import comb
from typing import Optional


def p_ensemble_detects(n: int, k: int, m: int = 5) -> float:
    """Probability a uniformly-random m-trace ensemble out of n candidates (k of which
    individually detect the family) detects it (>=1 of the m is a detector)."""
    if n < m or k < 0 or k > n:
        raise ValueError(f"invalid n={n}, k={k}, m={m}")
    non_detecting = n - k
    miss_count = comb(non_detecting, m) if non_detecting >= m else 0
    return 1 - miss_count / comb(n, m)


# Predeclared feasibility bands (fixed BEFORE applying to any family below; the task's
# own text gives the two extremes ("almost impossible", "almost guaranteed") and asks
# for a third, "sensitive to trace selection" -- the thresholds chosen operationalize
# those three qualitative bands symmetrically around p=0.5, not chosen to favor any
# outcome for a specific family):
NON_DISCRIMINATING_LOW = 0.05    # P(detect) < 5%: "almost impossible" -- too rare to use
NON_DISCRIMINATING_HIGH = 0.95   # P(detect) > 95%: "almost guaranteed" -- too saturating
# Between the two: "sensitive to trace selection" -- a usable, discriminating family.


@dataclass
class FeasibilityVerdict:
    family: str
    n: int
    k: int
    m: int
    p_detect: float
    band: str  # "ALMOST_IMPOSSIBLE" | "SENSITIVE_TO_SELECTION" | "ALMOST_GUARANTEED"


def classify(family: str, n: int, k: int, m: int = 5) -> FeasibilityVerdict:
    p = p_ensemble_detects(n, k, m)
    if p < NON_DISCRIMINATING_LOW:
        band = "ALMOST_IMPOSSIBLE"
    elif p > NON_DISCRIMINATING_HIGH:
        band = "ALMOST_GUARANTEED"
    else:
        band = "SENSITIVE_TO_SELECTION"
    return FeasibilityVerdict(family, n, k, m, p, band)


def feasibility_gate(verdicts: list) -> bool:
    """The task's Section 12 gate: before another confirmatory experiment, at least TWO
    genuinely independent families must show meaningful detection variation, i.e. land
    in SENSITIVE_TO_SELECTION. Returns True iff that bar is met."""
    sensitive = [v for v in verdicts if v.band == "SENSITIVE_TO_SELECTION"]
    return len(sensitive) >= 2


if __name__ == "__main__":
    # Applied here to the three already-measured Phase 15/17 families, at the task's
    # own n=10,m=5 protocol settings (the ACTUAL frozen Phase 15 configuration, not a
    # hypothetical larger pool -- that evaluation is separate, see
    # generator_saturation_analysis.py).
    measured = [
        classify("N1", n=10, k=7),   # mean k~6.9/10 across the 10 pools; k=7 as representative
        classify("N2", n=10, k=0),   # 0/10 per-pool average in practice (3/100 total, <1 per pool typically)
        classify("N3", n=10, k=0),   # 0/100 total
    ]
    for v in measured:
        print(v)
    print("Feasibility gate (>=2 SENSITIVE_TO_SELECTION families) passes:", feasibility_gate(measured))
