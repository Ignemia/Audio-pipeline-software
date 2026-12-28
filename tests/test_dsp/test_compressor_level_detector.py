"""The level detector keeps following the sound while the other measure is in use."""

import numpy as np

from src.dsp_nodes.compressor import CompressorDetectMode, CompressorLevelDetector


class TestCompressorLevelDetector:
    """Peak and RMS detection over a mode change."""

    RATE: int = 48000
    BLOCK: int = 480

    def test_rms_after_peak_mode_holds_no_old_energy(self) -> None:
        """A loud passage before Peak mode is gone when RMS is chosen again."""
        try:
            loud = np.full(self.BLOCK, 0.9, dtype=np.float32)
            quiet = np.full(self.BLOCK, 0.01, dtype=np.float32)
            switched = CompressorLevelDetector(self.RATE, CompressorDetectMode.RMS)
            steady = CompressorLevelDetector(self.RATE, CompressorDetectMode.RMS)
            got = np.zeros(self.BLOCK, dtype=np.float32)
            expected = np.zeros(self.BLOCK, dtype=np.float32)
            for detector in (switched, steady):
                detector.m_detect_downward_db_into(loud, got, self.BLOCK)
            assert switched.m_configure(self.RATE, CompressorDetectMode.PEAK, 10.0)
            assert steady.m_configure(self.RATE, CompressorDetectMode.RMS, 10.0)
            for _ in range(20):
                for detector in (switched, steady):
                    detector.m_detect_downward_db_into(quiet, got, self.BLOCK)
            assert switched.m_configure(self.RATE, CompressorDetectMode.RMS, 10.0)
            switched.m_detect_downward_db_into(quiet, got, self.BLOCK)
            steady.m_detect_downward_db_into(quiet, expected, self.BLOCK)
            np.testing.assert_allclose(got, expected)
        except Exception:
            raise
        finally:
            pass
