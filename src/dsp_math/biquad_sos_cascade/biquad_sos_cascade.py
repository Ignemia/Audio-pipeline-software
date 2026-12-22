"""Streaming SOS biquad cascade with persistent state."""

import numpy as np
from scipy import signal

from src.dsp_math.dsp_constants import DspConstants


class BiquadSosCascade:
    """Float64 Direct Form II Transposed second-order section IIR cascade."""

    def __init__(self) -> None:
        """Initialize empty SOS coefficient and state arrays."""
        try:
            self.__m_sos: np.ndarray = np.empty((0, 6), dtype=np.float64)
            self.__m_zi: np.ndarray = np.empty((0, 2), dtype=np.float64)
            self.__m_sections: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize BiquadSosCascade") from exc
        finally:
            pass

    def m_set_sos(self, sos: np.ndarray) -> bool:
        """Update SOS coefficients; same-shape updates copy in place and keep the float64 state."""
        try:
            if sos is None:
                return False
            arr = np.asarray(sos, dtype=np.float64)
            if arr.ndim != 2 or arr.shape[1] != 6:
                return False
            sec = int(arr.shape[0])
            if sec == self.__m_sections:
                np.copyto(self.__m_sos, arr)
                return True
            self.__m_sos = arr.copy()
            self.__m_zi = np.zeros((sec, 2), dtype=np.float64)
            self.__m_sections = sec
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_section_count(self) -> int:
        """Return the number of active second-order sections."""
        try:
            return self.__m_sections
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out DF2T section state registers."""
        try:
            if self.__m_sections > 0:
                self.__m_zi.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_copy_state_from(self, source: "BiquadSosCascade") -> bool:
        """Copy the filter state of a cascade with the same section count."""
        try:
            if source is None or source.m_get_section_count() != self.__m_sections:
                return False
            np.copyto(self.__m_zi, source.__m_zi)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Run float64 sosfilt over src[:n] and store float32 output in dst[:n]."""
        try:
            if src is None or dst is None:
                return 0
            n = int(src.shape[0])
            if n <= 0:
                return 0
            if self.__m_sections <= 0:
                np.copyto(dst[:n], src[:n], casting="unsafe")
                return n
            out_f64, zf = signal.sosfilt(
                self.__m_sos,
                np.asarray(src[:n], dtype=np.float64),
                zi=self.__m_zi,
            )
            self.__m_zi[:, :] = zf
            np.copyto(dst[:n], out_f64, casting="unsafe")
            return n
        except Exception as exc:
            raise RuntimeError("BiquadSosCascade.m_process_into failed") from exc
        finally:
            pass
