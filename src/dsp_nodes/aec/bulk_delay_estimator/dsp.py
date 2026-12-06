"""GCC-PHAT correlation helpers for BulkDelayEstimator."""

import math

import numpy as np

from src.dsp_math import DspPrimitiveConstants, FftEngine
from src.dsp_nodes.aec.aec_constants import AecConstants


def Aec_Compute_Gcc_Phat_Peak(
    ref_hist: np.ndarray,
    mic_hist: np.ndarray,
    max_delay_samples: int,
) -> tuple[int, float] | None:
    """Compute GCC-PHAT peak lag and PSR over sliding history; return None if inactive."""
    try:
        ref_energy = float(np.mean(np.square(ref_hist, dtype=np.float32)))
        if ref_energy < AecConstants.CORR_MIN_REF_ENERGY:
            return None

        n_fft = AecConstants.CORR_FFT_SIZE
        r_mic = FftEngine.s_Rfft(mic_hist, n=n_fft)
        r_ref = FftEngine.s_Rfft(ref_hist, n=n_fft)
        cross = r_mic * np.conj(r_ref)
        mag = np.abs(cross)
        floor = (
            AecConstants.GCC_PHAT_MAG_FLOOR_FRAC * float(np.max(mag))
            + DspPrimitiveConstants.EPSILON
        )
        weighted = cross / np.maximum(mag, floor)
        cc = FftEngine.s_Irfft(weighted, n=n_fft)

        search_len = min(max_delay_samples + 1, cc.shape[0])
        search = cc[:search_len]
        peak_idx = int(np.argmax(search))
        peak_val = float(search[peak_idx])
        if peak_val <= DspPrimitiveConstants.EPSILON:
            return None

        nb = AecConstants.CORR_NEIGHBORHOOD_SAMPLES
        lo = max(0, peak_idx - nb)
        hi = min(search_len, peak_idx + nb + 1)
        sq_sum = float(np.sum(np.square(search))) - float(np.sum(np.square(search[lo:hi])))
        count_other = max(1, search_len - (hi - lo))
        noise_rms = math.sqrt(max(DspPrimitiveConstants.EPSILON, sq_sum / float(count_other)))
        return (peak_idx, peak_val / noise_rms)
    except Exception:
        return None
    finally:
        pass

