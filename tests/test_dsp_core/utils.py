"""Helper factories for dsp_core fault-containment tests."""

import numpy as np

from tests.support.fault_test_constants import FaultTestConstants


def Dsp_Fault_Tone() -> np.ndarray:
    """Return fixed full-block float32 tone for fault containment tests."""
    try:
        return np.full(FaultTestConstants.BLOCK, FaultTestConstants.TONE, dtype=np.float32)
    except Exception:
        raise
    finally:
        pass
