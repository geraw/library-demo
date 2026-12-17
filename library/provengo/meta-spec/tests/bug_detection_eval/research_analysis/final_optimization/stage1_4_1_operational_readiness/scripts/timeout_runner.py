"""Stage 1.4.1 Section 2: a real outer wall-clock timeout wrapper with genuine PROCESS-TREE
cleanup (not just a Python-level timeout that kills only the parent and leaves children -- e.g.
SUT server processes spawned by sut_launcher.py via subprocess.Popen -- orphaned).

Research-layer only. Does not modify sut_launcher.py, replay_driver.py or any protected file --
it wraps an arbitrary subprocess (e.g. a real invocation of evaluate_selected_ensemble_v4.py)
from the OUTSIDE.

Uses psutil (confirmed installed on the Python 3.14 interpreter used for real evaluations) for
cross-platform process-tree enumeration and kill -- this environment is native Windows (win32),
where POSIX process groups (os.setsid / killpg) do not exist, so psutil.Process(pid).children()
is the correct, portable mechanism rather than a POSIX-only trick.
"""
from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import List, Optional

import psutil


@dataclass
class TimeoutRunResult:
    outcome: str  # "COMPLETED" | "TIMEOUT" | "PROCESS_ERROR"
    returncode: Optional[int]
    elapsed_s: float
    killed_pids: List[int] = field(default_factory=list)
    stdout_tail: str = ""
    stderr_tail: str = ""


def _kill_tree(pid: int) -> List[int]:
    """Kill pid and every live descendant. Returns the list of pids actually killed.
    Real process-tree cleanup: enumerates descendants BEFORE killing the parent (killing the
    parent first can orphan children with a changed parent pid on some platforms), kills children
    first, then the parent, then confirms with a short wait + force-kill fallback."""
    killed: List[int] = []
    try:
        root = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return killed
    children = root.children(recursive=True)
    for child in children:
        try:
            child.kill()
            killed.append(child.pid)
        except psutil.NoSuchProcess:
            pass
    try:
        root.kill()
        killed.append(pid)
    except psutil.NoSuchProcess:
        pass
    gone, alive = psutil.wait_procs([root] + children, timeout=5)
    for p in alive:  # force-kill fallback for anything that survived the first kill() call
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    return killed


def run_with_timeout(cmd: List[str], timeout_s: float, cwd: Optional[str] = None) -> TimeoutRunResult:
    """Runs `cmd` as a real child process; if it does not finish within timeout_s wall-clock
    seconds, kills the FULL process tree rooted at it (not just the immediate child) and returns
    outcome="TIMEOUT". No detached subprocess can survive this: every descendant is enumerated
    and killed, never merely the parent."""
    t0 = time.time()
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as e:
        return TimeoutRunResult(outcome="PROCESS_ERROR", returncode=None, elapsed_s=0.0, stderr_tail=str(e))

    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        elapsed = time.time() - t0
        return TimeoutRunResult(
            outcome="COMPLETED", returncode=proc.returncode, elapsed_s=round(elapsed, 2),
            stdout_tail=stdout[-2000:], stderr_tail=stderr[-2000:],
        )
    except subprocess.TimeoutExpired:
        killed = _kill_tree(proc.pid)
        # Drain whatever partial output exists now that the tree is dead, for diagnostics only.
        try:
            stdout, stderr = proc.communicate(timeout=5)
        except Exception:  # noqa: BLE001
            stdout, stderr = "", ""
        elapsed = time.time() - t0
        return TimeoutRunResult(
            outcome="TIMEOUT", returncode=None, elapsed_s=round(elapsed, 2), killed_pids=killed,
            stdout_tail=(stdout or "")[-2000:], stderr_tail=(stderr or "")[-2000:],
        )


if __name__ == "__main__":
    # Self-demo: python timeout_runner.py <timeout_s> <cmd...>
    t = float(sys.argv[1])
    result = run_with_timeout(sys.argv[2:], timeout_s=t)
    print(result)
