"""Singing labels per 20 ms frame, judged by level against the whole clip."""

import numpy as np

from src.dsp_math import DspUnitConverter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class SingingLabeler:
    """Labels the sung frames of a singing clip; TeacherLabeler does the same for speech."""

    @staticmethod
    def s_Label(clip: np.ndarray, excerpt: np.ndarray) -> np.ndarray:
        """Return 1 for every frame of excerpt that is sung, judged against the whole clip (KD-044).

        Silence is 35 dB below the loudest frame (Kroher et al., arXiv:1807.00069). In noisier
        clips the limit rises to just above the noise floor, but stays 20 dB below the loudest
        frame, so singing without pauses is not mistaken for noise.
        """
        try:
            judged = clip if clip.shape[0] >= VadTrainingConstants.HOP_SAMPLES else excerpt
            levels = SingingLabeler.c_FrameLevelDb(judged)
            loudest = float(np.max(levels))
            noise_floor = float(np.percentile(levels, VadTrainingConstants.NOISE_PERCENTILE))
            above_noise = noise_floor + VadTrainingConstants.NOISE_MARGIN_DB
            limit = max(
                loudest - VadTrainingConstants.SILENCE_BELOW_PEAK_DB,
                min(above_noise, loudest - VadTrainingConstants.SUNG_BELOW_PEAK_DB),
                VadTrainingConstants.SILENCE_FLOOR_DB,
            )
            return (SingingLabeler.c_FrameLevelDb(excerpt) > limit).astype(np.float32)
        except Exception as exc:
            raise ValueError(f"Cannot label singing: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_FrameLevelDb(audio: np.ndarray) -> np.ndarray:
        """Return the level of every whole 20 ms frame in dBFS."""
        try:
            hop = VadTrainingConstants.HOP_SAMPLES
            count = audio.shape[0] // hop
            frames = audio[: count * hop].astype(np.float64).reshape(count, hop)
            power = np.mean(frames**2, axis=1) + VadTrainingConstants.LEVEL_POWER_FLOOR
            return DspUnitConverter.s_PowerToDbArray(power)
        except Exception as exc:
            raise ValueError(f"Cannot measure frame levels: {exc}") from exc
        finally:
            pass
