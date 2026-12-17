"""Synthetic test fixture only (not part of any protected or production path).

Spawns a real CHILD process that sleeps, then sleeps itself -- used to prove that
timeout_runner.run_with_timeout() kills the full process tree (parent + child), not just the
immediate child process object subprocess.Popen() returns. Writes its own pid and its child's
pid to a file BEFORE sleeping, so the test can verify the actual pids died.
"""
import subprocess
import sys
import time
from pathlib import Path

marker_path = Path(sys.argv[1])
sleep_s = float(sys.argv[2])

child = subprocess.Popen([sys.executable, "-c", f"import time; time.sleep({sleep_s + 10})"])
marker_path.write_text(f"{__import__('os').getpid()},{child.pid}", encoding="utf-8")
time.sleep(sleep_s)
print("finished without being killed")
