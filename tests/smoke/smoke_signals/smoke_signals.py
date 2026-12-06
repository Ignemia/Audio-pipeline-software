"""Cached real-audio excerpts for smoke tests."""

import numpy as np

from tests.smoke.smoke_constants import SmokeConstants
from tests.support import SampleAudio


class SmokeSignals:
    """Cached real-audio excerpts."""

    @staticmethod
    def s_Vocal() -> np.ndarray:
        """Return default 3-second real vocal excerpt."""
        try:
            return SampleAudio.s_Seconds(SmokeConstants.SECONDS, SmokeConstants.OFFSET_S)
        except Exception:
            raise
        finally:
            pass
