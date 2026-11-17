# Phase 22 reproducibility instructions

## Contents (all new, additive; nothing historical overwritten)

- `phase22_protocol_freeze.md` — frozen protocol, component hashes, fresh validity
  check, recorded before replay.
- `fresh_pools/pool01.json` .. `pool10.json` — 100 fresh traces, never reused from any
  prior phase.
- `new_trace_hashes.json` — sha256 of every new trace, confirming 100/100 unique.
- `generation_log.txt` — raw `provengo sample` CLI output for all 10 pools.
- `run_phase22_evaluation.py` — the evaluation pipeline (imports, unmodified,
  `../mutation_pilot/replay_driver.py`, `../phase14b_features/phase14b_verifier.py`,
  `../phase14b_features/common_selection.py`).
- `reports_phase22_results.json` — raw per-pool and per-trace results.
- `phase22_report.md` — the full A-M final report.

## How to regenerate

1. Start the reference SUT (port 23250) and the C3 mutant
   (`../phase18_readiness/mutant_c3_loan_filter_validation_removed_sut.py 23260`); both
   were already running from prior phases when this phase executed.
2. Generate 10 fresh pools (from `library/provengo/`):
   ```
   for i in 01 02 03 04 05 06 07 08 09 10; do
     provengo sample --overwrite --size 10 --max-length 80 \
       -o meta-spec/tests/phase22_final_experiment/fresh_pools/pool$i.json .
   done
   ```
3. `curl -X POST http://127.0.0.1:23250/reset && curl -X POST http://127.0.0.1:23260/reset`
4. `python run_phase22_evaluation.py` (from this directory).
5. Regression check:
   ```
   (cd ../mutation_pilot && python -m unittest discover -p "test_*.py")
   (cd ../ranking_eval && python -m unittest discover -p "test_*.py")
   (cd ../ranking_eval/phase12_diagnostics && python -m unittest test_phase12_diagnostics)
   (cd ../ranking_eval/phase13_diagnostics && python -m unittest test_phase13_diagnostics)
   (cd ../phase14b_features && python -m unittest test_phase14b_features)
   (cd ../phase15_evaluation && python -m unittest test_phase15_evaluation)
   (cd ../phase17_sensitivity && python -m unittest discover -p "test_*.py")
   (cd ../phase18_readiness && python -m unittest discover -p "test_*.py")
   (cd ../phase19_oracle_completion && python -m unittest discover -p "test_*.py")
   ```
   All passed at the time this phase ran: 258 tests, 0 failures.

## What is explicitly NOT done in this phase

- Exactly one experimental batch was run, per the Phase 21 pre-registered stopping
  rule — no additional pools, mutants, or seed changes regardless of outcome.
- Neither frozen feature set, the common selection rule, `sut.py`, the C3 mutant, nor
  any historical trace/mutation data was modified.
- No commits were made.
