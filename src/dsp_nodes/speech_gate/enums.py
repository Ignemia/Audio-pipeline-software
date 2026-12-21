"""Speech Gate enumerations: fail policy, output mode, backends, execution mode, presets."""

from enum import Enum

from src.dsp_nodes.voice_gate_common.enums import FailPolicy, GateOutputMode

__all__ = [
    "FailPolicy",
    "GateOutputMode",
    "SpeechGatePresetId",
    "VadBackendId",
    "VadExecutionMode",
]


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
