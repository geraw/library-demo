"""
Phase 9B pilot: start the UNMODIFIED reference library/sut/sut.py on a non-production
test port. Imports the real sut module and calls its own `app.run(...)`; never edits
sut.py, and never touches sut.py's own `if __name__ == "__main__"` block (that only
runs when sut.py itself is executed directly, not when imported).

Usage:
    python start_reference_sut.py [port]

Defaults to 23250 (the Phase 9B pilot's reference test port -- NOT the production
port 23242 used by the main research pipeline).
"""

import os
import sys

_SUT_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "sut"))
sys.path.insert(0, _SUT_DIR)

import sut  # noqa: E402  (the real, unmodified library/sut/sut.py)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 23250
    sut.logger.info(f"Starting REFERENCE sut.py (unmodified) on localhost:{port}")
    sut.app.run(host="localhost", port=port, debug=True)
