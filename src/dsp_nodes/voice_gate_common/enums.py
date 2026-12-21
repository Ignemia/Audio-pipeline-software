"""Enumerations shared by the voice-driven gate nodes: fail policy and output mode."""

from src.common import TextEnum


class FailPolicy(TextEnum):
    """Gate behaviour while the detector is faulted, stalled or not ready (decision D3)."""

    FAIL_OPEN = "fail_open"
    FAIL_CLOSED = "fail_closed"


class GateOutputMode(TextEnum):
    """GATE delays and gates the audio; OBSERVE is a zero-latency unity pass-through."""

    GATE = "gate"
    OBSERVE = "observe"


class VoiceGatePresetId(TextEnum):
    """Named parameter presets; editing any preset-owned key switches to CUSTOM."""

    CONVERSATION = "conversation"
    NOISY_DESK = "noisy_desk"
    WHISPER_SENSITIVE = "whisper_sensitive"
    FAST_PTT = "fast_ptt"
    CUSTOM = "custom"
