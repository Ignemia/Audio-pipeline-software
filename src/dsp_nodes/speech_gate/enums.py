"""Speech Gate enumerations: fail policy, output mode, backends, execution mode, presets."""

from src.common import TextEnum
from src.dsp_nodes.voice_gate_common.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.voice_gate_common.enums import VoiceGatePresetId as SpeechGatePresetId

__all__ = [
    "FailPolicy",
    "GateOutputMode",
    "SpeechGatePresetId",
    "VadBackendId",
    "VadExecutionMode",
]


class VadBackendId(TextEnum):
    """Detector backends selectable through the backend parameter."""

    SILERO_ONNX = "silero_onnx"
    RESONANT_CNN = "resonant_cnn"
    HEURISTIC = "heuristic"


class VadExecutionMode(TextEnum):
    """SYNCHRONOUS runs inference inline (CLI, tests); ASYNC_WORKER uses a worker thread."""

    SYNCHRONOUS = "synchronous"
    ASYNC_WORKER = "async_worker"
