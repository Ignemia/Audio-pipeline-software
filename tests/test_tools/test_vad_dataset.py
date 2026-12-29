"""VadDataset: speaker-disjoint splits, reproducible items and runtime/training feature parity."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate import ResonantCnnRunner
from tests.support.fake_onnx_session_host import FakeOnnxSessionHost
from tools.vad_training.enums import DatasetSplit, ManifestRole
from tools.vad_training.singing_labeler import SingingLabeler
from tools.vad_training.speaker_splitter import SpeakerSplitter
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_dataset.utils import Vad_Load_Audio16k
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class TestVadDataset:
    """Plumbing guarantees that real data inherits."""

    @staticmethod
    def c_Sets(tmp_path: Path) -> tuple[list, dict[str, VadDataset]]:
        """Synthetic corpus plus one dataset per split (energy teacher)."""
        try:
            manifest = SyntheticVadCorpus().m_write(tmp_path, per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            sets = {s.value: VadDataset(entries, s, labeler) for s in DatasetSplit}
            return entries, sets
        except Exception:
            raise
        finally:
            pass

    def test_splits_are_speaker_disjoint_and_stable(self, tmp_path: Path) -> None:
        """A speaker lands in exactly one split, deterministically."""
        try:
            entries, sets = self.c_Sets(tmp_path)
            splits = {e.m_speaker_id: SpeakerSplitter.s_SplitOf(e.m_speaker_id) for e in entries}
            assert set(splits.values()) == set(DatasetSplit)
            assert sum(ds.m_size() for ds in sets.values()) == len(entries)
            assert SpeakerSplitter.s_SplitOf("spk5") == SpeakerSplitter.s_SplitOf("spk5")
        except Exception:
            raise
        finally:
            pass

    def test_items_are_reproducible_with_documented_shapes(self, tmp_path: Path) -> None:
        """Same index -> identical features/labels; shapes are [100, 64] and [100, 2]."""
        try:
            _, sets = self.c_Sets(tmp_path)
            first = sets["train"].m_get_item(0).m_get_data()
            again = sets["train"].m_get_item(0).m_get_data()
            assert first is not None and again is not None
            assert first.m_features.shape == (K.SEGMENT_FRAMES, K.N_MELS)
            assert first.m_labels.shape == (K.SEGMENT_FRAMES, 2)
            assert np.array_equal(first.m_features, again.m_features)
            assert np.array_equal(first.m_labels, again.m_labels)
            assert np.isfinite(first.m_features).all()
            assert sets["train"].m_get_item(10_000).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_labels_follow_the_role(self, tmp_path: Path) -> None:
        """Speech clips fill the speech column, singing clips the singing column."""
        try:
            _, sets = self.c_Sets(tmp_path)
            seen = {"speech": 0.0, "singing": 0.0}
            for ds in sets.values():
                for i in range(ds.m_size()):
                    item = ds.m_get_item(i).m_get_data()
                    assert item is not None
                    seen["speech"] += float(item.m_labels[:, 0].sum())
                    seen["singing"] += float(item.m_labels[:, 1].sum())
            assert seen["speech"] > 0.0 and seen["singing"] > 0.0
            for name, ds in sets.items():
                total = 0.0
                for i in range(ds.m_size()):
                    item = ds.m_get_audio_item(i).m_get_data()
                    total += 0.0 if item is None else float(item.m_labels[:, 0].sum())
                assert total > 0.0, f"{name} split has no speech label"
        except Exception:
            raise
        finally:
            pass

    def test_training_features_equal_runtime_features(self, tmp_path: Path) -> None:
        """The runner's per-hop mel+CMVN input equals the dataset features for the same audio."""
        try:
            _, sets = self.c_Sets(tmp_path)
            audio_res = sets["train"].m_get_audio_item(0).m_get_data()
            assert audio_res is not None
            audio = audio_res.m_audio
            expected = sets["train"].m_compute_features(audio)
            host = FakeOnnxSessionHost()
            runner = ResonantCnnRunner(host)
            assert runner.m_load(__file__).m_is_ok()
            out = np.zeros(2, dtype=np.float32)
            for t in range(K.SEGMENT_FRAMES):
                runner.m_infer_into(audio[t * K.HOP_SAMPLES : (t + 1) * K.HOP_SAMPLES], out)
            seen = np.stack([f["features"][0] for f in host.m_feeds_seen])
            np.testing.assert_allclose(seen, expected, atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_wav_loader_resamples_to_16k(self, tmp_path: Path) -> None:
        """A 48 kHz int16 file comes back mono at 16 kHz with the right duration."""
        try:
            from scipy.io import wavfile

            t = np.arange(48000) / 48000.0
            path = tmp_path / "tone48.wav"
            wavfile.write(path, 48000, (0.4 * np.sin(2 * np.pi * 440 * t) * 32000).astype(np.int16))
            x = Vad_Load_Audio16k(str(path))
            assert x.dtype == np.float32 and x.shape[0] == 16000
            assert 0.3 < float(np.max(np.abs(x))) < 0.5
        except Exception:
            raise
        finally:
            pass

    def test_no_clip_is_shared_between_splits(self, tmp_path: Path) -> None:
        """Noise clips are split like voices, so the benchmark never hears training noise."""
        try:
            entries, sets = self.c_Sets(tmp_path)
            assert any(e.m_role.value == "noise" for e in entries)
            paths = {
                name: {ds.m_get_entry(i).m_path for i in range(ds.m_size())}
                for name, ds in sets.items()
            }
            assert not paths["train"] & paths["test"]
            assert not paths["train"] & paths["val"]
            assert not paths["val"] & paths["test"]
            for name, ds in sets.items():
                roles = {ds.m_get_entry(i).m_role.value for i in range(ds.m_size())}
                assert roles == {"speech", "singing", "noise"}, name
        except Exception:
            raise
        finally:
            pass

    def test_noise_items_are_all_negative(self, tmp_path: Path) -> None:
        """A noise clip is an item of its own with no speech and no singing label."""
        try:
            _, sets = self.c_Sets(tmp_path)
            ds = sets["train"]
            noise = [i for i in range(ds.m_size()) if ds.m_get_entry(i).m_role.value == "noise"]
            assert noise
            for i in noise:
                item = ds.m_get_audio_item(i).m_get_data()
                assert item is not None and float(item.m_labels.sum()) == 0.0
                assert float(np.abs(item.m_audio).max()) > 0.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("broken", ["noise clip", "excerpt", "features"])
    def test_a_failed_step_is_an_error_and_not_an_item(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, broken: str
    ) -> None:
        """Unread noise is never clean audio, and lost sound never carries speech labels."""
        try:
            entries, _ = self.c_Sets(tmp_path)
            noise_paths = {e.m_path for e in entries if e.m_role == ManifestRole.NOISE}

            def load(path: str) -> np.ndarray:
                """Read a clip; in the first case the noise files are damaged."""
                if broken == "noise clip" and path in noise_paths:
                    raise OSError("damaged file")
                clip = Vad_Load_Audio16k(path)
                return clip.reshape(1, 1, -1) if broken == "excerpt" else clip

            if broken == "features":
                monkeypatch.setattr(MelFilterbank, "m_process_into", lambda *_args: False)
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            train = VadDataset(entries, DatasetSplit.TRAIN, labeler, loader=load)
            voices = [
                i for i in range(train.m_size()) if train.m_get_entry(i).m_path not in noise_paths
            ]
            assert voices
            assert all(train.m_get_item(i).m_is_err() for i in voices)
            assert all("failed" in train.m_get_item(i).m_get_message() for i in voices)
        except Exception:
            raise
        finally:
            pass

    def test_every_epoch_draws_new_audio_reproducibly(self, tmp_path: Path) -> None:
        """Epoch 1 differs from epoch 0, and going back to epoch 0 restores it exactly."""
        try:
            _, sets = self.c_Sets(tmp_path)
            ds = sets["train"]
            renders = []
            for epoch in (0, 1, 0):
                ds.m_set_epoch(epoch)
                item = ds.m_get_audio_item(0).m_get_data()
                assert item is not None
                renders.append(item.m_audio)
            assert not np.array_equal(renders[0], renders[1])
            assert np.array_equal(renders[0], renders[2])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("noise_db", "voice_db"), [(-60.0, -20.0), (-45.0, -20.0), (-75.0, -45.0)]
    )
    def test_pauses_in_singing_clips_are_not_singing(
        self, noise_db: float, voice_db: float
    ) -> None:
        """KD-044: the level is judged against the whole clip, also when an excerpt is a pause."""
        try:
            rate = K.SAMPLE_RATE
            rng = np.random.default_rng(3)
            t = np.arange(6 * rate) / rate
            sung = (t < 2.0) | (t >= 5.0)
            tone = np.sqrt(2.0) * 10.0 ** (voice_db / 20.0) * np.sin(2.0 * np.pi * 300.0 * t)
            noise = 10.0 ** (noise_db / 20.0) * rng.standard_normal(t.shape[0])
            clip = (np.where(sung, tone, 0.0) + noise).astype(np.float32)
            labels = SingingLabeler.s_Label(clip, clip)
            truth = sung[:: K.HOP_SAMPLES].astype(np.float32)
            assert np.array_equal(labels, truth)
            pause = clip[2 * rate + K.HOP_SAMPLES : 4 * rate]
            assert SingingLabeler.s_Label(clip, pause).sum() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_singing_without_pauses_and_silence_are_labelled(self) -> None:
        """Steady and slowly fading singing stays singing; padding and silence never are."""
        try:
            t = np.arange(4 * K.SAMPLE_RATE) / K.SAMPLE_RATE
            steady = (0.1 * np.sin(2.0 * np.pi * 300.0 * t)).astype(np.float32)
            assert SingingLabeler.s_Label(steady, steady).min() == 1.0
            fading = (steady * 10.0 ** (-18.0 * t / t[-1] / 20.0)).astype(np.float32)
            assert SingingLabeler.s_Label(fading, fading).min() == 1.0
            padded = np.concatenate([steady, np.zeros_like(steady)])
            assert SingingLabeler.s_Label(steady, padded).sum() == t.shape[0] // K.HOP_SAMPLES
            silence = np.zeros_like(steady)
            assert SingingLabeler.s_Label(silence, silence).sum() == 0.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("kind", [np.uint8, np.int16, np.int32])
    def test_wav_silence_stays_silent_in_every_sample_format(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: type
    ) -> None:
        """KD-056: 8-bit WAV stores silence as 128; loading it must not add an offset."""
        try:
            from scipy.io import wavfile

            monkeypatch.setattr("importlib.util.find_spec", lambda _name: None)
            middle = 128.0 if kind is np.uint8 else 0.0
            peak = 127.0 if kind is np.uint8 else float(np.iinfo(kind).max)
            tone = 0.5 * np.sin(2.0 * np.pi * 440.0 * np.arange(K.SAMPLE_RATE) / K.SAMPLE_RATE)
            path = tmp_path / "clip.wav"
            for wave, expected in ((np.zeros_like(tone), 0.0), (tone, 0.5)):
                wavfile.write(path, K.SAMPLE_RATE, (wave * peak + middle).round().astype(kind))
                loaded = Vad_Load_Audio16k(str(path))
                assert abs(float(np.max(np.abs(loaded))) - expected) < 0.01
                assert abs(float(np.mean(loaded))) < 0.005
        except Exception:
            raise
        finally:
            pass
