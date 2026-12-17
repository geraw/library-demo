"""Starts doctoral-researcher SUT processes (B1-B6, F1-F6, C1-C3) for paired
healthy/faulty validation, without ever modifying their source files.

B1-B6 are run directly from the already-existing, untouched
`library/mutants-v003/mutants.py --mode <ARM>` -- no wrapper needed.

F1-F6 (`doctoral_sut_copies/library_sut_netbox_gitea.py`) and C1-C3
(`doctoral_sut_copies/library_sut_featurefuzz.py`) are read-only copies (see PROVENANCE.md) whose
own `Path(__file__).resolve().parents[1] / "<dependency>"` lookup assumes they still sit next to
`library/sut/`'s original siblings. For the F-series that dependency (`mutants-v003/original.py`)
already exists for real in our tree; duplicating it a second time here just to satisfy a path
assumption was avoided. Instead, `_exec_with_virtual_file_location` reads this exact, unmodified
copy's bytes fresh every call and executes them with the interpreter's `__file__` set to the
*original historical path*, so `parents[1]` resolves to the real `library/mutants-v003/` --
nothing on disk is rewritten, and the executed code is byte-identical to the hashed copy.
"""

from __future__ import annotations

import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
EVAL_DIR = Path(__file__).resolve().parent
DOCTORAL_COPIES = EVAL_DIR / "doctoral_sut_copies"
LOG_DIR = EVAL_DIR / "reliability_logs"
LOG_DIR.mkdir(exist_ok=True)

# Root cause (see SUT_RELIABILITY_REPORT.md): every subprocess below was started with
# stdout=PIPE, stderr=STDOUT and NOTHING ever read from that pipe. Werkzeug logs one line per
# request by default; once the OS pipe buffer fills (empirically ~30-46 requests in on this
# machine), the child's next write() to stdout blocks -- and since the Flask dev server is
# single-threaded (every doctoral launcher script calls .run(..., threaded=False)), that one
# worker thread is now stuck inside a blocked write(), so the process stops accepting any new
# connection at all, even though the OS process itself is still alive. This reproduced
# identically against both SUT families tested and disappeared completely once stdout was
# continuously drained in a background thread -- confirmed directly (150/150 requests succeeded
# with draining enabled, vs. failing at request ~30-47 without it, same machine, same code).
# The fix below only changes how THIS launcher reads a subprocess's own output; it sends no new
# bytes to, and parses no output from, any doctoral SUT file.

# The historical path each file is a copy of -- used ONLY as the virtual __file__ value so the
# copy's own unmodified parents[1] lookup resolves correctly. No file at this path needs to exist.
_VIRTUAL_HISTORICAL_PATH = {
    "library_sut_netbox_gitea.py": REPO_ROOT / "library" / "sut" / "library_sut_netbox_gitea.py",
}


def _launcher_source(real_copy_path: Path, virtual_file: Path, argv_tail: list[str]) -> str:
    """A tiny `python -c` program that execs the real copy's current bytes with `__file__` set to
    `virtual_file` and `sys.argv` set so the copy's own `argparse` call sees `argv_tail`."""
    return (
        "import sys, pathlib\n"
        f"sys.argv = {[str(virtual_file)] + argv_tail!r}\n"
        f"_src = pathlib.Path({str(real_copy_path)!r}).read_text(encoding='utf-8')\n"
        f"_code = compile(_src, {str(virtual_file)!r}, 'exec')\n"
        f"exec(_code, {{'__name__': '__main__', '__file__': {str(virtual_file)!r}}})\n"
    )


def _capture_failure_output(process: subprocess.Popen) -> str:
    """Reads whatever the process wrote to its (merged stdout/stderr) pipe before exiting.
    Safe to call even if the pipe is already closed or empty."""
    try:
        if process.stdout is None:
            return "<no stdout pipe attached>"
        return process.stdout.read() or "<process exited with no captured output>"
    except (ValueError, OSError):
        return "<stdout pipe closed before it could be read>"


