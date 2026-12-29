"""Asks a server in a hidden console to end, for run.ps1.

Usage:
    python tools/stop_request/__init__.py PID [PID ...]   (the server and what run.ps1 started)
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.stop_request.enums import StopRequestOutcome  # noqa: E402
from tools.stop_request.stop_request import StopRequest  # noqa: E402

__all__ = ["StopRequest", "StopRequestOutcome"]

if __name__ == "__main__":
    raise SystemExit(StopRequest.s_Main(sys.argv[1:]))
