"""Bypass blend that also covers the blocks in which its node fails (KD-077)."""

import math
from collections.abc import Callable

import numpy as np

from src.dsp_core import DspLog
from src.dsp_math.bypass_crossfader import BypassCrossfader
from src.dsp_math.circular_delay_line import CircularDelayLine
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.sample_sanitizer import SampleSanitizer
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.step_declicker import StepDeclicker


class FaultCoverCrossfader(BypassCrossfader):
    """Replaces a failed block by the node's input, as late as the node's output is.

    The step to it decays over JOIN_MS, because the failed block has nothing to blend with. Then
    the node starts again like after a bypass: it fills its delay lines while the delayed input
    plays, and is blended in. Without a failure the output is that of BypassCrossfader.
    """

    JOIN_MS: float = 10.0
    LOG_SLOT: int = DspLog.s_RegisterComponent("fault_cover")  # real-time failure events
    # The longest delay of a node: twice the largest block, and the look-ahead of a model.
    LONGEST_DELAY_BLOCKS: int = 2
    LONGEST_LOOKAHEAD_MS: float = 120.0

    def __init__(
        self, sample_rate: int, largest_block: int = BypassCrossfader.INITIAL_BLOCK_SAMPLES
    ) -> None:
        """Pre-allocate the input history and the output block for blocks up to largest_block."""
        try:
            self.__m_largest_block: int = largest_block
            self.__m_line: CircularDelayLine = CircularDelayLine(1)
            self.__m_declicker: StepDeclicker = StepDeclicker()
            self.__m_dry: np.ndarray = np.zeros(largest_block, dtype=np.float32)
            self.__m_joined: np.ndarray = np.zeros(largest_block, dtype=np.float32)
            self.__m_fallback: Callable[[np.ndarray], np.ndarray] | None = None
            self.__m_delay: int = 0
            self.__m_last: float = 0.0
            self.__m_join_samples: int = 1
            self.__m_join_left: int = 0
            self.__m_join_level: float = 0.0
            self.__m_is_covering: bool = False
            self.__m_has_just_failed: bool = False
            super().__init__(sample_rate)
            if not self.__m_prepare(sample_rate):
                raise ValueError(f"Invalid sample rate {sample_rate}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize FaultCoverCrossfader") from exc
        finally:
            pass

    def __m_prepare(self, sample_rate: int) -> bool:
        """Size the history and the fade of the step for sample_rate."""
        try:
            lookahead = DspUnitConverter.s_MsToSamples(self.LONGEST_LOOKAHEAD_MS, sample_rate)
            longest = self.LONGEST_DELAY_BLOCKS * self.__m_largest_block + lookahead
            self.__m_join_samples = max(
                1, DspUnitConverter.s_MsToSamples(self.JOIN_MS, sample_rate)
            )
            return (
                self.__m_line.m_configure(longest, self.__m_largest_block)
                and self.__m_declicker.m_configure(self.__m_join_samples)
                and self.__m_declicker.m_ensure(self.__m_largest_block)
            )
        except Exception:
            return False
        finally:
            pass

    def __m_delay_dry(self, dry: np.ndarray) -> np.ndarray:
        """Store the input; return it without NaN or Inf, delayed while a failure is covered."""
        try:
            count: int = dry.shape[0]
            self.__m_dry = ScratchBuffer.s_Ensure(self.__m_dry, count)
            block = self.__m_dry[:count]
            SampleSanitizer.s_SanitizeInto(dry, block)
            self.__m_line.m_write_and_read(block, block, self.__m_delay)
            return block
        except Exception as exc:
            raise RuntimeError("FaultCoverCrossfader input delay failed") from exc
        finally:
            pass

    def __m_remember(self, block: np.ndarray) -> np.ndarray:
        """Keep the last sample that was played, for the step to the next block; return block."""
        try:
            last = float(block[-1]) if block.shape[0] > 0 else self.__m_last
            self.__m_last = last if math.isfinite(last) else 0.0
            return block
        except Exception as exc:
            raise RuntimeError("FaultCoverCrossfader memory failed") from exc
        finally:
            pass

    def __m_start_join(self) -> bool:
        """The next block does not continue the last one: let the step between them decay."""
        try:
            self.__m_join_level = abs(self.__m_last)
            self.__m_join_left = self.__m_join_samples
            return self.__m_declicker.m_hold(self.__m_last)
        except Exception as exc:
            raise RuntimeError("FaultCoverCrossfader join did not start") from exc
        finally:
            pass

    def __m_join(self, block: np.ndarray) -> np.ndarray:
        """Return a copy that continues the last block, never louder than the two it joins."""
        try:
            count: int = block.shape[0]
            if count == 0:
                return block
            self.__m_joined = ScratchBuffer.s_Ensure(self.__m_joined, count)
            joined = self.__m_joined[:count]
            np.copyto(joined, block)
            if self.__m_join_left > 0:
                level = max(self.__m_join_level, -float(joined.min()), float(joined.max()))
                self.__m_declicker.m_ensure(count)
                self.__m_declicker.m_apply(joined, 0, count)
                np.clip(joined, -level, level, out=joined)
                self.__m_join_left -= count
            return self.__m_remember(joined)
        except Exception as exc:
            raise RuntimeError("FaultCoverCrossfader join failed") from exc
        finally:
            pass

    def m_pass(self, dry: np.ndarray) -> np.ndarray:
        """Return the input of a switched-off node; joined when it ends a covered failure."""
        try:
            if self.__m_is_covering:
                self.__m_is_covering = False
                self.__m_has_just_failed = False
                self.__m_delay = 0
                self.__m_start_join()
            block = self.__m_delay_dry(dry)
            return self.__m_join(block) if self.__m_join_left > 0 else self.__m_remember(dry)
        except Exception as exc:
            DspLog.s_RtException(self.LOG_SLOT, exc)
            return dry
        finally:
            pass

    def m_finish_block(self, dry: np.ndarray, wet: np.ndarray) -> np.ndarray:
        """Return what BypassCrossfader does; after a failure, blend with the delayed input."""
        try:
            delayed = self.__m_delay_dry(dry)
            self.__m_has_just_failed = False
            if not self.__m_is_covering or self.__m_fallback is None:
                self.__m_join_left = 0
                return self.__m_remember(super().m_finish_block(dry, wet))
            out = super().m_finish_block(self.__m_fallback(delayed), wet)
            if out is not wet:
                return self.__m_join(out)
            self.__m_is_covering = False
            self.__m_delay = 0
            return self.__m_remember(wet)
        except Exception as exc:
            raise RuntimeError("FaultCoverCrossfader.m_finish_block failed") from exc
        finally:
            pass

    def m_cover_fault(
        self,
        dry: np.ndarray,
        delay_samples: int,
        fallback: Callable[[np.ndarray], np.ndarray],
    ) -> np.ndarray:
        """Return fallback of the delayed input, joined to the block before the failure."""
        try:
            if not self.__m_is_covering:
                self.__m_is_covering = True
                self.__m_delay = delay_samples
                self.__m_fallback = fallback
            if not self.__m_has_just_failed:
                self.__m_has_just_failed = True
                self.__m_start_join()
            super().m_force_resume()
            return self.__m_join(fallback(self.__m_delay_dry(dry)))
        except Exception as exc:
            DspLog.s_RtException(self.LOG_SLOT, exc)
            return fallback(dry)
        finally:
            pass

    def __m_forget(self) -> bool:
        """Drop the stored input and end the cover."""
        try:
            self.__m_delay = 0
            self.__m_last = 0.0
            self.__m_join_left = 0
            self.__m_is_covering = False
            self.__m_has_just_failed = False
            return self.__m_line.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_force_resume(self) -> bool:
        """After a gap in the chain the stored input is old: forget it and resume."""
        try:
            return self.__m_forget() and super().m_force_resume()
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Adapt to sample_rate; cancels a running transition."""
        try:
            return self.__m_prepare(sample_rate) and super().m_configure(sample_rate)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all history; the next block adopts the switch position without a blend."""
        try:
            return self.__m_forget() and super().m_reset()
        except Exception:
            return False
        finally:
            pass
