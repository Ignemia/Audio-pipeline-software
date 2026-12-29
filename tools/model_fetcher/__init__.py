"""Explicit model fetcher (user action only; weights are never committed).

Usage:
    py tools/model_fetcher/__init__.py                    (Silero VAD)
    py tools/model_fetcher/__init__.py dpdfnet8 dpdfnet2  (AI denoise models)
    py tools/model_fetcher/__init__.py --all              (every missing model, used by setup)
    py tools/model_fetcher/__init__.py --check            (no download; exit 1 if one is missing)
    py tools/model_fetcher/__init__.py --verify           (opens the speech model; exit 1 if not)
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.model_fetcher.model_fetcher_cli import ModelFetcherCli  # noqa: E402
from tools.model_fetcher.silero_model_fetcher import SileroModelFetcher  # noqa: E402

__all__ = ["ModelFetcherCli", "SileroModelFetcher"]

if __name__ == "__main__":
    if sys.argv[1:] == ["--all"]:
        raise SystemExit(ModelFetcherCli.s_FetchMissing())
    if sys.argv[1:] == ["--check"]:
        raise SystemExit(ModelFetcherCli.s_Check())
    if sys.argv[1:] == ["--verify"]:
        raise SystemExit(ModelFetcherCli.s_Verify())
    if sys.argv[1:]:
        raise SystemExit(ModelFetcherCli.s_Main(sys.argv[1:]))
    raise SystemExit(SileroModelFetcher.s_Main())
