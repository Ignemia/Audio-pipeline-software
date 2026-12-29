"""Computes instantaneous Peak/RMS dBFS and applies linear-dB decay smoothing."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DecayBallistics, LevelMeter
from src.visualizer.telemetry_constants import TelemetryConstants


class MeterBallisticsCalculator:
    """Computes instantaneous Peak/RMS dBFS and applies instant-attack / decay smoothing."""

    def __init__(self) -> None:
        """Start both smoothed levels at the silence floor."""
        try:
            self.__m_smoothed_peak_db: float = DspBaseConstants.SILENCE_DBFS
            self.__m_smoothed_rms_db: float = DspBaseConstants.SILENCE_DBFS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing MeterBallisticsCalculator: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ComputeInstantDbfs(samples: np.ndarray) -> tuple[float, float]:
        """Compute instantaneous (peak_dbfs, rms_dbfs) safely clamped above the silence floor."""
        try:
            if samples.size == 0:
                return (DspBaseConstants.SILENCE_DBFS, DspBaseConstants.SILENCE_DBFS)
            peak_db = LevelMeter.s_PeakDbfs(samples, DspBaseConstants.SILENCE_DBFS)
            rms_db = LevelMeter.s_RmsDbfs(
                samples, dtype=np.float64, floor_db=DspBaseConstants.SILENCE_DBFS
            )
            return (peak_db, rms_db)
        except Exception:
            return (DspBaseConstants.SILENCE_DBFS, DspBaseConstants.SILENCE_DBFS)
        finally:
            pass

    def m_update(self, samples: np.ndarray, dt_sec: float) -> tuple[float, float]:
        """Update ballistic peak/RMS levels over dt_sec and return smoothed tuple."""
        try:
            inst_peak, inst_rms = MeterBallisticsCalculator.s_ComputeInstantDbfs(samples)
            self.__m_smoothed_peak_db = DecayBallistics.s_StepLevel(
                self.__m_smoothed_peak_db,
                inst_peak,
                TelemetryConstants.DECAY_RATE_DB_PER_SEC,
                dt_sec,
                DspBaseConstants.SILENCE_DBFS,
            )
            self.__m_smoothed_rms_db = DecayBallistics.s_StepLevel(
                self.__m_smoothed_rms_db,
                inst_rms,
                TelemetryConstants.DECAY_RATE_DB_PER_SEC,
                dt_sec,
                DspBaseConstants.SILENCE_DBFS,
            )
            return (self.__m_smoothed_peak_db, self.__m_smoothed_rms_db)
        except Exception:
            return (self.__m_smoothed_peak_db, self.__m_smoothed_rms_db)
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset smoothed levels to digital silence floor."""
        try:
            self.__m_smoothed_peak_db = DspBaseConstants.SILENCE_DBFS
            self.__m_smoothed_rms_db = DspBaseConstants.SILENCE_DBFS
            return True
        except Exception:
            return False
        finally:
            pass

