# Ranking Functions Comparison — All 8 Functions

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, both unchanged throughout
this audit. All formulas below were read directly from `library/provengo/meta-spec/ensemble-code.js`
(lines 57-667) in this task, not copied from a prior report — then cross-checked against
`research_analysis/RANKING_FUNCTION_COMPARISON.md`'s independent, earlier transcription (exact
match, no discrepancy found).

## Inventory

`ensemble-code.js` defines **9** scoring-related functions, of which **8** are ranking functions
proper:

- `rankingFunction` (line 81) — State-Coverage-only, presence-based. This predates the CTD work
  and is **not** one of "the seven research functions" or the production default; it is not
  wired to any `--ranking-function=` CLI name used by any evaluated experiment. Excluded from the
  8-function comparison below; flagged here so it is not silently forgotten.
- `combinedCoverageFunctionV3` — the production default.
- 7 "Pilot Ranking Functions" (`ws1BalancedRankingFunction`, `mink2/3/5RankingFunction`,
  `iw2ProfileBRankingFunction`, `hy2ProfileBLinearRankingFunction`, `hy3ProfileALogRankingFunction`)
  — selected by the screening pilot + robustness follow-up in
  `tests/ranking_function_screening/`, confirmed present and unmodified.

`countMetGoals`/`GOALS` (lines 15-46) is a goal-counting helper, not a ranking function — excluded.

## Formula table (verbatim from source)

| # | Function | Formula | Inputs | Weighting | Repetition? | Rare/important states? | Interactions? | Normalization | Caps/nonlinearity | Can saturate? | Complexity |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `combinedCoverageFunctionV3` (production) | `100·(0.5·S + 0.5·P)` | `S`=state presence fraction (5 features), `P`=CTD presence fraction (26 units) | 50/50 fixed | No (Set union — repeats count once) | No | No | Linear, [0,1]→[0,100] | None | **Yes — both terms are near-saturated in real corpora (below)** | O(events) |
| 2 | `ws1BalancedRankingFunction` | `100·(0.5·r.state + 0.5·r.ctd)` | Same `S`,`P`, computed via a second code path (`pilotObservationRecord`) | 50/50 fixed | No | No | No | Linear | None | Yes | O(events) |
| 3 | `mink2RankingFunction` | `100·(0.5·(1/5)Σmin(c_i,2)/2 + 0.5·P)` | `c_i`=# traces in ensemble independently reaching feature `i` | 50/50 | Yes, capped at 2 | No | No | Linear | Cap at k=2 | Partially (state term can still vary) | O(events) |
| 4 | `mink3RankingFunction` | same, k=3 | same | 50/50 | Yes, capped at 3 | No | No | Linear | Cap at k=3 | Partially | O(events) |
| 5 | `mink5RankingFunction` | same, k=5 | same | 50/50 | Yes, capped at 5 | No | No | Linear | Cap at k=5; **degrades to linear frequency below ensemble size 5** (documented in-code) | Partially, size-dependent | O(events) |
| 6 | `iw2ProfileBRankingFunction` | `100·(0.7·IWP + 0.3·P)`, `IWP=Σw_i·[c_i≥1]/Σw_i` | Subjective weights `PILOT_PROFILE_B` (one feature weighted 4x) | **70/30** | No (presence only) | Yes, but subjectively, not evidence-derived | No | Linear, importance-weighted | None | **Yes — presence-only term saturates like #1/#2** | O(events) |
| 7 | `hy2ProfileBLinearRankingFunction` | `100·(0.6·HY + 0.4·P)`, `HY=Σw_i·(c_i/N)/Σw_i` | `PILOT_PROFILE_B`, `N`=ensemble size | **60/40** | Yes, uncapped linear | Yes (subjective) | No | Linear in `c_i`, size-normalized | None | No (keeps varying as repetition grows) | O(events) |
| 8 | `hy3ProfileALogRankingFunction` | `100·(0.5·HY + 0.5·P)`, `HY=Σw_i·log(1+c_i)/log(1+N)/Σw_i` | `PILOT_PROFILE_A` (hold-centric features weighted 3x) | 50/50 | Yes, log-damped | Yes (subjective, different profile) | No | Log-damped, size-normalized | Diminishing returns (log) | Slowly | O(events) |

All 8 reuse the **identical, unmodified** `STATE_FEATURES` (5 items), `CTD_UNIVERSE`
(26 units), and `ctdParameterCoverageDetails` classification logic — confirmed by direct code
inspection; no function reimplements State or CTD classification independently. Every difference
between the 8 is in (a) how per-feature presence/frequency is aggregated into the State term, and
(b) the State:CTD weight split (50/50, 50/50, 50/50, 50/50, 50/50, 70/30, 60/40, 50/50).

**None of the 8 functions models interactions between state features or between state and CTD.**
This is a structural gap shared by all 8, not a defect in any one of them (see
`NEW_RANKING_RESEARCH_PROPOSALS.md` Proposal D for a disclosed, untested interaction-aware
candidate already proposed by prior research — not implemented here either, per scope).

## Edge-case / boundary behavior (read from code, not run)

- Empty ensemble (`[]`): every function's `state`/`ctd` terms are `0/N = 0` (no division-by-zero,
  since `STATE_FEATURES.length`=5 and `CTD_UNIVERSE_SIZE`=26 are both compile-time constants, never
  the ensemble's own size) → every function returns `0` for all 8. Consistent, no special-case bug.
- `mink*` and the hybrid functions divide by the *ensemble's own trace count* (`N`) inside the
  per-feature frequency term, not by a constant — for `hy2`/`hy3` this is guarded by the
  `size > 0 ? ... : 0` check in `pilotLinearFreq`/`pilotLogFreq` (`ensemble-code.js:570-571`), so an
  empty ensemble still returns 0, not `NaN`/`Infinity`. Verified by reading the guard directly.
- `iw2ProfileBRankingFunction`'s denominator `Σw_i` is a compile-time constant (sum of
  `PILOT_PROFILE_B`'s 5 fixed weights = 10) — no divide-by-zero risk regardless of ensemble content.

## Score-distribution evidence (132 real candidates, `ranking_pilot_3fault/raw_results/pilot3fault_raw.csv`)

Independently recomputed in this task (`ranking_audit/scripts/independent_recompute.py`), not
copied:

| Function | Min | Max | Mean | Std | Distinct values (of 132) |
|---|---:|---:|---:|---:|---:|
| `ws1BalancedRankingFunction` | 58.08 | 100.00 | 99.31 | 3.97 | 6 |
| `combinedCoverageFunctionV3` | 58.08 | 100.00 | 99.31 | 3.97 | 6 |
| `iw2ProfileBRankingFunction` | 42.85 | 100.00 | 99.16 | 5.57 | 7 |
| `mink2RankingFunction` | 58.08 | 100.00 | 96.70 | 6.34 | 11 |
| `mink3RankingFunction` | 54.74 | 100.00 | 92.24 | 8.88 | 18 |
| `mink5RankingFunction` | 52.08 | 100.00 | 79.32 | 9.93 | 29 |
| `hy2ProfileBLinearRankingFunction` | 46.46 | 100.00 | 83.45 | 11.44 | 45 |
| `hy3ProfileALogRankingFunction` | 51.68 | 100.00 | 91.26 | 7.33 | 67 |

**CONFIRMED, exact match to 2 decimal places against `research_analysis/RANKING_FUNCTION_COMPARISON.md`'s
independently-published numbers** — two separate recomputation passes (that task's and this one's,
different scripts) agree exactly. See `RANKING_IMPLEMENTATION_AUDIT.md` for what this distribution
pattern reveals about redundancy and saturation.
