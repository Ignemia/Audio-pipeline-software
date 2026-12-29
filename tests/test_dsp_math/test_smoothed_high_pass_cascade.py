"""Direct unit tests for SmoothedHighPassCascade (M10 review: only covered via the node before)."""

import numpy as np

from src.dsp_math import SmoothedHighPassCascade
from tests.support.hpf_response_probe import HpfResponseProbe
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K
from tests.support.m10_review_constants import M10ReviewConstants as R


class TestSmoothedHighPassCascade:
    """T-SHC-01..06."""

    @staticmethod
    def c_Make(cutoff: float = 85.0, order: int = 3) -> SmoothedHighPassCascade:
        """Build a 48 kHz Butterworth cascade with the node's smoothing settings."""
        try:
            return SmoothedHighPassCascade(
                K.FS, K.SMOOTH_TAU_MS, K.SUB_BLOCK, cutoff, order, K.BUTTERWORTH_Q
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Noise(count: int) -> np.ndarray:
        """Return deterministic float32 noise."""
        try:
            rng = np.random.default_rng(R.NOISE_SEED)
            return (R.NOISE_AMP * rng.standard_normal(count)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_01_static_output_equals_reference(self) -> None:
        """T-SHC-01: with settled parameters every order equals a plain static cascade."""
        try:
            x = self.c_Noise(K.BLOCK * 4)
            for order in K.ORDERS:
                engine = self.c_Make(order=order)
                y = np.zeros_like(x)
                for s in range(0, x.shape[0], K.BLOCK):
                    end = s + K.BLOCK
                    assert engine.m_process_into(x[s:end], y[s:end], K.BLOCK) == K.BLOCK
                ref = HpfResponseProbe.s_Reference(x, 85.0, order, K.BUTTERWORTH_Q, K.FS)
                assert np.allclose(y, ref, atol=R.EXACT_ATOL), order
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_02_ramp_is_monotonic_and_lands_on_target(self) -> None:
        """T-SHC-02: the smoothed cutoff falls monotonically and ends on the target design."""
        try:
            engine = self.c_Make(cutoff=K.MAX_CUTOFF_HZ)
            assert engine.m_set_targets(K.MIN_CUTOFF_HZ, K.MAX_Q)
            assert engine.m_is_ramping()
            src = np.zeros(K.BLOCK, dtype=np.float32)
            dst = np.zeros_like(src)
            last = engine.m_get_smoothed_cutoff_hz()
            for _ in range(R.RAMP_BLOCKS):
                engine.m_process_into(src, dst, K.BLOCK)
                now = engine.m_get_smoothed_cutoff_hz()
                assert now <= last
                last = now
            assert not engine.m_is_ramping()
            assert abs(last - K.MIN_CUTOFF_HZ) < R.EXACT_ATOL
            x = self.c_Noise(K.BLOCK)  # only silence went through before: the filter is at rest
            engine.m_process_into(x, dst, K.BLOCK)
            ref = HpfResponseProbe.s_Reference(x, K.MIN_CUTOFF_HZ, 3, K.MAX_Q, K.FS)
            assert np.allclose(dst, ref, atol=R.EXACT_ATOL)
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_03_invalid_requests_change_nothing(self) -> None:
        """T-SHC-03: orders outside 1..4 and non-positive targets return False."""
        try:
            engine = self.c_Make()
            for order in (0, 5, -1):
                assert engine.m_set_order(order) is False
            assert engine.m_snap_targets(0.0, K.BUTTERWORTH_Q) is False
            assert engine.m_snap_targets(85.0, 0.0) is False
            assert engine.m_get_order() == 3
            assert abs(engine.m_get_smoothed_cutoff_hz() - 85.0) < R.EXACT_ATOL
            buf = np.zeros(K.BLOCK, dtype=np.float32)
            assert engine.m_process_into(buf, buf, 0) == 0
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_04_reset_snaps_and_clears_state(self) -> None:
        """T-SHC-04: after m_reset mid-ramp the next block equals a cold filter at the target."""
        try:
            engine = self.c_Make(cutoff=K.MAX_CUTOFF_HZ)
            x = self.c_Noise(K.BLOCK)
            y = np.zeros_like(x)
            engine.m_set_targets(65.0, K.BUTTERWORTH_Q)
            engine.m_process_into(x, y, K.BLOCK)
            assert engine.m_is_ramping()
            assert engine.m_reset()
            assert not engine.m_is_ramping()
            engine.m_process_into(x, y, K.BLOCK)
            ref = HpfResponseProbe.s_Reference(x, 65.0, 3, K.BUTTERWORTH_Q, K.FS)
            assert np.allclose(y, ref, atol=R.EXACT_ATOL)
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_05_configure_redesigns_for_new_rate(self) -> None:
        """T-SHC-05: m_configure keeps cutoff and order but redesigns at the new sample rate."""
        try:
            x = self.c_Noise(K.BLOCK)
            y = np.zeros_like(x)
            for fs in (R.RATE_LOW, R.RATE_HIGH):
                engine = self.c_Make()
                assert engine.m_configure(fs, K.SMOOTH_TAU_MS)
                engine.m_process_into(x, y, K.BLOCK)
                ref = HpfResponseProbe.s_Reference(x, 85.0, 3, K.BUTTERWORTH_Q, fs)
                assert np.allclose(y, ref, atol=R.EXACT_ATOL), fs
        except Exception:
            raise
        finally:
            pass

    def test_t_shc_06_copy_takes_smoothed_not_target_values(self) -> None:
        """T-SHC-06: copying mid-ramp starts from the current value, not the final target."""
        try:
            source = self.c_Make(cutoff=K.MAX_CUTOFF_HZ)
            buf = np.zeros(K.BLOCK, dtype=np.float32)
            source.m_set_targets(K.MIN_CUTOFF_HZ, K.MAX_Q)
            source.m_process_into(buf, np.zeros_like(buf), K.BLOCK)
            copy = self.c_Make()
            assert copy.m_copy_smoothed_state_from(source)
            current = source.m_get_smoothed_cutoff_hz()
            assert K.MIN_CUTOFF_HZ < current < K.MAX_CUTOFF_HZ
            assert abs(copy.m_get_smoothed_cutoff_hz() - current) < R.EXACT_ATOL
            assert abs(copy.m_get_smoothed_q() - source.m_get_smoothed_q()) < R.EXACT_ATOL
        except Exception:
            raise
        finally:
            pass
