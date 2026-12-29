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
        str(
            next(
                folder
                for folder in Path(__file__).resolve().parents
                if (folder / "pyproject.toml").is_file()
            )
        ),
    )

from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_param_keys import AecParamKeys
from src.dsp_nodes.aec.aec_preset_catalog import AecPresetCatalog
from src.dsp_nodes.aec.aec_telemetry_keys import AecTelemetryKeys
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.echo_cancellation_node import EchoCancellationNode
from src.dsp_nodes.aec.enums import AecDelayMode, AecOperatingState, AecPresetId
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter_service import SpectralPostFilterService
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker

__all__ = [
    "AecDelayMode",
    "AecOperatingState",
    "AecPresetId",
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
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(EchoCancellationNode, sys.argv[1:], AecParamKeys))
