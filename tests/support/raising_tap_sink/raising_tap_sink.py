"""Tap listener that fails on purpose."""

import numpy as np

from src.dsp_core import IAudioTapSink


class RaisingTapSink(IAudioTapSink):
    """Raises from m_offer, and from m_is_armed when fail_on_armed is set."""

    def __init__(self, fail_on_armed: bool = False) -> None:
        """Choose where to fail."""
        try:
            self.__m_fail_on_armed: bool = fail_on_armed
            self.m_offer_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_is_armed(self) -> bool:
        """Report armed, or raise."""
        try:
            if self.__m_fail_on_armed:
                raise RuntimeError("m_is_armed fails on purpose")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Count the call and raise."""
        try:
            _ = (tap_id, block)
            self.m_offer_calls += 1
            raise RuntimeError("m_offer fails on purpose")
        except Exception:
            raise
        finally:
            pass
