"""Explicit Silero VAD model fetcher (user action only; weights are never committed).

Usage:
    py tools/model_fetcher/__init__.py                    (Silero VAD)
    py tools/model_fetcher/__init__.py dpdfnet8 dpdfnet2  (AI denoise models)
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.model_fetcher.pinned_model_fetcher import PinnedModelFetcher  # noqa: E402
from tools.model_fetcher.silero_model_fetcher import SileroModelFetcher  # noqa: E402

__all__ = ["PinnedModelFetcher", "SileroModelFetcher"]

if __name__ == "__main__":
    if sys.argv[1:]:
        raise SystemExit(PinnedModelFetcher.s_Main(sys.argv[1:]))
    raise SystemExit(SileroModelFetcher.s_Main())
