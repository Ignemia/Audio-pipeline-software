"""Read-only clock-drift, buffer-fill, and WASAPI transport diagnostic snapshot."""

from src.audio.loopback_json_keys import LoopbackJsonKeys
from src.dsp_math import DspConstants


class LoopbackDiagnostics:
    """Clock-drift, fill-level, and WASAPI loopback transport diagnostic snapshot."""

    def __init__(
        self,
        drift_ppm: float = DspConstants.ZERO,
        fill_ms: float = DspConstants.ZERO,
        target_fill_ms: float = DspConstants.ZERO,
        underrun_count: int = 0,
        hard_skip_count: int = 0,
        discontinuity_count: int = 0,
        event_driven: bool = False,
        silent_keeper_active: bool = False,
        primed: bool = False,
        read_error_count: int = 0,
    ) -> None:
        """Initialize diagnostic metrics snapshot."""
        try:
            self.m_drift_ppm: float = float(drift_ppm)
            self.m_fill_ms: float = float(fill_ms)
            self.m_target_fill_ms: float = float(target_fill_ms)
            self.m_underrun_count: int = underrun_count
            self.m_hard_skip_count: int = hard_skip_count
            self.m_discontinuity_count: int = discontinuity_count
            self.m_event_driven: bool = event_driven
            self.m_silent_keeper_active: bool = silent_keeper_active
            self.m_primed: bool = primed
            self.m_read_error_count: int = read_error_count
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackDiagnostics: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize diagnostic metrics cleanly for GET /api/state."""
        try:
            return {
                LoopbackJsonKeys.DRIFT_PPM: round(self.m_drift_ppm, 2),
                LoopbackJsonKeys.FILL_MS: round(self.m_fill_ms, 2),
                LoopbackJsonKeys.TARGET_FILL_MS: round(self.m_target_fill_ms, 2),
                LoopbackJsonKeys.UNDERRUN_COUNT: self.m_underrun_count,
                LoopbackJsonKeys.HARD_SKIP_COUNT: self.m_hard_skip_count,
                LoopbackJsonKeys.DISCONTINUITY_COUNT: self.m_discontinuity_count,
                LoopbackJsonKeys.EVENT_DRIVEN: self.m_event_driven,
                LoopbackJsonKeys.SILENT_KEEPER_ACTIVE: self.m_silent_keeper_active,
                LoopbackJsonKeys.PRIMED: self.m_primed,
                LoopbackJsonKeys.READ_ERROR_COUNT: self.m_read_error_count,
            }
        except Exception:
            return {}
        finally:
            pass

