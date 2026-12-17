"""ResonantVAD-CNN training toolchain (Task 13-002); torch lives only in the training venv.

Usage (training venv, see requirements-training.txt):
    py tools/vad_training/__init__.py smoke                      # synthetic end-to-end check
    py tools/vad_training/__init__.py train --manifest m.json    # real run (Silero teacher)
    py tools/vad_training/__init__.py export --ckpt ckpt_best.pt
    py tools/vad_training/__init__.py benchmark --model resonant_vad_cnn.onnx --manifest m.json
    py tools/vad_training/__init__.py attribution --manifest m.json
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.vad_training.vad_training_cli import VadTrainingCli  # noqa: E402

__all__ = ["VadTrainingCli"]

if __name__ == "__main__":
    raise SystemExit(VadTrainingCli.s_Main())
