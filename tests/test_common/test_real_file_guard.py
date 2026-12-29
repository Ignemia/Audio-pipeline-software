"""The guard over the user's own files names every change and repairs what it can."""

import os
from pathlib import Path

from src.config import SettingsPathResolver
from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator
from tests.support.real_file_guard import RealFileGuard


class TestRealFileGuard:
    """Works on temporary files; the real ones are watched by tests/conftest.py."""

    def test_changed_models_come_back_and_recordings_are_named(self, tmp_path: Path) -> None:
        """Overwritten and removed models come back; new ones and recordings are left alone."""
        try:
            models = [tmp_path / "models" / f"{name}.onnx" for name in ("a", "b", "c", "d")]
            takes = tmp_path / "recordings"
            for folder in (models[0].parent, takes):
                folder.mkdir()
            for path in models[:3]:
                path.write_bytes(path.name.encode())
            (takes / "kept.wav").write_bytes(b"take")
            (takes / "gone.wav").write_bytes(b"take")
            times = models[0].stat().st_mtime_ns
            guard = RealFileGuard(models, takes)
            assert guard.m_restore() == []

            models[0].write_bytes(b"other")
            models[1].unlink()
            models[3].write_bytes(b"new")
            (takes / "gone.wav").unlink()
            (takes / "new.wav").write_bytes(b"new")
            changed = guard.m_restore()
            expected = [models[0], models[1], models[3], takes / "gone.wav", takes / "new.wav"]
            assert changed == sorted(expected)
            assert [path.read_bytes() for path in models[:3]] == [b"a.onnx", b"b.onnx", b"c.onnx"]
            assert models[0].stat().st_mtime_ns == times
            assert models[3].read_bytes() == b"new" and (takes / "new.wav").exists()
            models[3].unlink()  # as if it had never been there
            os.remove(takes / "new.wav")
            (takes / "gone.wav").write_bytes(b"take")
            assert guard.m_restore() == [takes / "gone.wav"], "a new time is a change too"
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_folder_is_empty(self, tmp_path: Path) -> None:
        """Without recordings and models there is nothing to notice."""
        try:
            guard = RealFileGuard([tmp_path / "models" / "a.onnx"], tmp_path / "recordings")
            assert guard.m_restore() == []
        except Exception:
            raise
        finally:
            pass

    def test_the_session_keeps_the_settings_out_of_the_user_folder(self) -> None:
        """Without a config_dir the settings go to a temporary folder on Windows."""
        try:
            assert len({ModelAssetLocator.s_PathFor(one) for one in ModelAssetCatalog.s_All()}) > 4
            if os.name == "nt":
                folder = SettingsPathResolver.s_ResolveConfigDir()
                assert "user_folders" in str(folder)
        except Exception:
            raise
        finally:
            pass
