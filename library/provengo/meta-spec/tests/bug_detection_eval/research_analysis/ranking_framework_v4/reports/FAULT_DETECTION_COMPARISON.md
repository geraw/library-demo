# Fault Detection Comparison — Full Per-Fault Matrix (n=3 pools × 3 approaches = 9 replays)

Source: `data/aggregate_results.json` → `per_fault_status_matrix`, produced by
`aggregate_results.py` directly from each replay's `status_by_fault`, which itself is derived
from each adapter's full per-trace classification (never the adapters' own lossy top-level
boolean dict — see `evaluate_selected_ensemble.py`'s module docstring). Full 6-value vocabulary
preserved; no NOT_APPLICABLE or NOT_EVALUATED outcome is ever counted as a miss below.

| Fault | pool0 A/B/C | pool1 A/B/C | pool2 A/B/C | Ever DETECTED this phase? |
|---|---|---|---|---|
| B1 | NOT_DETECTED / NOT_DETECTED / NOT_DETECTED | NOT_DETECTED ×3 | NOT_DETECTED ×3 | **No, 0/9** |
| F1 | DETECTED ×3 | DETECTED ×3 | DETECTED ×3 | **Yes, 9/9** |
| F6 | DETECTED / **NOT_DETECTED** / DETECTED | DETECTED ×3 | DETECTED ×3 | Yes, 8/9 |
| F2 | NOT_DETECTED / NOT_APPLICABLE / NOT_DETECTED | NOT_DETECTED ×3 | REPLAY_ERROR / NOT_APPLICABLE / REPLAY_ERROR | **No, 0/9** |
| F5 | DETECTED ×3 | DETECTED ×3 | DETECTED ×3 | **Yes, 9/9** |
| F3 | NOT_APPLICABLE ×3 | NOT_DETECTED ×3 | NOT_APPLICABLE / **DETECTED** / **DETECTED** | Yes, 2/9 — **first natural detection of F3 in this research program** |
| F4 | NOT_DETECTED ×3 | NOT_DETECTED ×3 | REPLAY_ERROR / NOT_DETECTED / NOT_DETECTED | No, 0/9 |
| C1 | NOT_APPLICABLE ×3 | NOT_APPLICABLE ×3 | NOT_APPLICABLE ×3 | No, 0/9 (consistent with Phase 3's 0/220; now 0/229 cumulative) |
| C3 | DETECTED ×3 | NOT_DETECTED ×3 | DETECTED ×3 | Yes, 6/9 |
| B2 | NOT_APPLICABLE ×3 | NOT_APPLICABLE ×3 | NOT_APPLICABLE ×3 | No, 0/9 |

## Reading this matrix correctly

- **F1 and F5 are maximally robust** — detected regardless of pool or feature-set choice. They
  carry no information about which approach is better; any approach would "pass" on them.
- **F6 is nearly as robust, with exactly one documented exception**: `pool0_B` — the one case
  this phase found where Approach B's worse discrimination (90/252 ties, `
  FEATURE_DISCRIMINATION_RESULTS.md`) corresponds to a real, concrete missed fault. This is the
  closest thing in this phase's data to a "worse discrimination → worse detection" example, and
  it is reported here precisely because it is the one case that *does* fit that simpler
  narrative (unlike H4's broader finding that the pattern does not hold in general).
- **F3's two detections (both in pool_2, both via Approach B/C's selection, never A's)** is this
  phase's single most interesting new data point — not because it proves anything about the new
  state features causing it, but because it is a genuinely new positive-detection event this
  research program had not previously recorded on natural (non-scripted) traces. Flagged as
  **PRELIMINARY** and worth dedicated follow-up (`NEXT_RESEARCH_STAGE.md`), not treated as
  confirmed causal evidence for either new feature.
- **F2's two REPLAY_ERROR entries** (`pool2_A`, `pool2_C`) are a genuine, isolated infra flake —
  not a concurrent-load artifact (no other background job was running at that time, unlike
  Phase 3's documented contention case) — recorded honestly as REPLAY_ERROR, **not** folded into
  NOT_DETECTED. F2 was never DETECTED this phase on any pool, consistent with Phase 3's own
  root-caused finding that F2's precondition, when it does occur, often produces a genuine
  negative rather than a positive.
- **C1 and B2 remain completely silent (NOT_APPLICABLE, 100% of the time)** across every pool
  this phase added — their precondition shapes simply do not occur under natural sampling at
  this trace length/pool size, now confirmed over meaningfully more natural data than before.

## Applicability-adjusted detection rate (brief section 9's required secondary metric)

Among **only** the fault-evaluation-slots that reached DETECTED or NOT_DETECTED (i.e., excluding
NOT_APPLICABLE/NOT_EVALUATED/REPLAY_ERROR/ORACLE_ERROR from the denominator):

| Approach | Applicable-and-evaluated slots | Detected | Detection rate among applicable |
|---|---|---|---|
| A | 20 | 11 | 55.0% |
| B | 21 | 11 | 52.4% |
| C | 22 | 12 | 54.5% |

(Counted precisely from `status_by_fault` across the 3 pools per approach, via a direct script
pass — not estimated.) **This metric does NOT track the same ranking as the raw detection counts
in `RESEARCH_FINDINGS.md`.** By raw count, C (12) > A=B (11 each); by rate-among-applicable, A
(55.0%) > C (54.5%) > B (52.4%) — A's rate is actually highest because it had fewer applicable
slots to begin with (20 vs C's 22), not because it detected more in absolute terms. This is
exactly the distinction the brief's section 9 warns must be reported separately rather than
conflated: raw count and applicability-adjusted rate answer different questions, and an approach
that merely has *more applicable evaluations* (as C does here, by 2 slots) is not thereby shown
superior — disclosed here explicitly rather than only in the raw-count framing.
