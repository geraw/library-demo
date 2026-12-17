# Phase 4 Readiness Check

Branch `ranking-framework-improvements` (new work, nothing staged/committed), still forked from
`parameter-coverage-redesign` @ `b1bf56f`. Master `44adbe9` and backup
`parameter-coverage-redesign-backup-ece67d7` untouched throughout this phase (verified by `git
diff` on every protected path below, all empty).

## 3.1 Ranking stability — resolved

At the start of this phase, Phase 3's background batch (`ranking_framework_v3/scripts/
run_stability_all7.sh`) was still running, not finished as Phase 3's own final report believed.
It completed during this phase's early minutes (log's last line: `ALL_DONE`,
`ranking_framework_v3/logs/stability_all7.log`). `ranking_framework_v3/scripts/analyze_stability.py`
was re-run once, over the complete dataset, to replace the partial `stability_analysis.json`
Phase 3 shipped (which was missing `hy2ProfileBLinearRankingFunction` rep 10 and all of
`hy3ProfileALogRankingFunction`). No new provengo runs were started by this phase for this
item — the already-running batch was allowed to finish and its existing output script was
re-invoked, per "complete only the missing runs, do not repeat completed experiments
unnecessarily."

Full result, all 8 functions, ensemble size 3, same shared development pool
(`real_fault_detection_sprint/data/fresh_pool.json`):

| Function | Repeats | Distinct ensembles | Exact-score ties among discovered | Mean pairwise Jaccard |
|---|---|---|---|---|
| `combinedCoverageFunctionV3` (production) | 3 (reused from Phase 2, not re-run) | 3 | 3 | 0.30 |
| `ws1BalancedRankingFunction` | 13 | 11 | 13 | 0.28 |
| `mink2RankingFunction` | 10 | 3 | 10 | 0.50 |
| `mink3RankingFunction` | 10 | 4 | 10 | 0.45 |
| `mink5RankingFunction` | 13 | 6 | 13 | 0.44 |
| `iw2ProfileBRankingFunction` | 10 | **10** | 10 | 0.31 |
| `hy2ProfileBLinearRankingFunction` | 10 | 3 | 10 | 0.50 |
| `hy3ProfileALogRankingFunction` | 10 | 3 | 10 | 0.50 |

**Every single function, with no exception, produced an exact score tie on every single repeat.**
This generalizes Phase 3's 3-function finding to the full set: tie-breaking instability is a
property of the optimizer/pool interaction, not specific to production or its mathematical twin.
`iw2ProfileBRankingFunction` is the extreme case — 10/10 repeats each picked a genuinely different
ensemble, never repeating a selection once.

## 3.2 Fault evaluation eligibility — frozen inventory for this phase

| Fault | Status this phase | Basis |
|---|---|---|
| B1 | Auto-evaluable (generic, always applicable) | 3-fault generic detector, unchanged from Phase 1 |
| F1 | Auto-evaluable (generic, always applicable) | ″ |
| F6 | Auto-evaluable (generic, always applicable) | ″ |
| F2 | Auto-evaluable; **validated** — root-caused in Phase 3 as a genuine negative on an applicable trace via positive-control replay against the original dedicated scenario, not an adapter defect | BODY adapter (`fault_pipeline_adapter.py`) |
| F5 | Auto-evaluable; **validated positive detection** | BODY adapter |
| F3, F4 | Auto-evaluable (STATE adapter); detected 0 times across the 3 pools below — consistent with "activates on scripted trigger but rare under natural sampling", not re-litigated this phase | STATE adapter (`state_fault_adapters.py`) |
| C3 | Auto-evaluable; **validated positive detection**, applicable and detected in every pool/approach combination run this phase | STATE adapter |
| C1 | Wired (adapter exists, `find_c1_candidates`) but its precondition shape did not occur in any of this phase's 3 pools either (`NOT_APPLICABLE` throughout) — consistent with Phase 3's 0/220 finding, included in the pipeline call rather than hand-excluded so the data can speak for itself | STATE adapter |
| B2 | Wired but, consistent with Phase 3, did not activate on any naturally-sampled trace this phase (`NOT_APPLICABLE` throughout) | STATE adapter |
| B3 | **Not included this phase** — no generic adapter exists; Phase 3 found it doesn't even activate on its own hand-written scripted trigger, and fixing that is explicitly out of this phase's scope (brief section 13: "do not spend substantial time attempting to solve B2/B3") | — |
| B4, B5, B6 | **Not included this phase** — oracles exist and activate on their own scripted trigger, but integration into the generic pipeline is unstarted engineering backlog, explicitly out of scope this phase (brief section 13) | — |

**Frozen fault inventory for the main comparison: B1, F1, F6, F2, F5, F3, F4, C1, C3, B2 (10
faults passed through the pipeline; realistically only F1, F5, F6, C3 ever actually fire on
natural traces in this phase's data — see FAULT_DETECTION_COMPARISON.md).** This inventory was
fixed *before* running the main A/B/C comparison and was not adjusted afterward.

## 3.3 Tie-breaking policy for the main experiment

Given 3.1's confirmation that every function ties on every repeat, the main comparison does not
use Provengo's own GeneticOptimizer at all. Instead, Approach A/B/C selection uses **exhaustive
enumeration** over all `C(10,5)=252` candidate combinations per pool (trivial at this pool size),
reimplementing `mink5RankingFunction`'s exact formula with a swappable feature set (see
`EXPERIMENTAL_PROTOCOL.md`), with a **frozen deterministic tie-break rule**: among ensembles
tied at full float precision (1e-12), pick the lexicographically lowest trace-index tuple. This
is Strategy-B-equivalent (deterministic, not diversity-secondary, not seeded-random) per the
brief's explicit preference in section 3.3, and it removes GeneticOptimizer's own un-auditable
RNG from this specific comparison entirely — a stronger, not weaker, version of what the brief
asked for, and it is used identically for every pool and every approach.
