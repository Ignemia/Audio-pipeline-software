"""Record of one agent-requested audio capture, persisted as manifest.json."""

from collections.abc import Mapping
from typing import Any

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import SampleCaptureState
from src.dsp_core import ServiceResult, StatusCode


class DebugSampleManifest:
    """Mutable while the capture runs (state, frames, telemetry, log excerpt, error)."""

    def __init__(
        self,
        capture_id: str,
        label: str,
        created_utc: str,
        seconds: float,
        sample_rate: int,
        taps: tuple[str, ...],
        context: dict[str, Any],
    ) -> None:
        """Create an ARMED manifest."""
        try:
            self.__m_capture_id: str = capture_id
            self.__m_label: str = label
            self.__m_created_utc: str = created_utc
            self.__m_seconds: float = seconds
            self.__m_sample_rate: int = sample_rate
            self.__m_taps: tuple[str, ...] = taps
            self.__m_context: dict[str, Any] = context
            self.__m_state: SampleCaptureState = SampleCaptureState.ARMED
            self.__m_frames: dict[str, int] = {}
            self.__m_telemetry: list[dict[str, Any]] = []
            self.__m_log_excerpt: list[str] = []
            self.__m_error: str = ""
        except Exception:
            raise
        finally:
            pass

    def m_get_capture_id(self) -> str:
        """Return the capture directory name."""
        try:
            return self.__m_capture_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_state(self) -> SampleCaptureState:
        """Return the lifecycle state."""
        try:
            return self.__m_state
        except Exception:
            return SampleCaptureState.FAILED
        finally:
            pass

    def m_get_error(self) -> str:
        """Return the failure reason (empty unless FAILED)."""
        try:
            return self.__m_error
        except Exception:
            return ""
        finally:
            pass

    def m_get_taps(self) -> tuple[str, ...]:
        """Return the tapped node ids."""
        try:
            return self.__m_taps
        except Exception:
            return ()
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return the capture sample rate."""
        try:
            return self.__m_sample_rate
        except Exception:
            return 0
        finally:
            pass

    def m_set_state(self, state: SampleCaptureState, error: str = "") -> bool:
        """Move to a new state, optionally recording a failure reason."""
        try:
            self.__m_state = state
            if error:
                self.__m_error = error
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_results(
        self,
        frames_written: dict[str, int],
        telemetry: list[dict[str, Any]],
        log_excerpt: list[str],
    ) -> bool:
        """Attach the frames written per tap, recent telemetry packets and the log window."""
        try:
            self.__m_frames = frames_written
            self.__m_telemetry = telemetry
            self.__m_log_excerpt = log_excerpt
            return True
        except Exception:
            return False
        finally:
            pass

    def m_to_dict(
        self, final_state: SampleCaptureState | None = None, final_error: str = ""
    ) -> dict[str, Any]:
        """Serialize for manifest.json and the API; the file is written before the state moves."""
        try:
            state = final_state or self.__m_state
            return {
                "capture_id": self.__m_capture_id,
                "label": self.__m_label,
                "state": state.value,
                "created_utc": self.__m_created_utc,
                "seconds": self.__m_seconds,
                "sample_rate": self.__m_sample_rate,
                "taps": list(self.__m_taps),
                "frames_written": self.__m_frames,
                "incomplete": state == SampleCaptureState.FAILED
                and any(self.__m_frames.values()),
                "context": self.__m_context,
                "telemetry": self.__m_telemetry,
                "log_excerpt": self.__m_log_excerpt,
                "error": final_error or self.__m_error,
                "warning": DiagnosticsConstants.TELEMETRY_RISK_NOTICE,
            }
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_FromDict(data: Mapping[str, Any]) -> ServiceResult["DebugSampleManifest"]:
        """Rebuild a manifest from manifest.json content."""
        try:
            manifest = DebugSampleManifest(
                str(data["capture_id"]),
                str(data.get("label", "")),
                str(data.get("created_utc", "")),
                float(data.get("seconds", 0.0)),
                int(data.get("sample_rate", 0)),
                tuple(str(t) for t in data.get("taps", [])),
                dict(data.get("context", {})),
            )
            manifest.m_set_state(
                SampleCaptureState(str(data.get("state", "FAILED"))), str(data.get("error", ""))
            )
            manifest.m_set_results(
                dict(data.get("frames_written", {})),
                list(data.get("telemetry", [])),
                list(data.get("log_excerpt", [])),
            )
            return ServiceResult.s_Ok(manifest)
        except Exception as exc:
            return ServiceResult.s_Err(f"Invalid capture manifest: {exc}", code=StatusCode.ERROR)
        finally:
            pass
