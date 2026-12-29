"""Per-hop one-pole smoother for P(speech): alpha = 1 - exp(-hop_ms / smooth_ms)."""

import math

from src.dsp_math import DspUnitConverter


class SpeechProbabilitySmoother:
    """Exponential smoothing of the detector output at the hop rate; NaN never poisons it."""

    def __init__(self) -> None:
        """Start as a pass-through at p = 0."""
        try:
            self.__m_alpha: float = 1.0
            self.__m_value: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechProbabilitySmoother") from exc
        finally:
            pass

    def m_configure(self, smooth_ms: float, hop_ms: float) -> bool:
        """Derive alpha from the time constant and hop; smooth_ms <= 0 means pass-through."""
        try:
            if smooth_ms <= 0.0 or hop_ms <= 0.0:
                self.__m_alpha = 1.0
            else:
                self.__m_alpha = 1.0 - DspUnitConverter.s_StepToCoeff(hop_ms, smooth_ms)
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
            if self.__m_alpha >= 1.0:
                self.__m_value = clamped_probability
            else:
                self.__m_value += self.__m_alpha * (clamped_probability - self.__m_value)
            return self.__m_value
        except Exception:
            return self.__m_value
        finally:
            pass

    def m_get_value(self) -> float:
        """Return the last smoothed probability."""
        try:
            return self.__m_value
        except Exception:
            return 0.0
        finally:
            pass

    def m_reset(self, p0: float) -> bool:
        """Restart from p0 (clamped to [0, 1])."""
        try:
            self.__m_value = min(1.0, max(0.0, p0)) if math.isfinite(p0) else 0.0
            return True
        except Exception:
            return False
        finally:
            pass
