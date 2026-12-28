"""Shared Capital_Snake_Case utilities for tests/test_dsp."""

import math

import numpy as np


def Aec_Make_Far_End_Signal(num_samples: int, seed: int = 42) -> np.ndarray:
    """Synthesize speech-like modulated broadband excitation for AEC tests."""
    try:
        rng = np.random.default_rng(seed)
        t = np.arange(num_samples, dtype=np.float32) / 48000.0
        env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 3.2 * t)
        noise = rng.normal(0.0, 0.25, size=num_samples).astype(np.float32)
        harm = 0.2 * np.sin(2.0 * math.pi * 240.0 * t) + 0.1 * np.sin(2.0 * math.pi * 680.0 * t)
        return ((noise + harm) * env).astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Aec_Apply_Sparse_Rir(ref: np.ndarray, delay_samples: int = 5280) -> np.ndarray:
    """Convolve far-end reference with a sparse delayed room impulse response."""
    try:
        h_len = delay_samples + 400
        h = np.zeros(h_len, dtype=np.float32)
        h[delay_samples] = 0.55
        h[delay_samples + 95] = -0.22
        h[delay_samples + 210] = 0.12
        conv = np.convolve(ref, h)[: len(ref)]
        return conv.astype(np.float32)
    except Exception:
        raise
    finally:
        pass
