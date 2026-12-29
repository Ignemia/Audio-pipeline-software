"""VadBenchmark metrics on synthetic score/label arrays (no model needed)."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.labelled_clip import LabelledClip
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_benchmark import VadBenchmark, vad_benchmark
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_dataset.utils import Vad_Load_Audio16k
from tools.vad_training.vad_training_constants import VadTrainingConstants


class TestVadBenchmark:
    """F1, FAR at the target FRR, onset latency and clipped-onset rate."""

    def test_perfect_detector_scores_one(self) -> None:
        """Scores equal to the labels give F1 = 1, no false alarms and zero onset latency."""
        try:
            labels = np.zeros((2, 100))
            labels[:, 20:60] = 1.0
            metrics = VadBenchmark().m_compute_metrics(labels.copy(), labels)
            assert metrics["f1"] == 1.0 and metrics["far_at_target_frr"] == 0.0
            assert metrics["onset_latency_ms"] == 0.0 and metrics["clipped_onset_rate"] == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_late_detector_reports_latency_and_clipping(self) -> None:
        """A detector firing 5 frames (100 ms) late clips every onset."""
        try:
            labels = np.zeros((1, 100))
            labels[0, 20:60] = 1.0
            scores = np.zeros((1, 100))
            scores[0, 25:60] = 0.9
            metrics = VadBenchmark().m_compute_metrics(scores, labels)
            assert metrics["onset_latency_ms"] == 100.0
            assert metrics["clipped_onset_rate"] == 1.0
            assert 0.8 < metrics["f1"] < 1.0
        except Exception:
            raise
        finally:
            pass

    def test_empty_input_returns_no_metrics(self) -> None:
        """No scored items -> empty report instead of an exception."""
        try:
            empty = np.zeros((0, 100))
            assert VadBenchmark().m_compute_metrics(empty, empty) == {}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Report(model_f1: float, whisper: float, yell: float) -> dict[str, float]:
        """Report with Silero at 0.90 overall and 0.50 on whisper and yell."""
        try:
            return {
                "silero.f1": 0.90,
                "silero.style_whisper.f1": 0.50,
                "silero.style_yell.f1": 0.50,
                "resonant_cnn.f1": model_f1,
                "resonant_cnn.style_whisper.f1": whisper,
                "resonant_cnn.style_yell.f1": yell,
            }
        except Exception:
            raise
        finally:
            pass

    def test_acceptance_gate(self) -> None:
        """Within 2 F1 points of Silero and better on whisper and yell; otherwise refused."""
        try:
            bench = VadBenchmark()
            assert bench.m_check_acceptance(self.c_Report(0.885, 0.6, 0.6)).m_is_ok()
            assert bench.m_check_acceptance(self.c_Report(0.87, 0.6, 0.6)).m_is_err()
            assert bench.m_check_acceptance(self.c_Report(0.95, 0.5, 0.6)).m_is_err()
            assert bench.m_check_acceptance(self.c_Report(0.95, 0.6, 0.4)).m_is_err()
            assert bench.m_check_acceptance({"resonant_cnn.f1": 0.9}).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_unloadable_model_is_an_error(self, tmp_path: Path) -> None:
        """A mistyped model path never ends as 'benchmark done' with baselines only."""
        try:
            manifest, _ = SyntheticVadCorpus().m_write(tmp_path, per_split=1)
            test_set = VadDataset(
                manifest.m_iter_all(), "test", TeacherLabeler(SyntheticEnergyRunner())
            )
            res = VadBenchmark().m_run(tmp_path / "missing.onnx", test_set)
            assert res.m_is_err() and "not found" in res.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_scores_only_use_finished_hops(self) -> None:
        """A 512-sample detector that fires on the first hop is visible from frame 1 on, not 0."""
        try:
            runner = ScriptedVadRunner(np.ones(200, dtype=np.float32), hop_samples=512)
            audio = np.zeros(32_000, dtype=np.float32)
            labels = np.zeros((100, 2), dtype=np.float32)
            items = [LabelledClip(audio, labels, VocalStyle.NORMAL)]
            scores = VadBenchmark().m_score(runner, items)
            assert scores[0, 0] == 0.0 and scores[0, 1] == 1.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("missing", [0, 1, 4])
    def test_missing_clips_are_counted_and_too_many_fail(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: int
    ) -> None:
        """A part of the test set is never reported as the whole."""
        try:
            manifest, _ = SyntheticVadCorpus().m_write(tmp_path, per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            test_set = VadDataset(entries, "test", labeler)
            size = test_set.m_size()
            is_failure = missing > VadTrainingConstants.MAX_SKIPPED_FRACTION * size
            assert is_failure == (missing == 4)
            tested = [test_set.m_get_entry(index) for index in range(size)]
            voices = [Path(e.m_path) for e in tested if e.m_role != ManifestRole.NOISE]
            for path in voices[:missing]:
                path.unlink()
            monkeypatch.setattr(vad_benchmark, "ResonantCnnRunner", self.c_LoadedRunner)
            res = VadBenchmark().m_run(Path("x"), test_set)
            report = res.m_get_data()
            if is_failure:
                assert res.m_is_err() and f"{missing} of {size}" in res.m_get_message()
            else:
                assert report is not None
                assert report["items"] == size - missing and report["skipped"] == missing
        except Exception:
            raise
        finally:
            pass

    def test_a_rendering_error_reaches_the_result(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The reason of a failed pass is not replaced by an empty test set."""
        try:

            def fail(_test_set: VadDataset, _index: int, _snr_db: float | None) -> ServiceResult:
                """Fail outside the item's own error answer."""
                raise MemoryError("out of memory")

            manifest, _ = SyntheticVadCorpus().m_write(tmp_path, per_split=1)
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            monkeypatch.setattr(vad_benchmark, "ResonantCnnRunner", self.c_LoadedRunner)
            monkeypatch.setattr(VadDataset, "m_get_audio_item", fail)
            test_set = VadDataset(manifest.m_iter_all(), "test", labeler)
            res = VadBenchmark().m_run(Path("x"), test_set)
            assert res.m_is_err() and "out of memory" in res.m_get_message()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_LoadedRunner() -> SyntheticEnergyRunner:
        """Stand-in for the trained model."""
        try:
            runner = SyntheticEnergyRunner()
            vars(runner)["m_load"] = lambda _path: ServiceResult.s_Ok(True)
            return runner
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("noise", ["none", "unreadable", "silent", "usable"])
    def test_snr_rows_need_real_noise(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, noise: str
    ) -> None:
        """KD-053: clean audio is never reported as a score at some SNR."""
        try:
            manifest, _ = SyntheticVadCorpus().m_write(tmp_path, per_split=2)
            entries = manifest.m_iter_shippable()
            noise_paths = {
                e.m_path for e in entries if e.m_role in (ManifestRole.NOISE, ManifestRole.MUSIC)
            }
            if noise == "none":
                entries = [e for e in entries if e.m_path not in noise_paths]

            def load(path: str) -> np.ndarray:
                """Synthetic clip, or a broken or silent noise file."""
                if path in noise_paths and noise == "unreadable":
                    raise OSError("broken file")
                clip = Vad_Load_Audio16k(path)
                return np.zeros_like(clip) if path in noise_paths and noise == "silent" else clip

            monkeypatch.setattr(vad_benchmark, "ResonantCnnRunner", self.c_LoadedRunner)
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            res = VadBenchmark().m_run(Path("x"), VadDataset(entries, "test", labeler, loader=load))
            report = res.m_get_data()
            if noise == "unreadable":
                assert res.m_is_err() and "broken file" in res.m_get_message()
                return
            assert res.m_is_ok() and report is not None
            assert "resonant_cnn.f1" in report
            assert any("snr_" in key for key in report) is (noise == "usable")
            assert ("without SNR rows" in res.m_get_message()) is (noise != "usable")
        except Exception:
            raise
        finally:
            pass
