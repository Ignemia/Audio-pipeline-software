"""Lookahead delay of one speech gate that knows whether it already holds the current block."""

import numpy as np

from src.dsp_math import CircularDelayLine


class SpeechDelayLine(CircularDelayLine):
    """A block that fails after it was stored is only read again, never stored twice."""

    def __init__(self, max_delay_samples: int) -> None:
        """Start empty, outside a block."""
        try:
            super().__init__(max_delay_samples)
            self.__m_is_stored: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechDelayLine") from exc
        finally:
            pass

    def m_begin_block(self) -> bool:
        """Audio thread: the next block arrives; it is not stored yet."""
        try:
            self.__m_is_stored = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_write_and_read(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> int:
        """Store src and fill dst with the delayed sound, as the base class does."""
        try:
            count = super().m_write_and_read(src, dst, delay_samples)
            self.__m_is_stored = True
            return count
        except Exception as exc:
            raise RuntimeError("SpeechDelayLine.m_write_and_read failed") from exc
        finally:
            pass

    def m_recover_block(
        self, src: np.ndarray, dst: np.ndarray, delay_samples: int, is_muted: bool
    ) -> int:
        """Fill dst with the delayed sound, or with silence when is_muted.

        src is stored first, unless this block did that already.
        """
        try:
            if self.__m_is_stored:
                count = self.m_read_latest(dst, delay_samples)
            else:
                count = self.m_write_and_read(src, dst, delay_samples)
            if is_muted:
                dst.fill(0.0)
            return count
        except Exception as exc:
            raise RuntimeError("SpeechDelayLine.m_recover_block failed") from exc
        finally:
            pass
