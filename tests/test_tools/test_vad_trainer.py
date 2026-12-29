"""VadTrainer refuses unusable data and survives an empty validation split (needs torch)."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import ServiceResult, StatusCode
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tools.vad_training.enums import DatasetSplit, ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_trainer import VadTrainer

torch = pytest.importorskip("torch")


class TestVadTrainer:
    """A success result always comes with trained weights."""

    @staticmethod
    def c_Trainer(train: VadDataset, val: VadDataset, out: Path) -> VadTrainer:
        """Small model on the CPU."""
        try:
            host = OptionalModuleHost()
            model = ResonantVadCnn(host, channels=8, dilations=(1,))
            assert model.m_build().m_is_ok()
            return VadTrainer(host, model, train, val, out, batch_size=4)
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_clips_fail_without_a_checkpoint(self, tmp_path: Path) -> None:
        """No clip can be read: ERROR with the reason, and no file that looks like a model."""
        try:
            entries = [
                ManifestEntry(f"missing_{i}.flac", "LibriSpeech", "CC-BY-4.0", ManifestRole.SPEECH)
                for i in range(40)
            ]
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            out = tmp_path / "out"
            trainer = self.c_Trainer(
                VadDataset(entries, DatasetSplit.TRAIN, labeler),
                VadDataset(entries, DatasetSplit.VALIDATION, labeler),
                out,
            )
            res = trainer.m_train(3)
            assert res.m_is_err() and "could not be used" in res.m_get_message()
            assert not (out / "ckpt_best.pt").exists()
        except Exception:
            raise
        finally:
            pass

    def test_empty_validation_split_still_keeps_the_best_epoch(self, tmp_path: Path) -> None:
        """NaN validation falls back to the training loss instead of freezing epoch 0."""
        try:
            manifest = SyntheticVadCorpus().m_write(tmp_path / "corpus", per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            trainer = self.c_Trainer(
                VadDataset(entries, DatasetSplit.TRAIN, labeler),
                VadDataset([], DatasetSplit.VALIDATION, labeler),
                tmp_path,
            )
            res = trainer.m_train(6)
            assert res.m_is_ok(), res.m_get_message()
            losses = [row["train"] for row in trainer.m_history]
            assert f"{min(losses):.4f}" in res.m_get_message()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("case", ["no teacher", "no speech clips", "teacher hears nothing"])
    def test_training_without_speech_is_an_error(self, tmp_path: Path, case: str) -> None:
        """KD-040: a detector that never saw speech is never reported as trained."""
        try:
            manifest = SyntheticVadCorpus().m_write(tmp_path / "corpus", per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            if case == "no teacher":
                broken = ScriptedVadRunner(np.zeros(1, dtype=np.float32), fail_at_hop=0)
                labeler = TeacherLabeler(broken)
            elif case == "no speech clips":
                entries = [e for e in entries if e.m_role != ManifestRole.SPEECH]
            else:
                labeler = TeacherLabeler(SyntheticEnergyRunner(), on_threshold=2.0)
            trainer = self.c_Trainer(
                VadDataset(entries, DatasetSplit.TRAIN, labeler),
                VadDataset([], DatasetSplit.VALIDATION, labeler),
                tmp_path,
            )
            assert trainer.m_train(1).m_is_err()
            assert not (tmp_path / "ckpt_best.pt").exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("case", ["crash", "unreadable"])
    def test_failed_validation_is_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
    ) -> None:
        """KD-055: a validation split that cannot be used is not treated as an empty one."""
        try:
            manifest = SyntheticVadCorpus().m_write(tmp_path / "corpus", per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            val = VadDataset(entries, DatasetSplit.VALIDATION, labeler)
            assert val.m_size() > 0
            if case == "unreadable":
                broken = ServiceResult.s_Err("broken file", StatusCode.ERROR)
                monkeypatch.setattr(val, "m_get_item", lambda _index: broken)
            out = tmp_path / "out"
            trainer = self.c_Trainer(VadDataset(entries, DatasetSplit.TRAIN, labeler), val, out)
            if case == "crash":
                forward = ResonantVadCnn.m_forward

                def fail_in_validation(model: ResonantVadCnn, x: object) -> object:
                    """Out of memory only outside training."""
                    if not model.m_get_container().training:
                        raise MemoryError("out of memory")
                    return forward(model, x)

                monkeypatch.setattr(ResonantVadCnn, "m_forward", fail_in_validation)
            res = trainer.m_train(1)
            assert res.m_is_err() and "Validation failed" in res.m_get_message()
            assert not (out / "ckpt_best.pt").exists()
        except Exception:
            raise
        finally:
            pass
