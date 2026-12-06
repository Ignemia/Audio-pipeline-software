"""Cohen-Berdugo two-buffer sliding minimum over a per-bin power stream."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class SubWindowMinimum:
    """Tracks the minimum of a stream over L sub-windows using running/temp buffers."""

    def __init__(self, bins: int) -> None:
        """Initialize running and temporary minimum buffers for bins."""
        try:
            self.__m_bins: int = bins
            self.__m_smin: np.ndarray = np.zeros(self.__m_bins, dtype=np.float32)
            self.__m_stmp: np.ndarray = np.zeros(self.__m_bins, dtype=np.float32)
            self.__m_count: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SubWindowMinimum") from exc
        finally:
            pass

    def m_configure(self, bins: int) -> bool:
        """Resize buffers when the bin count changes, then reset."""
        try:
            if bins <= 0:
                return False
            if bins != self.__m_bins:
                self.__m_bins = bins
                self.__m_smin = np.zeros(self.__m_bins, dtype=np.float32)
                self.__m_stmp = np.zeros(self.__m_bins, dtype=np.float32)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero both buffers and the sub-window counter."""
        try:
            self.__m_smin.fill(DspConstants.ZERO)
            self.__m_stmp.fill(DspConstants.ZERO)
            self.__m_count = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_prime(self, values: np.ndarray) -> bool:
        """Seed both buffers with the first observation."""
        try:
            if values is None:
                return False
            np.copyto(self.__m_smin, values, casting="unsafe")
            np.copyto(self.__m_stmp, values, casting="unsafe")
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update(self, values: np.ndarray, sub_window_hops: int) -> bool:
        """Advance one hop; at sub-window boundary temp buffer becomes the new minimum."""
        try:
            if values is None or sub_window_hops <= 0:
                return False
            self.__m_count += 1
            if self.__m_count >= sub_window_hops:
                np.minimum(self.__m_stmp, values, out=self.__m_smin)
                np.copyto(self.__m_stmp, values, casting="unsafe")
                self.__m_count = 0
            else:
                np.minimum(self.__m_smin, values, out=self.__m_smin)
                np.minimum(self.__m_stmp, values, out=self.__m_stmp)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_minimum(self) -> np.ndarray:
        """Return the current minimum estimate (live buffer, do not mutate)."""
        try:
            return self.__m_smin
        except Exception:
            return np.empty(0, dtype=np.float32)
        finally:
            pass
