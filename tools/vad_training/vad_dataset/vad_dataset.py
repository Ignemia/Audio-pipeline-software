"""Speaker-disjoint segments with causal log-mel features and speech/singing frame labels."""

from collections.abc import Callable

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate import StreamingCmvn, VadOutputColumn
from tools.vad_training.enums import ManifestRole
from tools.vad_training.labelled_clip import LabelledClip
from tools.vad_training.labelled_features import LabelledFeatures
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.singing_labeler import SingingLabeler
from tools.vad_training.speaker_splitter import SpeakerSplitter
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_augmenter import VadAugmenter
from tools.vad_training.vad_dataset.utils import Vad_Load_Audio16k
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadDataset:
    """Item i is a pure function of (entries, seed, epoch, i): features [T, 64], labels [T, 2].

    Voice and noise clips are both split by a stable hash, so no clip of any kind is shared
    between train, val and test. Noise and music clips are mixed into the voices and are also
    items of their own (all labels 0), because the gate must stay shut on them.
    """

    def __init__(
        self,
        entries: list[ManifestEntry],
        split: str,
        labeler: TeacherLabeler,
        augmenter: VadAugmenter | None = None,
        loader: Callable[[str], np.ndarray] = Vad_Load_Audio16k,
        seed: int = VadTrainingConstants.DEFAULT_SEED,
        items_per_entry: int = VadTrainingConstants.ITEMS_PER_ENTRY,
    ) -> None:
        """Keep only the entries of this split; noise/music entries also feed the mixer."""
        try:
            self.__m_labeler: TeacherLabeler = labeler
            self.__m_aug: VadAugmenter = augmenter if augmenter is not None else VadAugmenter()
            self.__m_loader: Callable[[str], np.ndarray] = loader
            self.__m_seed: int = seed
            self.__m_per_entry: int = max(1, items_per_entry)
            self.__m_mel: MelFilterbank = MelFilterbank(
                sample_rate=VadTrainingConstants.SAMPLE_RATE,
                n_fft=VadTrainingConstants.FRAME_SAMPLES,
                n_mels=VadTrainingConstants.N_MELS,
            )
            self.__m_epoch: int = 0
            self.__m_is_train: bool = split == "train"
            self.__m_items: list[ManifestEntry] = [
                e for e in entries if SpeakerSplitter.s_SplitOf(e.m_speaker_id) == split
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
        except Exception:
            return 0
        finally:
            pass

    def m_check_speech(self) -> ServiceResult[bool]:
        """ERROR when this split has no speech clips or the teacher cannot label them (KD-040)."""
        try:
            if not any(e.m_role == ManifestRole.SPEECH for e in self.__m_items):
                return ServiceResult.s_Err("the split has no speech clips", StatusCode.ERROR)
            probe_samples = VadTrainingConstants.SEGMENT_FRAMES * VadTrainingConstants.HOP_SAMPLES
            probe = np.zeros(probe_samples, dtype=np.float32)
            res = self.__m_labeler.m_label(probe)
            if res.m_is_err():
                return ServiceResult.s_Err(f"teacher: {res.m_get_message()}", StatusCode.ERROR)
            return ServiceResult.s_Ok(True, "speech can be labelled")
        except Exception as exc:
            return ServiceResult.s_Err(f"Speech check failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_set_epoch(self, epoch: int) -> bool:
        """Draw new excerpts, noise and augmentation for the next pass over the data."""
        try:
            self.__m_epoch = max(0, epoch)
            return True
        except Exception:
            return False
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

    def m_get_audio_item(
        self, index: int, snr_db: float | None = None
    ) -> ServiceResult[LabelledClip]:
        """Return the augmented 16 kHz audio with its labels; any runner can be scored on it.

        snr_db mixes noise at that fixed SNR (benchmark passes), None at a random one. With a
        fixed SNR a voice item without usable noise is an ERROR, never clean audio (KD-053).
        """
        try:
            if index < 0 or index >= self.m_size():
                return ServiceResult.s_Err("index out of range", StatusCode.INVALID_PARAMETER)
            rng = np.random.default_rng([self.__m_seed, self.__m_epoch, index])
            entry = self.m_get_entry(index)
            seg_samples = VadTrainingConstants.SEGMENT_FRAMES * VadTrainingConstants.HOP_SAMPLES
            is_noise = entry.m_role in (ManifestRole.NOISE, ManifestRole.MUSIC)
            source = self.__m_loader(entry.m_path)
            drawn_shift = self.__m_is_train and not is_noise
            if drawn_shift and rng.random() < VadTrainingConstants.PITCH_PROBABILITY:
                limit = VadTrainingConstants.SEMITONE_MAX
                source = self.__m_aug.m_pitch_shift(source, rng.uniform(-limit, limit))
            clean = self.c_Segment(source, seg_samples, rng)
            shape = (VadTrainingConstants.SEGMENT_FRAMES, len(VadOutputColumn))
            labels = np.zeros(shape, dtype=np.float32)
            if entry.m_role == ManifestRole.SPEECH:
                teacher = self.__m_labeler.m_label(clean)
                if teacher.m_is_err() or teacher.m_get_data() is None:
                    return ServiceResult.s_Err(teacher.m_get_message(), StatusCode.ERROR)
                speech = np.asarray(teacher.m_get_data())
                labels[:, VadOutputColumn.SPEECH] = speech[: VadTrainingConstants.SEGMENT_FRAMES]
                if self.__m_is_train and rng.random() < VadTrainingConstants.WHISPER_PROBABILITY:
                    clean = self.__m_aug.m_make_whisper(clean, rng)
            elif entry.m_role == ManifestRole.SINGING:
                labels[:, VadOutputColumn.SINGING] = SingingLabeler.s_Label(source, clean)
            noise = None if is_noise else self.__m_noise_clip(rng)
            if noise is None and not is_noise and snr_db is not None:
                return ServiceResult.s_Err("no usable noise clip for this SNR", StatusCode.ERROR)
            mixed = self.__m_aug.m_augment(clean, rng, noise, snr_db)
            clip = LabelledClip(mixed, labels, entry.m_style)
            return ServiceResult.s_Ok(clip, "audio item")
        except Exception as exc:
            return ServiceResult.s_Err(f"Dataset audio item failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_get_item(self, index: int) -> ServiceResult[LabelledFeatures]:
        """Return the features [T, 64] float32 and labels [T, 2] float32 of item index."""
        try:
            res = self.m_get_audio_item(index)
            item = res.m_get_data()
            if res.m_is_err() or item is None:
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR)
            features = self.m_compute_features(item.m_audio)
            return ServiceResult.s_Ok(LabelledFeatures(features, item.m_labels), "item")
        except Exception as exc:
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
            raise RuntimeError(f"Cutting an excerpt failed: {exc}") from exc
        finally:
            pass

    def __m_noise_clip(self, rng: np.random.Generator) -> np.ndarray | None:
        """Load a random noise/music clip; None without any, or when the clip is silent.

        Raises for a clip that cannot be read, so the item is skipped and counted.
        """
        try:
            if not self.__m_noise:
                return None
            entry = self.__m_noise[int(rng.integers(0, len(self.__m_noise)))]
            clip = self.__m_loader(entry.m_path)
            return clip if np.max(np.abs(clip)) >= VadTrainingConstants.MIN_NOISE_PEAK else None
        except Exception as exc:
            raise RuntimeError(f"Loading a noise clip failed: {exc}") from exc
        finally:
            pass

    def m_compute_features(self, audio: np.ndarray) -> np.ndarray:
        """Causal log-mel + streaming CMVN exactly as ResonantCnnRunner computes them."""
        try:
            keep = VadTrainingConstants.FRAME_SAMPLES - VadTrainingConstants.HOP_SAMPLES
            padded = np.concatenate([np.zeros(keep, dtype=np.float32), audio])
            cmvn = StreamingCmvn(VadTrainingConstants.N_MELS)
            mel = np.zeros(VadTrainingConstants.N_MELS, dtype=np.float32)
            shape = (VadTrainingConstants.SEGMENT_FRAMES, VadTrainingConstants.N_MELS)
            feats = np.zeros(shape, dtype=np.float32)
            for t in range(VadTrainingConstants.SEGMENT_FRAMES):
                start = t * VadTrainingConstants.HOP_SAMPLES
                frame = padded[start : start + VadTrainingConstants.FRAME_SAMPLES]
                is_done = self.__m_mel.m_process_into(frame, mel)
                if not is_done or not cmvn.m_normalize_into(mel, feats[t]):
                    raise RuntimeError(f"no features for frame {t}")
            return feats
        except Exception as exc:
            raise RuntimeError(f"Computing the features failed: {exc}") from exc
        finally:
            pass
