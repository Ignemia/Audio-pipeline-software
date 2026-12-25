"""Formant activation VAD: speech decision and formant bands from a tiny network (issue #1).

Directly runnable for offline testing:
    py <path>/formant_vad/__init__.py -i in.wav -o out.wav -p settings.json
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

from src.dsp_nodes.formant_vad.evolved_speech_network import EvolvedSpeechNetwork
from src.dsp_nodes.formant_vad.formant_decision import FormantDecision
from src.dsp_nodes.formant_vad.formant_decision_engine import FormantDecisionEngine
from src.dsp_nodes.formant_vad.formant_detector import FormantDetector
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants
from src.dsp_nodes.formant_vad.formant_vad_node import FormantVadNode
from src.dsp_nodes.formant_vad.formant_vad_param_keys import FormantVadParamKeys
from src.dsp_nodes.formant_vad.formant_vad_telemetry_keys import FormantVadTelemetryKeys
from src.dsp_nodes.formant_vad.gated_speech_layer import GatedSpeechLayer
from src.dsp_nodes.formant_vad.lookback_inputs import LookbackInputs
from src.dsp_nodes.formant_vad.lookback_network import LookbackNetwork
from src.dsp_nodes.formant_vad.speech_network import SpeechNetwork
from src.dsp_nodes.formant_vad.speech_network_weights import SpeechNetworkWeights

__all__ = [
    "EvolvedSpeechNetwork",
    "FormantDecision",
    "FormantDecisionEngine",
    "FormantDetector",
    "FormantVadConstants",
    "FormantVadNode",
    "FormantVadParamKeys",
    "FormantVadTelemetryKeys",
    "GatedSpeechLayer",
    "LookbackInputs",
    "LookbackNetwork",
    "SpeechNetwork",
    "SpeechNetworkWeights",
]


if __name__ == "__main__":
    from src.dsp_cli import NodeCliRunner

    sys.exit(NodeCliRunner.s_Run(FormantVadNode, sys.argv[1:], FormantVadParamKeys))
