"""Mixes the delayed microphone with the clean voice, without clicks when one of them drops out."""

import numpy as np

from src.dsp_math import DspUnitConverter, ParameterSmoother, ScratchBuffer
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C


class DryWetMixer:
    """Normal: g * dry + (1 - g) * wet. Without wet: the fail policy (dry or silence).

    The clean voice fades in over 10 ms. When it disappears there is nothing left to fade out, so
    the jump is measured and faded out instead (an offset that decays over 10 ms).
    """

    def __init__(self, sample_rate: int, block: int) -> None:
        """Pre-allocate for block samples."""
        try:
            self.__m_fade: int = 1
            self.__m_mute: bool = False
            self.__m_gain: ParameterSmoother = ParameterSmoother(
                self.s_DryGain(C.DEFAULT_LIMIT_DB), sample_rate, C.LIMIT_SMOOTH_MS
            )
            self.__m_presence: float = 0.0
            self.__m_last: float = 0.0
            self.__m_offset: float = 0.0
            self.__m_offset_left: int = 0
            self.__m_declick: bool = False
            self.__m_steps: np.ndarray = np.zeros(0, np.float32)
            self.__m_ramp: np.ndarray = np.zeros(0, np.float32)
            self.__m_clean: np.ndarray = np.zeros(0, np.float32)
            self.__m_policy: np.ndarray = np.zeros(0, np.float32)
            self.m_configure(sample_rate)
            self.__m_ensure(block)
        except Exception as exc:
            raise RuntimeError("Failed to initialize DryWetMixer") from exc
        finally:
            pass

    @staticmethod
    def s_DryGain(limit_db: float) -> float:
        """Return how much microphone stays: 10^(-limit/20), and nothing at the maximum."""
        try:
            if limit_db >= C.MAX_LIMIT_DB:
                return 0.0
            return float(DspUnitConverter.s_DbToLinear(-limit_db))
        except Exception:
            return 0.0
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the fade lengths for a sample rate."""
        try:
            self.__m_fade = max(1, round(C.FADE_MS * sample_rate / 1000.0))
            self.__m_gain.m_configure(sample_rate, C.LIMIT_SMOOTH_MS)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def __m_ensure(self, n: int) -> bool:
        """Grow the scratch arrays only when a block is larger than ever before."""
        try:
            if self.__m_steps.shape[0] < n:
                self.__m_steps = np.arange(1, n + 1, dtype=np.float32)
            self.__m_ramp = ScratchBuffer.s_Ensure(self.__m_ramp, n)
            self.__m_clean = ScratchBuffer.s_Ensure(self.__m_clean, n)
            self.__m_policy = ScratchBuffer.s_Ensure(self.__m_policy, n)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_limit_db(self, limit_db: float, immediate: bool = False) -> bool:
        """Set how far noise is reduced; ramped unless immediate."""
        try:
            return self.__m_gain.m_set_target(self.s_DryGain(limit_db), immediate)
        except Exception:
            return False
        finally:
            pass

    def m_set_mute(self, mute: bool) -> bool:
        """Choose silence (True) or the microphone (False) while the clean voice is missing."""
        try:
            self.__m_mute = mute
            self.__m_declick = self.__m_declick or self.__m_presence < 1.0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_hold(self, last_sample: float) -> bool:
        """Something else played last; join it without a click at the next block."""
        try:
            self.__m_last = last_sample
            self.__m_presence = 0.0
            self.__m_offset_left = 0
            self.__m_declick = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_request_declick(self) -> bool:
        """The delay is about to jump; hide the step at the next block."""
        try:
            self.__m_declick = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Start silent, without the clean voice."""
        try:
            self.__m_presence = 0.0
            self.__m_last = 0.0
            self.__m_offset_left = 0
            self.__m_declick = False
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_mix_clean(self, dry: np.ndarray, wet: np.ndarray, out: np.ndarray, n: int) -> bool:
        """out = clean mix, blended with the policy while the clean voice fades in."""
        try:
            gain = self.__m_ramp[:n]
            clean = self.__m_clean[:n]
            self.__m_gain.m_fill_ramp(gain, n)
            np.subtract(dry[:n], wet[:n], out=clean)
            np.multiply(clean, gain, out=clean)
            np.add(clean, wet[:n], out=clean)
            if self.__m_presence >= 1.0:
                np.copyto(out[:n], clean)
                return True
            np.multiply(self.__m_steps[:n], 1.0 / self.__m_fade, out=gain)
            np.add(gain, self.__m_presence, out=gain)
            np.minimum(gain, 1.0, out=gain)
            self.__m_presence = float(gain[n - 1])
            policy = self.__m_policy[:n]
            np.subtract(clean, policy, out=clean)
            np.multiply(clean, gain, out=clean)
            np.add(policy, clean, out=out[:n])
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer mix failed") from exc
        finally:
            pass

    def __m_apply_offset(self, out: np.ndarray, start: int, n: int) -> bool:
        """Join out[start] to the sample played before it and let the difference decay."""
        try:
            if self.__m_declick:
                self.__m_offset = self.__m_last - float(out[start])
                self.__m_offset_left = self.__m_fade
                self.__m_declick = False
            count = min(n - start, self.__m_offset_left)
            if count > 0:
                ramp = self.__m_ramp[:count]
                np.subtract(self.__m_offset_left + 1.0, self.__m_steps[:count], out=ramp)
                np.multiply(ramp, self.__m_offset / self.__m_fade, out=ramp)
                np.add(out[start : start + count], ramp, out=out[start : start + count])
                self.__m_offset_left -= count
            self.__m_last = float(out[n - 1])
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer declick failed") from exc
        finally:
            pass

    def m_mix_into(
        self, dry_delayed: np.ndarray, wet: np.ndarray, wet_valid: int, out: np.ndarray, n: int
    ) -> bool:
        """Write n samples; only the first wet_valid samples of wet exist."""
        try:
            self.__m_ensure(n)
            valid = max(0, min(wet_valid, n))
            if self.__m_mute:
                self.__m_policy[:n] = 0.0
            else:
                np.copyto(self.__m_policy[:n], dry_delayed[:n])
            if valid > 0:
                self.__m_mix_clean(dry_delayed, wet, out, valid)
                self.__m_apply_offset(out, 0, valid)
            if valid < n:
                np.copyto(out[valid:n], self.__m_policy[valid:n])
                if self.__m_presence > 0.0:
                    self.__m_presence = 0.0
                    self.__m_declick = True
                self.__m_apply_offset(out, valid, n)
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer.m_mix_into failed") from exc
        finally:
            pass
