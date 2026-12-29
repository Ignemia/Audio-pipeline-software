"""Shared block runner and RMS helper for smoke tests."""

from typing import Any

import numpy as np

from src.dsp_math import LevelMeter
from tests.smoke.smoke_constants import SmokeConstants


def Smoke_Run_Blocks(node: Any, signal: np.ndarray, ref: np.ndarray | None = None) -> np.ndarray:
    """Process signal blockwise through node, optionally setting reference."""
    try:
        out = np.zeros_like(signal)
        for idx in range(0, signal.shape[0], SmokeConstants.BLOCK):
            if ref is not None:
                node.m_set_reference_buffer(ref[idx : idx + SmokeConstants.BLOCK].copy(), True)
            out[idx : idx + SmokeConstants.BLOCK] = node.m_process(
                signal[idx : idx + SmokeConstants.BLOCK].copy()
            )
        return out
    except Exception:
        raise
    finally:
        pass


def Smoke_Rms_Db(x: np.ndarray) -> float:
    """Compute float64 RMS dBFS level for smoke test checks."""
    try:
        return LevelMeter.s_RmsDbfs(x, dtype=np.float64)
    except Exception:
        raise
    finally:
        pass
