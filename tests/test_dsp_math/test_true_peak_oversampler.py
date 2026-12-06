"""Unit tests for normative ITU-R BS.1770-4 TruePeakOversampler."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, TruePeakOversampler


class TestTruePeakOversampler:
    """EBU Tech 3341 sine tolerance, 12 kHz ISP detection, and base-sample impulse guard."""

    RATE: int = 48000

    def __m_run_chunked(
        self, tp: TruePeakOversampler, x: np.ndarray, block: int = 128
    ) -> np.ndarray:
        """Run oversampler chunkwise across input buffer."""
        try:
            out = np.zeros(x.shape[0], dtype=np.float64)
            for pos in range(0, x.shape[0], block):
                cnt = min(block, x.shape[0] - pos)
                tp.m_detect_peaks_into(x[pos : pos + cnt], out[pos : pos + cnt], cnt)
            return out
        except Exception:
            raise
        finally:
            pass

    def test_ebu_tech_3341_band_flatness_from_dc_to_20khz(self) -> None:
        """Verify 4x oversampled peak gain stays flat across DC through 20 kHz."""
        try:
            freqs = (0.0, 1000.0, 6000.0, 16000.0, 20000.0)
            n = 4800
            t = np.arange(n, dtype=np.float64) / float(self.RATE)
            for freq in freqs:
                tp = TruePeakOversampler()
                assert tp.m_get_group_delay_samples() == 6
                sig = (
                    np.ones(n, dtype=np.float64)
                    if freq == 0.0
                    else np.sin(2.0 * math.pi * freq * t)
                )
                peaks = self.__m_run_chunked(tp, sig.astype(np.float32))
                steady_dbtp = DspUnitConverter.s_LinearToDb(float(np.max(peaks[1024:])))
                assert -0.4 <= steady_dbtp <= 0.2
        except Exception:
            raise
        finally:
            pass

    def test_12khz_45deg_inter_sample_peak_detects_true_envelope(self) -> None:
        """Verify 12 kHz 45-degree inter-sample peak recovers full 0 dBTP envelope."""
        try:
            n = 4800
            idx = np.arange(n, dtype=np.float64)
            sig = np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0).astype(np.float32)
            discrete_peak_db = DspUnitConverter.s_LinearToDb(float(np.max(np.abs(sig))))
            assert abs(discrete_peak_db - (-3.0103)) < 0.05
            tp = TruePeakOversampler()
            peaks = self.__m_run_chunked(tp, sig)
            steady_dbtp = DspUnitConverter.s_LinearToDb(float(np.max(peaks[1024:])))
            assert abs(steady_dbtp) < 0.1
        except Exception:
            raise
        finally:
            pass

    def test_impulse_aligned_base_sample_guard_at_group_delay_6(self) -> None:
        """Verify impulse response honors base-sample guard and group delay of 6 samples."""
        try:
            tp = TruePeakOversampler()
            imp = np.zeros(64, dtype=np.float32)
            imp[10] = 4.0
            peaks = np.zeros(64, dtype=np.float64)
            max_pk = tp.m_detect_peaks_into(imp, peaks, 64)
            assert max_pk == 4.0
            assert peaks[16] == 4.0
            assert tp.m_reset() is True
            assert tp.m_detect_peaks_into(np.zeros(16, dtype=np.float32), peaks[:16], 16) == 0.0
        except Exception:
            raise
        finally:
            pass
