# Coverage Representation Comparison and Recommended Feature Sets

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. The original 5-feature set, as
defined in `ensemble-code.js`, is unchanged and is Set 0 (baseline) in every comparison below —
none of the three proposed sets replaces it; each is an explicit superset or alternative
*representation*, to be evaluated independently, never silently substituted.

## Coverage representation approaches — comparison

| Approach | What it captures that binary presence misses | Evidence this task found for/against it |
|---|---|---|
| **Binary presence** (current `distinctStateFeaturesHit`) | Nothing extra — this is the baseline | Directly responsible for the saturation problem: once a feature is present in nearly every candidate, presence-only scoring has almost no variance left (`STATE_FEATURES_ANALYSIS.md`) |
| **Frequency-based** (already exists: `mink2/3/5`, `hy2`, `hy3`'s per-trace counts) | How many *traces* reach a feature, not just whether any does | Already measured to correlate better with detection (`RANKING_FUNCTION_COMPARISON.md`: 0.3-0.56 vs. 0.15-0.2) — not a new idea, but this task's offline counterfactual (`research_analysis/scripts/counterfactuals.py`) confirms the mechanism directly: an **uncapped** frequency sum outperforms the existing capped (MIN-k) variants in the same offline re-analysis |
| **Repeated-state coverage** | Same as frequency-based, applied specifically to the *new* features in this catalog, not only the existing 5 | Not separately measured in this task (the simulator records presence/absence of each new feature per ensemble, not per-trace counts) — a concrete, cheap follow-up (extend the simulator), not done here |
| **State-transition coverage** (e.g. `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`, eligibility regained) | A *change* in business state, not a snapshot — directly targets Category D/F features this task proposed | Measured for the one transition feature built (P8): real association (φ=0.337 vs F1), the second-strongest finding in the catalog |
| **Multi-entity interaction coverage** (`CROSSED_LOAN_HOLD`, etc.) | Combinations across ≥2 users and ≥2 books simultaneously | Measured: the single strongest finding in this entire discovery pass (φ=0.463), and the least saturated (31.8%) |
| **Conditional/compound coverage** (`BOOK_WITH_LOAN_AND_TWO_HOLDS`) | A conjunction of two existing conditions, tracked as its own distinguishable unit | Measured: real but the most modest of the "promising" group (φ=0.141), with the most remaining headroom (87.1% saturation, the lowest of any proposal with real signal) |

**Does adding more features automatically improve ranking quality? No — demonstrated directly,
not merely cautioned against**: 3 of the 10 new proposals in this catalog (`LOAN_BLOCKED_BY_*`)
added zero measured information, being just as saturated as the feature they split. Multi-entity
interaction and state-transition representations, specifically, are where this task found real,
non-saturated signal — not representation complexity in general.

## Set 1 — Conservative (existing 5 + only strongly justified additions)

**Members**: the original 5 (unchanged) + `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` +
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (the two strongest measured associations, φ=0.463 and
0.293, and the two least saturated of the real-signal group: 31.8% and 96.2% respectively — the
second is a near-saturation case but kept for its F1-specific strength).

- **Advantages**: minimal change, both additions have direct, measured evidence (not just
  hypothesis), both have concrete model/fault justification disclosed.
- **Risks**: `CROSSED_LOAN_HOLD`'s size-3/Fault-Relevant anomaly (0%) is unexplained; adding it
  without understanding that anomaly risks an uneven effect across tracks/sizes.
- **Computational cost**: low — both are expressible as simple additional `ctx.bthread` markers
  structurally identical in cost to the existing 5 (same query-match mechanism, no new
  infrastructure).

## Set 2 — Extended (all meaningful, non-duplicative candidates)

**Members**: Set 1 + `USER_HOLDS_TWO_DIFFERENT_BOOKS`, `SAME_PAIR_LOAN_REPEATED`,
`BOOK_WITH_LOAN_AND_TWO_HOLDS`. Excludes `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` (near-duplicate of
an existing feature, confirmed by measurement) and the three `LOAN_BLOCKED_BY_*` splits (measured
zero added information).

- **Advantages**: captures every category (A-F) with at least one non-duplicative, evidence-backed
  feature; broadest coverage of distinct business situations.
- **Risks**: more features to maintain and interpret; some (e.g. `BOOK_WITH_LOAN_AND_TWO_HOLDS`
  at 87.1%) are closer to saturated than Set 1's two strongest picks, so expected marginal benefit
  is smaller per feature added.
- **Computational cost**: still low per-feature (same marker mechanism), but the combined cost of
  more `ctx.bthread`s and more scoring terms is non-trivial for maintainability, not raw compute.

## Set 3 — Experimental (promising but unverified)

**Members**: `ENTITY_ID_REUSED_AFTER_DELETE` (0% observed — cannot even be evaluated for
discrimination yet; included *because* it is a genuine gap, not because it is proven useful) +
a *repeated-state* variant of `CROSSED_LOAN_HOLD` (per-trace frequency, not yet built or measured)
+ the state-transition family generalized beyond P8 (e.g. "hold converted to loan for the same
pair," not built or measured in this pass).

- **Advantages**: targets the gaps this task could *not* fill with measured evidence (id reuse
  never observed at all; no frequency-sensitive version of the strongest new feature yet exists)
  — exactly where the next research cycle should look.
- **Risks**: by definition, unverified; `ENTITY_ID_REUSED_AFTER_DELETE` may turn out to need a
  guided (non-random) generation strategy to ever observe at all, which would make it unusable as
  a *ranking* feature (a feature that never fires cannot discriminate rankings) even if it remains
  theoretically well-motivated.
- **Computational cost**: unknown until built — flagged honestly rather than estimated without
  basis.

## Explicit non-recommendation

`LOAN_BLOCKED_BY_USER_ONLY`/`BOOK_ONLY`/`BOTH` and `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK` are
**not included in any of the three sets** — both were measured, both added no discrimination
beyond an existing feature, and including them in any "promising" set would misrepresent what
this task actually found.
