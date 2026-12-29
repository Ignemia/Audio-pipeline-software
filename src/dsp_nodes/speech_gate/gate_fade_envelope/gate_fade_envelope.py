"""Click-free raised-cosine gate gain with independent attack/release ramps."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, ScratchBuffer
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class GateFadeEnvelope:
    """phase in [0, 1] ramps linearly; g = floor + (1 - floor) * 0.5 * (1 - cos(pi * phase))."""

    def __init__(self, capacity: int = SpeechGateConstants.INITIAL_SCRATCH_CAPACITY) -> None:
        """Pre-allocate the ramp index used for vectorized fills."""
        try:
            self.__m_attack_step: float = 1.0
            self.__m_release_step: float = 1.0
            self.__m_floor: float = 0.0
            self.__m_phase: float = 0.0
            self.__m_is_forced_closed: bool = False
            self.__m_ramp: np.ndarray = np.arange(1, capacity + 1, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GateFadeEnvelope") from exc
        finally:
            pass

    def m_configure(
        self, sample_rate: int, attack_ms: float, release_ms: float, floor_db: float
    ) -> bool:
        """Per-sample phase steps from the ramp times; floor gain from floor_db."""
        try:
            n_att = max(1.0, DspUnitConverter.s_MsToSampleSpan(attack_ms, sample_rate))
            n_rel = max(1.0, DspUnitConverter.s_MsToSampleSpan(release_ms, sample_rate))
            self.__m_attack_step = 1.0 / n_att
            self.__m_release_step = 1.0 / n_rel
            self.__m_floor = DspUnitConverter.s_DbToLinear(floor_db)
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
            start_phase = self.__m_phase
            is_target_reached = start_phase >= 1.0 if target_open else start_phase <= 0.0
            if is_target_reached:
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
            self.__m_is_forced_closed = False
            return True
        except Exception:
            return False
        finally:
            pass
