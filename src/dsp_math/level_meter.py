"""Single implementation of RMS and peak level measurement."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.unit_converter import DspUnitConverter


class LevelMeter:
    """Block RMS, per-channel RMS, peak, and dBFS measurements."""

    @classmethod
    def rms(cls, samples: np.ndarray, dtype: type = np.float32) -> float:
        """Root-mean-square of a 1-D block, accumulated in dtype."""
        if samples.size == 0:
            return 0.0
        return float(np.sqrt(np.mean(np.square(samples, dtype=dtype))))

    @classmethod
    def rms_per_channel(cls, samples: np.ndarray, dtype: type = np.float32) -> np.ndarray:
        """RMS of each column of an (N, C) block."""
        return np.sqrt(np.mean(np.square(samples, dtype=dtype), axis=0))

    @classmethod
    def peak(cls, samples: np.ndarray) -> float:
        """Maximum absolute sample value."""
        if samples.size == 0:
            return 0.0
        return float(np.max(np.abs(samples)))

    @classmethod
    def peak_dbfs(
        cls,
        samples: np.ndarray,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
    ) -> float:
        """Peak expressed in dBFS clamped above floor_db cleanly."""
        if samples.size == 0:
            return float(floor_db)
        return DspUnitConverter.linear_to_db(cls.peak(samples), floor_db)

    @classmethod
    def rms_dbfs(
        cls,
        samples: np.ndarray,
        dtype: type = np.float32,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
    ) -> float:
        """RMS expressed in dBFS using the shared converter."""
        if samples.size == 0:
            return float(floor_db)
        return DspUnitConverter.linear_to_db(cls.rms(samples, dtype), floor_db)
