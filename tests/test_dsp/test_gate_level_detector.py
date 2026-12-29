"""Unit tests for GateLevelDetector RMS block continuity and transient response."""

import numpy as np

from src.dsp_math import LevelDetectMode
from src.dsp_nodes.gate import GateLevelDetector


class TestGateLevelDetector:
    """Verify RMS block-boundary continuity and Peak vs RMS transient response."""

    def test_rms_lfilter_continuity_across_arbitrary_block_sizes(self) -> None:
        """Chunking across 64/128/139/140/256 blocks matches single-shot RMS output."""
        try:
            rng = np.random.default_rng(42)
            total = 1024
            signal_in = (0.25 * rng.standard_normal(total)).astype(np.float32)

            det_ref = GateLevelDetector(sample_rate=48000, mode=LevelDetectMode.RMS)
            out_ref = np.zeros(total, dtype=np.float32)
            det_ref.m_detect_dbfs_into(signal_in, out_ref, total)

            det_chunked = GateLevelDetector(sample_rate=48000, mode=LevelDetectMode.RMS)
            out_chunked = np.zeros(total, dtype=np.float32)
            block_sizes = [64, 128, 139, 140, 256, 297]
            pos = 0
            for bsize in block_sizes:
                det_chunked.m_detect_dbfs_into(
                    signal_in[pos : pos + bsize],
                    out_chunked[pos : pos + bsize],
                    bsize,
                )
                pos += bsize

            np.testing.assert_allclose(out_chunked, out_ref, rtol=1e-5, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_rms_window_is_the_time_to_63_percent_of_the_power(self) -> None:
        """A step to 0.5 reads 1 - 1/e of its power after the default 15 ms, then -6.02 dBFS."""
        try:
            detector = GateLevelDetector(sample_rate=48000, mode=LevelDetectMode.RMS)
            step = np.full(14400, 0.5, dtype=np.float32)
            out = np.zeros(step.shape[0], dtype=np.float32)
            detector.m_detect_dbfs_into(step, out, step.shape[0])
            at_window = 10.0 * np.log10(0.25 * (1.0 - np.exp(-1.0)))
            assert abs(out[719] - at_window) < 0.01
            assert abs(out[-1] - (-6.02)) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_peak_vs_rms_impulse_response(self) -> None:
        """Peak mode reacts immediately to a single-sample impulse; 5 ms RMS attenuates it."""
        try:
            impulse = np.zeros(128, dtype=np.float32)
            impulse[10] = 0.5

            det_peak = GateLevelDetector(sample_rate=48000, mode=LevelDetectMode.PEAK)
            out_peak = np.zeros(128, dtype=np.float32)
            peak_max = det_peak.m_detect_dbfs_into(impulse, out_peak, 128)

            det_rms = GateLevelDetector(sample_rate=48000, mode=LevelDetectMode.RMS)
            out_rms = np.zeros(128, dtype=np.float32)
            rms_max = det_rms.m_detect_dbfs_into(impulse, out_rms, 128)

            assert abs(peak_max - (-6.02)) < 0.1
            assert rms_max < peak_max - 15.0
        except Exception:
            raise
        finally:
            pass
