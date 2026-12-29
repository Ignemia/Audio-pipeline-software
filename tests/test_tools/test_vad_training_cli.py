"""VadTrainingCli: attribution output and argument errors (torch-free paths)."""

import tempfile
from pathlib import Path

from src.dsp_core import ServiceResult
from src.dsp_nodes.speech_gate import ResonantCnnRunner
from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.onnx_exporter import OnnxExporter
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.vad_training_cli import VadTrainingCli
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class TestVadTrainingCli:
    """Exit codes and files of the commands that need no torch."""

    def test_attribution_command_writes_only_shippable_sources(self, tmp_path: Path) -> None:
        """ATTRIBUTION.md mentions the CC-BY source and not the NC one."""
        try:
            manifest = DatasetManifest()
            manifest.m_add(ManifestEntry("a.wav", "LibriSpeech", "CC-BY-4.0", ManifestRole.SPEECH))
            manifest.m_add(ManifestEntry("b.wav", "EARS", "CC-BY-NC-4.0", ManifestRole.SPEECH))
            mpath = tmp_path / "m.json"
            manifest.m_save(mpath)
            out = tmp_path / "ATTRIBUTION.md"
            args = ["attribution", "--manifest", str(mpath), "--out", str(out)]
            code = VadTrainingCli.s_Main(args)
            text = out.read_text(encoding="utf-8")
            assert code == 0 and "LibriSpeech" in text and "EARS" not in text
        except Exception:
            raise
        finally:
            pass

    def test_smoke_keeps_files_only_in_a_given_folder(self, tmp_path: Path, monkeypatch) -> None:
        """Without --out-dir the temporary folder is removed; with it the files land there."""
        try:
            temp_root, kept = tmp_path / "temp", tmp_path / "kept"
            temp_root.mkdir()
            monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
            stop = ServiceResult.s_Err("stop before training")
            monkeypatch.setattr(ResonantVadCnn, "m_build", lambda *_args: stop)
            assert VadTrainingCli.s_Main(["smoke"]) == 1
            assert list(temp_root.iterdir()) == []
            assert VadTrainingCli.s_Main(["smoke", "--out-dir", str(kept)]) == 1
            assert (kept / "corpus").is_dir() and list(temp_root.iterdir()) == []
        except Exception:
            raise
        finally:
            pass

    def test_a_manifest_that_cannot_be_read_says_why(self, tmp_path: Path, capsys) -> None:
        """attribution, benchmark and train print the reason before they end with code 1."""
        try:
            missing = str(tmp_path / "absent.json")
            reason = DatasetManifest().m_load(Path(missing)).m_get_message()
            for command in (
                ["attribution"],
                ["benchmark", "--model", "model.onnx"],
                ["train", "--out-dir", str(tmp_path)],
            ):
                assert VadTrainingCli.s_Main([*command, "--manifest", missing]) == 1
                assert reason in capsys.readouterr().out, command
        except Exception:
            raise
        finally:
            pass

    def test_default_outputs_do_not_depend_on_the_current_folder(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        """export writes where the app looks, and checkpoints stay below the repository."""
        try:
            monkeypatch.chdir(tmp_path)
            targets: list[Path] = []
            stop = ServiceResult.s_Err("stop before exporting")
            monkeypatch.setattr(
                OnnxExporter, "m_export", lambda *args: targets.append(args[2]) or stop
            )
            assert VadTrainingCli.s_Main(["export", "--ckpt", "absent.pt"]) == 1
            assert targets == [Path(ResonantCnnRunner.s_DefaultModelPath())]
            assert targets[0].is_absolute() and Path(K.CHECKPOINT_DIR).is_absolute()
        except Exception:
            raise
        finally:
            pass

    def test_unknown_command_and_missing_manifest_fail(self, tmp_path: Path) -> None:
        """Bad usage returns a non-zero exit code instead of raising."""
        try:
            assert VadTrainingCli.s_Main(["nope"]) != 0
            missing = str(tmp_path / "absent.json")
            assert VadTrainingCli.s_Main(["attribution", "--manifest", missing]) == 1
        except Exception:
            raise
        finally:
            pass
