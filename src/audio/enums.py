"""Audio subsystem enumerations for devices, presets, monitor targets, and recording."""

from enum import Enum


class AudioDeviceDirection(Enum):
    """Supported signal flow direction of a hardware audio endpoint."""

    INPUT = "input"
    OUTPUT = "output"
    DUPLEX = "duplex"


class HostApiType(Enum):
    """Normalized operating-system audio host API identifiers."""

    WASAPI = "Windows WASAPI"
    WDM_KS = "Windows WDM-KS"
    DIRECTSOUND = "Windows DirectSound"
    MME = "MME"
    OTHER = "Other"


class RecorderStatus(Enum):
    """Lifecycle states of DualTrackRecorderService."""

    IDLE = "IDLE"
    RECORDING = "RECORDING"
    FINALIZING = "FINALIZING"
    ERROR = "ERROR"


class TrackKind(Enum):
    """Dual-track identifiers for raw vs. filtered A/B review."""

    RAW_INPUT = "raw"
    PROCESSED_MONITOR = "processed"


class AudioEngineStatus(Enum):
    """Lifecycle states of AudioEngineService."""

    NOT_INITIATED = "NOT_INITIATED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    RECONFIGURING = "RECONFIGURING"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    ERROR = "ERROR"


class BufferSizePreset(Enum):
    """Supported block sizes matching the browser workstation Settings dropdown."""

    ULTRA_LOW = 64
    BALANCED = 128
    STABLE = 256

    @staticmethod
    def s_FromInt(value: int) -> "BufferSizePreset | None":
        """Resolve an integer sample count into a validated BufferSizePreset."""
        try:
            for member in BufferSizePreset:
                if member.value == value:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass


class MonitorOutputTarget(Enum):
    """Active destination for monitored audio."""

    BROWSER_PAGE = "browser"
    HARDWARE_DEVICE = "hardware"
    DISABLED = "disabled"


class VirtualOutputSource(Enum):
    """How a playback endpoint became a virtual input (Task 21-002A)."""

    AUTO = "auto"
    USER = "user"


__all__ = [
    "AudioDeviceDirection",
    "HostApiType",
    "RecorderStatus",
    "TrackKind",
    "AudioEngineStatus",
    "BufferSizePreset",
    "MonitorOutputTarget",
    "VirtualOutputSource",
]
