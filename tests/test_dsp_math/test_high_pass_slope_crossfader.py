"""Direct unit tests for HighPassSlopeCrossfader (M10 review: only covered via the node before)."""

import numpy as np
import pytest

from src.dsp_core import DspEventCode, DspLog
from src.dsp_math import HighPassSlopeCrossfader, SmoothedHighPassCascade
from tests.support.hpf_response_probe import HpfResponseProbe
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.m10_review_constants import M10ReviewConstants as R


class TestHighPassSlopeCrossfader:
    """T-HSX-01..06."""

    @staticmethod
    def c_Make(order: int) -> HighPassSlopeCrossfader:
        """Build an 85 Hz Butterworth crossfader at order."""
        try:
            return HighPassSlopeCrossfader(
                K.FS,
                K.SLOPE_XFADE_MS,
                K.SMOOTH_TAU_MS,
                K.SUB_BLOCK,
                K.BLOCK,
                K.DEFAULT_CUTOFF_HZ,
                order,
                K.BUTTERWORTH_Q,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(fader: HighPassSlopeCrossfader, x: np.ndarray) -> np.ndarray:
        """Process x in SMALL_BLOCK chunks."""
        try:
            y = np.zeros_like(x)
            for s in range(0, x.shape[0], R.SMALL_BLOCK):
                part = x[s : s + R.SMALL_BLOCK]
                assert fader.m_process_into(part, y[s : s + R.SMALL_BLOCK], part.shape[0]) > 0
            return y
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_01_unprimed_change_is_immediate(self) -> None:
        """T-HSX-01: before audio flows the order changes with no fade, from a cold state."""
        try:
            fader = self.c_Make(3)
            assert fader.m_set_order_now(4)
            assert not fader.m_is_transitioning()
            x = HpfResponseProbe.s_Tone(60.0, R.TONE_AMP, K.BLOCK * 2, K.FS)
            ref = HpfResponseProbe.s_Reference(x, K.DEFAULT_CUTOFF_HZ, 4, K.BUTTERWORTH_Q, K.FS)
            assert np.allclose(self.c_Run(fader, x), ref, atol=R.EXACT_ATOL)
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_02_fade_is_linear_blend_of_old_and_cold_new(self) -> None:
        """T-HSX-02: the fade is (1-w) * warm old + w * cold new and lasts 960 samples."""
        try:
            fade = K.SLOPE_XFADE_SAMPLES_48K
            fc = K.DEFAULT_CUTOFF_HZ
            warm = R.SMALL_BLOCK * 40
            x = HpfResponseProbe.s_Tone(60.0, R.TONE_AMP, warm + fade * 2, K.FS)
            fader = self.c_Make(2)
            self.c_Run(fader, x[:warm])
            assert fader.m_fade_to_order(4) and fader.m_is_transitioning()
            got = self.c_Run(fader, x[warm:])
            assert not fader.m_is_transitioning()
            old = HpfResponseProbe.s_Reference(x, fc, 2, K.BUTTERWORTH_Q, K.FS)[warm:]
            new = HpfResponseProbe.s_Reference(x[warm:], fc, 4, K.BUTTERWORTH_Q, K.FS)
            w = np.minimum(np.arange(1, new.shape[0] + 1) / fade, 1.0)
            assert np.allclose(got, (1.0 - w) * old + w * new, atol=R.EXACT_ATOL)
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_03_latest_latched_order_wins(self) -> None:
        """T-HSX-03: orders requested during a fade collapse to the last one, applied after it."""
        try:
            fader = self.c_Make(3)
            x = np.zeros(K.SLOPE_XFADE_SAMPLES_48K * 3, dtype=np.float32)
            self.c_Run(fader, x[: R.SMALL_BLOCK])
            for order in (4, 2, 1):
                assert fader.m_fade_to_order(order)
            assert fader.m_get_active_engine().m_get_order() == 4
            self.c_Run(fader, x)
            assert not fader.m_is_transitioning()
            assert fader.m_get_active_engine().m_get_order() == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_latched_order_that_cannot_start_is_reported_and_kept(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The wanted slope is not lost: it fades in as soon as it can."""
        try:
            ring = DspLog.s_GetEventRing()
            fader = self.c_Make(3)
            x = np.zeros(K.SLOPE_XFADE_SAMPLES_48K * 2, dtype=np.float32)
            self.c_Run(fader, x[: R.SMALL_BLOCK])
            assert fader.m_fade_to_order(4) and fader.m_fade_to_order(1)
            ring.m_drain(ring.DEFAULT_CAPACITY)
            with monkeypatch.context() as patch:
                patch.setattr(SmoothedHighPassCascade, "m_set_order", lambda *_args: False)
                self.c_Run(fader, x)
            codes = [event[0] for event in ring.m_drain(ring.DEFAULT_CAPACITY)]
            assert codes.count(DspEventCode.SLOPE_CHANGE_FAILED) == 1
            assert fader.m_get_active_engine().m_get_order() == 4
            self.c_Run(fader, x)
            assert fader.m_get_active_engine().m_get_order() == 1
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_04_returning_to_the_incoming_order_cancels_the_latch(self) -> None:
        """T-HSX-04: 3 -> 4 -> 1 -> 4 during one fade ends at 4 without a second fade."""
        try:
            fader = self.c_Make(3)
            x = np.zeros(K.SLOPE_XFADE_SAMPLES_48K, dtype=np.float32)
            self.c_Run(fader, x[: R.SMALL_BLOCK])
            for order in (4, 1, 4):
                assert fader.m_fade_to_order(order)
            self.c_Run(fader, x)
            assert not fader.m_is_transitioning()
            assert fader.m_get_active_engine().m_get_order() == 4
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_05_invalid_order_is_refused(self) -> None:
        """T-HSX-05: an order outside 1..4 returns False and starts no fade."""
        try:
            fader = self.c_Make(3)
            for change_order in (fader.m_set_order_now, fader.m_fade_to_order):
                assert change_order(9) is False
                assert not fader.m_is_transitioning()
                assert fader.m_get_active_engine().m_get_order() == 3
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("action", ["reset", "configure"])
    def test_t_hsx_06_latched_order_survives_a_cancelled_fade(self, action: str) -> None:
        """T-HSX-06 (KD-020): m_reset and m_configure apply the waiting order, then start cold."""
        try:
            fader = self.c_Make(3)
            assert fader.m_fade_to_order(4)
            assert fader.m_fade_to_order(1)
            assert fader.m_reset() if action == "reset" else fader.m_configure(K.FS)
            assert not fader.m_is_transitioning()
            assert fader.m_get_active_engine().m_get_order() == 1
            x = HpfResponseProbe.s_Tone(60.0, R.TONE_AMP, K.BLOCK * 2, K.FS)
            ref = HpfResponseProbe.s_Reference(x, K.DEFAULT_CUTOFF_HZ, 1, K.BUTTERWORTH_Q, K.FS)
            assert np.allclose(self.c_Run(fader, x), ref, atol=R.EXACT_ATOL)
        except Exception:
            raise
        finally:
            pass

    def test_t_hsx_07_in_place_fade_matches_two_buffers(self) -> None:
        """T-HSX-07: filtering one array in place gives the same output while a fade runs."""
        try:
            x = HpfResponseProbe.s_Tone(60.0, R.TONE_AMP, K.BLOCK * 4, K.FS).astype(np.float32)
            outputs: list[np.ndarray] = []
            for in_place in (False, True):
                fader = self.c_Make(1)
                warm = x[: K.BLOCK].copy()
                assert fader.m_process_into(warm, np.zeros_like(warm), K.BLOCK) == K.BLOCK
                assert fader.m_fade_to_order(4)
                src = x[K.BLOCK : K.BLOCK * 2].copy()
                dst = src if in_place else np.zeros_like(src)
                assert fader.m_is_transitioning()
                assert fader.m_process_into(src, dst, K.BLOCK) == K.BLOCK
                outputs.append(dst)
            np.testing.assert_array_equal(outputs[1], outputs[0])
        except Exception:
            raise
        finally:
            pass
