"""Enumerations of the diagnostics subsystem (data structures, shared by related classes)."""

from enum import Enum, IntEnum, StrEnum, auto


class RuntimeEventCategory(StrEnum):
    """Category column of a runtime log entry."""

    GENERAL = "GENERAL"
    LIFECYCLE = "LIFECYCLE"
    API = "API"
    SETTINGS = "SETTINGS"
    GRAPH = "GRAPH"
    NODE = "NODE"
    AUDITION = "AUDITION"
    DEVICE = "DEVICE"
    ENGINE = "ENGINE"
    RECORDING = "RECORDING"
    PROBE = "PROBE"
    DSP = "DSP"


class LogEntryVerdict(Enum):
    """What a tail reader does with the entry it looks at."""

    KEEP = auto()
    SKIP = auto()
    STOP = auto()


class SampleCaptureState(StrEnum):
    """Lifecycle of one agent-requested audio capture."""

    ARMED = "ARMED"
    WRITING = "WRITING"
    DONE = "DONE"
    FAILED = "FAILED"


class RuntimeLogSeverity(IntEnum):
    """Severity of a runtime log entry (same numeric values as stdlib logging)."""

    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50
