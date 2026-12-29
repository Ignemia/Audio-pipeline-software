"""Neural speech gate node package (M13).

Design and decisions: docs/plans/m13_neural_speech_gate_plan.md.

Directly runnable for offline testing:
    py <path>/speech_gate/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.speech_gate.cnn_feature_front_end import CnnFeatureFrontEnd
from src.dsp_nodes.speech_gate.detector_runner_host import DetectorRunnerHost
from src.dsp_nodes.speech_gate.enums import (
    FailPolicy,
    GateOutputMode,
    SpeechGatePresetId,
    VadBackendId,
    VadOutputColumn,
)
from src.dsp_nodes.speech_gate.gate_fade_envelope import GateFadeEnvelope
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from src.dsp_nodes.speech_gate.heuristic_vad_runner import HeuristicVadRunner
from src.dsp_nodes.speech_gate.i_vad_hop_scorer import IVadHopScorer
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.resonant_cnn_constants import ResonantCnnConstants
from src.dsp_nodes.speech_gate.resonant_cnn_runner import ResonantCnnRunner
from src.dsp_nodes.speech_gate.silero_vad_runner import SileroVadRunner
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_block_reading import SpeechGateBlockReading
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_event_ring import SpeechGateEventRing
from src.dsp_nodes.speech_gate.speech_gate_node import SpeechGateNode
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_preset_catalog import SpeechGatePresetCatalog
from src.dsp_nodes.speech_gate.speech_gate_state_machine import SpeechGateStateMachine
from src.dsp_nodes.speech_gate.speech_gate_status_reporter import SpeechGateStatusReporter
from src.dsp_nodes.speech_gate.speech_gate_telemetry_keys import SpeechGateTelemetryKeys
from src.dsp_nodes.speech_gate.speech_level_gate import SpeechLevelGate
from src.dsp_nodes.speech_gate.speech_probability_smoother import SpeechProbabilitySmoother
from src.dsp_nodes.speech_gate.streaming_cmvn import StreamingCmvn
from src.dsp_nodes.speech_gate.vad_edge_publisher import VadEdgePublisher
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory

__all__ = [
    "FailPolicy",
    "GateOutputMode",
    "SpeechGatePresetId",
    "VadBackendId",
    "VadOutputColumn",
    "SpeechGateConstants",
    "SpeechGateParamKeys",
    "SpeechGateTelemetryKeys",
    "SpeechGatePresetCatalog",
    "SpeechGateParameterConfig",
    "SpeechGateStateMachine",
    "SpeechProbabilitySmoother",
    "SpeechLevelGate",
    "StreamingCmvn",
    "CnnFeatureFrontEnd",
    "GateFadeEnvelope",
    "SpeechGateEventRing",
    "VadEdgePublisher",
    "VadModelRunner",
    "ResonantCnnConstants",
    "ResonantCnnRunner",
    "SileroVadRunner",
    "HeuristicVadRunner",
    "IVadHopScorer",
    "IVadRunnerFactory",
    "VadRunnerFactory",
    "VadInferenceWorker",
    "DetectorRunnerHost",
    "SpeechDecisionEngine",
    "SpeechGateBlockReading",
    "SpeechGateStatusReporter",
    "GateOutputStage",
    "SpeechGateNode",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(SpeechGateNode, sys.argv[1:], SpeechGateParamKeys))
