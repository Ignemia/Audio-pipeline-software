"""Load of the DSP thread: deadline, headroom, missed deadlines and the slowest block."""

from src.dsp_core import TimeUnitConstants
from src.visualizer.telemetry_constants import TelemetryConstants


class DspLoadTracker:
    """Follows the computing time of every block; the DSP thread calls it, nothing is allocated."""

    def __init__(self) -> None:
        """Start without a block."""
        try:
            self.__m_block_us: float = 0.0
            self.__m_deadline_us: float = 0.0
            self.__m_miss_count: int = 0
            self.__m_window_start_ns: int = 0
            self.__m_window_max_us: float = 0.0
            self.__m_prev_window_max_us: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize DspLoadTracker") from exc
        finally:
            pass

    @staticmethod
    def s_DeadlineUs(block_len: int, sample_rate: int) -> float:
        """Return the time one block of block_len samples may take, in microseconds."""
        try:
            return (float(block_len) / float(sample_rate)) * TimeUnitConstants.US_PER_SEC
        except Exception as exc:
            raise ValueError(f"No deadline for {block_len} samples at {sample_rate} Hz") from exc
        finally:
            pass

    def m_add_block(self, block_us: float, deadline_us: float, now_ns: int) -> bool:
        """Count a missed deadline and keep the slowest block; True when it was in time."""
        try:
            self.__m_block_us = block_us
            self.__m_deadline_us = deadline_us
            window_ns = now_ns - self.__m_window_start_ns
            if window_ns >= TelemetryConstants.MAX_WINDOW_NS:
                long_gap = window_ns >= 2 * TelemetryConstants.MAX_WINDOW_NS
                self.__m_prev_window_max_us = 0.0 if long_gap else self.__m_window_max_us
                self.__m_window_max_us = 0.0
                self.__m_window_start_ns = now_ns
            if block_us > self.__m_window_max_us:
                self.__m_window_max_us = block_us
            if block_us > deadline_us:
                self.__m_miss_count += 1
                return False
            return True
        except Exception as exc:
            raise RuntimeError("Failed updating the load figures") from exc
        finally:
            pass

    def m_get_block_us(self) -> float:
        """Return the computing time of the last block."""
        try:
            return self.__m_block_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_deadline_us(self) -> float:
        """Return the time the last block was allowed to take."""
        try:
            return self.__m_deadline_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_headroom_pct(self) -> float:
        """Return the unused share of the deadline of the last block, 0 to 100."""
        try:
            if self.__m_deadline_us <= 0.0:
                return 0.0
            unused = 1.0 - (self.__m_block_us / self.__m_deadline_us)
            percent = TelemetryConstants.PERCENT_MAX * unused
            return max(0.0, min(TelemetryConstants.PERCENT_MAX, percent))
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_miss_count(self) -> int:
        """Return how many blocks took longer than their deadline since the last reset."""
        try:
            return self.__m_miss_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_max_us(self) -> float:
        """Return the slowest block of the running and the previous window."""
        try:
            return max(self.__m_window_max_us, self.__m_prev_window_max_us)
        except Exception:
            return 0.0
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all blocks."""
        try:
            self.__m_block_us = 0.0
            self.__m_deadline_us = 0.0
            self.__m_miss_count = 0
            self.__m_window_start_ns = 0
            self.__m_window_max_us = 0.0
            self.__m_prev_window_max_us = 0.0
            return True
        except Exception:
            return False
        finally:
            pass
