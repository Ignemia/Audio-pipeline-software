"""Deterministic signal generators for Noise Gate unit tests."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspUnitConverter


class GateSignalFactory:
    """Deterministic signal generators for Noise Gate unit tests."""

    @staticmethod
    def s_DcDbfs(dbfs: float, length: int) -> np.ndarray:
        """Create constant-amplitude signal with exact level in dBFS."""
        try:
            amp = DspUnitConverter.s_DbToLinear(dbfs)
            return np.full(length, amp, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SineRmsDbfs(
        rms_dbfs: float,
        freq_hz: float,
        length: int,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> np.ndarray:
        """Create sine wave with exact RMS level in dBFS."""
        try:
            peak_amp = DspUnitConverter.s_DbToLinear(rms_dbfs) * math.sqrt(2.0)
            t = np.arange(length, dtype=np.float64) / float(sample_rate)
            return (peak_amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
