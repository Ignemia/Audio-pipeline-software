"""Core enumerations shared across ResonantAudio DSP libraries."""

from enum import Enum, IntEnum


class StatusCode(Enum):
    """Operation status codes mirroring Rust's Result/Error semantics."""

    OK = "OK"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INVALID_PARAMETER = "INVALID_PARAMETER"
    BYPASSED = "BYPASSED"
    CONFLICT = "CONFLICT"


class NodeConfigMode(Enum):
    """Operational mode tier for nodes and workstation state."""

    BASIC = "basic"
    ADVANCED = "adv"


class NodeImplementationStatus(Enum):
    """Implementation maturity of a node used for test-environment gating."""

    IMPLEMENTED = "implemented"
    PASSTHROUGH_STUB = "passthrough_stub"


class OutputPortRole(Enum):
    """Named node outputs; every node has MAIN, IMultiOutputNode nodes offer more."""

    MAIN = "main"
    FORMANT_1 = "formant_1"
    FORMANT_2 = "formant_2"
    FORMANT_3 = "formant_3"
    FORMANT_4 = "formant_4"
    FORMANT_5 = "formant_5"

    @classmethod
    def try_from_str(cls, raw: object) -> "OutputPortRole | None":
        """Parse a case-insensitive port name."""
        try:
            if not isinstance(raw, str):
                return None
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass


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


class VoiceKind(IntEnum):
    """What a voice is doing; the number is also the place of its output in the formant network."""

    NONE = 0
    SPEECH = 1
    WHISPER = 2
    SINGING = 3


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
