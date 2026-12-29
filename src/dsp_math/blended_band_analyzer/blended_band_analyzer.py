"""Band levels from a long FFT for low and a short FFT for high frequencies."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.band_power_analyzer import BandPowerAnalyzer
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class BlendedBandAnalyzer:
    """Joins two FFT lengths without a step (docs/dsp_research/realtime_spectrum.md)."""

    REFERENCE_RATE: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
    LONG_LENGTH: int = 8192
    SHORT_LENGTH: int = 2048
    BLEND_START_HZ: float = 1131.0
    BLEND_OCTAVES: float = 1.0
    BANDS_PER_OCTAVE: int = 12
    REFERENCE_HZ: float = 1000.0
    LOWEST_HZ: float = 20.0
    HIGHEST_HZ: float = 20000.0
    FLOOR_DB: float = DspBaseConstants.SILENCE_DBFS
    CEILING_DB: float = 24.0
    MIN_POWER: float = DspPrimitiveConstants.EPSILON  # the power of SILENCE_DBFS

    def __init__(self, sample_rate: int) -> None:
        """Prepare both lengths for the sample rate."""
        try:
            if sample_rate <= 0:
                raise ValueError("sample_rate must be positive")
            self.__m_centers_hz: np.ndarray = self.c_Centers(sample_rate)
            octaves_up = np.log2(self.__m_centers_hz / self.BLEND_START_HZ) / self.BLEND_OCTAVES
            short_share = np.clip(octaves_up, 0.0, 1.0)
            self.__m_long_bands: slice = slice(0, int(np.sum(short_share < 1.0)))
            self.__m_short_bands: slice = slice(int(np.sum(short_share <= 0.0)), None)
            self.__m_short_share: np.ndarray = short_share[self.__m_short_bands]
            self.__m_long_share: np.ndarray = 1.0 - short_share[self.__m_long_bands]
            self.__m_long: BandPowerAnalyzer = BandPowerAnalyzer(
                self.c_ScaledLength(self.LONG_LENGTH, sample_rate),
                sample_rate,
                self.__m_centers_hz[self.__m_long_bands],
            )
            self.__m_short: BandPowerAnalyzer = BandPowerAnalyzer(
                self.c_ScaledLength(self.SHORT_LENGTH, sample_rate),
                sample_rate,
                self.__m_centers_hz[self.__m_short_bands],
            )
            self.__m_long_powers: np.ndarray = np.zeros(self.__m_long_share.shape[0])
            self.__m_short_powers: np.ndarray = np.zeros(self.__m_short_share.shape[0])
        except Exception as exc:
            raise RuntimeError(f"Failed initializing BlendedBandAnalyzer: {exc}") from exc
        finally:
            pass

    @classmethod
    def c_Centers(cls, sample_rate: int) -> np.ndarray:
        """Return the band centres whose upper edge stays below half the sample rate."""
        try:
            ratio = BandPowerAnalyzer.OCTAVE_RATIO
            # Whole band steps from the reference that enclose LOWEST_HZ..HIGHEST_HZ.
            limits_hz = np.array([cls.LOWEST_HZ, cls.HIGHEST_HZ])
            limit_steps = np.log(limits_hz / cls.REFERENCE_HZ) / np.log(ratio)
            limit_steps *= cls.BANDS_PER_OCTAVE
            steps = np.arange(int(np.floor(limit_steps[0])), int(np.ceil(limit_steps[1])) + 1)
            centers = cls.REFERENCE_HZ * ratio ** (steps / cls.BANDS_PER_OCTAVE)
            upper_edges = centers * ratio ** (BandPowerAnalyzer.BAND_WIDTH_OCTAVES / 2.0)
            in_range = (centers >= cls.LOWEST_HZ) & (centers <= cls.HIGHEST_HZ)
            return np.asarray(centers[in_range & (upper_edges <= sample_rate / 2.0)])
        except Exception as exc:
            raise RuntimeError("Band centres cannot be computed") from exc
        finally:
            pass

    @classmethod
    def c_ScaledLength(cls, length: int, sample_rate: int) -> int:
        """Return the power of two that lasts about as long as length does at 48 kHz."""
        try:
            return int(2 ** round(float(np.log2(length * sample_rate / cls.REFERENCE_RATE))))
        except Exception as exc:
            raise RuntimeError("FFT length cannot be computed") from exc
        finally:
            pass

    def m_get_centers_hz(self) -> np.ndarray:
        """Return the centre frequency of every band."""
        try:
            return self.__m_centers_hz
        except Exception:
            return np.empty(0)
        finally:
            pass

    def m_get_history_length(self) -> int:
        """Return how many of the newest samples one analysis needs."""
        try:
            return self.__m_long.m_get_length()
        except Exception:
            return 0
        finally:
            pass

    def m_analyze_into(self, samples: np.ndarray, levels_db: np.ndarray) -> int:
        """Write the band levels of the newest samples (0 dB = full-scale sine).

        Returns the band count. Raises when the levels cannot be measured.
        """
        try:
            if levels_db.shape != self.__m_centers_hz.shape:
                raise ValueError(f"levels has {levels_db.shape}, not {self.__m_centers_hz.shape}")
            if self.__m_long_powers.shape[0] > 0:
                self.__m_long.m_analyze_into(samples, self.__m_long_powers)
            if self.__m_short_powers.shape[0] > 0:
                self.__m_short.m_analyze_into(samples, self.__m_short_powers)
            levels_db.fill(0.0)
            levels_db[self.__m_long_bands] += self.__m_long_share * self.__m_long_powers
            levels_db[self.__m_short_bands] += self.__m_short_share * self.__m_short_powers
            DspUnitConverter.s_PowerToDbInto(
                levels_db, levels_db, self.MIN_POWER, self.FLOOR_DB, self.CEILING_DB
            )
            return int(levels_db.shape[0])
        except Exception as exc:
            raise RuntimeError(f"Band levels cannot be measured: {exc}") from exc
        finally:
            pass
