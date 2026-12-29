"""Recordings with exactly known speech times, put together from the clean sample clips."""

import numpy as np

from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.sample_audio import SampleAudio
from tests.support.sample_audio_constants import SampleAudioConstants
from tests.support.spliced_speech_constants import SplicedSpeechConstants

RATE = SampleAudioConstants.RATE


class SplicedSpeechRecording:
    """Pieces of one clip with pauses of known length between them, all under one noise."""

    @staticmethod
    def s_Build(
        clip: int, noise_below_speech_db: float, is_recorded_noise: bool, later_s: float = 0.0
    ) -> tuple[np.ndarray, list[LabeledSpeechSegment]]:
        """Return the samples and where speech is in them.

        The noise is that of the clip's noisy twin or white; its level is relative to the RMS of
        all speech pieces. later_s moves all speech against the hops of the detector.
        """
        try:
            clean = SplicedSpeechRecording.c_Clip(SampleAudioConstants.CLEAN_NAMES, clip)
            pauses = SplicedSpeechConstants.PAUSES_S
            parts = [np.zeros(round((pauses[0] + later_s) * RATE))]
            labels: list[LabeledSpeechSegment] = []
            pieces = SplicedSpeechConstants.PIECES_S[clip]
            position = parts[0].shape[0]
            for (start_s, end_s), pause_s in zip(pieces, pauses[1:], strict=False):
                piece = SplicedSpeechRecording.c_Cut(clean, start_s, end_s)
                end = position + piece.shape[0]
                labels.append(LabeledSpeechSegment(position / RATE, end / RATE))
                parts += [piece, np.zeros(round(pause_s * RATE))]
                position = end + parts[-1].shape[0]
            speech_rms = SplicedSpeechRecording.c_Rms(np.concatenate(parts[1::2]))
            noise = SplicedSpeechRecording.c_Noise(clip, position, is_recorded_noise)
            noise *= speech_rms * 10.0 ** (-noise_below_speech_db / 20.0)
            return (np.concatenate(parts) + noise).astype(np.float32), labels
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsLoudFrame(clip: int) -> np.ndarray:
        """Return per 5 ms frame of the clean clip whether its level counts as speech."""
        try:
            clean = SplicedSpeechRecording.c_Clip(SampleAudioConstants.CLEAN_NAMES, clip)
            frame = round(SplicedSpeechConstants.LEVEL_FRAME_S * RATE)
            frames = clean[: clean.shape[0] // frame * frame].reshape(-1, frame)
            power = np.mean(frames.astype(np.float64) ** 2, axis=1)
            level_db = 10.0 * np.log10(power + SplicedSpeechConstants.POWER_FLOOR)
            loud_db = np.percentile(level_db, SplicedSpeechConstants.LOUD_PERCENTILE)
            return level_db >= loud_db - SplicedSpeechConstants.BELOW_LOUD_DB
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Clip(names: tuple[str, ...], clip: int) -> np.ndarray:
        """Return the whole clip with this number (from 1)."""
        try:
            return SampleAudio.s_Named(names[clip - 1], SplicedSpeechConstants.CLIP_S)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Cut(clean: np.ndarray, start_s: float, end_s: float) -> np.ndarray:
        """Return one piece with a short fade at both cuts."""
        try:
            piece = clean[round(start_s * RATE) : round(end_s * RATE)].astype(np.float64)
            fade = np.linspace(0.0, 1.0, round(SplicedSpeechConstants.EDGE_FADE_S * RATE))
            piece[: fade.shape[0]] *= fade
            piece[-fade.shape[0] :] *= fade[::-1]
            return piece
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Noise(clip: int, length: int, is_recorded: bool) -> np.ndarray:
        """Return noise of RMS 1: what the noisy twin has more than the clean clip, or white."""
        try:
            if is_recorded:
                clean = SplicedSpeechRecording.c_Clip(SampleAudioConstants.CLEAN_NAMES, clip)
                noisy = SplicedSpeechRecording.c_Clip(SampleAudioConstants.NOISY_NAMES, clip)
                noise = np.resize(noisy.astype(np.float64) - clean, length)
            else:
                random = np.random.default_rng(SplicedSpeechConstants.NOISE_SEED)
                noise = random.standard_normal(length)
            return noise / SplicedSpeechRecording.c_Rms(noise)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Rms(samples: np.ndarray) -> float:
        """Return the root mean square."""
        try:
            return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))
        except Exception:
            raise
        finally:
            pass
