# Phase 15 reproducibility instructions

## What this directory contains (all new, additive; nothing historical overwritten)

- `phase15_mutant_audit.md` — Stage 15A mutant design audit (accepted N1, rejected N2/N3 with full reasoning, considered-and-rejected-without-implementation list).
- `phase15_protocol_freeze.md` — frozen experimental protocol, written and committed to before any Stage 15B trace was generated.
- `mutant_n1_empty_title_accepted_sut.py` — accepted, frozen primary mutant (port 23256 default).
- `mutant_n2_delete_loan_noop_sut.py`, `mutant_n3_hold_delete_blocked_by_loan_sut.py` — validated but empirically too-rare-within-budget mutants, kept for documentation, NOT used in Stage 15B (ports 23257/23258 default).
- `fresh_pools/pool01.json` .. `pool10.json` — 10 independent pools, 10 traces each, generated fresh against the live reference SUT, never reused from any prior phase's diagnostic or evaluation data.
- `diagnostic/smoke_traces.json`, `diagnostic/smoke_traces_batch2.json` — 25 traces generated ONLY for Stage 15A's own reachability verification of N1/N2/N3 (Phase 15 task Section 7/10). **Not reused as Stage 15B evaluation data.**
- `run_phase15_evaluation.py` — the Stage 15B pipeline: coverage scoring, ensemble selection (via `../phase14b_features/common_selection.py`, imported unmodified), mutation execution (via `../mutation_pilot/replay_driver.py`, imported unmodified, and the same `run_one`/`classify` scheme as `../mutation_pilot/run_phase10b_batch.py`), primary/secondary/tie-break/ceiling analysis.
- `phase15_exploratory_tiebreak.py` — supplementary exploratory tie-break tier analysis for the M1/M2_M3/M4/M5 secondary families, recomputed from the stored results with no new SUT calls.
- `reports_phase15_results.json`, `reports_phase15_exploratory_tiebreak.json` — raw results.
- `test_phase15_evaluation.py` — 14 unit tests (no live SUT required).

## How to regenerate

1. Start the reference SUT and all 6 mutant SUTs (5 historical + N1; N2/N3 optional, not used in the primary run):
   ```
   python ../../../sut/sut.py 23250          &  # reference (edit sut.py's own __main__ port, or use ../mutation_pilot/start_reference_sut.py 23250)
   python ../mutation_pilot/mutant_m1_loan_overflow_sut.py 23251 &
   python ../mutation_pilot/mutant_m2_delete_user_hold_sut.py 23252 &
   python ../mutation_pilot/mutant_m3_delete_book_hold_sut.py 23253 &
   python ../mutation_pilot/mutant_m4_hold_cap_sut.py 23254 &
   python ../mutation_pilot/mutant_m5_loan_nonexistent_book_sut.py 23255 &
   python mutant_n1_empty_title_accepted_sut.py 23256 &
   ```
2. Generate 10 fresh pools (requires the Provengo CLI; adjust the path to your install):
   ```
   curl -X POST http://127.0.0.1:23250/reset
   for i in 01 02 03 04 05 06 07 08 09 10; do
     provengo sample --overwrite --size 10 --max-length 80 -o fresh_pools/pool$i.json ../../../provengo/. 
   done
   ```
   (Run from `library/provengo/` with `-o` pointed at this directory's `fresh_pools/`; see `phase15_protocol_freeze.md` for the exact frozen settings.)
3. Run the evaluation: `python run_phase15_evaluation.py`
4. Run the exploratory secondary tie-break analysis: `python phase15_exploratory_tiebreak.py`
5. Run this phase's own tests, plus a full regression check of every earlier phase's tests:
   ```
   python -m unittest test_phase15_evaluation -v
   (cd ../mutation_pilot && python -m unittest test_replay_driver -v)
   (cd ../ranking_eval && python -m unittest test_ranking_eval -v && python -m unittest test_ranking_eval_11b -v)
   (cd ../ranking_eval/phase12_diagnostics && python -m unittest test_phase12_diagnostics -v)
   (cd ../ranking_eval/phase13_diagnostics && python -m unittest test_phase13_diagnostics -v)
   (cd ../phase14b_features && python -m unittest test_phase14b_features -v)
   ```
   All of the above passed at the time this phase was run: 14 (Phase 15) + 55 + 28 + 12 + 18 + 14 + 38 = 179 tests, 0 failures.

## What is explicitly NOT done in this phase

- No additional mutant families beyond N1 were used as PRIMARY evidence (N2/N3 validated but rejected for empirical rarity-within-budget; M1-M5 used only as labeled exploratory secondary diagnostics).
- Neither frozen feature set, the common selection rule, `sut.py`, or any historical trace/mutation data was modified.
- No commits were made.
