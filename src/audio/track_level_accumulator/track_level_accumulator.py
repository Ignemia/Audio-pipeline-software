"""Peak and RMS level of one recorded track, measured while it is written."""

import numpy as np

from src.audio.track_levels import TrackLevels
from src.dsp_core import DspBaseConstants
from src.dsp_math import DspUnitConverter, LevelMeter


class TrackLevelAccumulator:
    """Collects peak and energy of one track chunk by chunk."""

    def __init__(self) -> None:
        """Start with silence."""
        try:
            self.__m_peak_linear: float = 0.0
            self.__m_energy: float = 0.0  # sum of the squared samples
            self.__m_frames: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing TrackLevelAccumulator: {exc}") from exc
        finally:
            pass

    def m_add(self, chunk: np.ndarray) -> bool:
        """Include one chunk; False for an empty one."""
        try:
            if chunk.size == 0:
                return False
            self.__m_peak_linear = max(self.__m_peak_linear, LevelMeter.s_Peak(chunk))
            self.__m_energy += LevelMeter.s_Energy(chunk, np.float64)
            self.__m_frames += int(chunk.shape[0])
            return True
        except Exception:
            return False
        finally:
            pass

    def m_measure(self) -> TrackLevels:
        """Return the levels of everything added so far in dBFS."""
        try:
            rms_linear = LevelMeter.s_RmsOfEnergy(self.__m_energy, self.__m_frames)
            return TrackLevels(
                DspUnitConverter.s_LinearToDb(self.__m_peak_linear, DspBaseConstants.SILENCE_DBFS),
                DspUnitConverter.s_LinearToDb(rms_linear, DspBaseConstants.SILENCE_DBFS),
            )
        except Exception:
            return TrackLevels()
        finally:
            pass
