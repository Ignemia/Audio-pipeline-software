"""Click-free node bypass: equal-gain blend between dry and processed sound."""

import numpy as np

from src.dsp_core import BypassAction, DspBaseConstants, IBypassTransition
from src.dsp_math.parametric_crossfader import ParametricCrossfader
from src.dsp_math.scratch_buffer import ScratchBuffer


class BypassCrossfader(IBypassTransition):
    """Blends a node in and out over FADE_MS instead of switching between two blocks.

    A hard switch clicks when dry and processed sound differ, and replays the sound that was
    frozen in the node's memory (KD-021). Here the node keeps running while it blends out, is
    then skipped at no cost, and after RESUME blends in once its delay lines hold fresh audio.
    A switch during a blend waits for the end of that blend, as in HighPassSlopeCrossfader.
    """

    FADE_MS: float = 20.0
    INITIAL_BLOCK_SAMPLES: int = DspBaseConstants.MAX_BLOCK_SAMPLES

    def __init__(self, sample_rate: int) -> None:
        """Pre-allocate the fade and the output block for sample_rate."""
        try:
            self.__m_fader: ParametricCrossfader = ParametricCrossfader(
                sample_rate, self.FADE_MS, self.INITIAL_BLOCK_SAMPLES
            )
            self.__m_out: np.ndarray = np.zeros(self.INITIAL_BLOCK_SAMPLES, dtype=np.float32)
            self.__m_has_state: bool = False
            self.__m_wet: bool = False
            self.__m_frozen: bool = False
            self.__m_warmup_left: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize BypassCrossfader") from exc
        finally:
            pass

    def m_begin_block(self, enabled: bool) -> BypassAction:
        """Follow the switch: pass through, process (also while blending), or resume."""
        try:
            if not self.__m_has_state:
                self.__m_has_state = True
                self.__m_wet = enabled
                self.__m_frozen = not enabled
            if self.__m_warmup_left > 0 and not enabled:
                self.__m_warmup_left = 0
                self.__m_wet = False
                self.__m_frozen = True
            if self.__m_warmup_left > 0 or self.__m_fader.m_is_active():
                return BypassAction.PROCESS
            if enabled and self.__m_frozen:
                self.__m_wet = True
                self.__m_frozen = False
                return BypassAction.RESUME
            if enabled != self.__m_wet:
                self.__m_wet = enabled
                if not self.__m_fader.m_start():
                    raise RuntimeError("the fade did not start")
                return BypassAction.PROCESS
            self.__m_frozen = not enabled
            return BypassAction.PROCESS if enabled else BypassAction.PASSTHROUGH
        except Exception as exc:
            raise RuntimeError("BypassCrossfader.m_begin_block failed") from exc
        finally:
            pass

    def m_start_warmup(self, samples: int) -> bool:
        """Hold the dry signal for at least samples (whole blocks), then start the blend."""
        try:
            self.__m_warmup_left = max(0, samples)
            return True if self.__m_warmup_left > 0 else self.__m_fader.m_start()
        except Exception:
            return False
        finally:
            pass

    def m_finish_block(self, dry: np.ndarray, wet: np.ndarray) -> np.ndarray:
        """Return dry while warming up, the blend while fading, else wet."""
        try:
            count: int = dry.shape[0]
            if self.__m_warmup_left > 0:
                self.__m_warmup_left = max(0, self.__m_warmup_left - count)
                if self.__m_warmup_left == 0 and not self.__m_fader.m_start():
                    raise RuntimeError("the fade did not start")
                return dry
            if not self.__m_fader.m_is_active():
                return wet
            self.__m_out = ScratchBuffer.s_Ensure(self.__m_out, count)
            out: np.ndarray = self.__m_out[:count]
            old, new = (dry, wet) if self.__m_wet else (wet, dry)
            self.__m_fader.m_blend_into(old, new, out, count)
            return out
        except Exception as exc:
            raise RuntimeError("BypassCrossfader.m_finish_block failed") from exc
        finally:
            pass

    def m_is_dry_heard(self) -> bool:
        """Return True while the output still holds dry sound: skipped, warming up or blending."""
        try:
            return self.__m_frozen or self.__m_warmup_left > 0 or self.__m_fader.m_is_active()
        except Exception:
            return True
        finally:
            pass

    def m_force_resume(self) -> bool:
        """After a gap in the chain: resume like after a bypass, if this node ever ran (KD-024)."""
        try:
            if not self.__m_has_state:
                return True  # never ran, so its memory is clean
            self.__m_wet = False
            self.__m_frozen = True
            self.__m_warmup_left = 0
            return self.__m_fader.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Keep the fade FADE_MS long at sample_rate; cancels a running transition."""
        try:
            return self.__m_fader.m_configure(sample_rate, self.FADE_MS) and self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all history; the next block adopts the switch position without a blend."""
        try:
            self.__m_has_state = False
            self.__m_wet = False
            self.__m_frozen = False
            self.__m_warmup_left = 0
            return self.__m_fader.m_reset()
        except Exception:
            return False
        finally:
            pass
