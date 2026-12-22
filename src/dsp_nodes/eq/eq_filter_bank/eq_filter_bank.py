"""Two filter cascades and the crossfade between them."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import BiquadSosCascade, ParametricCrossfader
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign


class EqFilterBank:
    """Runs the current design and, after a change, fades over to the next one."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Pre-allocate both paths."""
        try:
            self.__m_current: BiquadSosCascade = BiquadSosCascade()
            self.__m_next: BiquadSosCascade = BiquadSosCascade()
            self.__m_gains: list[float] = [1.0, 1.0]
            self.__m_design: EqDesign | None = None
            self.__m_primed: bool = False
            self.__m_sample_rate: int = sample_rate
            self.__m_fader: ParametricCrossfader = ParametricCrossfader(
                sample_rate, EqConstants.CROSSFADE_MS, EqConstants.SCRATCH_CAPACITY
            )
            self.__m_old: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
            self.__m_new: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("EqFilterBank failed") from exc
        finally:
            pass

    def m_apply(self, design: EqDesign) -> bool:
        """Take over a design: at once when cold, else by crossfade (not while one is running)."""
        try:
            if design is self.__m_design:
                return True
            if design.m_sample_rate != self.__m_sample_rate or self.__m_fader.m_is_active():
                return False
            gain = float(10.0 ** (design.m_output_gain_db / 20.0))
            if not self.__m_primed:
                self.__m_current.m_set_sos(design.m_sos)
                self.__m_current.m_reset()
                self.__m_gains[0] = gain
            else:
                self.__m_next.m_set_sos(design.m_sos)
                self.__m_next.m_reset()
                self.__m_next.m_copy_state_from(self.__m_current)
                self.__m_gains[1] = gain
                self.__m_fader.m_start()
            self.__m_design = design
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter count samples of src into dst."""
        try:
            if self.__m_old.shape[0] < count:
                self.__m_old = np.zeros(count, dtype=np.float32)
                self.__m_new = np.zeros(count, dtype=np.float32)
            self.__m_primed = True
            if not self.__m_fader.m_is_active():
                self.__m_run(self.__m_current, self.__m_gains[0], src, dst, count)
                return count
            old, new = self.__m_old[:count], self.__m_new[:count]
            self.__m_run(self.__m_current, self.__m_gains[0], src, old, count)
            self.__m_run(self.__m_next, self.__m_gains[1], src, new, count)
            if self.__m_fader.m_blend_into(old, new, dst, count) == 0:
                self.__m_current, self.__m_next = self.__m_next, self.__m_current
                self.__m_gains[0] = self.__m_gains[1]
            return count
        except Exception as exc:
            raise RuntimeError("EqFilterBank.m_process_into failed") from exc
        finally:
            pass

    def __m_run(
        self,
        cascade: BiquadSosCascade,
        gain: float,
        src: np.ndarray,
        dst: np.ndarray,
        count: int,
    ) -> bool:
        """One path: filter, then output gain."""
        try:
            cascade.m_process_into(src[:count], dst)
            if gain != 1.0:
                dst[:count] *= gain
            return True
        except Exception as exc:
            raise RuntimeError("EqFilterBank path failed") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear filter state; the next design applies without a fade."""
        try:
            if self.__m_fader.m_is_active():
                self.__m_current, self.__m_next = self.__m_next, self.__m_current
                self.__m_gains[0] = self.__m_gains[1]
            self.__m_fader.m_reset()
            self.__m_primed = False
            return self.__m_current.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Adapt to a sample rate; pass through until a design for it arrives."""
        try:
            if sample_rate == self.__m_sample_rate:
                return True
            self.__m_sample_rate = sample_rate
            self.__m_design = None
            self.__m_current.m_set_sos(np.empty((0, 6), dtype=np.float64))
            self.__m_gains[0] = 1.0
            self.__m_fader.m_configure(sample_rate, EqConstants.CROSSFADE_MS)
            self.__m_primed = False
            return True
        except Exception:
            return False
        finally:
            pass
