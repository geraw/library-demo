# Phase 18 -- Correction to Phase 17's N2 Projection

Phase 17's `generator_saturation_analysis.py`/`phase17_report.md` Section F projected
N2's future ensemble-level "detection probability" using its **precondition-reach
rate** (3/100 = 3%) as the per-trace rate fed into the saturation formula, concluding
N2 would enter the `SENSITIVE_TO_SELECTION` band around pool size n~=30.

Re-examining Phase 17's own `full_corpus_diagnosis_results.json` this phase (not new
data -- the same file, read more carefully) shows this conflates two different
quantities:

- **Precondition-reach rate**: 3/100 (a successful loan delete occurred).
- **Actual DETECTED rate**: **0/100.** In all 3 cases where the precondition was
  reached, Phase 16/17's own classification is `STATE_REACHED_TRIGGER_NOT_EXECUTED`
  (the documented "model re-attempts createLoan on the same pair" retry, which N2's own
  mutant docstring describes as something the model's bthread *should* do automatically,
  was not observed to occur in any of the 3 cases within the frozen trace-length
  budget).

The saturation formula's `k` parameter is "number of traces that would detect the
family if included in an ensemble" -- that is the DETECTED rate, not the
precondition-reach rate. Using 3% overstates N2's usability: with a **real, measured
k=0 in every one of the 10 actual Phase 15 pools and in every regrouping up to
n=100**, N2 classifies as `ALMOST_IMPOSSIBLE` at every pool size actually measurable
from existing data, not `SENSITIVE_TO_SELECTION` at n~=30 as Phase 17's own report
suggested.

This is reported as a correction to this research program's own prior reasoning, not
attributed to Phase 17 as an error of execution -- Phase 17's own Section K explicitly
flagged "a pool-size increase's benefit for N2-like families is a probabilistic
improvement, not a guarantee," which was the right instinct; this phase's contribution
is replacing that hedge with the harder fact that the guarantee's premise (the trigger
reliably follows the precondition) has itself never been observed to hold, not even
once, in the only data available. Whether increasing pool size would ever let the
trigger actually fire remains genuinely unknown and is NOT re-asserted here in either
direction -- it is reported as unresolved, not re-estimated from the same 3 data
points that already failed to confirm it.

**Practical consequence for Phase 18's feasibility gate**: N2 cannot be counted as a
usable second family alongside C3 based on current evidence. See
`phase18_feasibility_gate_results.py` / `phase18_feasibility_gate_output.txt` for the
resulting gate verdict.
