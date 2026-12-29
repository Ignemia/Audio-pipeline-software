"""5-state noise gate node package.

Directly runnable for offline testing:
    py <path>/gate/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.enums import GateDetectMode, GatePresetId, GateState
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_preset_catalog import GatePresetCatalog
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys
from src.dsp_nodes.gate.noise_gate_node import NoiseGateNode
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine
from src.dsp_nodes.gate.room_noise_calibrator import RoomNoiseCalibrator

__all__ = [
    "GateState",
    "GateDetectMode",
    "GatePresetId",
    "GateConstants",
    "GateParamKeys",
    "GateTelemetryKeys",
    "GatePresetCatalog",
    "GateSidechainFilter",
    "AmbientNoiseFloorTracker",
    "GateLevelDetector",
    "NoiseGateStateMachine",
    "RoomNoiseCalibrator",
    "NoiseGateNode",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(NoiseGateNode, sys.argv[1:], GateParamKeys))
