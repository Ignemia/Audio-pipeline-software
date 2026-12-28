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
        str(
            next(
                folder
                for folder in Path(__file__).resolve().parents
                if (folder / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.compressor.compressor_ballistics_smoother import CompressorBallisticsSmoother
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_level_detector import CompressorLevelDetector
from src.dsp_nodes.compressor.compressor_macro_mapper import CompressorMacroMapper
from src.dsp_nodes.compressor.compressor_node import CompressorNode
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.compressor_preset_catalog import CompressorPresetCatalog
from src.dsp_nodes.compressor.compressor_sidechain_filter import CompressorSidechainFilter
from src.dsp_nodes.compressor.compressor_telemetry_keys import CompressorTelemetryKeys
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.enums import CompressorDetectMode, CompressorPresetId
from src.dsp_nodes.compressor.soft_knee_gain_computer import SoftKneeGainComputer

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
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(CompressorNode, sys.argv[1:], CompressorParamKeys))
