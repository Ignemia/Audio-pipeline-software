"""Click-free high-pass order (slope) changes: warm-to-cold equal-gain crossfade + latch."""

import numpy as np

from src.dsp_math.parametric_crossfader import ParametricCrossfader
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.smoothed_high_pass_cascade import SmoothedHighPassCascade


class HighPassSlopeCrossfader:
    """Two SmoothedHighPassCascades; an order change fades from the warm one to a cold one.

    Identity-row padding is not a transition fix (audit 2026-12-07); the crossfade is.
    A further order change during a fade is latched and applied when the fade ends.
    """

    NO_PENDING: int = 0

    def __init__(
        self,
        sample_rate: int,
        fade_ms: float,
        smooth_ms: float,
        sub_block: int,
        max_block: int,
        cutoff_hz: float,
        order: int,
        q_eff: float,
    ) -> None:
        """Build both cascades at the initial design and a fade of fade_ms."""
        try:
            self.__m_smooth_ms: float = float(smooth_ms)
            self.__m_fade_ms: float = float(fade_ms)
            self.__m_cutoff_hz: float = float(cutoff_hz)
            self.__m_q_eff: float = float(q_eff)
            self.__m_pending: int = self.NO_PENDING
            self.__m_engines: list[SmoothedHighPassCascade] = [
                SmoothedHighPassCascade(sample_rate, smooth_ms, sub_block, cutoff_hz, order, q_eff),
                SmoothedHighPassCascade(sample_rate, smooth_ms, sub_block, cutoff_hz, order, q_eff),
            ]
            self.__m_active: int = 0
            self.__m_fader: ParametricCrossfader = ParametricCrossfader(
                sample_rate, fade_ms, max_block
            )
            self.__m_old_buf: np.ndarray = np.zeros(max(1, max_block), dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize HighPassSlopeCrossfader") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Re-target the sample rate for both cascades and the fade; cancels any transition."""
        try:
            ok = all(e.m_configure(sample_rate, self.__m_smooth_ms) for e in self.__m_engines)
            ok = self.__m_fader.m_configure(sample_rate, self.__m_fade_ms) and ok
            self.__m_pending = self.NO_PENDING
            return ok
        except Exception:
            return False
        finally:
            pass

    def m_get_active_engine(self) -> SmoothedHighPassCascade:
        """Return the cascade currently feeding the output."""
        try:
            return self.__m_engines[self.__m_active]
        except Exception as exc:
            raise RuntimeError("No active high-pass cascade") from exc
        finally:
            pass

    def m_is_transitioning(self) -> bool:
        """Return True while an order crossfade is running."""
        try:
            return self.__m_fader.m_is_active()
        except Exception:
            return False
        finally:
            pass

    def m_set_targets(self, cutoff_hz: float, q_eff: float, immediate: bool) -> bool:
        """Forward cutoff / Q targets to both cascades."""
        try:
            self.__m_cutoff_hz = float(cutoff_hz)
            self.__m_q_eff = float(q_eff)
            return all(e.m_set_targets(cutoff_hz, q_eff, immediate) for e in self.__m_engines)
        except Exception:
            return False
        finally:
            pass

    def m_request_order(self, order: int, primed: bool) -> bool:
        """Change order: immediately when not primed, else by crossfade (latched if busy)."""
        try:
            active = self.__m_engines[self.__m_active]
            if not primed:
                self.__m_fader.m_reset()
                self.__m_pending = self.NO_PENDING
                return active.m_set_order(order) and active.m_reset()
            if self.__m_fader.m_is_active():
                self.__m_pending = order
                return True
            if order == active.m_get_order():
                return True
            standby = self.__m_engines[1 - self.__m_active]
            if not standby.m_set_order(order):
                return False
            standby.m_reset()
            standby.m_copy_smoothed_state_from(active)
            standby.m_set_targets(self.__m_cutoff_hz, self.__m_q_eff, False)
            self.__m_active = 1 - self.__m_active
            return self.__m_fader.m_start()
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count], blending the outgoing cascade while fading."""
        try:
            if count <= 0:
                return 0
            self.__m_engines[self.__m_active].m_process_into(src, dst, count)
            if not self.__m_fader.m_is_active():
                return count
            self.__m_old_buf = ScratchBuffer.s_Ensure(self.__m_old_buf, count)
            old = self.__m_old_buf[:count]
            self.__m_engines[1 - self.__m_active].m_process_into(src, old, count)
            remaining = self.__m_fader.m_blend_into(old, dst, dst, count)
            if remaining == 0 and self.__m_pending != self.NO_PENDING:
                pending = self.__m_pending
                self.__m_pending = self.NO_PENDING
                self.m_request_order(pending, True)
            return count
        except Exception as exc:
            raise RuntimeError("HighPassSlopeCrossfader.m_process_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Cancel any fade and latch, zero both cascades and snap their smoothers."""
        try:
            self.__m_fader.m_reset()
            self.__m_pending = self.NO_PENDING
            return all(e.m_reset() for e in self.__m_engines)
        except Exception:
            return False
        finally:
            pass
