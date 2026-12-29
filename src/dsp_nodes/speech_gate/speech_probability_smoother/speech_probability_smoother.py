"""Per-hop one-pole smoother for P(speech): keep = exp(-hop_ms / smooth_ms)."""

import math

from src.dsp_math import DspUnitConverter, OnePoleSmoother


class SpeechProbabilitySmoother:
    """Exponential smoothing of the detector output at the hop rate; NaN never poisons it."""

    def __init__(self) -> None:
        """Start as a pass-through at p = 0."""
        try:
            self.__m_keep: float = 0.0  # share of the previous value
            self.__m_value: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechProbabilitySmoother") from exc
        finally:
            pass

    def m_configure(self, smooth_ms: float, hop_ms: float) -> bool:
        """Derive the coefficient from time constant and hop; smooth_ms <= 0: pass-through."""
        try:
            if smooth_ms <= 0.0 or hop_ms <= 0.0:
                self.__m_keep = 0.0
            else:
                self.__m_keep = DspUnitConverter.s_StepToCoeff(hop_ms, smooth_ms)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_step(self, raw_probability: float) -> float:
        """Advance one hop; non-finite input keeps the previous value; output in [0, 1]."""
        try:
            if not math.isfinite(raw_probability):
                return self.__m_value
            clamped_probability = min(max(raw_probability, 0.0), 1.0)
            self.__m_value = OnePoleSmoother.s_Blend(
                self.__m_value, clamped_probability, self.__m_keep
            )
            return self.__m_value
        except Exception as exc:
            raise RuntimeError("Smoothing the speech probability failed") from exc
        finally:
            pass

    def m_reset(self, start_probability: float) -> bool:
        """Restart from start_probability (clamped to [0, 1])."""
        try:
            usable = math.isfinite(start_probability)
            self.__m_value = min(1.0, max(0.0, start_probability)) if usable else 0.0
            return True
        except Exception:
            return False
        finally:
            pass
