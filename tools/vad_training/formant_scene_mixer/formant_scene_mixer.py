"""Builds reproducible 10 s training scenes from speech, noise, object sounds and rooms."""

import hashlib
from collections.abc import Callable

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.formant_scene_mixer.utils import (
    Formant_Apply_Room,
    Formant_Default_Loader,
    Formant_Rms,
    Formant_Shift_Bands,
    Formant_Shift_Voice,
    Formant_Source_Shares,
    Formant_Speaker_Shares,
    Formant_Split_Of,
    Formant_Whisper_Marks,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.vad_augmenter import VadAugmenter
from tools.vad_training.word_alignment_reader import WordAlignmentReader


class FormantSceneMixer:
    """Scene kinds: speech, whispers or singing with sounds and noise, sounds or noise only.

    In some scenes with a voice another kind takes over after a few seconds, because a network
    that never hears this sticks to its first guess.

    Only clips of this mixer's split are used, only releasable clips train, and the same index
    always gives the same scene. Sealed clips are refused.
    """

    def __init__(
        self,
        entries: list[ManifestEntry],
        split: str,
        words: dict[str, list[tuple[float, float]]],
        speaker_bands: dict[str, np.ndarray],
        responses: list[str] | None = None,
        loader: Callable[[str], np.ndarray] = Formant_Default_Loader,
    ) -> None:
        """Group the usable clips by what they are for."""
        try:
            if split == "sealed":
                raise ValueError("the sealed split is never mixed by the training tools")
            self.__m_split: str = split
            self.__m_words: dict[str, list[tuple[float, float]]] = words
            self.__m_bands: dict[str, np.ndarray] = speaker_bands
            self.__m_loader: Callable[[str], np.ndarray] = loader
            self.__m_reader: WordAlignmentReader = WordAlignmentReader()
            self.__m_augmenter: VadAugmenter = VadAugmenter()
            trained = {
                entry.m_speaker_id
                for entry in entries
                if entry.m_speaker_id and Formant_Split_Of(entry.m_path) == "train"
            }
            usable = [
                entry
                for entry in entries
                if Formant_Split_Of(entry.m_path) == split
                and (split != "train" or entry.m_is_shippable())
                and (split == "train" or entry.m_speaker_id not in trained)
            ]
            self.__m_speech: dict[str, list[ManifestEntry]] = {}
            self.__m_whisper: list[ManifestEntry] = []
            self.__m_singing: list[ManifestEntry] = []
            self.__m_steady: list[ManifestEntry] = []
            self.__m_events: list[ManifestEntry] = []
            for entry in usable:
                if entry.m_role == ManifestRole.SINGING:
                    self.__m_singing.append(entry)
                elif entry.m_role == ManifestRole.SPEECH and entry.m_style == VocalStyle.WHISPER:
                    self.__m_whisper.append(entry)
                elif entry.m_role == ManifestRole.SPEECH and entry.m_speaker_id in speaker_bands:
                    self.__m_speech.setdefault(entry.m_speaker_id, []).append(entry)
                elif entry.m_role in (ManifestRole.NOISE, ManifestRole.MUSIC):
                    self.__m_steady.append(entry)
                elif entry.m_role == ManifestRole.EVENT:
                    self.__m_events.append(entry)
            self.__m_whisper_shares: np.ndarray = Formant_Speaker_Shares(
                [entry.m_speaker_id for entry in self.__m_whisper]
            )
            self.__m_singing_shares: np.ndarray = Formant_Source_Shares(self.__m_singing)
            if not self.__m_singing_shares.any():
                self.__m_singing.clear()  # none of a known source
            self.__m_speakers: list[str] = sorted(self.__m_speech)
            self.__m_responses: list[str] = [
                path for path in (responses or []) if Formant_Split_Of(path) == split
            ]
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FormantSceneMixer: {exc}") from exc
        finally:
            pass

    def m_get_clip_paths(self) -> list[str]:
        """Return every file this mixer may read (used to check the splits)."""
        try:
            flat = [entry.m_path for clips in self.__m_speech.values() for entry in clips]
            for group in (self.__m_whisper, self.__m_singing, self.__m_steady, self.__m_events):
                flat.extend(entry.m_path for entry in group)
            return flat + list(self.__m_responses)
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_make_scene(
        self, index: int
    ) -> ServiceResult[tuple[np.ndarray, np.ndarray, np.ndarray]]:
        """Return audio, a VoiceKind per hop and the speaker's (5, 2) bands (NaN when unknown).

        The message names what the scene holds, for example "speech" or "speech, singing".
        """
        try:
            if not self.__m_speakers or not self.__m_steady or not self.__m_events:
                return ServiceResult.s_Err("Not enough clips for this split", StatusCode.ERROR)
            seed = int(hashlib.md5(f"{self.__m_split}:{index}".encode()).hexdigest()[:8], 16)
            rng = np.random.default_rng(seed)
            kind = self.__m_pick_kind(rng)
            audio = np.zeros(K.SCENE_HOPS * K.HOP_SAMPLES, dtype=np.float32)
            labels = np.zeros(K.SCENE_HOPS, dtype=np.int8)
            bands = np.full((N.FORMANT_COUNT, 2), np.nan)
            voices = self.__m_plan_voices(rng, kind)
            for voice, first, last in voices:
                if voice == VoiceKind.SPEECH:
                    speaker = self.__m_speakers[rng.integers(len(self.__m_speakers))]
                    shift = float(rng.uniform(*K.VOICE_SHIFT)) if self.__m_shifts(rng) else 1.0
                    part, marks = self.__m_place_speech(rng, speaker, shift, (first, last))
                    bands = Formant_Shift_Bands(self.__m_bands[speaker], shift)
                else:
                    part, marks = self.__m_place_clips(rng, voice, (first, last))
                audio += part
                labels[marks] = int(voice)
            if len(voices) > 1:
                kind = ", ".join(voice.name.lower() for voice, _, _ in voices)
            self.__m_add_noise(rng, audio, labels, kind)
            events = 3 if kind == "events" else 0
            extra = int(rng.integers(events, events + 5 if events else 4))
            if kind != "steady":
                self.__m_add_events(rng, audio, extra)
            audio, cutoff = self.__m_finish(rng, audio)
            # a formant the narrowed audio no longer holds has no label in this scene
            bands[bands[:, 0] + bands[:, 1] / 2.0 > cutoff] = np.nan
            return ServiceResult.s_Ok((audio, labels, bands), kind)
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Scene {index} failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_pick_kind(self, rng: np.random.Generator) -> str:
        """Draw the scene kind; without clips of a kind of voice that share goes to speech."""
        try:
            draw = rng.random()
            if draw < K.EVENTS_SHARE:
                return "events"
            if draw < K.EVENTS_SHARE + K.STEADY_SHARE:
                return "steady"
            if draw < K.EVENTS_SHARE + K.STEADY_SHARE + K.WHISPER_SHARE and self.__m_whisper:
                return "whisper"
            if draw >= 1.0 - K.SINGING_SHARE and self.__m_singing:
                return "singing"
            return "speech"
        except Exception:
            raise
        finally:
            pass

    def __m_plan_voices(
        self, rng: np.random.Generator, kind: str
    ) -> list[tuple[VoiceKind, int, int]]:
        """Return the voices of a scene, each with its first hop and the hop after its last."""
        try:
            shares = {VoiceKind.SPEECH: K.SPEECH_SHARE}
            if self.__m_whisper:
                shares[VoiceKind.WHISPER] = K.WHISPER_SHARE
            if self.__m_singing:
                shares[VoiceKind.SINGING] = K.SINGING_SHARE
            first = next((voice for voice in shares if voice.name.lower() == kind), None)
            if first is None:
                return []
            others = [voice for voice in shares if voice != first and shares[voice] > 0.0]
            if not others or rng.random() >= K.CHANGE_SHARE:
                return [(first, 0, K.SCENE_HOPS)]
            weights = np.array([shares[voice] for voice in others])
            second = others[rng.choice(len(others), p=weights / weights.sum())]
            change = int(rng.integers(*K.CHANGE_HOPS))
            return [(first, 0, change), (second, change, K.SCENE_HOPS)]
        except Exception:
            raise
        finally:
            pass

    def __m_shifts(self, rng: np.random.Generator) -> bool:
        """Decide whether this training scene uses a shifted voice; development scenes never do."""
        try:
            return self.__m_split == "train" and rng.random() < K.VOICE_SHIFT_PROBABILITY
        except Exception:
            raise
        finally:
            pass

    def __m_place_speech(
        self, rng: np.random.Generator, speaker: str, shift: float, span: tuple[int, int]
    ) -> tuple[np.ndarray, np.ndarray]:
        """Place pieces of one speaker's utterances within a span, labelled from word times.

        A shift above 1 plays the voice faster: pitch and all resonances rise by that factor, as
        in a smaller speaker. The word times shrink with it.
        """
        try:
            audio = np.zeros(K.SCENE_HOPS * K.HOP_SAMPLES, dtype=np.float32)
            labels = np.zeros(K.SCENE_HOPS, dtype=bool)
            position = span[0] + int(rng.uniform(0.3, 1.5) * 50)
            clips = self.__m_speech[speaker]
            while position < span[1] - 50:
                entry = clips[rng.integers(len(clips))]
                words = self.__m_words.get(self.c_UtteranceId(entry.m_path), [])
                piece = Formant_Shift_Voice(self.__m_loader(entry.m_path), shift)
                words = [(start / shift, end / shift) for start, end in words]
                frames = piece.shape[0] // K.HOP_SAMPLES
                marks = self.__m_reader.m_label_frames(words, frames)
                spoken = np.flatnonzero(marks)
                if spoken.shape[0] == 0:
                    position += 25
                    continue
                first = max(0, spoken[0] - 5)
                length = min(int(rng.uniform(1.5, 5.0) * 50), span[1] - position)
                marks = marks[first : first + length]
                part = piece[first * K.HOP_SAMPLES : (first + marks.shape[0]) * K.HOP_SAMPLES]
                voiced = part[np.repeat(marks, K.HOP_SAMPLES)[: part.shape[0]]]
                gain = K.SPEECH_RMS / Formant_Rms(voiced if voiced.shape[0] else part)
                begin = position * K.HOP_SAMPLES
                audio[begin : begin + part.shape[0]] = part * gain
                labels[position : position + marks.shape[0]] = marks
                position += marks.shape[0] + int(rng.uniform(0.6, 2.5) * 50)
            return self.__m_place_in_room(rng, self.s_EndSoftly(audio, span[1])), labels
        except Exception:
            raise
        finally:
            pass

    def __m_place_clips(
        self, rng: np.random.Generator, voice: VoiceKind, span: tuple[int, int]
    ) -> tuple[np.ndarray, np.ndarray]:
        """Place whispers or singing within a span, labelled by their level; hiss is no voice."""
        try:
            audio = np.zeros(K.SCENE_HOPS * K.HOP_SAMPLES, dtype=np.float32)
            labels = np.zeros(K.SCENE_HOPS, dtype=bool)
            sung = voice == VoiceKind.SINGING
            clips = self.__m_singing if sung else self.__m_whisper
            shares = self.__m_singing_shares if sung else self.__m_whisper_shares
            position = span[0] + int(rng.uniform(0.3, 1.5) * 50)
            while position < span[1] - 50:
                chosen = rng.choice(len(clips), p=shares)
                shift = float(rng.uniform(*K.VOICE_SHIFT)) if self.__m_shifts(rng) else 1.0
                whole = Formant_Shift_Voice(self.__m_loader(clips[chosen].m_path), shift)
                if sung:
                    late = max(0, whole.shape[0] - K.SINGING_PART_SECONDS * K.SAMPLE_RATE)
                    whole = whole[int(rng.integers(late + 1)) :]
                marks = self.__m_reader.m_fill_gaps(Formant_Whisper_Marks(whole))
                spoken = np.flatnonzero(marks)
                if spoken.shape[0] == 0:  # too short, or its own background covers the voice
                    position += 5
                    continue
                first = max(0, spoken[0] - 25)
                marks = marks[first : first + min(250, span[1] - position)]
                part = whole[first * K.HOP_SAMPLES : (first + marks.shape[0]) * K.HOP_SAMPLES]
                heard = part[np.repeat(marks, K.HOP_SAMPLES)]
                level = float(rng.uniform(*K.SINGING_LEVEL)) if sung else K.WHISPER_LEVEL
                gain = K.SPEECH_RMS * level / Formant_Rms(heard if marks.any() else part)
                begin = position * K.HOP_SAMPLES
                audio[begin : begin + part.shape[0]] = part * gain
                labels[position : position + marks.shape[0]] = marks
                position += marks.shape[0] + int(rng.uniform(0.6, 2.0) * 50)
            return self.__m_place_in_room(rng, self.s_EndSoftly(audio, span[1])), labels
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EndSoftly(audio: np.ndarray, end: int) -> np.ndarray:
        """Fade a voice that is cut off for the next one: a click would give the change away."""
        try:
            last = end * K.HOP_SAMPLES
            if last < audio.shape[0]:
                audio[last - K.FADE_SAMPLES : last] *= np.linspace(
                    1.0, 0.0, K.FADE_SAMPLES, dtype=np.float32
                )
            return audio
        except Exception:
            raise
        finally:
            pass

    def __m_place_in_room(self, rng: np.random.Generator, audio: np.ndarray) -> np.ndarray:
        """Let some voices sound in a room."""
        try:
            if not self.__m_responses or rng.random() >= K.ROOM_PROBABILITY:
                return audio
            chosen = self.__m_responses[rng.integers(len(self.__m_responses))]
            return Formant_Apply_Room(audio, self.__m_loader(chosen))
        except Exception:
            raise
        finally:
            pass

    def __m_add_noise(
        self, rng: np.random.Generator, audio: np.ndarray, labels: np.ndarray, kind: str
    ) -> bool:
        """Add a steady bed scaled to a random signal-to-noise ratio of the quietest voice."""
        try:
            if kind != "steady" and rng.random() >= K.NOISE_PROBABILITY:
                return False
            entry = self.__m_steady[rng.integers(len(self.__m_steady))]
            clip = self.__m_loader(entry.m_path)
            if clip.shape[0] == 0:
                return False
            start = int(rng.integers(max(1, clip.shape[0] - audio.shape[0])))
            bed = np.resize(clip[start:], audio.shape[0])
            voices = [np.repeat(labels == int(voice), K.HOP_SAMPLES) for voice in VoiceKind][1:]
            level = min(
                [Formant_Rms(audio[part]) for part in voices if part.any()] or [K.SPEECH_RMS]
            )
            ratio = rng.uniform(K.SNR_DB_MIN, K.SNR_DB_MAX)
            audio += (bed * level / Formant_Rms(bed) * 10.0 ** (-ratio / 20.0)).astype(np.float32)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_add_events(self, rng: np.random.Generator, audio: np.ndarray, count: int) -> bool:
        """Drop object sounds at random places and loudness."""
        try:
            for _ in range(count):
                entry = self.__m_events[rng.integers(len(self.__m_events))]
                sound = self.__m_loader(entry.m_path)[: 3 * K.SAMPLE_RATE]
                at = int(rng.integers(0, audio.shape[0] - K.SAMPLE_RATE))
                sound = sound[: audio.shape[0] - at]
                peak = float(np.max(np.abs(sound))) if sound.shape[0] else 0.0
                if peak <= 0.0:
                    continue
                level = rng.uniform(K.EVENT_PEAK_DB_MIN, K.EVENT_PEAK_DB_MAX)
                target = K.EVENT_PEAK * 10.0 ** (level / 20.0)
                audio[at : at + sound.shape[0]] += (sound / peak * target).astype(np.float32)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_finish(
        self, rng: np.random.Generator, audio: np.ndarray
    ) -> tuple[np.ndarray, float]:
        """Add the microphone floor, a random gain and sometimes a narrower band.

        Returns the audio and the highest frequency it still holds.
        """
        try:
            floor = 0.1 * 10.0 ** (rng.uniform(K.FLOOR_DB_MIN, K.FLOOR_DB_MAX) / 20.0)
            out = audio + floor * rng.standard_normal(audio.shape[0]).astype(np.float32)
            out = out * 10.0 ** (rng.uniform(K.GAIN_DB_MIN, K.GAIN_DB_MAX) / 20.0)
            cutoff = K.SAMPLE_RATE / 2.0
            if rng.random() < K.BAND_LIMIT_PROBABILITY:
                cutoff = float(rng.uniform(3400.0, 7500.0))
                out = self.__m_augmenter.m_band_limit(out, cutoff)
            return np.clip(out, -1.0, 1.0).astype(np.float32), cutoff
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_UtteranceId(path: str) -> str:
        """Return the utterance id that names a LibriSpeech file."""
        try:
            return path.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass
