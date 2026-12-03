"""Dynamic Range Compressor & Uniform Vocal Leveler node package.

Directly runnable for offline testing:
    py <path>/compressor/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.compressor.ballistics_smoother import CompressorBallisticsSmoother
from src.dsp_nodes.compressor.constants import CompressorConstants
from src.dsp_nodes.compressor.effective_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.gain_computer import SoftKneeGainComputer
from src.dsp_nodes.compressor.keys import CompressorParamKeys, CompressorTelemetryKeys
from src.dsp_nodes.compressor.level_detector import CompressorLevelDetector
from src.dsp_nodes.compressor.macro_mapper import CompressorMacroMapper
from src.dsp_nodes.compressor.modes import CompressorDetectMode, CompressorPresetId
from src.dsp_nodes.compressor.node import CompressorNode
from src.dsp_nodes.compressor.presets import CompressorPresetCatalog
from src.dsp_nodes.compressor.sidechain_hpf import CompressorSidechainFilter

__all__ = [
    "CompressorDetectMode",
    "CompressorPresetId",
    "CompressorParamKeys",
    "CompressorTelemetryKeys",
    "CompressorConstants",
    "CompressorPresetCatalog",
    "EffectiveCompressorProfile",
    "SoftKneeGainComputer",
    "CompressorMacroMapper",
    "CompressorSidechainFilter",
    "CompressorLevelDetector",
    "CompressorBallisticsSmoother",
    "CompressorNode",
]


if __name__ == "__main__":
    from src.dsp_cli.runner import NodeCliRunner

    sys.exit(NodeCliRunner.run(CompressorNode, sys.argv[1:], CompressorParamKeys))
