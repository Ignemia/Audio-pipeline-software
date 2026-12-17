"""VadTrainingCli: attribution output and argument errors (torch-free paths)."""

from pathlib import Path

from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.vad_training_cli import VadTrainingCli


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
