"""Default bypass strategy: switch between two blocks, without a transition."""

import numpy as np

from src.dsp_core.enums import BypassAction
from src.dsp_core.i_bypass_transition import IBypassTransition


class HardBypassSwitch(IBypassTransition):
    """Stateless null object that every AudioNode starts with.

    Right for nodes whose output equals their input, or whose bypass must act at once
    (push-to-talk release, raw microphone). It clicks when dry and processed sound differ;
    such nodes install a blending transition instead.
    """

    def m_begin_block(self, enabled: bool) -> BypassAction:
        """Process while enabled, pass the input through otherwise."""
        try:
            return BypassAction.PROCESS if enabled else BypassAction.PASSTHROUGH
        except Exception:
            return BypassAction.PASSTHROUGH
        finally:
            pass

    def m_start_warmup(self, samples: int) -> bool:
        """Ignore the request: a hard switch never returns RESUME."""
        try:
            return samples >= 0
        except Exception:
            return False
        finally:
            pass

    def m_finish_block(self, dry: np.ndarray, wet: np.ndarray) -> np.ndarray:
        """Return the processed block unchanged."""
        try:
            return wet
        except Exception:
            return dry
        finally:
            pass

    def m_force_resume(self) -> bool:
        """Nothing to resume: such nodes keep no audio that a gap could leave stale."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Accept any positive rate: nothing depends on it."""
        try:
            return sample_rate > 0
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Nothing to forget."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass
