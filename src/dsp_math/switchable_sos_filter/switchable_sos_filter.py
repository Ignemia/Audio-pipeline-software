"""Base of the detector filters: a biquad cascade that can be switched off."""

import numpy as np

from src.dsp_math.biquad_sos_cascade import BiquadSosCascade


class SwitchableSosFilter:
    """Switched off, the sound passes unchanged. Subclasses design the filter."""

    def __init__(self) -> None:
        """Start switched off."""
        try:
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
            self.__m_active: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize SwitchableSosFilter") from exc
        finally:
            pass

    def m_set_sections(self, sos: np.ndarray) -> bool:
        """Take over new coefficients; the filter stays on or off as it was."""
        try:
            return self.__m_cascade.m_set_sos(sos)
        except Exception:
            return False
        finally:
            pass

    def m_set_active(self, active: bool) -> bool:
        """Switch on or off; switching on clears the memory, so no old sound is heard again."""
        try:
            if active and not self.__m_active and not self.__m_cascade.m_reset():
                return False
            self.__m_active = active
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count], or copy it when switched off."""
        try:
            if count <= 0:
                return 0
            if not self.__m_active:
                np.copyto(dst[:count], src[:count], casting="unsafe")
                return count
            return self.__m_cascade.m_process_into(src[:count], dst[:count])
        except Exception as exc:
            raise RuntimeError(f"{type(self).__name__} processing failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the filter memory."""
        try:
            return self.__m_cascade.m_reset()
        except Exception:
            return False
        finally:
            pass
