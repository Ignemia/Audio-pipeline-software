"""Computes instantaneous Peak/RMS dBFS and applies linear-dB decay smoothing."""

import numpy as np

from src.dsp_math import LevelMeter
from src.visualizer.telemetry_constants import TelemetryConstants


class MeterBallisticsCalculator:
    """Computes instantaneous Peak/RMS dBFS and applies instant-attack / decay smoothing."""

    def __init__(self, decay_db_per_sec: float = TelemetryConstants.DECAY_RATE_DB_PER_SEC) -> None:
        """Initialize ballistics decay rate and reset peak/RMS states."""
        try:
            self.__m_decay_db_per_sec: float = max(0.0, decay_db_per_sec)
            self.__m_smoothed_peak_db: float = TelemetryConstants.FLOOR_DBFS
            self.__m_smoothed_rms_db: float = TelemetryConstants.FLOOR_DBFS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing MeterBallisticsCalculator: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ComputeInstantDbfs(samples: np.ndarray) -> tuple[float, float]:
        """Compute instantaneous (peak_dbfs, rms_dbfs) safely clamped above FLOOR_DBFS."""
        try:
            if samples.size == 0:
                return (TelemetryConstants.FLOOR_DBFS, TelemetryConstants.FLOOR_DBFS)
            peak_db = LevelMeter.s_PeakDbfs(samples, TelemetryConstants.FLOOR_DBFS)
            rms_db = LevelMeter.s_RmsDbfs(
                samples, dtype=np.float64, floor_db=TelemetryConstants.FLOOR_DBFS
            )
            return (peak_db, rms_db)
        except Exception:
            return (TelemetryConstants.FLOOR_DBFS, TelemetryConstants.FLOOR_DBFS)
        finally:
            pass

    def m_update(self, samples: np.ndarray, dt_sec: float) -> tuple[float, float]:
        """Update ballistic peak/RMS levels over dt_sec and return smoothed tuple."""
        try:
            inst_peak, inst_rms = MeterBallisticsCalculator.s_ComputeInstantDbfs(samples)
            decay_drop = self.__m_decay_db_per_sec * max(TelemetryConstants.ZERO_FLOAT, dt_sec)
            self.__m_smoothed_peak_db = max(
                TelemetryConstants.FLOOR_DBFS,
                max(inst_peak, self.__m_smoothed_peak_db - decay_drop),
            )
            self.__m_smoothed_rms_db = max(
                TelemetryConstants.FLOOR_DBFS,
                max(inst_rms, self.__m_smoothed_rms_db - decay_drop),
            )
            return (self.__m_smoothed_peak_db, self.__m_smoothed_rms_db)
        except Exception:
            return (self.__m_smoothed_peak_db, self.__m_smoothed_rms_db)
        finally:
            pass

    def m_get_smoothed_peak_dbfs(self) -> float:
        """Return current smoothed peak dBFS."""
        try:
            return self.__m_smoothed_peak_db
        except Exception:
            return TelemetryConstants.FLOOR_DBFS
        finally:
            pass

    def m_get_smoothed_rms_dbfs(self) -> float:
        """Return current smoothed RMS dBFS."""
        try:
            return self.__m_smoothed_rms_db
        except Exception:
            return TelemetryConstants.FLOOR_DBFS
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset smoothed levels to digital silence floor."""
        try:
            self.__m_smoothed_peak_db = TelemetryConstants.FLOOR_DBFS
            self.__m_smoothed_rms_db = TelemetryConstants.FLOOR_DBFS
            return True
        except Exception:
            return False
        finally:
            pass

