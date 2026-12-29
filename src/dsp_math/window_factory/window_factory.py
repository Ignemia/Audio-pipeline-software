"""Analysis/synthesis window and fade curve generation."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_primitive_constants import DspPrimitiveConstants


class WindowFactory:
    """Window builders used by STFT processors and the raised-cosine curve of the fades."""

    @staticmethod
    def s_HannPeriodic(length: int) -> np.ndarray:
        """Periodic Hann window of the given length (DFT-even)."""
        try:
            if length <= 0:
                return np.empty(0, dtype=np.float64)
            return np.hanning(length + 1)[:-1]
        except Exception as exc:
            raise RuntimeError("WindowFactory.s_HannPeriodic failed") from exc
        finally:
            pass

    @staticmethod
    def s_RaisedCosineFall(length: int) -> np.ndarray:
        """Fade-out gains from one to zero, both included, with no kink at either end."""
        try:
            if length <= 0:
                return np.empty(0, dtype=np.float64)
            angle = np.arange(length, dtype=np.float64) * (math.pi / max(1, length - 1))
            return DspConstants.HALF * (DspConstants.UNITY + np.cos(angle))
        except Exception as exc:
            raise RuntimeError("WindowFactory.s_RaisedCosineFall failed") from exc
        finally:
            pass

    @staticmethod
    def s_KaiserAt(times: np.ndarray, half_width: float, beta: float) -> np.ndarray:
        """Return the Kaiser window at any times; zero further than half_width from the centre."""
        try:
            arg = np.clip(
                DspConstants.UNITY - np.square(times / half_width),
                DspConstants.ZERO,
                DspConstants.UNITY,
            )
            i0_beta = float(np.i0(beta))
            return np.where(
                np.abs(times) <= half_width,
                np.i0(beta * np.sqrt(arg)) / max(DspPrimitiveConstants.EPSILON, i0_beta),
                DspConstants.ZERO,
            )
        except Exception as exc:
            raise RuntimeError("WindowFactory.s_KaiserAt failed") from exc
        finally:
            pass

    @staticmethod
    def s_VorbisPower(length: int) -> np.ndarray:
        """Vorbis window; its square and the square half a window later add up to one."""
        try:
            if length <= 0:
                return np.empty(0, dtype=np.float64)
            ramp = np.sin(np.pi * (np.arange(length) + 0.5) / length)
            return np.sin(0.5 * np.pi * ramp * ramp)
        except Exception as exc:
            raise RuntimeError("WindowFactory.s_VorbisPower failed") from exc
        finally:
            pass
