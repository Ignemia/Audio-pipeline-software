"""Click-free high-pass order (slope) changes: warm-to-cold equal-gain crossfade + latch."""

import numpy as np

from src.dsp_core import DspEventCode, DspLog
from src.dsp_math.parametric_crossfader import ParametricCrossfader
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.smoothed_high_pass_cascade import SmoothedHighPassCascade


class HighPassSlopeCrossfader:
    """Two SmoothedHighPassCascades; an order change fades from the warm one to a cold one.

    Identity-row padding is not a transition fix (audit 2026-12-07); the crossfade is.
    A further order change during a fade is latched and applied when the fade ends, or at
    once when a reset or sample-rate change cancels that fade (KD-020).
    """

    NO_PENDING: int = 0
    LOG_SLOT: int = DspLog.s_RegisterComponent("high_pass_slope")  # real-time failure events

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

    def __m_apply_pending_order(self) -> bool:
        """Give a latched order to the active cascade, so cancelling a fade never loses it."""
        try:
            if self.__m_pending == self.NO_PENDING:
                return True
            pending = self.__m_pending
            self.__m_pending = self.NO_PENDING
            return self.__m_engines[self.__m_active].m_set_order(pending)
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Re-target the sample rate; cancels any transition but applies a latched order."""
        try:
            ok = self.__m_apply_pending_order()
            for engine in self.__m_engines:
                ok = engine.m_configure(sample_rate, self.__m_smooth_ms) and ok
            return self.__m_fader.m_configure(sample_rate, self.__m_fade_ms) and ok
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

    def m_set_targets(self, cutoff_hz: float, q_eff: float) -> bool:
        """Ramp both cascades to a new cutoff and Q."""
        try:
            self.__m_cutoff_hz = float(cutoff_hz)
            self.__m_q_eff = float(q_eff)
            return all(
                cascade.m_set_targets(cutoff_hz, q_eff) for cascade in self.__m_engines
            )
        except Exception:
            return False
        finally:
            pass

    def m_snap_targets(self, cutoff_hz: float, q_eff: float) -> bool:
        """Give both cascades a new cutoff and Q at once."""
        try:
            self.__m_cutoff_hz = float(cutoff_hz)
            self.__m_q_eff = float(q_eff)
            return all(
                cascade.m_snap_targets(cutoff_hz, q_eff) for cascade in self.__m_engines
            )
        except Exception:
            return False
        finally:
            pass

    def m_set_order_now(self, order: int) -> bool:
        """Change order at once and clear the filter; for a cascade that has played nothing."""
        try:
            active = self.__m_engines[self.__m_active]
            cancelled = self.__m_fader.m_reset()
            self.__m_pending = self.NO_PENDING
            return active.m_set_order(order) and active.m_reset() and cancelled
        except Exception:
            return False
        finally:
            pass

    def m_fade_to_order(self, order: int) -> bool:
        """Change order by crossfade; the order is latched while a fade is running."""
        try:
            active = self.__m_engines[self.__m_active]
            if self.__m_fader.m_is_active():
                self.__m_pending = order
                return True
            self.__m_pending = self.NO_PENDING  # this request replaces a latched one
            if order == active.m_get_order():
                return True
            standby = self.__m_engines[1 - self.__m_active]
            if not (
                standby.m_set_order(order)
                and standby.m_reset()
                and standby.m_copy_smoothed_state_from(active)
                and standby.m_set_targets(self.__m_cutoff_hz, self.__m_q_eff)
            ):
                return False  # the old slope keeps playing
            self.__m_active = 1 - self.__m_active
            return self.__m_fader.m_start()
        except Exception:
            return False
        finally:
            pass

    def __m_start_pending(self) -> bool:
        """Fade to the latched order; it stays latched until that fade has started."""
        try:
            wanted = self.__m_pending
            if self.m_fade_to_order(wanted):
                return True
            self.__m_pending = wanted
            return False
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count], blending the outgoing cascade while fading.

        src and dst may be the same array.
        """
        try:
            if count <= 0:
                return 0
            if self.__m_pending != self.NO_PENDING and not self.__m_fader.m_is_active():
                self.__m_start_pending()  # a fade that could not start: try again
            active = self.__m_engines[self.__m_active]
            if not self.__m_fader.m_is_active():
                active.m_process_into(src, dst, count)
                return count
            self.__m_old_buf = ScratchBuffer.s_Ensure(self.__m_old_buf, count)
            old = self.__m_old_buf[:count]
            # The outgoing filter reads first: the incoming one may overwrite src.
            self.__m_engines[1 - self.__m_active].m_process_into(src, old, count)
            active.m_process_into(src, dst, count)
            remaining = self.__m_fader.m_blend_into(old, dst, dst, count)
            if remaining == 0 and self.__m_pending != self.NO_PENDING:
                wanted = self.__m_pending
                if not self.__m_start_pending():  # reported once, not for every new try
                    DspLog.s_RtEvent(DspEventCode.SLOPE_CHANGE_FAILED, self.LOG_SLOT, float(wanted))
            return count
        except Exception as exc:
            raise RuntimeError("HighPassSlopeCrossfader.m_process_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Cancel any fade, apply a latched order, zero both cascades and snap their smoothers."""
        try:
            cancelled = self.__m_fader.m_reset()
            ok = self.__m_apply_pending_order()
            return all(cascade.m_reset() for cascade in self.__m_engines) and ok and cancelled
        except Exception:
            return False
        finally:
            pass
