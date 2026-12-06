"""Unit tests for BiquadDesigner Butterworth SOS filter design and BiquadSosCascade."""

import math

import numpy as np
from scipy import signal

from src.dsp_math import BiquadDesigner, BiquadSosCascade, FilterKind
from tests.support.math_test_constants import MathTestConstants


class TestBiquadDesigner:
    """Butterworth design equals scipy and has -3 dB at cutoff."""

    def test_matches_scipy_and_half_power_at_cutoff(self) -> None:
        """Verify s_ButterSos matches scipy.signal.butter SOS with -3 dB cutoff."""
        try:
            nyq = MathTestConstants.RATE / 2.0
            wn = MathTestConstants.FC_HZ / nyq
            sos = BiquadDesigner.s_ButterSos(FilterKind.LOWPASS, MathTestConstants.ORDER, wn)
            np.testing.assert_array_equal(
                sos, signal.butter(MathTestConstants.ORDER, wn, btype="lowpass", output="sos")
            )
            _, h = signal.sosfreqz(
                sos, worN=[MathTestConstants.FC_HZ], fs=MathTestConstants.RATE
            )
            h_arr = np.asarray(h)
            assert (
                abs(20.0 * math.log10(abs(h_arr[0])) - MathTestConstants.HALF_POWER_DB)
                < MathTestConstants.DB_TOL
            )
        except Exception:
            raise
        finally:
            pass

    def test_highpass_blocks_dc_through_cascade(self) -> None:
        """Verify highpass cascade attenuates constant DC step toward zero."""
        try:
            wn = MathTestConstants.FC_HZ / (MathTestConstants.RATE / 2.0)
            cascade = BiquadSosCascade()
            cascade.m_set_sos(
                BiquadDesigner.s_ButterSos(FilterKind.HIGHPASS, MathTestConstants.ORDER, wn)
            )
            out = np.zeros(MathTestConstants.N, dtype=np.float32)
            cascade.m_process_into(np.ones(MathTestConstants.N, dtype=np.float32), out)
            assert abs(float(out[-1])) < 1e-3
        except Exception:
            raise
        finally:
            pass
