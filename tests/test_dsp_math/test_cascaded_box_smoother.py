"""Unit tests for CascadedBoxSmoother fixed-point int64 C2 smoother."""

import numpy as np

from src.dsp_math import CascadedBoxSmoother


class TestCascadedBoxSmoother:
    """Impulse unity gain, monotonic step response, drift-free long run, and edge guards."""

    def test_impulse_response_sums_to_unity_and_has_expected_support(self) -> None:
        """Verify cascaded box impulse sums to 1.0 within compact support [0, span]."""
        try:
            span = 72
            smoother = CascadedBoxSmoother(span_samples=span, stages=3, initial_value=0.0)
            assert smoother.m_get_span_samples() == span
            assert smoother.m_get_kernel_length() == span + 1
            impulse = np.zeros(128, dtype=np.float64)
            impulse[0] = 1.0
            ir = np.zeros_like(impulse)
            assert smoother.m_process_block_into(impulse, ir, 128) == 128
            assert abs(float(np.sum(ir)) - 1.0) < 1e-7
            assert np.all(ir >= 0.0)
            assert np.all(ir[span + 1 :] == 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_step_response_monotonic_c2_reaches_unity(self) -> None:
        """Verify C2 step response increases monotonically to unity."""
        try:
            span = 73
            smoother = CascadedBoxSmoother(span_samples=span, stages=3, initial_value=0.0)
            step = np.ones(200, dtype=np.float64)
            out = np.zeros_like(step)
            smoother.m_process_block_into(step, out, 200)
            diffs = np.diff(out)
            assert np.all(diffs >= -1e-9)
            assert abs(float(out[span]) - 1.0) < 1e-8
            assert abs(float(out[-1]) - 1.0) < 1e-8
        except Exception:
            raise
        finally:
            pass

    def test_million_sample_run_has_zero_cumulative_drift(self) -> None:
        """Verify integer accumulator has zero floating-point drift after 1M samples."""
        try:
            rng = np.random.default_rng(123)
            smoother = CascadedBoxSmoother(span_samples=72, stages=3, initial_value=0.0)
            tail = np.zeros(256, dtype=np.float64)
            block = np.zeros(2048, dtype=np.float64)
            out = np.zeros(2048, dtype=np.float64)
            for _ in range(500):
                block[:] = rng.uniform(-30.0, 0.0, size=2048)
                smoother.m_process_block_into(block, out, 2048)
            zeros = np.zeros(256, dtype=np.float64)
            smoother.m_process_block_into(zeros, tail, 256)
            assert float(np.max(np.abs(tail[128:]))) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_negative_db_conservative_rounding_and_zero_span_bypass(self) -> None:
        """Verify zero-span passthrough and conservative floor rounding on negative dB."""
        try:
            smoother = CascadedBoxSmoother(span_samples=0, stages=3, initial_value=0.0)
            src = np.array([-6.0, -3.5, 0.0, -1.0], dtype=np.float64)
            dst = np.zeros_like(src)
            assert smoother.m_process_block_into(src, dst, 4) == 4
            np.testing.assert_array_equal(dst, src)

            neg_smoother = CascadedBoxSmoother(span_samples=24, stages=3, initial_value=0.0)
            neg = np.full(128, -10.0, dtype=np.float64)
            neg_out = np.zeros(128, dtype=np.float64)
            neg_smoother.m_process_block_into(neg, neg_out, 128)
            assert np.all(neg_out <= 0.0)
            assert float(neg_out[-1]) <= -10.0 + 1e-9
            assert float(neg_out[-1]) >= -10.0 - 1e-7
        except Exception:
            raise
        finally:
            pass

    def test_non_finite_and_extreme_values_clamped_without_int64_overflow(self) -> None:
        """Verify NaN/Inf and extreme values clamp cleanly without accumulator overflow."""
        try:
            smoother = CascadedBoxSmoother(span_samples=24, stages=3, initial_value=0.0)
            assert smoother.m_reset(float("nan")) is True
            dirty = np.array(
                [np.nan, np.inf, -np.inf, -500.0, 500.0] + [0.0] * 123, dtype=np.float64
            )
            out = np.zeros_like(dirty)
            assert smoother.m_process_block_into(dirty, out, dirty.shape[0]) == dirty.shape[0]
            assert np.isfinite(out).all()
            assert np.all(out >= smoother.MIN_INPUT_VAL - 1e-6)
            assert np.all(out <= smoother.MAX_INPUT_VAL + 1e-6)
        except Exception:
            raise
        finally:
            pass
