"""Delay line that blends from the old to the new delay when its length changes."""

import numpy as np

from src.dsp_math.circular_delay_line import CircularDelayLine
from src.dsp_math.parametric_crossfader import ParametricCrossfader
from src.dsp_math.scratch_buffer import ScratchBuffer


class FadingDelayLine:
    """Keeps the last sound at every delay, so that a new delay starts with real sound.

    A change during a blend waits for the end of that blend.
    """

    def __init__(
        self, sample_rate: int, max_delay_samples: int, fade_ms: float, max_block: int
    ) -> None:
        """Pre-allocate the storage for max_delay_samples and a blend of fade_ms."""
        try:
            self.__m_line: CircularDelayLine = CircularDelayLine(max_delay_samples)
            self.__m_fade: ParametricCrossfader = ParametricCrossfader(
                sample_rate, fade_ms, max_block
            )
            self.__m_old_sound: np.ndarray = np.zeros(max(1, max_block), dtype=np.float32)
            self.__m_delay: int | None = None  # None: nothing was heard with a delay yet
            self.__m_old_delay: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize FadingDelayLine") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, max_delay_samples: int, fade_ms: float) -> bool:
        """Size storage and blend for sample_rate; the stored sound is dropped."""
        try:
            is_sized = self.__m_line.m_configure(max_delay_samples)
            return self.__m_fade.m_configure(sample_rate, fade_ms) and self.m_reset() and is_sized
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Drop the stored sound; the next block takes over its delay without a blend."""
        try:
            self.__m_delay = None
            return self.__m_line.m_reset() and self.__m_fade.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> bool:
        """Write src, delayed by delay_samples, into dst of the same length."""
        try:
            if self.__m_delay is None:
                self.__m_delay = delay_samples
            elif delay_samples != self.__m_delay and not self.__m_fade.m_is_active():
                self.__m_old_delay, self.__m_delay = self.__m_delay, delay_samples
                if not self.__m_fade.m_start():
                    raise RuntimeError("the fade did not start")
            self.__m_line.m_write_and_read(src, dst, self.__m_delay)
            if self.__m_fade.m_is_active():
                count = int(src.shape[0])
                self.__m_old_sound = ScratchBuffer.s_Ensure(self.__m_old_sound, count)
                old = self.__m_old_sound[:count]
                self.__m_line.m_read_latest(old, self.__m_old_delay)
                self.__m_fade.m_blend_into(old, dst, dst, count)
            return True
        except Exception as exc:
            raise RuntimeError("FadingDelayLine.m_process_into failed") from exc
        finally:
            pass
