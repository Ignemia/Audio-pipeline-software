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
        str(
            next(
                folder
                for folder in Path(__file__).resolve().parents
                if (folder / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.limiter.enums import LimiterPresetId, LimiterReactionMode
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys
from src.dsp_nodes.limiter.limiter_preset_catalog import LimiterPresetCatalog
from src.dsp_nodes.limiter.limiter_telemetry_keys import LimiterTelemetryKeys
from src.dsp_nodes.limiter.peak_limiter_node import PeakLimiterNode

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
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(PeakLimiterNode, sys.argv[1:], LimiterParamKeys))
