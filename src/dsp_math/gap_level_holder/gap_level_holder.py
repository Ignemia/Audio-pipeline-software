"""At which level the input plays while the processed signal is missing (KD-073)."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.one_pole_smoother import OnePoleSmoother


class GapLevelHolder:
    """A gap starts at the level that the mix had against the input, so a short gap between two
    words lets no room noise through. A longer gap rises to the full input, so that a voice that
    starts in it is heard. Levels are factors of the input, 0 to 1.
    """

    MEMORY_MS: float = 10.0  # the level of the mix is measured over about this long
    HOLD_MS: float = 100.0  # a stall of the whole computer lasts up to this long
    RISE_MS: float = 100.0

    def __init__(self) -> None:
        """Nothing is measured; m_configure sets the times."""
        try:
            self.__m_memory: float = 1.0  # the three times in samples
            self.__m_hold: int = 0
            self.__m_rise: int = 1
            self.__m_dry_power: float = 0.0
            self.__m_mix_power: float = 0.0
            self.__m_held_level: float = 1.0  # while the gap is short
            self.__m_level: float = 1.0  # now
            self.__m_gap: int = 0  # samples since the processed signal disappeared
        except Exception as exc:
            raise RuntimeError("Failed to initialize GapLevelHolder") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the times for a sample rate; False when they cannot be worked out."""
        try:
            to_samples = DspUnitConverter.s_MsToSamples
            self.__m_memory = max(1.0, float(to_samples(self.MEMORY_MS, sample_rate)))
            self.__m_hold = to_samples(self.HOLD_MS, sample_rate)
            self.__m_rise = max(1, to_samples(self.RISE_MS, sample_rate))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_forget(self) -> bool:
        """The next gap plays the whole input until a mix has been measured."""
        try:
            self.__m_dry_power = 0.0
            self.__m_mix_power = 0.0
            self.__m_held_level = DspConstants.UNITY
            self.__m_level = DspConstants.UNITY
            return True
        except Exception:
            return False
        finally:
            pass

    def m_measure(self, dry_power: float, mix_power: float, sample_count: int) -> bool:
        """Follow the power of the input and of the mix of one block, both over MEMORY_MS."""
        try:
            kept = DspUnitConverter.s_StepToCoeff(sample_count, self.__m_memory)
            self.__m_dry_power = OnePoleSmoother.s_Blend(self.__m_dry_power, dry_power, kept)
            self.__m_mix_power = OnePoleSmoother.s_Blend(self.__m_mix_power, mix_power, kept)
            return True
        except Exception as exc:
            raise RuntimeError("GapLevelHolder measurement failed") from exc
        finally:
            pass

    def m_begin_gap(self) -> bool:
        """The processed signal has just disappeared: go on at the level of the last mix."""
        try:
            self.__m_gap = 0
            self.__m_held_level = DspConstants.UNITY
            if self.__m_dry_power > DspPrimitiveConstants.EPSILON:
                ratio = self.__m_mix_power / self.__m_dry_power
                self.__m_held_level = min(DspConstants.UNITY, math.sqrt(ratio))
            self.__m_level = self.__m_held_level
            return True
        except Exception as exc:
            raise RuntimeError("GapLevelHolder gap failed") from exc
        finally:
            pass

    def m_get_level(self) -> float:
        """Return the level the input plays at now."""
        try:
            return self.__m_level
        except Exception:
            return DspConstants.UNITY
        finally:
            pass

    def m_advance_gap(self, steps: np.ndarray, level: np.ndarray) -> bool:
        """Write the level of each sample of the gap into level: it holds, then rises.

        steps holds 1, 2, 3 and so on, as long as level.
        """
        try:
            count = level.shape[0]
            slope = (DspConstants.UNITY - self.__m_held_level) / self.__m_rise
            np.add(steps, np.float32(self.__m_gap - self.__m_hold), out=level)
            np.multiply(level, np.float32(slope), out=level)
            np.add(level, np.float32(self.__m_held_level), out=level)
            np.maximum(level, np.float32(self.__m_held_level), out=level)
            np.minimum(level, np.float32(DspConstants.UNITY), out=level)
            self.__m_level = float(level[count - 1])
            self.__m_gap += count
            return True
        except Exception as exc:
            raise RuntimeError("GapLevelHolder rise failed") from exc
        finally:
            pass
