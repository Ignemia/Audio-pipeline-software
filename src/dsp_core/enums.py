"""Core enumerations shared across ResonantAudio DSP libraries."""

from enum import Enum


class StatusCode(Enum):
    """Operation status codes mirroring Rust's Result/Error semantics."""

    OK = "OK"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INVALID_PARAMETER = "INVALID_PARAMETER"
    BYPASSED = "BYPASSED"


class NodeConfigMode(Enum):
    """Operational mode tier for nodes and workstation state."""

    BASIC = "basic"
    ADVANCED = "adv"


class NodeImplementationStatus(Enum):
    """Implementation maturity of a node used for test-environment gating."""

    IMPLEMENTED = "implemented"
    PASSTHROUGH_STUB = "passthrough_stub"


class VoiceActivityState(Enum):
    """Four-state speech gate decision FSM phases (M13 SpeechGateStateMachine)."""

    SILENT = "SILENT"
    ONSET_DEBOUNCE = "ONSET_DEBOUNCE"
    ACTIVE = "ACTIVE"
    HANGOVER = "HANGOVER"


class VoiceActivityReason(Enum):
    """Why a VoiceActivityEvent was published (decision edge or forced release)."""

    DECISION = "decision"
    BYPASS = "bypass"
    FAULT = "fault"
    STOP = "stop"
    TEST = "test"
