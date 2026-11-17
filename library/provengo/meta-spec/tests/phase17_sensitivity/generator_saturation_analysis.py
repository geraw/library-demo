"""
Phase 17 Section 9 -- quantify, not merely assert, whether increasing pool size (number
of candidate traces per pool) would help or hurt experimental sensitivity for families
at different trace-level detection rates. Uses the measured rates from
`full_corpus_diagnosis_results.json` (N1: 69/100 = 0.69; N2: 3/100 = 0.03; N3: 0/100,
illustrated parametrically since a rate of exactly 0 gives p_detect=0 at every n).

Does NOT change the generator. Does NOT implement a pool-size change. Purely a
what-if calculation using `feasibility_gate.p_ensemble_detects`.
"""
from __future__ import annotations

import os
import sys
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from feasibility_gate import p_ensemble_detects, classify  # noqa: E402

M = 5  # ensemble size -- held fixed throughout; the task does not authorize changing it.


def asymptotic_p_detect(p_trace: float, m: int = M) -> float:
    """As n -> infinity at fixed trace-level rate p_trace (sampling-without-replacement
    converges to sampling-with-replacement), P(ensemble detects) -> 1 - (1-p_trace)^m.
    This is the ceiling a pool-size increase can approach but never exceed for a FIXED
    underlying trace-level rate -- raising n alone cannot push a family past this limit;
    only a change that raises p_trace itself (e.g. a generator bias, explicitly
    disallowed) could do that."""
    return 1 - (1 - p_trace) ** m


def main():
    print("=== N1-like family (measured trace-level rate p=0.69) ===")
    print(f"Asymptotic ceiling as n->inf: {asymptotic_p_detect(0.69):.6f}")
    for n in (10, 15, 20, 30, 50, 100):
        k = round(n * 0.69)
        v = classify(f"N1@n={n}", n, k, M)
        print(f"  n={n:4d} k={k:4d}  P(detect)={v.p_detect:.6f}  band={v.band}")
    print("Conclusion: already essentially at the asymptotic ceiling (~0.999) even at")
    print("n=10; raising pool size for a family already this common cannot meaningfully")
    print("reduce its saturation -- confirms the task's own warning quantitatively for")
    print("THIS specific family, rather than asserting it qualitatively.")
    print()

    print("=== N2-like family (measured trace-level rate p=0.03) ===")
    print(f"Asymptotic ceiling as n->inf: {asymptotic_p_detect(0.03):.6f}")
    for n in (10, 30, 100, 300, 1000):
        k = round(n * 0.03)
        v = classify(f"N2@n={n}", n, k, M)
        print(f"  n={n:5d} k={k:4d}  P(detect)={v.p_detect:.6f}  band={v.band}")
    print("Conclusion: raising n moves this family from ALMOST_IMPOSSIBLE (effectively")
    print("absent at n=10) into SENSITIVE_TO_SELECTION already by n~30, converging")
    print("toward the ~14.1% asymptotic ceiling. This IS a real, quantified improvement")
    print("achievable by pool-size alone, at this measured rate -- correcting an initial")
    print("hand-computed guess during this phase's own drafting, which wrongly assumed")
    print("the family would stay ALMOST_IMPOSSIBLE at every n; rerunning the actual")
    print("formula showed otherwise, and the corrected conclusion is reported here rather")
    print("than the discarded first guess. The remaining caveat: the ~14% ceiling is a")
    print("per-ensemble detection probability, not a certainty -- a single future run at")
    print("n=30-100 would very likely still show several pools where neither Method S")
    print("nor Method B happens to detect N2 at all, so this materially helps but does")
    print("not single-handedly guarantee a fully discriminating experiment.")
    print()

    print("=== Where exactly does the SENSITIVE_TO_SELECTION band sit, for reference? ===")
    for p in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9):
        print(f"  trace-level p={p:.1f} -> asymptotic P(detect)={asymptotic_p_detect(p):.4f}")
    print("A trace-level rate roughly in [0.01, 0.40] keeps the FIVE-trace ensemble-level")
    print("detection probability within the predeclared [0.05,0.95] band at large n --")
    print("this is a property of the fixed ensemble size m=5 and the 1-(1-p)^5 formula,")
    print("not a per-family tuning choice.")


if __name__ == "__main__":
    main()
