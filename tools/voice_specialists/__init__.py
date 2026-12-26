"""Opens "Voice specialists" on Dear PyGui; also its command line entry point.

Usage (training venv): py tools/voice_specialists/__init__.py [runs folder] [data folder]
"""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from tools.voice_specialists.voice_specialists import VoiceSpecialists  # noqa: E402

__all__ = ["VoiceSpecialists"]

if __name__ == "__main__":
    raise SystemExit(VoiceSpecialists.s_Run(*sys.argv[1:3]))
