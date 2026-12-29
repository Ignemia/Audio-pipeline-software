"""Mixes a delayed input with its processed version, without clicks when that one drops out."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter
from src.dsp_math.gap_level_holder import GapLevelHolder
from src.dsp_math.level_meter import LevelMeter
from src.dsp_math.parameter_smoother import ParameterSmoother
from src.dsp_math.scratch_buffer import ScratchBuffer
from src.dsp_math.step_declicker import StepDeclicker


class DryWetMixer:
    """Normal: g * dry + (1 - g) * wet. Without wet: the fail policy (dry or silence).

    The processed signal fades in over 10 ms. When it disappears there is nothing left to fade out,
    so a StepDeclicker measures the jump and fades it out instead over 10 ms.

    The dry policy plays the input at the level that GapLevelHolder gives: that of the last mix
    in a short gap, rising to the full input in a longer one.
    """

    FADE_MS: float = 10.0
    GAIN_SMOOTH_MS: float = 20.0

    def __init__(self, sample_rate: int, block: int) -> None:
        """Pre-allocate for block samples; no input stays in the mix until a dry gain is set."""
        try:
            self.__m_fade: int = 1
            self.__m_mute: bool = False
            self.__m_gain: ParameterSmoother = ParameterSmoother(
                0.0, sample_rate, self.GAIN_SMOOTH_MS
            )
            self.__m_presence: float = 0.0
            self.__m_declicker: StepDeclicker = StepDeclicker()
            self.__m_steps: np.ndarray = np.zeros(0, np.float32)
            self.__m_ramp: np.ndarray = np.zeros(0, np.float32)
            self.__m_clean: np.ndarray = np.zeros(0, np.float32)
            self.__m_policy: np.ndarray = np.zeros(0, np.float32)
            self.__m_gap_level: GapLevelHolder = GapLevelHolder()  # of the dry policy
            if not (self.m_configure(sample_rate) and self.__m_ensure(block)):
                raise ValueError(f"Invalid rate {sample_rate} or block size {block}")
        except Exception as exc:
            raise RuntimeError("Failed to initialize DryWetMixer") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Set the fade lengths for a sample rate."""
        try:
            self.__m_fade = max(1, DspUnitConverter.s_MsToSamples(self.FADE_MS, sample_rate))
            timed = self.__m_gap_level.m_configure(sample_rate)
            smoothed = self.__m_gain.m_configure(sample_rate, self.GAIN_SMOOTH_MS)
            faded = self.__m_declicker.m_configure(self.__m_fade)
            return self.m_reset() and timed and smoothed and faded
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
            return self.__m_declicker.m_ensure(sample_count)
        except Exception:
            return False
        finally:
            pass

    def m_set_dry_gain(self, gain: float) -> bool:
        """Ramp to how much input stays in the mix, 0 to 1."""
        try:
            return self.__m_gain.m_set_target(gain)
        except Exception:
            return False
        finally:
            pass

    def m_snap_dry_gain(self, gain: float) -> bool:
        """Set how much input stays in the mix, 0 to 1, at once."""
        try:
            return self.__m_gain.m_snap_to(gain)
        except Exception:
            return False
        finally:
            pass

    def m_set_mute(self, mute: bool) -> bool:
        """Choose silence (True) or the input (False) while the processed signal is missing."""
        try:
            self.__m_mute = mute
            if self.__m_presence < 1.0:
                return self.__m_declicker.m_request()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_fill_policy(self, dry: np.ndarray, start: int, stop: int, is_gap: bool) -> bool:
        """Write what plays without the processed signal; in a gap the level holds, then rises."""
        try:
            policy = self.__m_policy[start:stop]
            if self.__m_mute:
                policy.fill(DspConstants.ZERO)
                return True
            held = self.__m_gap_level.m_get_level()
            if held >= DspConstants.UNITY:
                np.copyto(policy, dry[start:stop])
                return True
            if not is_gap:
                np.multiply(dry[start:stop], np.float32(held), out=policy)
                return True
            level = self.__m_ramp[start:stop]
            self.__m_gap_level.m_advance_gap(self.__m_steps[: stop - start], level)
            np.multiply(dry[start:stop], level, out=policy)
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer policy failed") from exc
        finally:
            pass

    def m_hold(self, last_sample: float) -> bool:
        """Something else played last; join it without a click at the next block."""
        try:
            self.__m_presence = 0.0
            self.__m_gap_level.m_forget()
            return self.__m_declicker.m_hold(last_sample)
        except Exception:
            return False
        finally:
            pass

    def m_request_declick(self) -> bool:
        """The delay is about to jump; hide the step at the next block."""
        try:
            return self.__m_declicker.m_request()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Start silent, without the processed signal."""
        try:
            self.__m_presence = 0.0
            self.__m_gap_level.m_forget()
            return self.__m_declicker.m_reset()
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
            self.__m_gap_level.m_measure(
                LevelMeter.s_MeanSquare(dry, sample_count),
                LevelMeter.s_MeanSquare(clean, sample_count),
                sample_count,
            )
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
            if not self.__m_ensure(sample_count):
                raise RuntimeError("scratch buffers cannot be grown")
            valid = max(0, min(wet_valid, sample_count))
            if valid > 0:
                if self.__m_presence < 1.0:
                    self.__m_fill_policy(dry_delayed, 0, valid, is_gap=False)
                self.__m_mix_clean(dry_delayed, wet, out, valid)
                self.__m_declicker.m_apply(out, 0, valid)
            if valid < sample_count:
                if self.__m_presence > 0.0:
                    self.__m_presence = 0.0
                    self.__m_gap_level.m_begin_gap()
                    self.__m_declicker.m_request()
                self.__m_fill_policy(dry_delayed, valid, sample_count, is_gap=True)
                np.copyto(out[valid:sample_count], self.__m_policy[valid:sample_count])
                self.__m_declicker.m_apply(out, valid, sample_count)
            return True
        except Exception as exc:
            raise RuntimeError("DryWetMixer.m_mix_into failed") from exc
        finally:
            pass
