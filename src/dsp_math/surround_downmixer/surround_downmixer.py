"""Mixes stereo and surround sound to mono without losing the level of a stereo source."""

import numpy as np

from src.dsp_math.level_meter import LevelMeter
from src.dsp_math.resampler_constants import ResamplerConstants
from src.dsp_math.surround_downmix_constants import SurroundDownmixConstants


class SurroundDownmixer:
    """Weighs the channels by their place; AudioFormatAdapter averages microphone channels."""

    @staticmethod
    def s_ToMono(frames: np.ndarray) -> np.ndarray:
        """Return float32 mono from (frames, channels) float32 samples in Windows channel order.

        A layout without known weights is divided by the number of channels that carry sound.
        """
        try:
            channels = int(frames.shape[1])
            if channels == SurroundDownmixConstants.MONO_CHANNELS:
                return frames[:, 0]
            if channels == SurroundDownmixConstants.STEREO_CHANNELS:
                pair = frames[:, 0] + frames[:, 1]
                return (SurroundDownmixConstants.STEREO_HALF * pair).astype(np.float32, copy=False)
            known_weights = SurroundDownmixConstants.SURROUND_WEIGHTS.get(channels)
            if known_weights is not None:
                mixed = frames @ np.asarray(known_weights, dtype=np.float32)
            else:
                channel_rms = LevelMeter.s_RmsPerChannel(frames)
                active_count = max(
                    SurroundDownmixConstants.MIN_ACTIVE_CHANNELS,
                    int(
                        np.count_nonzero(channel_rms > SurroundDownmixConstants.CHANNEL_ACTIVE_RMS)
                    ),
                )
                mixed = np.sum(frames, axis=1, dtype=np.float32) / np.float32(active_count)
            return np.clip(
                mixed, ResamplerConstants.MIN_CLIP, ResamplerConstants.MAX_CLIP
            ).astype(np.float32, copy=False)
        except Exception as exc:
            raise RuntimeError("SurroundDownmixer.s_ToMono failed") from exc
        finally:
            pass
