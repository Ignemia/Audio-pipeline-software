"""Audio subsystem enumerations for devices, presets, monitor targets, and recording."""

import math
from enum import Enum

from src.dsp_core import TextEnum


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

    @staticmethod
    def s_FromName(raw_name: str) -> "HostApiType":
        """Map a raw PortAudio host API name to its member, OTHER when unknown."""
        try:
            lowered = raw_name.lower()
            for member in HostApiType:
                if member.value.lower() == lowered:
                    return member
            return HostApiType.OTHER
        except Exception:
            return HostApiType.OTHER
        finally:
            pass


class RecorderStatus(Enum):
    """Lifecycle states of DualTrackRecorderService."""

    IDLE = "IDLE"
    RECORDING = "RECORDING"
    FINALIZING = "FINALIZING"
    ERROR = "ERROR"


class TrackKind(TextEnum):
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
    INPUT_LOST = "INPUT_LOST"  # mic stream died; the reconnect pass reopens it (KD-017)

    def m_is_live(self) -> bool:
        """Return True while a DSP worker's decisions count: starting or running (KD-037)."""
        try:
            return self in (AudioEngineStatus.STARTING, AudioEngineStatus.RUNNING)
        except Exception:
            return False
        finally:
            pass

    def m_owes_audio(self) -> bool:
        """Return True when a reconfigure must end with running audio (running, or input lost)."""
        try:
            return self in (AudioEngineStatus.RUNNING, AudioEngineStatus.INPUT_LOST)
        except Exception:
            return False
        finally:
            pass

    def m_is_failed(self) -> bool:
        """Return True for a failed engine or a lost microphone; both are always logged."""
        try:
            return self in (AudioEngineStatus.ERROR, AudioEngineStatus.INPUT_LOST)
        except Exception:
            return True
        finally:
            pass

    def m_after_stuck_stop(self) -> "AudioEngineStatus":
        """Return the status after a stuck stop: keep INPUT_LOST so reconnect retries."""
        try:
            if self == AudioEngineStatus.INPUT_LOST:
                return self
            return AudioEngineStatus.ERROR
        except Exception:
            return AudioEngineStatus.ERROR
        finally:
            pass


class ReconfigureOutcome(Enum):
    """What a change of the engine config led to; all but the first three are errors."""

    APPLIED = "applied"  # the engine runs with the new config
    STAGED = "staged"  # the engine is off and starts with the new config
    WAITING = "waiting"  # the microphone is lost; its return starts the engine with the new config
    REFUSED = "refused"  # the config cannot work; nothing was changed
    DEFERRED = "deferred"  # the old worker is still busy; the restart comes later
    ROLLED_BACK = "rolled_back"  # the engine runs with the config it had before
    STOPPED = "stopped"  # not even the old config started; the reconnect pass tries again


class OutputSinkState(Enum):
    """What one hardware output (master or monitor) is doing."""

    NONE = "none"
    STREAMING = "streaming"
    MISSING = "missing"
    ERROR = "error"


class LoopbackCaptureState(Enum):
    """What the speaker capture for the echo canceller is doing."""

    OFF = "off"
    RUNNING = "running"
    LOST = "lost"  # speaker gone or not startable; the capture thread keeps trying


class LoopbackReadState(Enum):
    """What the DSP worker got for one block of the speaker reference."""

    OFF = "off"  # no running capture
    PRIMING = "priming"  # too little sound queued to start
    UNDERRUN = "underrun"  # the queue ran empty; it fills again first
    SILENT = "silent"  # delivered, but the speakers are quiet
    ACTIVE = "active"  # delivered with a signal
    FAILED = "failed"  # an exception; counted in the status

    def m_has_signal(self) -> bool:
        """Return True when the block holds speaker sound the echo canceller can use."""
        try:
            return self == LoopbackReadState.ACTIVE
        except Exception:
            return False
        finally:
            pass


class BufferSizePreset(Enum):
    """Supported block sizes matching the browser workstation Settings buffer slider."""

    ULTRA_LOW = 64
    LOW_LATENCY = 128
    BALANCED = 256
    STABLE = 512
    HIGH_STABILITY = 1024
    HEAVY_LOAD = 2048
    MAX_STABILITY = 4096
    EXTREME = 8192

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

    @staticmethod
    def s_ForLatency(latency_sec: float, sample_rate: int) -> "BufferSizePreset | None":
        """Return smallest BufferSizePreset covering latency_sec at sample_rate, or None."""
        try:
            if (
                not math.isfinite(latency_sec)
                or latency_sec <= 0.0
                or sample_rate <= 0
            ):
                return None
            required = math.ceil(latency_sec * float(sample_rate))
            for member in BufferSizePreset:
                if member.value >= required:
                    return member
            return BufferSizePreset.EXTREME
        except Exception:
            return None
        finally:
            pass


class MonitorOutputTarget(Enum):
    """Active destination for monitored audio."""

    BROWSER_PAGE = "browser"
    HARDWARE_DEVICE = "hardware"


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
    "ReconfigureOutcome",
    "OutputSinkState",
    "LoopbackCaptureState",
    "LoopbackReadState",
    "BufferSizePreset",
    "MonitorOutputTarget",
    "VirtualOutputSource",
]
