"""Read-only clock-drift, buffer-fill, and WASAPI transport diagnostic snapshot."""

from dataclasses import dataclass

from src.audio.loopback_json_keys import LoopbackJsonKeys
from src.dsp_math import DspConstants


@dataclass(frozen=True)
class LoopbackDiagnostics:
    """Clock-drift, fill-level, and WASAPI loopback transport diagnostic snapshot."""

    m_drift_ppm: float = DspConstants.ZERO
    m_fill_ms: float = DspConstants.ZERO
    m_target_fill_ms: float = DspConstants.ZERO
    m_underrun_count: int = 0
    m_hard_skip_count: int = 0
    m_discontinuity_count: int = 0
    m_event_driven: bool = False
    m_silent_keeper_active: bool = False
    m_primed: bool = False
    m_read_error_count: int = 0  # blocks the DSP worker could not read in full
    m_packet_error_count: int = 0  # packets the capture thread could not pass on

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
                LoopbackJsonKeys.PACKET_ERROR_COUNT: self.m_packet_error_count,
            }
        except Exception:
            return {}
        finally:
            pass

