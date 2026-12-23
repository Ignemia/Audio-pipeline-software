"""FormantSceneMixer: reproducible scenes, split separation (FP1-T-02, FP1-T-04)."""

import json
from pathlib import Path

import numpy as np
import pytest

from tests.support.formant_training_fixtures import FormantTrainingFixtures
from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.formant_scene_mixer import FormantSceneMixer
from tools.vad_training.formant_scene_mixer.utils import (
    Formant_Apply_Room,
    Formant_Shift_Bands,
    Formant_Shift_Voice,
    Formant_Speaker_Shares,
    Formant_Split_Of,
    Formant_Whisper_Marks,
)
from tools.vad_training.formant_training_cli.utils import Formant_Whisper_Entries
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.manifest_entry import ManifestEntry


class TestFormantSceneMixer:
    """Scenes are reproducible and never cross splits."""

    def __m_mixer(self, split: str = "train") -> FormantSceneMixer:
        """Build a mixer over the in-memory clips."""
        try:
            clips = FormantTrainingFixtures.s_Clips()
            return FormantSceneMixer(
                FormantTrainingFixtures.s_Entries(),
                split,
                FormantTrainingFixtures.s_Words(),
                FormantTrainingFixtures.s_Bands(),
                [],
                clips.__getitem__,
            )
        except Exception:
            raise
        finally:
            pass

    def test_scenes_reproduce_and_hit_snr(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Same index, same scene; labels fit the kind; the noise ratio is the requested one."""
        try:
            kinds: set[str] = set()
            for index in range(40):
                first = self.__m_mixer().m_make_scene(index)
                again = self.__m_mixer().m_make_scene(index)
                assert first.m_is_ok(), first.m_get_message()
                kinds.add(first.m_get_message())
                data, repeat = first.m_get_data(), again.m_get_data()
                assert data is not None and repeat is not None
                audio, labels, bands = data
                assert np.array_equal(audio, repeat[0])
                assert audio.shape == (160000,) and labels.shape == (500,)
                assert np.abs(audio).max() <= 1.0 and np.isfinite(audio).all()
                if first.m_get_message() == "speech":
                    assert labels.any() and np.isfinite(bands[:3]).all()
                else:
                    assert not labels.any() or first.m_get_message() == "whisper"
                    assert np.isnan(bands).all()
            assert kinds >= {"speech", "events", "steady"}
            only_speech_and_noise = {
                "EVENTS_SHARE": 0.0, "STEADY_SHARE": 0.0, "WHISPER_SHARE": 0.0,
                "SNR_DB_MIN": 10.0, "SNR_DB_MAX": 10.0, "NOISE_PROBABILITY": 1.0,
                "EVENT_PEAK": 0.0, "FLOOR_DB_MIN": -200.0, "FLOOR_DB_MAX": -200.0,
                "GAIN_DB_MIN": 0.0, "GAIN_DB_MAX": 0.0, "BAND_LIMIT_PROBABILITY": 0.0,
            }
            for name, value in only_speech_and_noise.items():
                monkeypatch.setattr(K, name, value)
            for index in range(5):
                made = self.__m_mixer().m_make_scene(index).m_get_data()
                assert made is not None
                audio, labels, _ = made
                speaking = np.repeat(labels, K.HOP_SAMPLES)
                noise = np.mean(audio[~speaking] ** 2)
                speech = np.mean(audio[speaking] ** 2) - noise
                assert abs(10.0 * np.log10(speech / noise) - 10.0) < 0.5
            monkeypatch.setattr(K, "BAND_LIMIT_PROBABILITY", 1.0)
            narrowed = [self.__m_mixer().m_make_scene(index).m_get_data() for index in range(12)]
            assert all(made is not None and np.isfinite(made[2][:3]).all() for made in narrowed)
            assert any(made is not None and np.isnan(made[2][4]).all() for made in narrowed)
        except Exception:
            raise
        finally:
            pass

    def test_splits_do_not_overlap(self) -> None:
        """No file is in two splits, sealed files never appear, unreleasable ones never train."""
        try:
            train = set(self.__m_mixer("train").m_get_clip_paths())
            dev = set(self.__m_mixer("dev").m_get_clip_paths())
            assert train and dev and not train & dev
            assert not any("sealed" in path for path in train | dev)
            assert "data/fsd50k/dev/14.wav" not in train
            shared = ManifestEntry(
                "data/librispeech/dev/a/a-9.flac", "librispeech", "CC-BY-4.0",
                ManifestRole.SPEECH, "libri-a", "", VocalStyle.NORMAL,
            )
            entries = [*FormantTrainingFixtures.s_Entries(), shared]
            bands, words = FormantTrainingFixtures.s_Bands(), FormantTrainingFixtures.s_Words()
            checked = FormantSceneMixer(entries, "dev", words, bands)
            assert shared.m_path not in checked.m_get_clip_paths(), "a trained speaker is not dev"
            assert Formant_Split_Of("data/sealed/ears/p007/a.wav") == "sealed"
            with pytest.raises(RuntimeError):
                self.__m_mixer("sealed")
        except Exception:
            raise
        finally:
            pass

    def test_shifted_voice_moves_sound_and_bands_together(self) -> None:
        """A tone, its duration and the target band all follow the same factor."""
        try:
            tone = np.sin(2 * np.pi * 500 * np.arange(32000) / 16000).astype(np.float32)
            bands = np.array([[450.0, 200.0], [np.nan, np.nan]])
            for shift in (0.85, 1.1):
                moved = Formant_Shift_Voice(tone, shift)
                assert moved.shape[0] == pytest.approx(32000 / shift, rel=0.01)
                spectrum = np.abs(np.fft.rfft(moved))
                peak = np.argmax(spectrum) * 16000 / moved.shape[0]
                assert peak == pytest.approx(500 * shift, rel=0.01)
                new = Formant_Shift_Bands(bands, shift)
                assert new[0] == pytest.approx(bands[0] * shift) and np.isnan(new[1]).all()
            assert Formant_Shift_Voice(tone, 1.0) is tone
        except Exception:
            raise
        finally:
            pass

    def test_hiss_between_whispers_is_not_marked(self) -> None:
        """Pauses full of hiss stay noise; a clip whose hiss covers the whisper marks nothing."""
        try:
            rng = np.random.default_rng(0)
            truth = np.zeros(200, dtype=bool)
            truth[40:90] = truth[130:170] = True
            whisper = rng.standard_normal(64000) * np.repeat(truth, K.HOP_SAMPLES) * 0.03
            for below_db, found in ((40.0, True), (15.0, True), (0.0, False)):
                hiss = rng.standard_normal(64000) * 0.03 * 10.0 ** (-below_db / 20.0)
                marks = Formant_Whisper_Marks((whisper + hiss).astype(np.float32))
                assert marks.shape == truth.shape
                assert marks.any() == found
                if found:
                    assert marks[truth].mean() > 0.95 and marks[~truth].mean() < 0.05
            assert not Formant_Whisper_Marks(np.zeros(100, dtype=np.float32)).any()
        except Exception:
            raise
        finally:
            pass

    def test_no_whisperer_drowns_the_others(self) -> None:
        """A hundred clips of one person count ten times as much as a single clip, not 100 times."""
        try:
            shares = Formant_Speaker_Shares(["a"] * 100 + ["b"])
            assert shares.sum() == pytest.approx(1.0)
            assert shares[:100].sum() == pytest.approx(10.0 * shares[100])
            assert Formant_Speaker_Shares([]).shape == (0,)
        except Exception:
            raise
        finally:
            pass

    def test_whisper_folders_split_whole_speakers(self, tmp_path: Path) -> None:
        """Whisper recordings follow their folder and carry licence, speaker and style."""
        try:
            for part, speaker in (("train", "sp1"), ("dev", "sp7")):
                folder = tmp_path / "whisper/hindi" / part / speaker
                folder.mkdir(parents=True)
                (folder / f"{speaker}_01.flac").write_bytes(b"")
            about = {"name": "hindi", "licence": "MIT", "author": "someone"}
            (tmp_path / "whisper/hindi/source.json").write_text(json.dumps(about))
            entries = Formant_Whisper_Entries(tmp_path)
            assert [Formant_Split_Of(entry.m_path) for entry in entries] == ["dev", "train"]
            assert [entry.m_speaker_id for entry in entries] == ["hindi-sp7", "hindi-sp1"]
            assert all(entry.m_is_shippable() for entry in entries)
            assert all(entry.m_style == VocalStyle.WHISPER for entry in entries)
        except Exception:
            raise
        finally:
            pass

    def test_room_response_keeps_timing_and_level(self) -> None:
        """A delayed room response is aligned at its direct sound."""
        try:
            signal = np.zeros(1000, dtype=np.float32)
            signal[100] = 1.0
            response = np.zeros(400, dtype=np.float32)
            response[50], response[200] = 1.0, 0.3
            wet = Formant_Apply_Room(signal, response)
            assert int(np.argmax(np.abs(wet))) == 100 and wet.shape == signal.shape
            assert np.isclose(np.sqrt(np.mean(wet**2)), np.sqrt(np.mean(signal**2)), rtol=0.01)
        except Exception:
            raise
        finally:
            pass
