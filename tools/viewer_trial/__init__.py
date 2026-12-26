"""The trial application for Dear PyGui; also its command line entry point.

Usage (training venv): py tools/viewer_trial/__init__.py [runs folder]
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.viewer_trial.viewer_trial import ViewerTrial  # noqa: E402

__all__ = ["ViewerTrial"]

if __name__ == "__main__":
    raise SystemExit(ViewerTrial().m_run(sys.argv[1] if len(sys.argv) > 1 else ViewerTrial.RUNS))
