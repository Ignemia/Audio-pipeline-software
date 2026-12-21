"""SmoothedBandPassFilter: response, click-free glides, edge rules."""

import numpy as np
from scipy import signal as scipy_signal

from src.dsp_math import HighPassSosDesigner, LowPassSosDesigner, SmoothedBandPassFilter

RATE = 48000
BLOCK = 512


class TestSmoothedBandPassFilter:
    """FP1-I-08."""

    def __m_render(self, unit: SmoothedBandPassFilter, audio: np.ndarray) -> np.ndarray:
        """Run a signal block by block."""
        try:
            out = np.zeros_like(audio)
            for start in range(0, audio.shape[0], BLOCK):
                count = min(BLOCK, audio.shape[0] - start)
                assert unit.m_process_into(audio[start:], out[start:], count) == count
            return out
        except Exception:
            raise
        finally:
            pass

    def __m_tone(self, freq_hz: float, seconds: float) -> np.ndarray:
        """Return a unit sine."""
        try:
            time_axis = np.arange(int(seconds * RATE)) / RATE
            return np.sin(2 * np.pi * freq_hz * time_axis).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_low_pass_matches_scipy(self) -> None:
        """The low-pass sections equal SciPy's Butterworth design."""
        try:
            sos = np.zeros((2, 6))
            assert LowPassSosDesigner.s_BuildSosMatrixInto(1200.0, RATE, sos)
            freqs = np.array([100.0, 800.0, 1200.0, 2400.0, 6000.0])
            ours = HighPassSosDesigner.s_EvaluateMagnitudeDb(sos, freqs, RATE)
            reference = scipy_signal.butter(4, 1200.0, "lowpass", fs=RATE, output="sos")
            theirs = HighPassSosDesigner.s_EvaluateMagnitudeDb(reference, freqs, RATE)
            assert np.allclose(ours, theirs, atol=0.05)
            assert not LowPassSosDesigner.s_BuildSosMatrixInto(0.0, RATE, sos)
        except Exception:
            raise
        finally:
            pass

    def test_static_response(self) -> None:
        """Unity inside the band, 3 dB down at the edges, 24 dB per octave outside."""
        try:
            expected = ((1000.0, 0.0, 0.5), (500.0, -3.0, 0.4), (2000.0, -3.0, 0.4))
            expected += ((250.0, -24.0, 1.0), (4000.0, -24.0, 1.5))
            for freq_hz, level_db, tolerance in expected:
                unit = SmoothedBandPassFilter(RATE, 50.0, 500.0, 2000.0)
                tail = self.__m_render(unit, self.__m_tone(freq_hz, 0.5))[RATE // 4 :]
                measured = 20 * np.log10(np.max(np.abs(tail)))
                assert abs(measured - level_db) < tolerance, (freq_hz, measured)
        except Exception:
            raise
        finally:
            pass

    def test_edges_glide_without_clicks(self) -> None:
        """Moving both edges on a tone adds no energy far away from the tone."""
        try:
            tone = 0.5 * self.__m_tone(900.0, 1.0)
            unit = SmoothedBandPassFilter(RATE, 50.0, 500.0, 2000.0)
            middle = 48 * BLOCK
            first = self.__m_render(unit, tone[:middle])
            assert unit.m_set_band(250.0, 1100.0, False)
            second = self.__m_render(unit, tone[middle:])
            out = np.concatenate([first, second])
            high = scipy_signal.butter(8, 5000.0, "highpass", fs=RATE, output="sos")
            residue = scipy_signal.sosfilt(high, out)[RATE // 4 :]
            assert np.max(np.abs(residue)) < 0.5 * 10 ** (-60 / 20)
            assert np.allclose(unit.m_get_edges_hz(), (250.0, 1100.0), rtol=1e-3)
        except Exception:
            raise
        finally:
            pass

    def test_band_rules_and_reset(self) -> None:
        """Crossed edges are refused, tiny moves ignored, reset repeats exactly."""
        try:
            unit = SmoothedBandPassFilter(RATE, 50.0, 500.0, 2000.0)
            assert not unit.m_set_band(1000.0, 900.0, False)
            assert not unit.m_set_band(-1.0, 900.0, False)
            assert unit.m_set_band(505.0, 2010.0, False)
            assert np.allclose(unit.m_get_edges_hz(), (500.0, 2000.0))
            tone = self.__m_tone(700.0, 0.1)
            first = self.__m_render(unit, tone)
            assert unit.m_reset()
            assert np.array_equal(first, self.__m_render(unit, tone))
        except Exception:
            raise
        finally:
            pass
