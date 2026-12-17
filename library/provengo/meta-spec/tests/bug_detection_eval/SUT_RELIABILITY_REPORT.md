# SUT Reliability Repair Report

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
Nothing staged, committed, pushed, merged, reset, or cleaned. The only file modified is
`sut_launcher.py` — an evaluation-side script owned by this research track, not a doctoral SUT
file. No doctoral SUT implementation, `replay_driver.py`, or Gera's model was touched.

## Root cause

**The doctoral SUT subprocesses were started with `stdout=subprocess.PIPE, stderr=subprocess.STDOUT`, and nothing ever read from that pipe.** Werkzeug (Flask's dev server) logs one access line per
request by default. Once the OS pipe buffer between the child process and the parent fills up —
empirically, after roughly 30-47 requests on this machine — the child's next `write()` to its own
stdout **blocks**. Every doctoral launcher script calls `.run(..., threaded=False)` (confirmed
directly in `mutants.py`, `library_sut_netbox_gitea.py`, and `feature-mutants-v001/server.py`'s
own `main()`), so the Flask dev server has exactly one worker thread — and that thread is now
stuck inside a blocked `write()` call, unable to accept or process any new HTTP connection,
**even though the OS process is still alive** (confirmed: `process.poll()` continued returning
`None`, i.e. "still running," throughout every hang observed in the prior pilot and in this task's
own reproduction below).

This is **not** a bug in any doctoral SUT's business logic, **not** a Flask/Werkzeug bug, and
**not** a bug in `replay_driver.py` (which performed with 100% fidelity against the long-lived
reference SUT in the prior task). It is a bug in `sut_launcher.py` — our own evaluation-side
subprocess-management code — a textbook instance of the well-known Python
`subprocess.PIPE`-deadlock pattern (the parent must drain a piped stream continuously, or the
child can block writing to it).

This also explains, retroactively, every observation from the prior pilot's investigation without
requiring any new assumption:
- **Reproduced across two SUT families** (`literature_v003`, `netbox_gitea`): both are started by
  the same `sut_launcher.py` code path, and both run Werkzeug with `threaded=False` — the bug is
  in the shared launcher, not either family's own code.
- **Never reproduced against the long-lived reference SUT**: that instance is started directly in
  a real terminal by the user, with its stdout going to an actual console, never captured into a
  finite, unread pipe by this tooling.
- **Reproduced on two different traces**: irrelevant to the actual mechanism — any sequence of
  ~30+ HTTP requests triggers it, regardless of trace content.

## Reproduction (this task, with instrumentation)

```
PID: 18100, port: 64927
FAILED at request 47 after 3.75s: timed out
process alive: True
```
(Plain, tight request loop against a fresh `start_literature_v003("baseline")` instance, **no**
code changes yet — confirms the hang reproduces exactly as the pilot reported, with the OS process
remaining alive throughout.)

**Direct confirmation of the mechanism**, before writing any fix: the identical loop, with a
background thread continuously draining `proc.stdout`, run against the same `mutants.py`
subprocess directly:
```
process alive after 2s: True
all 150 requests succeeded in 2.48s
process alive: True
drained lines so far: 155
```
150 requests — more than 3x the point where the undrained version always failed — completed in
2.48 seconds with zero failures, purely by adding a reader thread. This is direct causal evidence,
not merely a correlation: the only variable changed between the failing and succeeding runs is
whether `stdout` is being read.

## Fix

`sut_launcher.py`'s `RunningSut` now opens a dedicated log file and starts a daemon thread that
continuously reads `self.process.stdout` line-by-line for the subprocess's entire lifetime,
writing every line to that file (so output is preserved for debugging, never discarded) the
moment it starts, before any HTTP request is ever sent. `stop()` joins that thread (bounded,
2s) and closes the log file as part of the normal teardown. No doctoral SUT file needed any
change — the fix is entirely in how **our own code** reads a subprocess's output stream.

Additional hardening added alongside the fix, all evaluation-side only:
- **`_wait_for_port` now fails fast and explicitly** if the subprocess has already exited
  (checks `process.poll()` every polling iteration) instead of waiting out the full timeout for a
  process that will never respond — an explicit startup-failure path, not a generic timeout.
- **Per-instance log files**, named by family/arm/PID/port, under a new `reliability_logs/`
  directory (separate from all prior research output).
- **Startup time, PID, and drained-line count are now recorded on every `RunningSut` instance**,
  directly supporting this task's "process identifiers, startup time" requirement without any
  separate instrumentation layer.

No change was needed, and none was made, to any original doctoral SUT implementation — the root
cause and the fix are both entirely on the evaluation side, so the "stop and document instead of
applying" branch for doctoral-SUT changes was never triggered.

## Reliability tests (this task, real runs, `reliability_tests.py`)

All 9 required test categories (12 individual checks) passed — **0 exceptions, 0 status
mismatches, 0 hangs** — full results in `reliability_test_results.json`:

| Test | Requested | Completed | Elapsed | Mean latency | Max latency | Process alive after | PID |
|---|---|---|---|---|---|---|---|
| 30-event | 30 | 30 | 0.49s | 16.2ms | 32.6ms | Yes | 18072 |
| 50-event | 50 | 50 | 0.66s | 13.1ms | 31.4ms | Yes | 14696 |
| 80-event, rep 1 | 80 | 80 | 1.24s | 15.4ms | 31.2ms | Yes | 4616 |
| 80-event, rep 2 | 80 | 80 | 1.01s | 12.5ms | 38.2ms | Yes | 19528 |
| 80-event, rep 3 | 80 | 80 | 1.20s | 14.9ms | 31.4ms | Yes | 13796 |
| 80-event, netbox_gitea healthy | 80 | 80 | 0.96s | 11.8ms | 29.9ms | Yes | 5744 |
| 80-event, netbox_gitea F1-faulty | 80 | 80 | 1.10s | 13.6ms | 31.4ms | Yes | 8252 |
| 80-event, featurefuzz healthy | 80 | 80 | 1.01s | 12.4ms | 31.0ms | Yes | 14596 |
| 80-event, literature_v003 B1-faulty | 80 | 80 | 1.29s | 15.9ms | 31.4ms | Yes | 11912 |
| 80-event, different trace (trace 1) | 80 | 80 | 0.95s | 11.6ms | 31.8ms | Yes | 15316 |

**Three independent full 80-event replays against fresh instances of the same family/arm
(`literature_v003`/baseline), each a distinct process (PIDs 4616, 19528, 13796), all passed with
zero mismatches** — the task's specific "run the same 80-event trace against a fresh SUT at least
three times" requirement, met directly.

**State isolation** (two consecutive fresh instances, distinct PIDs 12980/7688): instance A had a
user created in it; instance B, started fresh afterward and reset, showed `[]` for `GET /users` —
**zero state leakage** between independent instances.

Startup time was consistently **~1.6-1.8 seconds** per fresh subprocess across every test
(dominated by Python/Flask interpreter + import startup, not by anything this fix changed).
Per-request latency stayed in the **12-16ms mean / 30-38ms max** range throughout every test,
including the full 80-event runs — no degradation as request count grows, which is exactly what
the root-cause diagnosis predicts (the pipe is now never allowed to fill, so there is no backlog
to degrade).

## Remaining risks

- **The exact pipe-buffer byte threshold was not characterized precisely** (this task established
  *that* draining fixes it and *roughly where* the undrained failure point falls — ~30-47
  requests — not the OS's exact buffer size in bytes). A future change that significantly
  increases per-request log verbosity in a doctoral SUT's own code (none observed to do so
  currently) could in principle shift that threshold; it would not defeat the fix, since draining
  removes the ceiling entirely rather than raising it.
- **Startup time (~1.6-1.8s per fresh subprocess)** is a real, now-quantified cost that scales
  linearly with however many fresh-subprocess replays a future campaign needs — relevant input to
  `NEXT_RANKING_EXPERIMENT_PROTOCOL.md`'s resource estimate, not a defect.
- **The fix was validated against `literature_v003`, `netbox_gitea`, and `featurefuzz`** (all
  three doctoral SUT families used in this research program) but not against every possible
  fault arm individually — one healthy and one faulty arm per family were tested, not all 12.
  The mechanism (continuous draining) has no reason to depend on which fault flag is passed, so
  this is a low-confidence risk, not a known gap, but it is not exhaustively proven.
- **Full, untruncated 80-event replay is now confirmed reliable** — the 25-event truncation
  workaround from the prior pilot is no longer needed and should not be carried forward into the
  next experiment design (reflected in `NEXT_RANKING_EXPERIMENT_PROTOCOL.md`).
