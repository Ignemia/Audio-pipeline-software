"""Speaker echo cancellation node package.

Directly runnable for offline testing:
    py <path>/aec/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.constants import AecConstants
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.keys import AecParamKeys, AecTelemetryKeys
from src.dsp_nodes.aec.modes import AecDelayMode, AecOperatingState
from src.dsp_nodes.aec.node import EchoCancellationNode
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.presets import AecPresetCatalog
from src.dsp_nodes.aec.spectral_post_filter import SpectralPostFilterService
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker

__all__ = [
    "AecDelayMode",
    "AecOperatingState",
    "AecConstants",
    "AecParamKeys",
    "AecTelemetryKeys",
    "AecPresetCatalog",
    "BulkDelayEstimator",
    "DoubleTalkDetector",
    "PbfdafEchoCanceller",
    "StationaryPsdTracker",
    "ClosedLoopHowlSuppressor",
    "SpectralPostFilterService",
    "EchoCancellationNode",
]


if __name__ == "__main__":
    from src.dsp_cli.runner import NodeCliRunner
    from src.dsp_nodes.aec.node import AecParamKeys

    sys.exit(NodeCliRunner.run(EchoCancellationNode, sys.argv[1:], AecParamKeys))
