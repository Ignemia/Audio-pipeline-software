"""Exports for FormantTrainingCli; also the command line entry point.

Usage (training venv):
    py tools/vad_training/formant_training_cli/__init__.py prepare
    py tools/vad_training/formant_training_cli/__init__.py evolve --generations 5
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[3])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.vad_training.formant_training_cli.formant_training_cli import (  # noqa: E402
    FormantTrainingCli,
)

__all__ = ["FormantTrainingCli"]

if __name__ == "__main__":
    raise SystemExit(FormantTrainingCli.s_Main())
