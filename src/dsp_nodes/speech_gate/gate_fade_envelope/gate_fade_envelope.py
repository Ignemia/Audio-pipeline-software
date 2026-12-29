"""Click-free raised-cosine gate gain with independent attack/release ramps."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, ScratchBuffer
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class GateFadeEnvelope:
    """phase in [0, 1] ramps linearly; g = floor + (1 - floor) * 0.5 * (1 - cos(pi * phase)).

    Once sound has run, a moved floor glides linearly to its new value over the release time.
    """

    def __init__(self, capacity: int = SpeechGateConstants.INITIAL_SCRATCH_CAPACITY) -> None:
        """Pre-allocate the ramp index used for vectorized fills."""
        try:
            self.__m_attack_step: float = 1.0
            self.__m_release_step: float = 1.0
            self.__m_floor: float = 0.0
            self.__m_floor_target: float = 0.0
            self.__m_floor_step: float = 0.0
            self.__m_has_run: bool = False
            self.__m_phase: float = 0.0
            self.__m_is_forced_closed: bool = False
            self.__m_ramp: np.ndarray = np.arange(1, capacity + 1, dtype=np.float32)
            self.__m_floor_line: np.ndarray = np.zeros(capacity, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateFadeEnvelope") from exc
        finally:
            pass

    def m_configure(
        self, sample_rate: int, attack_ms: float, release_ms: float, floor_db: float
    ) -> bool:
        """Per-sample phase steps from the ramp times; floor gain from floor_db.

        Before the first block the floor applies at once.
        """
        try:
            n_att = max(1.0, DspUnitConverter.s_MsToSampleSpan(attack_ms, sample_rate))
            n_rel = max(1.0, DspUnitConverter.s_MsToSampleSpan(release_ms, sample_rate))
            self.__m_attack_step = 1.0 / n_att
            self.__m_release_step = 1.0 / n_rel
            self.__m_floor_target = DspUnitConverter.s_DbToLinear(floor_db)
            if not self.__m_has_run:
                self.__m_floor = self.__m_floor_target
            self.__m_floor_step = (self.__m_floor_target - self.__m_floor) / n_rel
            return True
        except Exception:
            return False
        finally:
            pass

    def m_ensure_capacity(self, sample_count: int) -> bool:
        """Grow the ramp index; runs every block and allocates only for a larger block."""
        try:
            if self.__m_ramp.shape[0] < sample_count:
                grown = ScratchBuffer.s_Ensure(self.__m_ramp, sample_count)
                grown[:] = np.arange(1, grown.shape[0] + 1, dtype=np.float32)
                self.__m_ramp = grown
                self.__m_floor_line = ScratchBuffer.s_Ensure(self.__m_floor_line, sample_count)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_fill_gain(self, gain: np.ndarray, sample_count: int, target_open: bool) -> int:
        """Write sample_count gains toward target_open, or closing while forced closed."""
        try:
            if self.__m_is_forced_closed:
                target_open = False
            self.__m_has_run = True
            start_phase = self.__m_phase
            if start_phase >= 1.0:
                self.__m_floor = self.__m_floor_target  # not heard while the gate is open
            is_target_reached = start_phase >= 1.0 if target_open else start_phase <= 0.0
            if is_target_reached:
                if self.m_is_floor_gliding():
                    np.copyto(gain[:sample_count], self.__m_glide_floor(sample_count))
                else:
                    gain[:sample_count] = self.m_get_gain()
                self.__m_clear_force_if_closed()
                return sample_count
            self.m_ensure_capacity(sample_count)
            out = gain[:sample_count]
            step = self.__m_attack_step if target_open else -self.__m_release_step
            np.multiply(self.__m_ramp[:sample_count], step, out=out)
            out += start_phase
            np.clip(out, 0.0, 1.0, out=out)
            self.__m_phase = min(1.0, max(0.0, start_phase + step * sample_count))
            out *= math.pi
            np.cos(out, out=out)
            if self.m_is_floor_gliding():  # the same formula: 1 - (1 - floor) * (1 - shape)
                floors = self.__m_glide_floor(sample_count)
                np.subtract(1.0, floors, out=floors)
                out += 1.0
                out *= 0.5
                out *= floors
                np.subtract(1.0, out, out=out)
            else:
                np.subtract(1.0, out, out=out)
                out *= 0.5 * (1.0 - self.__m_floor)
                out += self.__m_floor
            self.__m_clear_force_if_closed()
            return sample_count
        except Exception:
            gain[:sample_count] = self.m_get_gain()
            return sample_count
        finally:
            pass

    def __m_glide_floor(self, sample_count: int) -> np.ndarray:
        """Move the floor on; return a view of its value at every sample."""
        try:
            self.m_ensure_capacity(sample_count)
            line = self.__m_floor_line[:sample_count]
            step, target = self.__m_floor_step, self.__m_floor_target
            np.multiply(self.__m_ramp[:sample_count], step, out=line)
            line += self.__m_floor
            limit = np.minimum if step > 0.0 else np.maximum
            limit(line, target, out=line)
            moved = self.__m_floor + step * sample_count
            self.__m_floor = min(moved, target) if step > 0.0 else max(moved, target)
            return line
        except Exception as exc:
            raise RuntimeError("The floor of the gate did not glide") from exc
        finally:
            pass

    def m_is_floor_gliding(self) -> bool:
        """Return True while the gain of the closed gate is on its way to a new level."""
        try:
            return self.__m_floor != self.__m_floor_target
        except Exception:
            return False
        finally:
            pass

    def __m_clear_force_if_closed(self) -> bool:
        """Drop the forced close once the phase reached the floor."""
        try:
            if self.__m_phase <= 0.0:
                self.__m_is_forced_closed = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_force_closed(self) -> bool:
        """Fade (never step) closed regardless of the decision until the floor is reached."""
        try:
            self.__m_is_forced_closed = True
            self.__m_clear_force_if_closed()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_mute(self) -> bool:
        """The block was replaced by silence: go on from gain 0, back to the floor or open."""
        try:
            self.__m_phase = 0.0
            self.__m_floor_step = self.__m_floor_target * self.__m_release_step
            self.__m_floor = 0.0
            self.__m_has_run = True
            return self.__m_clear_force_if_closed()
        except Exception:
            return False
        finally:
            pass

    def m_get_gain(self) -> float:
        """Return the gain at the current phase."""
        try:
            shaped = 0.5 * (1.0 - math.cos(math.pi * self.__m_phase))
            return self.__m_floor + (1.0 - self.__m_floor) * shaped
        except Exception:
            return 1.0
        finally:
            pass

    def m_is_unity(self) -> bool:
        """Return True when the gain rests at exactly 1 (fully up)."""
        try:
            return self.__m_phase >= 1.0
        except Exception:
            return False
        finally:
            pass

    def m_is_closed(self) -> bool:
        """Return True when the gain rests at the floor."""
        try:
            return self.__m_phase <= 0.0
        except Exception:
            return False
        finally:
            pass

    def m_reset(self, open_: bool) -> bool:
        """Jump to fully open or closed (only for fresh state, never mid-stream)."""
        try:
            self.__m_phase = 1.0 if open_ else 0.0
            self.__m_floor = self.__m_floor_target
            self.__m_has_run = False
            self.__m_is_forced_closed = False
            return True
        except Exception:
            return False
        finally:
            pass
