"""What run.sh asks of the running app.

Usage:
    python tools/run_probe/__init__.py get URL TIMEOUT_S   (prints the answer of a GET)
    python tools/run_probe/__init__.py gate                (health answer on stdin)
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.run_probe.run_probe import RunProbe  # noqa: E402

__all__ = ["RunProbe"]

if __name__ == "__main__":
    raise SystemExit(RunProbe.s_Main(sys.argv[1:]))
