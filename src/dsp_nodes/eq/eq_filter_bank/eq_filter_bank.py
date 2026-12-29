"""Two filter cascades and the crossfade between them."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    BiquadSosCascade,
    DspUnitConverter,
    ParametricCrossfader,
    ScratchBuffer,
)
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design import EqDesign


class EqFilterBank:
    """Runs the current design and, after a change, fades over to the next one.

    The next filters start from zero and first run unheard: filter state only fits the filters it
    came from, and handing it to different ones can ring far above full scale.
    """

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Pre-allocate both paths."""
        try:
            self.__m_current: BiquadSosCascade = BiquadSosCascade()
            self.__m_next: BiquadSosCascade = BiquadSosCascade()
            self.__m_current_gain: float = 1.0
            self.__m_next_gain: float = 1.0
            self.__m_design: EqDesign | None = None
            self.__m_primed: bool = False
            self.__m_sample_rate: int = sample_rate
            self.__m_warmup_left: int = 0
            self.__m_fader: ParametricCrossfader = ParametricCrossfader(
                sample_rate, EqConstants.CROSSFADE_MS, EqConstants.SCRATCH_CAPACITY
            )
            self.__m_old: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
            self.__m_new: np.ndarray = np.zeros(EqConstants.SCRATCH_CAPACITY, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("EqFilterBank failed") from exc
        finally:
            pass

    def m_can_take(self, design: EqDesign) -> bool:
        """False while a switch runs or for another sample rate: offer the design again later."""
        try:
            return design is self.__m_design or (
                design.m_sample_rate == self.__m_sample_rate and not self.__m_is_switching()
            )
        except Exception as exc:
            raise RuntimeError("EqFilterBank.m_can_take failed") from exc
        finally:
            pass

    def m_apply(self, design: EqDesign) -> bool:
        """Take over a design: at once when cold, else by warm-up and crossfade.

        False if m_can_take says not now; a design that the filters refuse raises.
        """
        try:
            if design is self.__m_design:
                return True
            if not self.m_can_take(design):
                return False
            gain = DspUnitConverter.s_DbToLinear(design.m_output_gain_db)
            if not self.__m_primed:
                self.__m_load(self.__m_current, design.m_sos)
                self.__m_current_gain = gain
            else:
                self.__m_load(self.__m_next, design.m_sos)
                self.__m_next_gain = gain
                self.__m_warmup_left = DspUnitConverter.s_MsToSamples(
                    EqConstants.WARMUP_MS, self.__m_sample_rate
                )
            self.__m_design = design
            return True
        except Exception as exc:
            raise RuntimeError(f"EqFilterBank.m_apply failed: {exc}") from exc
        finally:
            pass

    def __m_load(self, cascade: BiquadSosCascade, sos: np.ndarray) -> bool:
        """Give cascade new coefficients and an empty memory; raises when it refuses."""
        try:
            if not (cascade.m_set_sos(sos) and cascade.m_reset()):
                raise RuntimeError("the filters refused the coefficients")
            return True
        except Exception as exc:
            raise RuntimeError("EqFilterBank coefficients were not loaded") from exc
        finally:
            pass

    def __m_is_switching(self) -> bool:
        """Return True while the next filters warm up or fade in."""
        try:
            return self.__m_warmup_left > 0 or self.__m_fader.m_is_active()
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter count samples of src into dst."""
        try:
            self.__m_old = ScratchBuffer.s_Ensure(self.__m_old, count)
            self.__m_new = ScratchBuffer.s_Ensure(self.__m_new, count)
            self.__m_primed = True
            warmed = min(self.__m_warmup_left, count)
            if warmed > 0:
                self.__m_run(self.__m_current, self.__m_current_gain, src, dst, warmed)
                self.__m_run(self.__m_next, self.__m_next_gain, src, self.__m_new, warmed)
                self.__m_warmup_left -= warmed
                if self.__m_warmup_left == 0 and not self.__m_fader.m_start():
                    raise RuntimeError("the fade did not start")
            if warmed < count:
                self.__m_process_faded(src[warmed:], dst[warmed:], count - warmed)
            return count
        except Exception as exc:
            raise RuntimeError("EqFilterBank.m_process_into failed") from exc
        finally:
            pass

    def __m_process_faded(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Run the current filters, blended with the next ones while the fade lasts."""
        try:
            if not self.__m_fader.m_is_active():
                self.__m_run(self.__m_current, self.__m_current_gain, src, dst, count)
                return count
            old, new = self.__m_old[:count], self.__m_new[:count]
            self.__m_run(self.__m_current, self.__m_current_gain, src, old, count)
            self.__m_run(self.__m_next, self.__m_next_gain, src, new, count)
            if self.__m_fader.m_blend_into(old, new, dst, count) == 0:
                self.__m_current, self.__m_next = self.__m_next, self.__m_current
                self.__m_current_gain = self.__m_next_gain
            return count
        except Exception as exc:
            raise RuntimeError("EqFilterBank fade failed") from exc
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
            if self.__m_is_switching():
                self.__m_current, self.__m_next = self.__m_next, self.__m_current
                self.__m_current_gain = self.__m_next_gain
            self.__m_warmup_left = 0
            self.__m_primed = False
            is_fade_idle = self.__m_fader.m_reset()
            return self.__m_current.m_reset() and is_fade_idle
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
            no_sections = np.empty((0, BiquadSosCascade.SOS_COLUMNS), dtype=np.float64)
            if not self.__m_current.m_set_sos(no_sections):
                return False
            self.__m_current_gain = 1.0
            self.__m_warmup_left = 0
            self.__m_primed = False
            return self.__m_fader.m_configure(sample_rate, EqConstants.CROSSFADE_MS)
        except Exception:
            return False
        finally:
            pass
