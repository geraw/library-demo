# Stage 2 — Integrity and Regression Report

- **Branch**: `ranking-framework-improvements` — unchanged throughout, verified before and after.
- **Git status**: unchanged set of untracked directories from before this stage began (25 lines,
  same as Stage 1 reported); nothing staged, committed, or pushed.
- **Protected files**: `git diff --stat` against `fault_oracles.py`, `test_fault_oracles.py`,
  `doctoral_sut_copies/` (all 15 faulty SUT files), `ensemble-code.js`, and `replay_driver.py`
  produced **empty output** — byte-identical to HEAD. No original Provengo model, DAL, ESS,
  `StrictGuidedRun.java`, Oracle, or SUT file was modified.
- **Historical results**: no file under any `phase_1` through `phase_10` directory, or under
  `ranking_framework_v2` through `v5`, was opened for writing. Only new files were created, all
  under the new `full_15_fault_reassessment/` directory.
- **New experiments**: none. The only command executed that touches runtime behavior was
  `python test_fault_oracles.py` — a scripted, no-live-SUT regression suite that starts no
  subprocess and sends no HTTP request. No SUT was launched, no trace pool was generated, no
  candidate-pool replay was run, consistent with Stage 2's audit-only scope.
- **Disk**: 29GB free at both the start and end of this stage — no measurable consumption.
- **Scope discipline**: this stage deliberately stopped short of two temptations that would have
  exceeded its mandate: (1) actually constructing and running a corrected B2 3-book-chain sequence
  against the live SUT (that would be real experimentation, reserved for Stage 3 at the earliest,
  and only after user review); (2) actually writing the missing B4/B5/B6 generic adapters (that is
  implementation, explicitly Stage 3's job, not Stage 2's).
- **Single writer**: this fork was the only process writing to `full_15_fault_reassessment/`
  during this stage; no competing agent was spawned.

## Regression check on reused infrastructure

`test_fault_oracles.py`: **31/31 passed, 0 failed** — identical pass count to what
`ORACLE_VALIDATION_REPORT.md` reported, confirming no drift in the oracle assertion logic since
that report was written.
