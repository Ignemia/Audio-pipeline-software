"""Explicit Silero VAD model fetcher (user action only; weights are never committed).

Usage:
    py tools/model_fetcher/__init__.py
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.model_fetcher.silero_model_fetcher import SileroModelFetcher  # noqa: E402

__all__ = ["SileroModelFetcher"]

if __name__ == "__main__":
    raise SystemExit(SileroModelFetcher.s_Main())
