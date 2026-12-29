"""Checkpoints of VadTrainer survive a failed save and a later run (no torch needed)."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.synthetic_energy_runner import SyntheticEnergyRunner
from tools.vad_training.teacher_labeler import TeacherLabeler
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_trainer import VadTrainer


class TestVadTrainerCheckpoint:
    """Hours of training are not lost."""

    @staticmethod
    def c_Trainer(monkeypatch: pytest.MonkeyPatch, folder: Path) -> VadTrainer:
        """A trainer whose torch.save writes the loss as text, or half of it and then fails."""
        try:

            def save(content: dict[str, object], target: Path) -> bool:
                """Write the loss; a negative one stands for a full disk."""
                loss = content["val_loss"]
                target.write_text(str(loss), encoding="utf-8")
                if isinstance(loss, float) and loss < 0.0:
                    raise OSError("disk full")
                return True

            host = OptionalModuleHost()
            model = ResonantVadCnn(host)
            monkeypatch.setattr(host, "m_require", lambda _name: SimpleNamespace(save=save))
            container = SimpleNamespace(state_dict=dict)
            monkeypatch.setattr(model, "m_get_container", lambda: container)
            empty = VadDataset([], "train", TeacherLabeler(SyntheticEnergyRunner()))
            return VadTrainer(host, model, empty, empty, folder)
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_save_keeps_the_best_model_so_far(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A full disk leaves the last good file as it was, and nothing half written beside it."""
        try:
            trainer = self.c_Trainer(monkeypatch, tmp_path)
            path = tmp_path / "ckpt_best.pt"
            assert trainer.m_save_checkpoint(path, 0.5)
            with pytest.raises(RuntimeError, match="disk full"):
                trainer.m_save_checkpoint(path, -1.0)
            assert path.read_text(encoding="utf-8") == "0.5"
            assert [entry.name for entry in tmp_path.iterdir()] == ["ckpt_best.pt"]
        except Exception:
            raise
        finally:
            pass

    def test_a_new_run_keeps_the_model_of_the_earlier_ones(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each earlier best gets the next free number; an empty folder needs nothing."""
        try:
            trainer = self.c_Trainer(monkeypatch, tmp_path)
            path = tmp_path / "ckpt_best.pt"
            assert trainer.m_keep_previous(path) is None
            for loss in (0.3, 0.2, 0.1):
                trainer.m_keep_previous(path)
                assert trainer.m_save_checkpoint(path, loss)
            kept = {entry.name: entry.read_text(encoding="utf-8") for entry in tmp_path.iterdir()}
            assert kept == {"ckpt_best_1.pt": "0.3", "ckpt_best_2.pt": "0.2", "ckpt_best.pt": "0.1"}
        except Exception:
            raise
        finally:
            pass
