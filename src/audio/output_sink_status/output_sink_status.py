"""State, fill and dropout counters of one hardware output sink."""

from dataclasses import dataclass
from typing import Any

from src.audio.enums import OutputSinkState
from src.audio.output_sink_json_keys import OutputSinkJsonKeys


@dataclass(frozen=True)
class OutputSinkStatus:
    """One hardware output sink at one moment; only the state is needed for an unreadable one."""

    m_state: OutputSinkState
    m_device: str = ""
    m_device_index: int = -1
    m_message: str = ""
    m_retryable: bool = False
    m_drift_ppm: float = 0.0
    m_fill_ms: float = 0.0
    m_device_latency_ms: float = 0.0
    m_underruns: int = 0
    m_overruns: int = 0
    m_hard_skips: int = 0
    m_dropped_blocks: int = 0

    def m_is_failed(self) -> bool:
        """Return True while the sink is in error."""
        try:
            return self.m_state == OutputSinkState.ERROR
        except Exception:
            return True
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Serialize the sink for the API."""
        try:
            return {
                OutputSinkJsonKeys.DEVICE: self.m_device,
                OutputSinkJsonKeys.DEVICE_INDEX: self.m_device_index,
                OutputSinkJsonKeys.STATE: self.m_state.value,
                OutputSinkJsonKeys.MESSAGE: self.m_message,
                OutputSinkJsonKeys.RETRYABLE: self.m_retryable,
                OutputSinkJsonKeys.DRIFT_PPM: self.m_drift_ppm,
                OutputSinkJsonKeys.FILL_MS: self.m_fill_ms,
                OutputSinkJsonKeys.DEVICE_LATENCY_MS: self.m_device_latency_ms,
                OutputSinkJsonKeys.UNDERRUNS: self.m_underruns,
                OutputSinkJsonKeys.OVERRUNS: self.m_overruns,
                OutputSinkJsonKeys.HARD_SKIPS: self.m_hard_skips,
                OutputSinkJsonKeys.DROPPED_BLOCKS: self.m_dropped_blocks,
            }
        except Exception:
            return {OutputSinkJsonKeys.STATE: OutputSinkState.ERROR.value}
        finally:
            pass
