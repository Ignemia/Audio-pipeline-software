"""Speech Gate enumerations: fail policy, output mode, backends, execution mode, presets."""

from enum import IntEnum

from src.dsp_core import TextEnum


class FailPolicy(TextEnum):
    """Gate behaviour while the detector is faulted, stalled or not ready."""

    FAIL_OPEN = "fail_open"
    FAIL_CLOSED = "fail_closed"


class GateOutputMode(TextEnum):
    """GATE delays and gates the audio; OBSERVE is a zero-latency unity pass-through."""

    GATE = "gate"
    OBSERVE = "observe"


class VadBackendId(TextEnum):
    """Detector backends selectable through the backend parameter."""

    SILERO_ONNX = "silero_onnx"
    RESONANT_CNN = "resonant_cnn"
    HEURISTIC = "heuristic"


class VadOutputColumn(IntEnum):
    """Column of a detector's answer and of the training labels."""

    SPEECH = 0
    SINGING = 1


class VadExecutionMode(TextEnum):
    """SYNCHRONOUS runs inference inline (CLI, tests); ASYNC_WORKER uses a worker thread."""

    SYNCHRONOUS = "synchronous"
    ASYNC_WORKER = "async_worker"


class SpeechGatePresetId(TextEnum):
    """Named parameter presets; editing any preset-owned key switches to CUSTOM."""

    CONVERSATION = "conversation"
    NOISY_DESK = "noisy_desk"
    WHISPER_SENSITIVE = "whisper_sensitive"
    FAST_PTT = "fast_ptt"
    CUSTOM = "custom"
