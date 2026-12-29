"""GCC-PHAT correlation helpers for BulkDelayEstimator."""

import numpy as np

from src.dsp_math import DspPrimitiveConstants, FftEngine, LevelMeter
from src.dsp_nodes.aec.aec_constants import AecConstants


def Aec_Compute_Gcc_Phat_Peak(
    ref_hist: np.ndarray,
    mic_hist: np.ndarray,
    max_delay_samples: int,
    squares: np.ndarray,
) -> tuple[int, float] | None:
    """Compute GCC-PHAT peak lag and PSR over sliding history; return None if inactive.

    squares is float32 work space for CORR_FFT_SIZE samples.
    """
    try:
        ref_energy = LevelMeter.s_Power(ref_hist, scratch=squares)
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
        correlation = FftEngine.s_Irfft(weighted, n=n_fft)

        search_len = min(max_delay_samples + 1, correlation.shape[0])
        search = correlation[:search_len]
        peak_idx = int(np.argmax(search))
        peak_val = float(search[peak_idx])
        if peak_val <= DspPrimitiveConstants.EPSILON:
            return None

        neighbourhood = AecConstants.CORR_NEIGHBORHOOD_SAMPLES
        peak_start = max(0, peak_idx - neighbourhood)
        peak_end = min(search_len, peak_idx + neighbourhood + 1)
        sq_sum = LevelMeter.s_Energy(search, scratch=squares) - LevelMeter.s_Energy(
            search[peak_start:peak_end], scratch=squares
        )
        count_other = max(1, search_len - (peak_end - peak_start))
        noise_rms = LevelMeter.s_RmsOfEnergy(
            sq_sum, count_other, min_power=DspPrimitiveConstants.EPSILON
        )
        return (peak_idx, peak_val / noise_rms)
    except Exception as exc:
        raise RuntimeError(f"GCC-PHAT correlation failed: {exc}") from exc
    finally:
        pass

