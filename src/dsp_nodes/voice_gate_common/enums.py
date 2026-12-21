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
