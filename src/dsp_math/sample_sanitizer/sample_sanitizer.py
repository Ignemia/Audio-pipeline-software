"""Cleans NaN and Inf out of audio samples."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.resampler_constants import ResamplerConstants


class SampleSanitizer:
    """Replaces samples that are not finite numbers before they reach a filter or a device."""

    @staticmethod
    def s_SanitizeNonFinite(samples: np.ndarray) -> np.ndarray:
        """Replace any NaN or +/-Inf values with 0.0 and clamp within [-1.0, +1.0]."""
        try:
            if samples is None or samples.size == 0:
                return np.zeros(0, dtype=np.float32)
            cleaned = np.nan_to_num(
                samples.astype(np.float32, copy=False),
                nan=DspConstants.ZERO,
                posinf=ResamplerConstants.MAX_CLIP,
                neginf=ResamplerConstants.MIN_CLIP,
            )
            return np.clip(
                cleaned,
                ResamplerConstants.MIN_CLIP,
                ResamplerConstants.MAX_CLIP,
            ).astype(np.float32, copy=False)
        except Exception as exc:
            raise RuntimeError("SampleSanitizer.s_SanitizeNonFinite failed") from exc
        finally:
            pass

    @staticmethod
    def s_SanitizeInto(src: np.ndarray, dst: np.ndarray) -> int:
        """Copy src into pre-allocated dst while scrubbing NaN/Inf to zero.

        Returns how many samples were scrubbed. Raises when it cannot copy, so no caller plays
        what dst still holds from the last block.
        """
        try:
            n = int(src.shape[0])
            if n <= 0:
                return 0
            src_view = src[:n]
            dst_view = dst[:n]
            finite_mask = np.isfinite(src_view)
            scrubbed = n - int(np.count_nonzero(finite_mask))
            np.copyto(dst_view, src_view, casting="unsafe")
            if scrubbed:
                dst_view[~finite_mask] = DspConstants.ZERO
            return scrubbed
        except Exception as exc:
            raise RuntimeError("SampleSanitizer.s_SanitizeInto failed") from exc
        finally:
            pass
