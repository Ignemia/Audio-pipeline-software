"""Mixes a delayed input with its processed version, without clicks when that one drops out."""

import numpy as np

from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.parameter_smoother import ParameterSmoother
from src.dsp_math.scratch_buffer import ScratchBuffer


class DryWetMixer:
    """Normal: g * dry + (1 - g) * wet. Without wet: the fail policy (dry or silence).

    The processed signal fades in over 10 ms. When it disappears there is nothing left to fade out,
    so the jump is measured and faded out instead (an offset that decays over 10 ms).
    """

    FADE_MS: float = 10.0
    GAIN_SMOOTH_MS: float = 20.0

    def __init__(self, sample_rate: int, block: int, dry_gain: float = 0.0) -> None:
        """Pre-allocate for block samples; dry_gain is how much input stays in the mix."""
        try:
            self.__m_fade: int = 1
            self.__m_mute: bool = False
            self.__m_gain: ParameterSmoother = ParameterSmoother(
                dry_gain, sample_rate, self.GAIN_SMOOTH_MS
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

    def m_configure(self, sample_rate: int) -> bool:
        """Set the fade lengths for a sample rate."""
        try:
            self.__m_fade = max(1, DspUnitConverter.s_MsToSamples(self.FADE_MS, sample_rate))
            self.__m_gain.m_configure(sample_rate, self.GAIN_SMOOTH_MS)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def __m_ensure(self, sample_count: int) -> bool:
        """Grow the scratch arrays only when a block is larger than ever before."""
        try:
            if self.__m_steps.shape[0] < sample_count:
                self.__m_steps = np.arange(1, sample_count + 1, dtype=np.float32)
            self.__m_ramp = ScratchBuffer.s_Ensure(self.__m_ramp, sample_count)
            self.__m_clean = ScratchBuffer.s_Ensure(self.__m_clean, sample_count)
            self.__m_policy = ScratchBuffer.s_Ensure(self.__m_policy, sample_count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_dry_gain(self, gain: float, immediate: bool = False) -> bool:
        """Set how much input stays in the mix, 0 to 1; ramped unless immediate."""
        try:
            return self.__m_gain.m_set_target(gain, immediate)
        except Exception:
            return False
        finally:
            pass

    def m_set_mute(self, mute: bool) -> bool:
        """Choose silence (True) or the input (False) while the processed signal is missing."""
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
        """Start silent, without the processed signal."""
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

    def __m_mix_clean(
        self, dry: np.ndarray, wet: np.ndarray, out: np.ndarray, sample_count: int
    ) -> bool:
        """out = mix, blended with the policy while the processed signal fades in."""
        try:
            gain = self.__m_ramp[:sample_count]
            clean = self.__m_clean[:sample_count]
            self.__m_gain.m_fill_ramp(gain, sample_count)
            np.subtract(dry[:sample_count], wet[:sample_count], out=clean)
            np.multiply(clean, gain, out=clean)
            np.add(clean, wet[:sample_count], out=clean)
            if self.__m_presence >= 1.0:
                np.copyto(out[:sample_count], clean)
                return True
            np.multiply(self.__m_steps[:sample_count], 1.0 / self.__m_fade, out=gain)
            np.add(gain, self.__m_presence, out=gain)
            np.minimum(gain, 1.0, out=gain)
            self.__m_presence = float(gain[sample_count - 1])
            policy = self.__m_policy[:sample_count]
            np.subtract(clean, policy, out=clean)
            np.multiply(clean, gain, out=clean)
            np.add(policy, clean, out=out[:sample_count])
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer mix failed") from exc
        finally:
            pass

    def __m_apply_offset(self, out: np.ndarray, start: int, sample_count: int) -> bool:
        """Join out[start] to the sample played before it and let the difference decay."""
        try:
            if self.__m_declick:
                self.__m_offset = self.__m_last - float(out[start])
                self.__m_offset_left = self.__m_fade
                self.__m_declick = False
            count = min(sample_count - start, self.__m_offset_left)
            if count > 0:
                ramp = self.__m_ramp[:count]
                np.subtract(self.__m_offset_left + 1.0, self.__m_steps[:count], out=ramp)
                np.multiply(ramp, self.__m_offset / self.__m_fade, out=ramp)
                np.add(out[start : start + count], ramp, out=out[start : start + count])
                self.__m_offset_left -= count
            self.__m_last = float(out[sample_count - 1])
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer declick failed") from exc
        finally:
            pass

    def m_mix_into(
        self,
        dry_delayed: np.ndarray,
        wet: np.ndarray,
        wet_valid: int,
        out: np.ndarray,
        sample_count: int,
    ) -> bool:
        """Write sample_count samples; only the first wet_valid samples of wet exist."""
        try:
            self.__m_ensure(sample_count)
            valid = max(0, min(wet_valid, sample_count))
            if self.__m_mute:
                self.__m_policy[:sample_count] = 0.0
            else:
                np.copyto(self.__m_policy[:sample_count], dry_delayed[:sample_count])
            if valid > 0:
                self.__m_mix_clean(dry_delayed, wet, out, valid)
                self.__m_apply_offset(out, 0, valid)
            if valid < sample_count:
                np.copyto(out[valid:sample_count], self.__m_policy[valid:sample_count])
                if self.__m_presence > 0.0:
                    self.__m_presence = 0.0
                    self.__m_declick = True
                self.__m_apply_offset(out, valid, sample_count)
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer.m_mix_into failed") from exc
        finally:
            pass
