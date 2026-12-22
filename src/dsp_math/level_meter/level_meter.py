"""Single implementation of RMS and peak level measurement."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class LevelMeter:
    """Block RMS, per-channel RMS, peak, and dBFS measurements."""

    @staticmethod
    def s_Rms(samples: np.ndarray, dtype: type = np.float32) -> float:
        """Root-mean-square of a 1-D block, accumulated in dtype."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            return float(np.sqrt(np.mean(np.square(samples, dtype=dtype))))
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_Energy(samples: np.ndarray, dtype: type | None = None) -> float:
        """Sum of the squared samples, computed in dtype (default: the type of the samples)."""
        try:
            return float(np.sum(np.square(samples, dtype=dtype)))
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_Power(samples: np.ndarray, dtype: type = np.float32) -> float:
        """Mean of the squared samples, accumulated in dtype."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            return float(np.mean(np.square(samples, dtype=dtype)))
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_MeanSquare(samples: np.ndarray, n: int) -> float:
        """Mean square of samples[:n] via a dot product (no temporary array; RT-safe)."""
        try:
            count = min(n, int(samples.shape[0]))
            if count <= 0:
                return 0.0
            block = samples[:count]
            return float(np.dot(block, block)) / count
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_RmsPerChannel(samples: np.ndarray, dtype: type = np.float32) -> np.ndarray:
        """RMS of each column of an (N, C) block."""
        try:
            if samples is None or samples.size == 0:
                return np.empty(0, dtype=dtype)
            return np.sqrt(np.mean(np.square(samples, dtype=dtype), axis=0))
        except Exception:
            return np.empty(0, dtype=dtype)
        finally:
            pass

    @staticmethod
    def s_Peak(samples: np.ndarray) -> float:
        """Maximum absolute sample value."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            return float(np.max(np.abs(samples)))
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_PeakDbfs(
        samples: np.ndarray,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
    ) -> float:
        """Peak expressed in dBFS clamped above floor_db cleanly."""
        try:
            if samples is None or samples.size == 0:
                return float(floor_db)
            return DspUnitConverter.s_LinearToDb(LevelMeter.s_Peak(samples), floor_db)
        except Exception:
            return float(floor_db)
        finally:
            pass

    @staticmethod
    def s_RmsDbfs(
        samples: np.ndarray,
        dtype: type = np.float32,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
    ) -> float:
        """RMS expressed in dBFS using the shared converter."""
        try:
            if samples is None or samples.size == 0:
                return float(floor_db)
            return DspUnitConverter.s_LinearToDb(LevelMeter.s_Rms(samples, dtype), floor_db)
        except Exception:
            return float(floor_db)
        finally:
            pass