def _wait_for_port(
    port: int, process: subprocess.Popen, timeout: float = 10.0, failure_log_prefix: str = "sut"
) -> float:
    """Returns elapsed startup seconds. Fails fast (not just on timeout) if the process has
    already exited -- an explicit, immediate failure instead of waiting out the full timeout for
    a process that will never answer.

    On a pre-port-ready exit, captures the process's own stdout/stderr (merged) and writes it to
    reliability_logs/ before raising, since RunningSut -- the normal log-writing path -- is never
    constructed for a launch that fails this early. See SUT_RELIABILITY_REPORT.md Stage 4.39:
    a prior launch failure (pid 9892-class, exit code 1) left zero diagnostic trace for exactly
    this reason."""
    t0 = time.time()
    deadline = t0 + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            captured = _capture_failure_output(process)
            fail_log = LOG_DIR / f"{failure_log_prefix}_FAILED_pid{process.pid}_port{port}.log"
            try:
                fail_log.write_text(captured, encoding="utf-8", errors="replace")
            except OSError:
                fail_log = None
            raise RuntimeError(
                f"SUT process (pid {process.pid}) exited with code {process.returncode} "
                f"before port {port} became ready. "
                f"Captured output saved to {fail_log}.\n--- captured output (first 2000 chars) ---\n"
                f"{captured[:2000]}"
            )
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/users", timeout=1.0) as resp:
                if resp.status in (200, 404, 405):
                    return time.time() - t0
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            pass
        time.sleep(0.1)
    raise TimeoutError(f"SUT on port {port} did not become ready within {timeout}s")


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class RunningSut:
    def __init__(self, process: subprocess.Popen, port: int, label: str, log_path: Path, startup_seconds: float):
        self.process = process
        self.port = port
        self.label = label
        self.base_url = f"http://127.0.0.1:{port}"
        self.pid = process.pid
        self.log_path = log_path
        self.startup_seconds = startup_seconds
        self.lines_drained = 0
        self._log_file = open(log_path, "w", encoding="utf-8", errors="replace")
        self._drain_thread = threading.Thread(target=self._drain, daemon=True)
        self._drain_thread.start()

    def _drain(self) -> None:
        # Reads every line the subprocess ever writes to stdout/stderr (merged, per Popen's
        # stderr=STDOUT) for as long as the pipe is open. This alone is the fix: as long as
        # something keeps reading, the child's write() to its own stdout never blocks.
        try:
            for line in self.process.stdout:
                self._log_file.write(line)
                self._log_file.flush()
                self.lines_drained += 1
        except (ValueError, OSError):
            pass  # pipe closed during process teardown -- expected, not an error

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self._drain_thread.join(timeout=2)
        self._log_file.close()

    def __enter__(self) -> "RunningSut":
        return self

    def __exit__(self, *exc) -> None:
        self.stop()


def start_literature_v003(mode: str, port: int | None = None) -> RunningSut:
    """B1-B6 (or 'original'/'baseline'). Runs the real, unmodified, already-present
    library/mutants-v003/mutants.py directly -- no doctoral copy involved."""
    port = port or free_port()
    mutants_py = REPO_ROOT / "library" / "mutants-v003" / "mutants.py"
    assert mutants_py.is_file(), f"expected existing file missing: {mutants_py}"
    proc = subprocess.Popen(
        [sys.executable, str(mutants_py), "--mode", mode, "--port", str(port)],
        cwd=str(mutants_py.parent),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    startup_seconds = _wait_for_port(port, proc, failure_log_prefix=f"literature_v003_{mode}")
    log_path = LOG_DIR / f"literature_v003_{mode}_pid{proc.pid}_port{port}.log"
    return RunningSut(proc, port, f"literature_v003[{mode}]", log_path, startup_seconds)


def start_netbox_gitea(fault: str | None, port: int | None = None) -> RunningSut:
    """F1-F6 (fault=None for healthy). Executes the unmodified, freshly-read bytes of
    doctoral_sut_copies/library_sut_netbox_gitea.py with a virtual __file__ so its own
    parents[1]/mutants-v003 lookup finds the real, pre-existing library/mutants-v003/original.py."""
    port = port or free_port()
    real_copy = DOCTORAL_COPIES / "library_sut_netbox_gitea.py"
    assert real_copy.is_file(), f"expected copy missing: {real_copy}"
    virtual_file = _VIRTUAL_HISTORICAL_PATH["library_sut_netbox_gitea.py"]
    argv_tail = ["--port", str(port)] + (["--faults", fault] if fault else [])
    src = _launcher_source(real_copy, virtual_file, argv_tail)
    proc = subprocess.Popen(
        [sys.executable, "-c", src],
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    startup_seconds = _wait_for_port(port, proc, failure_log_prefix=f"netbox_gitea_{fault or 'healthy'}")
    log_path = LOG_DIR / f"netbox_gitea_{fault or 'healthy'}_pid{proc.pid}_port{port}.log"
    return RunningSut(proc, port, f"netbox_gitea[{fault or 'healthy'}]", log_path, startup_seconds)


def start_featurefuzz(fault: str | None, port: int | None = None) -> RunningSut:
    """C1-C3 (fault=None for healthy). Runs the unmodified doctoral_sut_copies/
    library_sut_featurefuzz.py copy directly -- its parents[1]/feature-mutants-v001/server.py
    lookup already resolves correctly, since feature-mutants-v001/ was copied as a real sibling
    of doctoral_sut_copies/ (both directly under this evaluation directory)."""
    port = port or free_port()
    real_copy = DOCTORAL_COPIES / "library_sut_featurefuzz.py"
    assert real_copy.is_file(), f"expected copy missing: {real_copy}"
    assert (EVAL_DIR / "feature-mutants-v001" / "server.py").is_file(), (
        "expected sibling feature-mutants-v001/server.py missing next to doctoral_sut_copies/"
    )
    argv = [sys.executable, str(real_copy), "--port", str(port)]
    if fault:
        argv += ["--faults", fault]
    proc = subprocess.Popen(
        argv, cwd=str(real_copy.parent),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    startup_seconds = _wait_for_port(port, proc, failure_log_prefix=f"featurefuzz_{fault or 'healthy'}")
    log_path = LOG_DIR / f"featurefuzz_{fault or 'healthy'}_pid{proc.pid}_port{port}.log"
    return RunningSut(proc, port, f"featurefuzz[{fault or 'healthy'}]", log_path, startup_seconds)
