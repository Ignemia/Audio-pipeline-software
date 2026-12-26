"""Exports for PageLayer; run as a program it is a pytest whose pages are drawn by Dear PyGui."""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tests.support.page_layer.page_layer import PageLayer  # noqa: E402

__all__ = ["PageLayer"]

if __name__ == "__main__":
    raise SystemExit(PageLayer.s_Main(sys.argv[1:]))
