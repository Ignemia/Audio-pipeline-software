"""Unit tests for DspUnitConverter linear/dB/power conversion helpers."""

import math

import numpy as np
import pytest

from src.dsp_math import DspConstants, DspUnitConverter


class TestUnitConverterAdditions:
    """New converter helpers used by gate, AEC, telemetry and recorder."""

    def test_linear_to_db_floor_and_epsilon_policy(self) -> None:
        """Verify s_LinearToDb symmetric magnitude, floor clamping, and precision."""
        try:
            assert (
                abs(DspUnitConverter.s_LinearToDb(0.5, -120.0) - 20.0 * math.log10(0.5)) < 1e-12
            )
            assert DspUnitConverter.s_LinearToDb(0.0, -120.0) == -120.0
            assert DspUnitConverter.s_LinearToDb(-0.5, -120.0) == DspUnitConverter.s_LinearToDb(
                0.5, -120.0
            )
        except Exception:
            raise
        finally:
            pass

    def test_power_ratio_to_db(self) -> None:
        """Verify s_PowerRatioToDb converts power ratios accurately with safe zero floor."""
        try:
            assert abs(DspUnitConverter.s_PowerRatioToDb(100.0) - 20.0) < 1e-9
            assert DspUnitConverter.s_PowerRatioToDb(0.5, DspConstants.UNITY) == 0.0
            assert math.isfinite(DspUnitConverter.s_PowerRatioToDb(0.0))
        except Exception:
            raise
        finally:
            pass

    def test_amp_and_power_to_db_into_clip_and_stay_finite(self) -> None:
        """Verify vectorized amp/power to dB conversion clamps bounds cleanly."""
        try:
            work = np.array([0.0, 0.5, 1.0, -2.0], dtype=np.float32)
            out = np.zeros(4, dtype=np.float32)
            DspUnitConverter.s_AmpToDbInto(work, out, 1e-12, -120.0, 0.0)
            assert np.isfinite(out).all()
            assert out[0] == -120.0 and out[2] == 0.0 and out[3] == 0.0
            power = np.array([0.0, 0.25, 4.0], dtype=np.float64)
            DspUnitConverter.s_PowerToDbInto(power, power, 1e-12, -120.0, 0.0)
            assert np.isfinite(power).all()
            assert power[0] == -120.0 and abs(power[1] - (-6.0206)) < 1e-3 and power[2] == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_db_to_linear_into_float32_and_float64(self) -> None:
        """Verify s_DbToLinearInto supports float32 and float64 destination arrays."""
        try:
            db = np.array([-120.0, -20.0, -6.0205999, 0.0, 6.0205999], dtype=np.float64)
            out32 = np.zeros(5, dtype=np.float32)
            out64 = np.zeros(5, dtype=np.float64)
            assert DspUnitConverter.s_DbToLinearInto(db, out32) is True
            assert DspUnitConverter.s_DbToLinearInto(db, out64) is True
            expected = np.array([1e-6, 0.1, 0.5, 1.0, 2.0], dtype=np.float64)
            np.testing.assert_allclose(out32, expected, rtol=1e-5, atol=1e-6)
            np.testing.assert_allclose(out64, expected, rtol=1e-6, atol=1e-7)
        except Exception:
            raise
        finally:
            pass

    def test_step_to_coeff_is_the_share_of_the_previous_value(self) -> None:
        """exp(-step / time); no smoothing without a positive time."""
        try:
            assert DspUnitConverter.s_StepToCoeff(0.01, 0.2) == math.exp(-0.01 / 0.2)
            assert DspUnitConverter.s_StepToCoeff(0.01, 0.0) == 0.0
            assert DspUnitConverter.s_StepToCoeff(0.01, -1.0) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_power_fall_is_that_of_a_one_pole_average(self) -> None:
        """In one second the power average loses as many dB as its coefficients say."""
        try:
            left = DspUnitConverter.s_TimeMsToCoeff(500.0, 1)
            fall_db = DspUnitConverter.s_PowerFallDbPerS(500.0)
            assert fall_db == pytest.approx(-DspUnitConverter.s_PowerRatioToDb(left))
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_PowerFallDbPerS(0.0)
        except Exception:
            raise
        finally:
            pass

    def test_array_conversions_raise_instead_of_leaving_old_values(self) -> None:
        """A target that cannot take the result is an error, not a silent False."""
        try:
            source = np.zeros(4, dtype=np.float32)
            short = np.zeros(2, dtype=np.float32)
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_AmpToDbInto(source.copy(), short, 1e-12, -120.0, 0.0)
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_PowerToDbInto(source, short, 1e-12, -120.0, 0.0)
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_DbToLinearInto(source, short)
        except Exception:
            raise
        finally:
            pass

    def test_array_conversions_leave_the_source_unchanged(self) -> None:
        """All three take (source, out); only out changes, and out may be the source."""
        try:
            source = np.array([-2.0, 0.5, 1.0], dtype=np.float64)
            kept = source.copy()
            out = np.zeros(3, dtype=np.float64)
            DspUnitConverter.s_AmpToDbInto(source, out, 1e-12, -120.0, 40.0)
            np.testing.assert_allclose(out, 20.0 * np.log10(np.abs(kept)))
            DspUnitConverter.s_PowerToDbInto(np.abs(source), out, 1e-12, -120.0, 40.0)
            np.testing.assert_allclose(out, 10.0 * np.log10(np.abs(kept)))
            DspUnitConverter.s_DbToLinearInto(source, out)
            np.testing.assert_array_equal(source, kept)
            DspUnitConverter.s_AmpToDbInto(source, source, 1e-12, -120.0, 40.0)
            np.testing.assert_allclose(source, 20.0 * np.log10(np.abs(kept)))
        except Exception:
            raise
        finally:
            pass

    def test_values_that_cannot_be_converted_raise(self) -> None:
        """An overflow is no silence, and an endless time is not zero samples."""
        try:
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_DbToLinear(1e5)
            with pytest.raises(RuntimeError):
                DspUnitConverter.s_MsToSamples(float("inf"), 48000)
        except Exception:
            raise
        finally:
            pass
