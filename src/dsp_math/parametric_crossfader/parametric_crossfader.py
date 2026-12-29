"""Configurable-length equal-gain crossfade with pre-allocated ramp and scratch."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.parametric_crossfader.enums import FadeCurve
from src.dsp_math.scratch_buffer import ScratchBuffer


class ParametricCrossfader:
    """Blend an outgoing signal into an incoming one with gains that always sum to 1."""

    def __init__(
        self,
        sample_rate: int,
        fade_ms: float,
        max_block: int,
        curve: FadeCurve = FadeCurve.LINEAR,
        sample_type: type[np.floating] = np.float64,
    ) -> None:
        """Pre-allocate the fade ramp and blend scratch for sample_rate, fade_ms and max_block.

        Give the sample_type of the blended signals where a blend must not allocate: NumPy takes
        a conversion buffer per call otherwise.
        """
        try:
            self.__m_sample_type: type[np.floating] = sample_type
            self.__m_curve: FadeCurve = curve
            self.__m_fade_len: int = 1
            self.__m_pos: int = 0
            self.__m_active: bool = False
            self.__m_one_minus_w: np.ndarray = np.zeros(1, dtype=sample_type)
            self.__m_scratch: np.ndarray = np.zeros(max(1, max_block), dtype=sample_type)
            if not self.m_configure(sample_rate, fade_ms):
                raise ValueError(f"Invalid rate {sample_rate} or fade time {fade_ms} ms")
        except Exception as exc:
            raise RuntimeError("Failed to initialize ParametricCrossfader") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, fade_ms: float) -> bool:
        """Rebuild the ramp for sample_rate and fade_ms; cancels any running fade."""
        try:
            rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            if not math.isfinite(fade_ms):
                return False
            length = max(1, DspUnitConverter.s_MsToSamples(fade_ms, rate))
            if self.__m_curve == FadeCurve.RAISED_COSINE:
                angle = np.arange(length, dtype=np.float64) * (math.pi / max(1, length - 1))
                ramp = DspConstants.HALF * (DspConstants.UNITY + np.cos(angle))
            else:
                steps = np.arange(1, length + 1, dtype=np.float64) / float(length)
                ramp = DspConstants.UNITY - steps
            self.__m_one_minus_w = ramp.astype(self.__m_sample_type)
            self.__m_fade_len = length
            self.__m_pos = 0
            self.__m_active = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Arm a fresh fade starting at its first sample."""
        try:
            self.__m_pos = 0
            self.__m_active = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a fade is in progress."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_blend_into(
        self, old_buf: np.ndarray, new_buf: np.ndarray, dst: np.ndarray, count: int
    ) -> int:
        """Write new + (old - new) * (1 - w) into dst[:count]; return samples left in the fade."""
        try:
            if count <= 0 or old_buf is None or new_buf is None or dst is None:
                return self.__m_fade_len - self.__m_pos if self.__m_active else 0
            if not self.__m_active:
                if dst is not new_buf:
                    np.copyto(dst[:count], new_buf[:count], casting="unsafe")
                return 0
            faded = min(count, self.__m_fade_len - self.__m_pos)
            self.__m_scratch = ScratchBuffer.s_Ensure(self.__m_scratch, faded)
            tmp = self.__m_scratch[:faded]
            np.subtract(old_buf[:faded], new_buf[:faded], out=tmp, casting="unsafe")
            np.multiply(tmp, self.__m_one_minus_w[self.__m_pos : self.__m_pos + faded], out=tmp)
            np.add(new_buf[:faded], tmp, out=dst[:faded], casting="unsafe")
            if count > faded and dst is not new_buf:
                np.copyto(dst[faded:count], new_buf[faded:count], casting="unsafe")
            self.__m_pos += faded
            if self.__m_pos >= self.__m_fade_len:
                self.__m_active = False
                self.__m_pos = 0
                return 0
            return self.__m_fade_len - self.__m_pos
        except Exception as exc:
            raise RuntimeError("ParametricCrossfader.m_blend_into failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Cancel any running fade."""
        try:
            self.__m_active = False
            self.__m_pos = 0
            return True
        except Exception:
            return False
        finally:
            pass
