"""The seven network outputs in real units."""

import math

import numpy as np

from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K


class FormantDecision:
    """Activate as a probability, base (lower edge) and range (width) of three formants in Hz."""

    def __init__(self) -> None:
        """Start closed, with every band in the middle of its limits."""
        try:
            self.m_activate_probability: float = 0.0
            self.m_base_hz: np.ndarray = np.zeros(K.FORMANT_COUNT, dtype=np.float64)
            self.m_range_hz: np.ndarray = np.zeros(K.FORMANT_COUNT, dtype=np.float64)
            self.m_update(np.zeros(K.OUTPUT_COUNT))
            self.m_activate_probability = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantDecision") from exc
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

    def m_update(self, raw: np.ndarray) -> bool:
        """Take activate, then base and range of formant 1, 2 and 3; False on bad values."""
        try:
            if raw.shape[0] < K.OUTPUT_COUNT or not np.isfinite(raw[: K.OUTPUT_COUNT]).all():
                return False
            self.m_activate_probability = 1.0 / (1.0 + math.exp(-K.LOGIT_GAIN * float(raw[0])))
            for formant in range(K.FORMANT_COUNT):
                base = FormantDecision.s_ToHz(
                    float(raw[1 + 2 * formant]), K.BASE_LIMITS_HZ[formant]
                )
                width = FormantDecision.s_ToHz(
                    float(raw[2 + 2 * formant]), K.RANGE_LIMITS_HZ[formant]
                )
                self.m_base_hz[formant] = base
                self.m_range_hz[formant] = min(width, K.MAX_EDGE_HZ - base)
            return True
        except Exception:
            return False
        finally:
            pass
