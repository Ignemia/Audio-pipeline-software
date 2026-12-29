"""Cleans NaN and Inf out of audio samples."""

import math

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
                posinf=DspConstants.ZERO,
                neginf=DspConstants.ZERO,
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
    def s_SanitizeInPlace(samples: np.ndarray) -> int:
        """Do the work of s_SanitizeNonFinite in the array itself; returns the scrubbed samples."""
        try:
            scrubbed = SampleSanitizer.s_SanitizeInto(samples, samples)
            np.clip(
                samples, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP, out=samples
            )
            return scrubbed
        except Exception as exc:
            raise RuntimeError("SampleSanitizer.s_SanitizeInPlace failed") from exc
        finally:
            pass

    @staticmethod
    def s_SanitizeInto(src: np.ndarray, dst: np.ndarray) -> int:
        """Copy src into pre-allocated dst while scrubbing NaN/Inf to zero.

        Allocates only for a block that has something to scrub. Returns how many samples were
        scrubbed. Raises when it cannot copy, so no caller plays
        what dst still holds from the last block.
        """
        try:
            frame_count = int(src.shape[0])
            if frame_count <= 0:
                return 0
            src_view = src[:frame_count]
            dst_view = dst[:frame_count]
            # A NaN passes through min and max, so clean sound needs no mask array.
            if math.isfinite(float(src_view.min())) and math.isfinite(float(src_view.max())):
                np.copyto(dst_view, src_view, casting="unsafe")
                return 0
            damaged = np.logical_not(np.isfinite(src_view))
            np.copyto(dst_view, src_view, casting="unsafe")
            dst_view[damaged] = DspConstants.ZERO
            return int(np.count_nonzero(damaged))
        except Exception as exc:
            raise RuntimeError("SampleSanitizer.s_SanitizeInto failed") from exc
        finally:
            pass
