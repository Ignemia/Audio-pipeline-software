"""Speaker-disjoint segments with causal log-mel features and speech/singing frame labels."""

from collections.abc import Callable

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate import StreamingCmvn
from tools.app_log import AppLog
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_augmenter import VadAugmenter
from tools.vad_training.vad_dataset.utils import (
    Vad_Load_Audio16k,
    Vad_Singing_Labels,
    Vad_Split_Of,
)
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class VadDataset:
    """Item i is a pure function of (entries, seed, epoch, i): features [T, 64], labels [T, 2].

    Voice and noise clips are both split by a stable hash, so no clip of any kind is shared
    between train, val and test. Noise and music clips are mixed into the voices and are also
    items of their own (all labels 0), because the gate must stay shut on them.
    """

    PITCH_PROBABILITY: float = 0.3
    WHISPER_PROBABILITY: float = 0.2

    def __init__(
        self,
        entries: list[ManifestEntry],
        split: str,
        labeler: TeacherLabeler,
        augmenter: VadAugmenter | None = None,
        loader: Callable[[str], np.ndarray] = Vad_Load_Audio16k,
        seed: int = 20261217,
        items_per_entry: int = 1,
    ) -> None:
        """Keep only the entries of this split; noise/music entries also feed the mixer."""
        try:
            self.__m_labeler: TeacherLabeler = labeler
            self.__m_aug: VadAugmenter = augmenter if augmenter is not None else VadAugmenter()
            self.__m_loader: Callable[[str], np.ndarray] = loader
            self.__m_seed: int = seed
            self.__m_per_entry: int = max(1, items_per_entry)
            self.__m_mel: MelFilterbank = MelFilterbank()
            self.__m_epoch: int = 0
            self.__m_is_train: bool = split == "train"
            self.__m_snr_db: float | None = None
            self.__m_items: list[ManifestEntry] = [
                e for e in entries if Vad_Split_Of(e.m_speaker_id) == split
            ]
            self.__m_noise: list[ManifestEntry] = [
                e for e in self.__m_items if e.m_role in (ManifestRole.NOISE, ManifestRole.MUSIC)
            ]
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize VadDataset: {exc}") from exc
        finally:
            pass

    def m_size(self) -> int:
        """Return the number of items of this split."""
        try:
            return len(self.__m_items) * self.__m_per_entry
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_check_speech(self) -> ServiceResult[bool]:
        """ERROR when this split has no speech clips or the teacher cannot label them (KD-040)."""
        try:
            if not any(e.m_role == ManifestRole.SPEECH for e in self.__m_items):
                return ServiceResult.s_Err("the split has no speech clips", StatusCode.ERROR)
            probe = np.zeros(K.SEGMENT_FRAMES * K.HOP_SAMPLES, dtype=np.float32)
            res = self.__m_labeler.m_label(probe)
            if res.m_is_err():
                return ServiceResult.s_Err(f"teacher: {res.m_get_message()}", StatusCode.ERROR)
            return ServiceResult.s_Ok(True, "speech can be labelled")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Speech check failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_set_epoch(self, epoch: int) -> bool:
        """Draw new excerpts, noise and augmentation for the next pass over the data."""
        try:
            self.__m_epoch = max(0, epoch)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_set_snr(self, snr_db: float | None) -> bool:
        """Mix noise at one fixed SNR (benchmark passes); None restores the random SNR.

        With a fixed SNR a voice item without usable noise is an ERROR, never clean audio (KD-053).
        """
        try:
            self.__m_snr_db = snr_db
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_entry(self, index: int) -> ManifestEntry:
        """Return the manifest entry behind item index."""
        try:
            return self.__m_items[index % len(self.__m_items)]
        except Exception as exc:
            raise IndexError(f"No dataset item {index}: {exc}") from exc
        finally:
            pass

    def m_get_audio_item(self, index: int) -> ServiceResult[tuple[np.ndarray, np.ndarray]]:
        """Return (augmented 16 kHz audio, labels [T, 2]); any runner can be scored on it."""
        try:
            if index < 0 or index >= self.m_size():
                return ServiceResult.s_Err("index out of range", StatusCode.INVALID_PARAMETER)
            rng = np.random.default_rng([self.__m_seed, self.__m_epoch, index])
            entry = self.m_get_entry(index)
            seg_samples = K.SEGMENT_FRAMES * K.HOP_SAMPLES
            is_noise = entry.m_role in (ManifestRole.NOISE, ManifestRole.MUSIC)
            source = self.__m_loader(entry.m_path)
            if self.__m_is_train and not is_noise and rng.random() < self.PITCH_PROBABILITY:
                limit = self.__m_aug.SEMITONE_MAX
                source = self.__m_aug.m_pitch_shift(source, rng.uniform(-limit, limit))
            clean = self.c_Segment(source, seg_samples, rng)
            labels = np.zeros((K.SEGMENT_FRAMES, 2), dtype=np.float32)
            if entry.m_role == ManifestRole.SPEECH:
                teacher = self.__m_labeler.m_label(clean)
                if teacher.m_is_err() or teacher.m_get_data() is None:
                    return ServiceResult.s_Err(teacher.m_get_message(), StatusCode.ERROR)
                labels[:, 0] = np.asarray(teacher.m_get_data())[: K.SEGMENT_FRAMES]
                if self.__m_is_train and rng.random() < self.WHISPER_PROBABILITY:
                    clean = self.__m_aug.m_make_whisper(clean, rng)
            elif entry.m_role == ManifestRole.SINGING:
                labels[:, 1] = Vad_Singing_Labels(source, clean)
            noise = None if is_noise else self.__m_noise_clip(rng)
            if noise is None and not is_noise and self.__m_snr_db is not None:
                return ServiceResult.s_Err("no usable noise clip for this SNR", StatusCode.ERROR)
            mixed = self.__m_aug.m_augment(clean, rng, noise, self.__m_snr_db)
            return ServiceResult.s_Ok((mixed, labels), "audio item")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Dataset audio item failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_get_item(self, index: int) -> ServiceResult[tuple[np.ndarray, np.ndarray]]:
        """Return (features [T, 64] float32, labels [T, 2] float32) for item index."""
        try:
            res = self.m_get_audio_item(index)
            item = res.m_get_data()
            if res.m_is_err() or item is None:
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR)
            return ServiceResult.s_Ok((self.m_compute_features(item[0]), item[1]), "item")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Dataset item failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Segment(audio: np.ndarray, length: int, rng: np.random.Generator) -> np.ndarray:
        """Random excerpt of exactly length samples (zero padded when the clip is shorter)."""
        try:
            if audio.shape[0] <= length:
                out = np.zeros(length, dtype=np.float32)
                out[: audio.shape[0]] = audio
                return out
            start = int(rng.integers(0, audio.shape[0] - length))
            return audio[start : start + length].astype(np.float32)
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros(length, dtype=np.float32))
        finally:
            pass

    def __m_noise_clip(self, rng: np.random.Generator) -> np.ndarray | None:
        """Load a random noise/music clip or None when the manifest has none."""
        try:
            if not self.__m_noise:
                return None
            entry = self.__m_noise[int(rng.integers(0, len(self.__m_noise)))]
            clip = self.__m_loader(entry.m_path)
            return clip if np.max(np.abs(clip)) >= self.__m_aug.MIN_NOISE_PEAK else None
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_compute_features(self, audio: np.ndarray) -> np.ndarray:
        """Causal log-mel + streaming CMVN exactly as ResonantCnnRunner computes them."""
        try:
            keep = K.FRAME_SAMPLES - K.HOP_SAMPLES
            padded = np.concatenate([np.zeros(keep, dtype=np.float32), audio])
            cmvn = StreamingCmvn(K.N_MELS)
            mel = np.zeros(K.N_MELS, dtype=np.float32)
            feats = np.zeros((K.SEGMENT_FRAMES, K.N_MELS), dtype=np.float32)
            for t in range(K.SEGMENT_FRAMES):
                frame = padded[t * K.HOP_SAMPLES : t * K.HOP_SAMPLES + K.FRAME_SAMPLES]
                self.__m_mel.m_process_into(frame, mel)
                cmvn.m_normalize_into(mel, feats[t])
            return feats
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros((K.SEGMENT_FRAMES, K.N_MELS), dtype=np.float32))
        finally:
            pass
