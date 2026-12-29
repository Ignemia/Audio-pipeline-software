"""Model-free fallback detector: voice-band tonality x SNR above a tracked floor."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspUnitConverter,
    FftEngine,
    SampleSanitizer,
    SubWindowMinimum,
    WindowFactory,
)
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class HeuristicVadRunner(VadModelRunner):
    """Pseudo-probability p = tonality(SFM, 300-3400 Hz) * snr_term(band power vs floor).

    Voiced speech is harmonic (low spectral flatness) and louder than the ambient floor;
    stationary noise and keyboard clicks are flat. Whispers are unvoiced and therefore
    under-detected (documented limitation; use a neural backend for whispers).
    """

    def __init__(self) -> None:
        """Pre-compute the analysis window and voice-band bin range."""
        try:
            n_fft = SpeechGateConstants.HEURISTIC_FFT_SIZE
            hop = SpeechGateConstants.HEURISTIC_HOP_SAMPLES
            bin_hz = SpeechGateConstants.MODEL_SAMPLE_RATE / n_fft
            self.__m_lo: int = math.ceil(SpeechGateConstants.HEURISTIC_BAND_LO_HZ / bin_hz)
            self.__m_hi: int = math.floor(SpeechGateConstants.HEURISTIC_BAND_HI_HZ / bin_hz) + 1
            self.__m_window: np.ndarray = WindowFactory.s_HannPeriodic(hop).astype(np.float32)
            self.__m_frame: np.ndarray = np.zeros(n_fft, dtype=np.float32)
            self.__m_band: np.ndarray = np.zeros(self.__m_hi - self.__m_lo, dtype=np.float64)
            self.__m_floor: SubWindowMinimum = SubWindowMinimum(1)
            self.__m_power: np.ndarray = np.zeros(1, dtype=np.float32)
            self.__m_primed: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize HeuristicVadRunner") from exc
        finally:
            pass

    def m_get_backend_id(self) -> VadBackendId:
        """Return HEURISTIC."""
        try:
            return VadBackendId.HEURISTIC
        except Exception:
            return VadBackendId.HEURISTIC
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return 16000."""
        try:
            return SpeechGateConstants.MODEL_SAMPLE_RATE
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms)."""
        try:
            return SpeechGateConstants.HEURISTIC_HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return 20 ms."""
        try:
            return (
                DspBaseConstants.MS_PER_SEC
                * SpeechGateConstants.HEURISTIC_HOP_SAMPLES
                / SpeechGateConstants.MODEL_SAMPLE_RATE
            )
        except Exception:
            return 0.0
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

    def m_supports_singing(self) -> bool:
        """No singing head."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Score one 320-sample hop into out[0]; out[1] = NaN."""
        try:
            n = SpeechGateConstants.HEURISTIC_HOP_SAMPLES
            frame = self.__m_frame
            np.multiply(hop[:n], self.__m_window, out=frame[:n])
            frame[n:] = 0.0
            SampleSanitizer.s_SanitizeInto(frame, frame)
            spec = FftEngine.s_Rfft(frame)
            band = self.__m_band
            np.abs(spec[self.__m_lo : self.__m_hi], out=band)
            np.square(band, out=band)
            power = float(np.mean(band))
            out[1] = math.nan
            if power <= SpeechGateConstants.HEURISTIC_SILENCE_POWER:
                out[0] = 0.0
                return True
            tonal = self.__m_tonality(band, power)
            snr = self.__m_snr_term(power)
            out[0] = min(1.0, max(0.0, tonal * snr))
            return True
        except Exception:
            out[0] = 0.0
            out[1] = math.nan
            return False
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
        except Exception:
            return 0.0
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
        except Exception:
            return 0.0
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
