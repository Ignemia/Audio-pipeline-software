"""Lookahead Brickwall True-Peak Limiter node package.

Directly runnable for offline testing:
    py <path>/limiter/__init__.py -i in.wav -o out.wav -p settings.json
"""

import sys
from pathlib import Path

# Direct execution cannot import src.* yet: put the repo root (folder holding pyproject.toml) on
# sys.path first.
if __name__ == "__main__":
    sys.path.insert(
        0,
        str(next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())),
    )

from src.dsp_nodes.limiter.constants import LimiterConstants
from src.dsp_nodes.limiter.keys import LimiterParamKeys, LimiterTelemetryKeys
from src.dsp_nodes.limiter.modes import LimiterPresetId, LimiterReactionMode
from src.dsp_nodes.limiter.node import PeakLimiterNode
from src.dsp_nodes.limiter.presets import LimiterPresetCatalog

__all__ = [
    "LimiterReactionMode",
    "LimiterPresetId",
    "LimiterParamKeys",
    "LimiterTelemetryKeys",
    "LimiterConstants",
    "LimiterPresetCatalog",
    "PeakLimiterNode",
]


if __name__ == "__main__":
    from src.dsp_cli.runner import NodeCliRunner

    sys.exit(NodeCliRunner.run(PeakLimiterNode, sys.argv[1:], LimiterParamKeys))
