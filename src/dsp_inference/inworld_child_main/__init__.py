"""Inworld child process package.

Usage (with the .venv-inworld interpreter):
    python src/dsp_inference/inworld_child_main/__init__.py <channel> <parent pid>
    python src/dsp_inference/inworld_child_main/__init__.py --verify
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from src.dsp_inference.inworld_child_main.inworld_child_main import InworldChildMain  # noqa: E402

__all__ = ["InworldChildMain"]

if __name__ == "__main__":
    raise SystemExit(InworldChildMain.s_Main(sys.argv[1:]))
