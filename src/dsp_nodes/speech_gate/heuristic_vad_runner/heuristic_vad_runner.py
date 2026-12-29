"""Model-free fallback detector: voice-band tonality x SNR above a tracked floor."""

import math
from typing import ClassVar

import numpy as np

from src.dsp_math import (
    DspUnitConverter,
    FftEngine,
    SampleSanitizer,
    SubWindowMinimum,
    WindowFactory,
)
from src.dsp_nodes.speech_gate.enums import VadBackendId, VadOutputColumn
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class HeuristicVadRunner(VadModelRunner):
    """Pseudo-probability p = tonality(SFM, 300-3400 Hz) * snr_term(band power vs floor).

    Voiced speech is harmonic (low spectral flatness) and louder than the ambient floor;
    stationary noise and keyboard clicks are flat. Whispers are unvoiced and therefore
    under-detected (documented limitation; use a neural backend for whispers).
    """

    BACKEND_ID: ClassVar[VadBackendId] = VadBackendId.HEURISTIC
    HOP_SAMPLES: ClassVar[int] = SpeechGateConstants.HEURISTIC_HOP_SAMPLES

    def __init__(self) -> None:
        """Pre-compute the analysis window and voice-band bin range."""
        try:
            n_fft = SpeechGateConstants.HEURISTIC_FFT_SIZE
            hop = SpeechGateConstants.HEURISTIC_HOP_SAMPLES
            bin_hz = SpeechGateConstants.MODEL_SAMPLE_RATE / n_fft
            self.__m_first_bin: int = math.ceil(SpeechGateConstants.HEURISTIC_BAND_LO_HZ / bin_hz)
            top_hz = SpeechGateConstants.HEURISTIC_BAND_HI_HZ
            self.__m_end_bin: int = math.floor(top_hz / bin_hz) + 1
            self.__m_window: np.ndarray = WindowFactory.s_HannPeriodic(hop).astype(np.float32)
            self.__m_frame: np.ndarray = np.zeros(n_fft, dtype=np.float32)
            band_bins = self.__m_end_bin - self.__m_first_bin
            self.__m_band: np.ndarray = np.zeros(band_bins, dtype=np.float64)
            self.__m_floor: SubWindowMinimum = SubWindowMinimum(1)
            self.__m_power: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_primed: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize HeuristicVadRunner") from exc
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Always ready: needs no model file and no onnxruntime."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Score one 320-sample hop into out[0]; out[1] = NaN."""
        try:
            hop_samples = SpeechGateConstants.HEURISTIC_HOP_SAMPLES
            frame = self.__m_frame
            np.multiply(hop[:hop_samples], self.__m_window, out=frame[:hop_samples])
            frame[hop_samples:] = 0.0
            SampleSanitizer.s_SanitizeInto(frame, frame)
            spectrum = FftEngine.s_Rfft(frame)
            band = self.__m_band
            np.abs(spectrum[self.__m_first_bin : self.__m_end_bin], out=band)
            np.square(band, out=band)
            power = float(np.mean(band))
            out[VadOutputColumn.SINGING] = math.nan
            if power <= SpeechGateConstants.HEURISTIC_SILENCE_POWER:
                out[VadOutputColumn.SPEECH] = 0.0
                return True
            tonal = self.__m_tonality(band, power)
            snr = self.__m_snr_term(power)
            out[VadOutputColumn.SPEECH] = min(1.0, max(0.0, tonal * snr))
            return True
        except Exception as exc:
            raise RuntimeError(f"Heuristic detection failed: {exc}") from exc
        finally:
            pass

    def __m_tonality(self, band: np.ndarray, power: float) -> float:
        """Map spectral flatness (geometric / arithmetic mean) to [0, 1] tonality."""
        try:
            band += SpeechGateConstants.POWER_EPS
            np.log(band, out=band)
            sfm = math.exp(float(np.mean(band))) / (power + SpeechGateConstants.POWER_EPS)
            span = SpeechGateConstants.HEURISTIC_SFM_NOISE - SpeechGateConstants.HEURISTIC_SFM_TONAL
            return min(1.0, max(0.0, (SpeechGateConstants.HEURISTIC_SFM_NOISE - sfm) / span))
        except Exception as exc:
            raise RuntimeError("Measuring the tonality failed") from exc
        finally:
            pass

    def __m_snr_term(self, power: float) -> float:
        """Map band power above the sub-window minimum floor to [0, 1]."""
        try:
            self.__m_power[0] = power
            if not self.__m_primed:
                self.__m_floor.m_prime(self.__m_power)
                self.__m_primed = True
            else:
                self.__m_floor.m_update(
                    self.__m_power, SpeechGateConstants.HEURISTIC_FLOOR_SUBWINDOW_HOPS
                )
            floor = float(self.__m_floor.m_get_minimum()[0])
            snr_db = DspUnitConverter.s_PowerRatioToDb(
                (power + SpeechGateConstants.POWER_EPS) / (floor + SpeechGateConstants.POWER_EPS)
            )
            span = SpeechGateConstants.HEURISTIC_SNR_HI_DB - SpeechGateConstants.HEURISTIC_SNR_LO_DB
            return min(1.0, max(0.0, (snr_db - SpeechGateConstants.HEURISTIC_SNR_LO_DB) / span))
        except Exception as exc:
            raise RuntimeError("Comparing with the noise floor failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the noise floor."""
        try:
            self.__m_floor.m_reset()
            self.__m_primed = False
            return True
        except Exception:
            return False
        finally:
            pass
