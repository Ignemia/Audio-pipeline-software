"""State, fill and dropout counters of one hardware output sink."""

import math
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
    m_device_holes: int = 0
    m_dropped_blocks: int = 0
    m_failed_blocks: int = 0
    m_failed_callbacks: int = 0
    m_last_error: str = ""

    def m_is_failed(self) -> bool:
        """Return True while the sink is in error."""
        try:
            return self.m_state == OutputSinkState.ERROR
        except Exception:
            return True
        finally:
            pass

    def m_get_delay_ms(self) -> float:
        """Return waiting sound plus device delay in ms; 0.0 unless the sink is streaming.

        NaN when a part is not a finite, non-negative time.
        """
        try:
            if self.m_state != OutputSinkState.STREAMING:
                return 0.0
            parts = (self.m_fill_ms, self.m_device_latency_ms)
            if not all(math.isfinite(part) and part >= 0.0 for part in parts):
                return math.nan
            return sum(parts)
        except Exception:
            return math.nan
        finally:
            pass

    def m_get_dropouts(self) -> dict[str, int]:
        """Return the counters of lost or repeated sound by their JSON key."""
        try:
            return {
                OutputSinkJsonKeys.UNDERRUNS: self.m_underruns,
                OutputSinkJsonKeys.OVERRUNS: self.m_overruns,
                OutputSinkJsonKeys.HARD_SKIPS: self.m_hard_skips,
                OutputSinkJsonKeys.DEVICE_HOLES: self.m_device_holes,
                OutputSinkJsonKeys.DROPPED_BLOCKS: self.m_dropped_blocks,
            }
        except Exception:
            raise
        finally:
            pass

    def m_get_log_detail(self) -> dict[str, str | float]:
        """Return the device, its fill and its drift by their JSON key, for a log line."""
        try:
            return {
                OutputSinkJsonKeys.DEVICE: self.m_device,
                OutputSinkJsonKeys.FILL_MS: self.m_fill_ms,
                OutputSinkJsonKeys.DRIFT_PPM: self.m_drift_ppm,
            }
        except Exception:
            raise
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
                **self.m_get_dropouts(),
                OutputSinkJsonKeys.FAILED_BLOCKS: self.m_failed_blocks,
                OutputSinkJsonKeys.FAILED_CALLBACKS: self.m_failed_callbacks,
                OutputSinkJsonKeys.LAST_ERROR: self.m_last_error,
            }
        except Exception:
            return {OutputSinkJsonKeys.STATE: OutputSinkState.ERROR.value}
        finally:
            pass
