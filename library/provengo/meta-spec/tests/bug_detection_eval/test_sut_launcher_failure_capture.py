"""Offline tests for sut_launcher.py's Stage 4.39 failure-capture fix.

Uses dummy subprocesses (never the real SUT) so these tests don't require any real SUT launch:
- a deliberately-failing dummy process (exits 1 immediately, writes to stdout first) exercises
  the failed-startup path.
- a deliberately-successful dummy HTTP server exercises the normal, unchanged successful-startup
  path, to confirm the fix didn't disturb it.

Run: python test_sut_launcher_failure_capture.py
"""
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sut_launcher as sl  # noqa: E402

FAILURES = []


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name}" + (f" -- {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_failed_startup_is_captured():
    port = free_port()
    dummy_src = (
        "import sys\n"
        "print('dummy SUT boot log line 1: simulated ImportError-like failure')\n"
        "print('dummy SUT boot log line 2: exiting before binding any port')\n"
        "sys.exit(1)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", dummy_src],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    raised = None
    try:
        sl._wait_for_port(port, proc, timeout=5.0, failure_log_prefix="TEST_dummy_fail")
    except RuntimeError as e:
        raised = e
    check("raises_RuntimeError_on_immediate_exit", raised is not None)
    if raised is not None:
        msg = str(raised)
        check("exception_preserves_exit_code", "code 1" in msg, msg)
        check("exception_includes_captured_output", "simulated ImportError-like failure" in msg, msg)
        log_path = sl.LOG_DIR / f"TEST_dummy_fail_FAILED_pid{proc.pid}_port{port}.log"
        check("failure_log_file_written", log_path.is_file())
        if log_path.is_file():
            content = log_path.read_text(encoding="utf-8")
            check("failure_log_contains_captured_output",
                  "simulated ImportError-like failure" in content and "exiting before binding" in content)
            log_path.unlink()  # clean up the test artifact only
    proc.wait(timeout=2)


def test_successful_startup_path_unchanged():
    # A dummy "SUT" that actually binds the port and answers an HTTP GET with 200. (A plain
    # 404/405 response makes urllib.request.urlopen raise HTTPError, which _wait_for_port's
    # except clause swallows as a URLError subclass and retries forever -- so only a 200 response
    # exercises the real success return path; this is pre-existing behavior, unrelated to the fix.)
    # Confirms the success path (no exception, no failure log written, startup_seconds returned)
    # is untouched by the fix.
    port = free_port()
    dummy_src = (
        "import http.server, sys\n"
        "class H(http.server.BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        self.send_response(200)\n"
        "        self.end_headers()\n"
        "    def log_message(self, *a): pass\n"
        f"http.server.HTTPServer(('127.0.0.1', {port}), H).serve_forever()\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", dummy_src],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        startup_seconds = sl._wait_for_port(port, proc, timeout=5.0, failure_log_prefix="TEST_dummy_ok")
        check("successful_startup_returns_elapsed_time", isinstance(startup_seconds, float) and startup_seconds >= 0)
        fail_logs = list(sl.LOG_DIR.glob("TEST_dummy_ok_FAILED_*"))
        check("no_failure_log_written_on_success", len(fail_logs) == 0)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)


if __name__ == "__main__":
    test_failed_startup_is_captured()
    test_successful_startup_path_unchanged()
    if FAILURES:
        print(f"\n{len(FAILURES)} FAILED: {FAILURES}")
        sys.exit(1)
    print("\nAll tests passed.")
