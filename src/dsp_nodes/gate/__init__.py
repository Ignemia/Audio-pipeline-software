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
        str(next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())),
    )

from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.constants import GateConstants
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.keys import GateParamKeys, GateTelemetryKeys
from src.dsp_nodes.gate.modes import GateDetectMode, GateState
from src.dsp_nodes.gate.node import NoiseGateNode
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine
from src.dsp_nodes.gate.presets import GatePresetCatalog

__all__ = [
    "GateState",
    "GateDetectMode",
    "GateConstants",
    "GateParamKeys",
    "GateTelemetryKeys",
    "GatePresetCatalog",
    "GateSidechainFilter",
    "AmbientNoiseFloorTracker",
    "GateLevelDetector",
    "NoiseGateStateMachine",
    "NoiseGateNode",
]


if __name__ == "__main__":
    from src.dsp_cli.runner import NodeCliRunner
    from src.dsp_nodes.gate.node import GateParamKeys

    sys.exit(NodeCliRunner.run(NoiseGateNode, sys.argv[1:], GateParamKeys))
