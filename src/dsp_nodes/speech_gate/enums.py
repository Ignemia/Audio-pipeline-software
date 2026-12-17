"""Speech Gate enumerations: fail policy, output mode, backends, execution mode, presets."""

from enum import Enum


class FailPolicy(Enum):
    """Gate behaviour while the detector is faulted, stalled or not ready (decision D3)."""

    FAIL_OPEN = "fail_open"
    FAIL_CLOSED = "fail_closed"

    @classmethod
    def try_from_str(cls, raw: object) -> "FailPolicy | None":
        """Parse a case-insensitive policy string."""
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


class GateOutputMode(Enum):
    """GATE delays and gates the audio; OBSERVE is a zero-latency unity pass-through."""

    GATE = "gate"
    OBSERVE = "observe"

    @classmethod
    def try_from_str(cls, raw: object) -> "GateOutputMode | None":
        """Parse a case-insensitive output mode string."""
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


class VadBackendId(Enum):
    """Detector backends selectable through the backend parameter."""

    SILERO_ONNX = "silero_onnx"
    RESONANT_CNN = "resonant_cnn"
    HEURISTIC = "heuristic"

    @classmethod
    def try_from_str(cls, raw: object) -> "VadBackendId | None":
        """Parse a case-insensitive backend id string."""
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


class VadExecutionMode(Enum):
    """SYNCHRONOUS runs inference inline (CLI, tests); ASYNC_WORKER uses a worker thread."""

    SYNCHRONOUS = "synchronous"
    ASYNC_WORKER = "async_worker"

    @classmethod
    def try_from_str(cls, raw: object) -> "VadExecutionMode | None":
        """Parse a case-insensitive execution mode string."""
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


class SpeechGatePresetId(Enum):
    """Named parameter presets; editing any preset-owned key switches to CUSTOM."""

    CONVERSATION = "conversation"
    NOISY_DESK = "noisy_desk"
    WHISPER_SENSITIVE = "whisper_sensitive"
    FAST_PTT = "fast_ptt"
    CUSTOM = "custom"

    @classmethod
    def try_from_str(cls, raw: object) -> "SpeechGatePresetId | None":
        """Parse a case-insensitive preset id string."""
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
