"""The level detector keeps following the sound while the other measure is in use."""

import numpy as np

from src.dsp_math import LevelDetectMode
from src.dsp_nodes.compressor import CompressorLevelDetector


class TestCompressorLevelDetector:
    """Peak and RMS detection over a mode change."""

    RATE: int = 48000
    BLOCK: int = 480

    def test_rms_window_is_the_time_to_63_percent_of_the_power(self) -> None:
        """A step to 0.5 reads 1 - 1/e of its power after 10 ms, then -6.02 dBFS."""
        try:
            detector = CompressorLevelDetector(
                self.RATE, LevelDetectMode.RMS, 10.0, capacity=14400
            )
            step = np.full(14400, 0.5, dtype=np.float32)
            out = np.zeros(step.shape[0], dtype=np.float32)
            detector.m_detect_downward_db_into(step, out, step.shape[0])
            at_window = 10.0 * np.log10(0.25 * (1.0 - np.exp(-1.0)))
            assert abs(out[self.BLOCK - 1] - at_window) < 0.01
            assert abs(out[-1] - (-6.02)) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_rms_after_peak_mode_holds_no_old_energy(self) -> None:
        """A loud passage before Peak mode is gone when RMS is chosen again."""
        try:
            loud = np.full(self.BLOCK, 0.9, dtype=np.float32)
            quiet = np.full(self.BLOCK, 0.01, dtype=np.float32)
            switched = CompressorLevelDetector(self.RATE, LevelDetectMode.RMS)
            steady = CompressorLevelDetector(self.RATE, LevelDetectMode.RMS)
            got = np.zeros(self.BLOCK, dtype=np.float32)
            expected = np.zeros(self.BLOCK, dtype=np.float32)
            for detector in (switched, steady):
                detector.m_detect_downward_db_into(loud, got, self.BLOCK)
            assert switched.m_configure(self.RATE, LevelDetectMode.PEAK, 10.0)
            assert steady.m_configure(self.RATE, LevelDetectMode.RMS, 10.0)
            for _ in range(20):
                for detector in (switched, steady):
                    detector.m_detect_downward_db_into(quiet, got, self.BLOCK)
            assert switched.m_configure(self.RATE, LevelDetectMode.RMS, 10.0)
            switched.m_detect_downward_db_into(quiet, got, self.BLOCK)
            steady.m_detect_downward_db_into(quiet, expected, self.BLOCK)
            np.testing.assert_allclose(got, expected)
        except Exception:
            raise
        finally:
            pass
