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
    def s_Rms(samples: np.ndarray, dtype: type = np.float32) -> float:
        """Root-mean-square of a 1-D block, accumulated in dtype."""
        try:
            if samples is None or samples.size == 0:
                return 0.0
            return float(np.sqrt(np.mean(np.square(samples, dtype=dtype))))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Rms failed") from exc
        finally:
            pass

    @staticmethod
    def s_Energy(
        samples: np.ndarray, dtype: type | None = None, scratch: np.ndarray | None = None
    ) -> float:
        """Sum of the squared samples, computed in dtype (default: the type of the samples).

        On the audio thread pass a scratch of that type for the squares; the result is the same
        bit for bit. Without one, or with one that is too short, a new array is made.
        """
        try:
            if scratch is None or scratch.shape[0] < samples.shape[0]:
                return float(np.sum(np.square(samples, dtype=dtype)))
            squares = scratch[: samples.shape[0]]
            np.square(samples, dtype=dtype, out=squares)
            return float(np.sum(squares))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Energy failed") from exc
        finally:
            pass

    @staticmethod
    def s_Power(
        samples: np.ndarray, dtype: type = np.float32, scratch: np.ndarray | None = None
    ) -> float:
        """Mean of the squared samples, accumulated in dtype.

        On the audio thread pass a scratch of that dtype for the squares; the result is the same
        bit for bit. Without one, or with one that is too short, a new array is made.
        """
        try:
            if samples is None or samples.size == 0:
                return 0.0
            if scratch is None or scratch.shape[0] < samples.shape[0]:
                return float(np.mean(np.square(samples, dtype=dtype)))
            squares = scratch[: samples.shape[0]]
            np.square(samples, dtype=dtype, out=squares)
            return float(np.mean(squares))
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_Power failed") from exc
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
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_MeanSquare failed") from exc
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
    def s_RmsPerChannel(samples: np.ndarray, dtype: type = np.float32) -> np.ndarray:
        """RMS of each column of an (N, C) block."""
        try:
            if samples is None or samples.size == 0:
                return np.empty(0, dtype=dtype)
            return np.sqrt(np.mean(np.square(samples, dtype=dtype), axis=0))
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
    def s_BlockRmsDbfs(
        block: np.ndarray, floor_db: float = DspBaseConstants.SILENCE_DBFS
    ) -> float:
        """RMS of a 1-D float block in dBFS for meters (no temporary array; RT-safe).

        It can differ from s_RmsDbfs in the last digits, because it adds in another order.
        """
        try:
            power = LevelMeter.s_MeanSquare(block, int(block.shape[0]))
            return DspUnitConverter.s_LinearToDb(math.sqrt(power), floor_db)
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_BlockRmsDbfs failed") from exc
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
            return DspUnitConverter.s_LinearToDb(LevelMeter.s_Rms(samples, dtype), floor_db)
        except Exception as exc:
            raise RuntimeError("LevelMeter.s_RmsDbfs failed") from exc
        finally:
            pass
