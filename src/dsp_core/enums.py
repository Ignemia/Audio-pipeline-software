"""Core enumerations shared across Simply Voice DSP libraries."""

from enum import Enum, IntEnum
from typing import Self


class StatusCode(Enum):
    """Outcome of an operation, carried by every ServiceResult."""

    OK = "OK"
    ERROR = "ERROR"
    WARNING = "WARNING"  # only for a success with a remark
    INVALID_PARAMETER = "INVALID_PARAMETER"
    NOT_FOUND = "NOT_FOUND"
    NO_DATA = "NO_DATA"  # nothing there yet, or nothing to do
    CONFLICT = "CONFLICT"


class TextEnum(Enum):
    """Members have text values; reading ignores case and surrounding spaces."""

    @classmethod
    def s_TryFromStr(cls, raw: object) -> Self | None:
        """Return the member for a text, or None."""
        try:
            if not isinstance(raw, str):
                return None
            wanted = raw.strip().lower()
            for member in cls:
                if str(member.value).lower() == wanted:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass


class NodeConfigMode(TextEnum):
    """Operational mode tier for nodes and workstation state."""

    BASIC = "basic"
    ADVANCED = "adv"


class NodeImplementationStatus(Enum):
    """Implementation maturity of a node used for test-environment gating."""

    IMPLEMENTED = "implemented"
    PASSTHROUGH_STUB = "passthrough_stub"


class BypassAction(Enum):
    """What AudioNode.m_process does with one block, decided by its IBypassTransition."""

    PASSTHROUGH = "passthrough"
    PROCESS = "process"
    RESUME = "resume"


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


class DspLogSeverity(IntEnum):
    """Severity of DSP-library log entries (stdlib logging values, host-independent)."""

    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50


class DspEventCode(IntEnum):
    """Real-time event codes pushed from the audio thread (append-only; see DspEventCatalog)."""

    NODE_EXCEPTION = 1
    NODE_TRIPPED = 2
    SCRATCH_REALLOCATED = 3
    GATE_OPENED = 4
    GATE_CLOSED = 5
    SPEECH_GATE_OPENED = 6
    SPEECH_GATE_CLOSED = 7
    MODEL_RESET_FAILED = 8
    SLOPE_CHANGE_FAILED = 9
