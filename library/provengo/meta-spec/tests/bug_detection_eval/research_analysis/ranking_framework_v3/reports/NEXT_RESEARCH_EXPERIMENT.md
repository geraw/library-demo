# Recommended Next Experiment

## Priority 1 — Resolve the tie-breaking question before any further ranking-function comparison

This phase's extended stability probe (see `ALL_RANKING_FUNCTIONS_STABILITY.md`) confirms, across
every function with enough repeats to check, that repeated optimizer invocations select
*different* ensembles at the *exact same* score, but the DEGREE varies substantially by function
— some functions are far more stable than others. Until a deliberate tie-breaking strategy
(§4, already implemented) is adopted, any single-run comparison between ranking functions is
confounded by this run-to-run selection noise. **Smallest valid next step**: adopt Strategy B
(deterministic) or D (complementary-diversity) as the default selection rule, then re-run the
existing ranking-function comparisons using that fixed rule instead of "whatever the optimizer's
first invocation happened to return."

## Priority 2 — Re-derive `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s discrimination value

This phase found its real occurrence rate (0–6.7% on genuinely independent data) is far below the
previously-repeated 31.8% figure, which traced back to the pre-fix discovery simulator. Its
fault-detection association (φ=0.463) was computed against that same inflated dataset and should
be re-derived from real natural-trace data before it informs any feature-selection decision.

## Priority 3 — Extend fault coverage where it's cheap, skip where it isn't

- **C3** is now a second reliably-detectable fault from natural sampling (90% applicable, detected
  on the first trace tried) — cheap to add to any future fault-detection experiment's generic set
  alongside B1/F1/F6/F5.
- **B4, B5, B6**: confirmed reachable via their own scripted trigger; wiring them into the generic
  pipeline is pure engineering effort (their preconditions are long, precisely-ordered multi-step
  dances) — worth doing in a future phase, but each is its own small project, not a quick add.
- **B2, B3**: do NOT invest further engineering effort here until their basic activatability is
  re-investigated — both failed to activate 3/3 times even via their own minimal scripted trigger.
  The question to answer first is whether `mutants-v003/mutants.py`'s B2/B3 fault logic still
  matches its own documented precondition, not whether a better trace can find it.
- **C1**: do not attempt a generic natural-trace adapter further — its precondition (an
  unfiltered `/loans` read after a filtered one) essentially never occurs in CTD-generated
  traces (0/220). A dedicated scenario trace, explicitly labeled as a separate diagnostic track
  (per the original sprint brief's own instruction), is the only path to evaluating it at all.

## Priority 4 — A genuinely larger, fresh candidate pool before any ensemble-size experiment

`fresh_pool.json`'s 10 traces degenerate at size=10 (the optimizer just returns the whole pool —
see `ENSEMBLE_SIZE_READINESS.md`). A real size-sensitivity experiment needs a pool of at least
15–20 traces, generated fresh (not reusing any existing pool as both development and validation
data).

## What NOT to do yet

- Do not declare any of the 8 ranking functions "best" — even with tie-breaking resolved, every
  comparison so far is on one 10-trace pool at one size.
- Do not treat B2/B3's generic-pipeline wiring as "done" in any future summary — it is wired and
  tested, but has not yet demonstrated a single detection, including under its own ideal
  conditions.
- Do not reuse `fresh_pool.json` or any `ranking_pilot_3fault` pool as "independent validation"
  for a future experiment that also used it for development — every pool touched this phase is
  now firmly in the development-tier bucket for any future confirmatory claim.
