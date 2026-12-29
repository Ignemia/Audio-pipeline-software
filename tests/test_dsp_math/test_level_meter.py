"""Unit tests for LevelMeter RMS and peak measurements."""

import math

import numpy as np
import pytest

from src.dsp_math import DspUnitConverter, LevelMeter
from tests.support.math_test_constants import MathTestConstants


class TestLevelMeter:
    """One RMS/peak implementation."""

    def test_full_scale_sine_is_minus_three_db(self) -> None:
        """Verify 0 dBFS sine produces -3.01 dBFS RMS and ~1.0 peak."""
        try:
            t = np.arange(MathTestConstants.N) / MathTestConstants.RATE
            sine = np.sin(2.0 * math.pi * 1000.0 * t).astype(np.float32)
            assert (
                abs(LevelMeter.s_RmsDbfs(sine) - MathTestConstants.HALF_POWER_DB)
                < MathTestConstants.DB_TOL
            )
            assert abs(LevelMeter.s_Peak(sine) - 1.0) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_power_and_energy_equal_the_plain_formulas(self) -> None:
        """Bit for bit, because echo cancellation compares these values with limits."""
        try:
            noise = np.random.default_rng(5).normal(0.0, 0.1, 479).astype(np.float32)
            assert LevelMeter.s_Power(noise) == float(
                np.mean(np.square(noise, dtype=np.float32))
            )
            assert LevelMeter.s_Energy(noise) == float(np.sum(np.square(noise)))
            assert LevelMeter.s_Energy(noise, np.float64) == float(
                np.sum(np.square(noise, dtype=np.float64))
            )
            assert LevelMeter.s_Power(noise[:0]) == 0.0 and LevelMeter.s_Energy(noise[:0]) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_rms_of_a_running_energy(self) -> None:
        """The sum of squares of many blocks gives the level of them all, never below min_power."""
        try:
            assert LevelMeter.s_RmsOfEnergy(4.0, 16) == 0.5
            assert LevelMeter.s_RmsOfEnergy(4.0, 0) == 0.0
            assert LevelMeter.s_RmsOfEnergy(-1e-9, 16, min_power=0.25) == 0.5
        except Exception:
            raise
        finally:
            pass

    def test_silence_and_per_channel(self) -> None:
        """Verify silence, empty buffers, half-scale peaks, and multi-channel RMS."""
        try:
            zeros = np.zeros(256, dtype=np.float32)
            empty = np.zeros(0, dtype=np.float32)
            assert LevelMeter.s_Rms(zeros) == 0.0
            assert LevelMeter.s_RmsDbfs(zeros) == DspUnitConverter.s_LinearToDb(0.0)
            assert LevelMeter.s_PeakDbfs(empty) == -120.0
            assert LevelMeter.s_RmsDbfs(empty) == -120.0
            half = np.full(64, 0.5, dtype=np.float32)
            assert abs(LevelMeter.s_PeakDbfs(half) - (-6.0206)) < 1e-2
            stereo = np.stack([np.ones(64, np.float32), np.zeros(64, np.float32)], axis=1)
            per = LevelMeter.s_RmsPerChannel(stereo)
            assert per.shape == (2,) and per[0] == 1.0 and per[1] == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_samples_raise_instead_of_reading_as_silence(self) -> None:
        """A detector must see a fault, not -120 dBFS."""
        try:
            unreadable = np.array(["no", "sound"], dtype=object)
            for measure in (
                LevelMeter.s_Rms,
                LevelMeter.s_Energy,
                LevelMeter.s_Power,
                LevelMeter.s_Peak,
                LevelMeter.s_PeakDbfs,
                LevelMeter.s_RmsDbfs,
                LevelMeter.s_RmsPerChannel,
            ):
                with pytest.raises(RuntimeError):
                    measure(unreadable)
            with pytest.raises(RuntimeError):
                LevelMeter.s_MeanSquare(unreadable, 2)
        except Exception:
            raise
        finally:
            pass
