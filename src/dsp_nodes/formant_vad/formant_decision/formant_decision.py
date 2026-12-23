"""The fourteen network outputs in real units."""

import math

import numpy as np

from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K


class FormantDecision:
    """Open and the kinds of voice as probabilities, base and range of five formants in Hz.

    m_kind_probabilities holds speech, whisper and singing in the order of VoiceKind. Base is a
    band's lower edge, range its width.
    """

    def __init__(self) -> None:
        """Start closed, with every band in the middle of its limits."""
        try:
            self.m_open_probability: float = 0.0
            self.m_kind_probabilities: np.ndarray = np.zeros(K.KIND_COUNT, dtype=np.float64)
            self.m_base_hz: np.ndarray = np.zeros(K.FORMANT_COUNT, dtype=np.float64)
            self.m_range_hz: np.ndarray = np.zeros(K.FORMANT_COUNT, dtype=np.float64)
            self.m_update(np.zeros(K.OUTPUT_COUNT))
            self.m_close()
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantDecision") from exc
        finally:
            pass

    @staticmethod
    def s_ToProbability(value: float) -> float:
        """Map a network output in (-1, 1) to 0 to 1; 0 becomes 0.5."""
        try:
            return 1.0 / (1.0 + math.exp(-K.LOGIT_GAIN * value))
        except OverflowError:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_ToHz(value: float, limits: tuple[float, float]) -> float:
        """Map (-1, 1) to limits on a logarithmic scale, clamped at both ends."""
        try:
            low, high = limits
            position = min(1.0, max(0.0, (value + 1.0) / 2.0))
            return float(low * (high / low) ** position)
        except Exception:
            return float(limits[0])
        finally:
            pass

    def m_close(self) -> bool:
        """No voice: closed and of no kind; the bands stay."""
        try:
            self.m_open_probability = 0.0
            self.m_kind_probabilities.fill(0.0)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update(self, raw: np.ndarray) -> bool:
        """Take open, the three kinds, then base and range of formants 1 to 5; False if bad."""
        try:
            if raw.shape[0] < K.OUTPUT_COUNT or not np.isfinite(raw[: K.OUTPUT_COUNT]).all():
                return False
            self.m_open_probability = FormantDecision.s_ToProbability(float(raw[K.OPEN]))
            for kind in range(K.KIND_COUNT):
                self.m_kind_probabilities[kind] = FormantDecision.s_ToProbability(
                    float(raw[K.OPEN + 1 + kind])
                )
            for formant in range(K.FORMANT_COUNT):
                place = K.BAND_FIRST + 2 * formant
                base = FormantDecision.s_ToHz(float(raw[place]), K.BASE_LIMITS_HZ[formant])
                width = FormantDecision.s_ToHz(float(raw[place + 1]), K.RANGE_LIMITS_HZ[formant])
                self.m_base_hz[formant] = base
                self.m_range_hz[formant] = min(width, K.MAX_EDGE_HZ - base)
            return True
        except Exception:
            return False
        finally:
            pass
