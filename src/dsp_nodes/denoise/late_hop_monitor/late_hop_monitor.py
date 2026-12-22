"""How hard the engine works: a rolling two-second window of compute times and misses."""

import numpy as np

from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C


class LateHopMonitor:
    """Written by the worker thread, read by the status request."""

    def __init__(self) -> None:
        """Start empty."""
        try:
            self.__m_times: np.ndarray = np.zeros(C.LATE_WINDOW_HOPS, np.float32)
            self.__m_late: np.ndarray = np.zeros(C.LATE_WINDOW_HOPS, np.bool_)
            self.__m_count: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize LateHopMonitor") from exc
        finally:
            pass

    def m_record(self, compute_ms: float, late: bool) -> bool:
        """Store one hop."""
        try:
            slot = self.__m_count % C.LATE_WINDOW_HOPS
            self.__m_times[slot] = compute_ms
            self.__m_late[slot] = late
            self.__m_count += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_filled(self) -> int:
        """Return how many slots hold data."""
        try:
            return min(self.__m_count, C.LATE_WINDOW_HOPS)
        except Exception:
            return 0
        finally:
            pass

    def m_get_late_ratio(self) -> float:
        """Return the share of late hops, 0 to 1."""
        try:
            filled = self.__m_filled()
            return float(np.mean(self.__m_late[:filled])) if filled else 0.0
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_busy_ms(self) -> float:
        """Return a typical hop that computes.

        The 75th percentile, because Inworld computes on every second hop only.
        """
        try:
            filled = self.__m_filled()
            if not filled:
                return 0.0
            return float(np.percentile(self.__m_times[:filled], C.BUSY_PERCENTILE))
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_p99_ms(self) -> float:
        """Return the slowest one percent."""
        try:
            filled = self.__m_filled()
            return float(np.percentile(self.__m_times[:filled], 99.0)) if filled else 0.0
        except Exception:
            return 0.0
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget everything."""
        try:
            self.__m_count = 0
            return True
        except Exception:
            return False
        finally:
            pass
