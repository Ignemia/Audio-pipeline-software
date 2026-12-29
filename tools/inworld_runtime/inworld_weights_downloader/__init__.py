"""Download one file from Hugging Face; the Inworld installer runs this in .venv-inworld.

Usage (with the .venv-inworld interpreter, which has huggingface_hub):
    python tools/inworld_runtime/inworld_weights_downloader/__init__.py <repo> <file> <revision>
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.inworld_runtime.inworld_weights_downloader.inworld_weights_downloader import (  # noqa: E402
    InworldWeightsDownloader,
)

__all__ = ["InworldWeightsDownloader"]

if __name__ == "__main__":
    raise SystemExit(InworldWeightsDownloader.s_Main(sys.argv[1:]))
