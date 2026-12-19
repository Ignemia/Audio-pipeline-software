"""VadTrainer refuses unusable data and survives an empty validation split (needs torch)."""

from pathlib import Path

import pytest

from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.synthetic_vad_corpus import SyntheticVadCorpus
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_trainer import VadTrainer

torch = pytest.importorskip("torch")


class TestVadTrainer:
    """A success result always comes with trained weights."""

    @staticmethod
    def c_Trainer(train: VadDataset, val: VadDataset, out: Path) -> VadTrainer:
        """Small model on the CPU."""
        try:
            host = TorchModuleHost()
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
                VadDataset(entries, "train", labeler), VadDataset(entries, "val", labeler), out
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
            manifest, _ = SyntheticVadCorpus().m_write(tmp_path / "corpus", per_split=2)
            entries = manifest.m_iter_shippable()
            labeler = TeacherLabeler(SyntheticEnergyRunner())
            trainer = self.c_Trainer(
                VadDataset(entries, "train", labeler), VadDataset([], "val", labeler), tmp_path
            )
            res = trainer.m_train(6)
            assert res.m_is_ok(), res.m_get_message()
            losses = [row["train"] for row in trainer.m_history]
            assert f"{min(losses):.4f}" in res.m_get_message()
        except Exception:
            raise
        finally:
            pass
