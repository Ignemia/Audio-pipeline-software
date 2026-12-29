"""Record of one agent-requested audio capture, persisted as manifest.json."""

from collections.abc import Mapping
from typing import Any

from src.diagnostics.debug_sample_manifest_keys import DebugSampleManifestKeys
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
                DebugSampleManifestKeys.CAPTURE_ID: self.__m_capture_id,
                DebugSampleManifestKeys.LABEL: self.__m_label,
                DebugSampleManifestKeys.STATE: state.value,
                DebugSampleManifestKeys.CREATED_UTC: self.__m_created_utc,
                DebugSampleManifestKeys.SECONDS: self.__m_seconds,
                DebugSampleManifestKeys.SAMPLE_RATE: self.__m_sample_rate,
                DebugSampleManifestKeys.TAPS: list(self.__m_taps),
                DebugSampleManifestKeys.FRAMES_WRITTEN: self.__m_frames,
                DebugSampleManifestKeys.INCOMPLETE: state == SampleCaptureState.FAILED
                and any(self.__m_frames.values()),
                DebugSampleManifestKeys.CONTEXT: self.__m_context,
                DebugSampleManifestKeys.TELEMETRY: self.__m_telemetry,
                DebugSampleManifestKeys.LOG_EXCERPT: self.__m_log_excerpt,
                DebugSampleManifestKeys.ERROR: final_error or self.__m_error,
                DebugSampleManifestKeys.WARNING: DiagnosticsConstants.TELEMETRY_RISK_NOTICE,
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
                str(data[DebugSampleManifestKeys.CAPTURE_ID]),
                str(data.get(DebugSampleManifestKeys.LABEL, "")),
                str(data.get(DebugSampleManifestKeys.CREATED_UTC, "")),
                float(data.get(DebugSampleManifestKeys.SECONDS, 0.0)),
                int(data.get(DebugSampleManifestKeys.SAMPLE_RATE, 0)),
                tuple(str(tap) for tap in data.get(DebugSampleManifestKeys.TAPS, [])),
                dict(data.get(DebugSampleManifestKeys.CONTEXT, {})),
            )
            state = data.get(DebugSampleManifestKeys.STATE, SampleCaptureState.FAILED)
            manifest.m_set_state(
                SampleCaptureState(str(state)),
                str(data.get(DebugSampleManifestKeys.ERROR, "")),
            )
            manifest.m_set_results(
                dict(data.get(DebugSampleManifestKeys.FRAMES_WRITTEN, {})),
                list(data.get(DebugSampleManifestKeys.TELEMETRY, [])),
                list(data.get(DebugSampleManifestKeys.LOG_EXCERPT, [])),
            )
            return ServiceResult.s_Ok(manifest)
        except Exception as exc:
            return ServiceResult.s_Err(f"Invalid capture manifest: {exc}", code=StatusCode.ERROR)
        finally:
            pass
