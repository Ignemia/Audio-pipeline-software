"""Single implementation of RMS and peak level measurement."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class LevelMeter:
    """Block RMS, per-channel RMS, peak, and dBFS measurements.

    No or empty input counts as silence; samples that cannot be read raise, so that no detector
    takes a fault for silence.
    """

    @staticmethod
    def s_Energy(samples: np.ndarray, dtype: type | None = None) -> float:
        """Sum of the squared samples, computed in dtype (default: the type of the samples).

        Every level below comes from here. The dot product needs no array for the squares, so
        it may run on the audio thread as long as dtype does not ask for another type.
        """
        try:
            flat = samples.reshape(-1)
            if dtype is not None:
                flat = flat.astype(dtype, copy=False)
            return float(np.dot(flat, flat))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Energy failed") from exc
        finally:
            pass

    @staticmethod
    def s_MeanSquare(
        samples: np.ndarray, sample_count: int | None = None, dtype: type | None = None
    ) -> float:
        """Mean of the squared samples, or of the first sample_count ones; dtype as in s_Energy."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            block = samples if sample_count is None else samples[: max(0, sample_count)]
            if block.size == 0:
                return 0.0
            return LevelMeter.s_Energy(block, dtype) / block.size
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_MeanSquare failed") from exc
        finally:
            pass

    @staticmethod
    def s_Rms(samples: np.ndarray, dtype: type | None = None) -> float:
        """Root-mean-square of a block; dtype as in s_Energy."""
        try:
            return math.sqrt(LevelMeter.s_MeanSquare(samples, dtype=dtype))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Rms failed") from exc
        finally:
            pass

    @staticmethod
    def s_RmsOfEnergy(energy: float, count: int, min_power: float = 0.0) -> float:
        """Root-mean-square of count samples from the sum of their squares; 0.0 without samples."""
        try:
            if count <= 0:
                return 0.0
            return math.sqrt(max(min_power, energy / float(count)))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_RmsOfEnergy failed") from exc
        finally:
            pass

    @staticmethod
    def s_RmsPerChannel(samples: np.ndarray) -> np.ndarray:
        """RMS of each column of an (N, C) block."""
        try:
            if samples is None or samples.size == 0:
                return np.empty(0, dtype=np.float32)
            return np.sqrt(np.mean(np.square(samples, dtype=np.float32), axis=0))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_RmsPerChannel failed") from exc
        finally:
            pass

    @staticmethod
    def s_Peak(samples: np.ndarray) -> float:
        """Maximum absolute sample value (no temporary array; RT-safe)."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            return abs(max(float(np.max(samples)), -float(np.min(samples))))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Peak failed") from exc
        finally:
            pass

    @staticmethod
    def s_PeakDbfs(
        samples: np.ndarray,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
    ) -> float:
        """Peak expressed in dBFS clamped above floor_db."""
        try:
            return DspUnitConverter.s_LinearToDb(LevelMeter.s_Peak(samples), floor_db)
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_PeakDbfs failed") from exc
        finally:
            pass

    @staticmethod
    def s_RmsDbfs(
        samples: np.ndarray,
        floor_db: float = DspBaseConstants.SILENCE_DBFS,
        dtype: type | None = None,
    ) -> float:
        """RMS in dBFS, clamped above floor_db; dtype as in s_Energy."""
        try:
            return DspUnitConverter.s_LinearToDb(LevelMeter.s_Rms(samples, dtype), floor_db)
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_RmsDbfs failed") from exc
        finally:
            pass
