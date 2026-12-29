"""Hides a jump in a signal by measuring the step and letting it decay."""

import numpy as np

from src.dsp_math.scratch_buffer import ScratchBuffer


class StepDeclicker:
    """Joins the next block to the sample played before it with an offset that decays.

    For a signal that is switched without a mix: ask for the join, then pass every block through
    m_apply, which also remembers the last sample for the next join.
    """

    def __init__(self) -> None:
        """Start silent, with a fade of one sample."""
        try:
            self.__m_fade: int = 1
            self.__m_last: float = 0.0
            self.__m_offset: float = 0.0
            self.__m_offset_left: int = 0
            self.__m_pending: bool = False
            self.__m_steps: np.ndarray = np.zeros(0, np.float32)
            self.__m_ramp: np.ndarray = np.zeros(0, np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize StepDeclicker") from exc
        finally:
            pass

    def m_configure(self, fade_samples: int) -> bool:
        """Set over how many samples a step decays; forgets the signal played before."""
        try:
            self.__m_fade = max(1, fade_samples)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_ensure(self, sample_count: int) -> bool:
        """Grow the scratch arrays only when a block is larger than ever before."""
        try:
            if self.__m_steps.shape[0] < sample_count:
                self.__m_steps = np.arange(1, sample_count + 1, dtype=np.float32)
            self.__m_ramp = ScratchBuffer.s_Ensure(self.__m_ramp, sample_count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_hold(self, last_sample: float) -> bool:
        """Something else played last_sample; join it at the next block."""
        try:
            self.__m_last = last_sample
            self.__m_offset_left = 0
            self.__m_pending = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_request(self) -> bool:
        """The signal is about to jump; hide the step at the next block."""
        try:
            self.__m_pending = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Start silent, with nothing to join."""
        try:
            self.__m_last = 0.0
            self.__m_offset_left = 0
            self.__m_pending = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_apply(self, out: np.ndarray, start: int, sample_count: int) -> bool:
        """Join out[start] to the sample played before it and let the difference decay.

        Works in place on out[start:sample_count]; m_ensure must have covered that length.
        """
        try:
            if self.__m_pending:
                self.__m_offset = self.__m_last - float(out[start])
                self.__m_offset_left = self.__m_fade
                self.__m_pending = False
            count = min(sample_count - start, self.__m_offset_left)
            if count > 0:
                ramp = self.__m_ramp[:count]
                np.subtract(self.__m_offset_left + 1.0, self.__m_steps[:count], out=ramp)
                np.multiply(ramp, self.__m_offset / self.__m_fade, out=ramp)
                np.add(out[start : start + count], ramp, out=out[start : start + count])
                self.__m_offset_left -= count
            self.__m_last = float(out[sample_count - 1])
            return True
        except Exception as exc:
            raise RuntimeError("StepDeclicker.m_apply failed") from exc
        finally:
            pass
