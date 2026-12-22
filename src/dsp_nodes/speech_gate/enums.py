"""Speech Gate enumerations: fail policy, output mode, backends, execution mode, presets."""

from src.common import TextEnum


class FailPolicy(TextEnum):
    """Gate behaviour while the detector is faulted, stalled or not ready (decision D3)."""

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
