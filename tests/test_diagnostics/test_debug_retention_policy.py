"""Unit tests for DebugRetentionPolicy (oldest capture directories go first)."""

from pathlib import Path

from src.diagnostics import DebugRetentionPolicy


class TestDebugRetentionPolicy:
    """T-4003-13: delete oldest first until under the cap; never the active capture."""

    @staticmethod
    def c_MakeCapture(root: Path, name: str, size: int) -> Path:
        """Create a capture directory holding one file of the given size."""
        try:
            folder = root / name
            folder.mkdir(parents=True)
            (folder / "tap.wav").write_bytes(b"x" * size)
            return folder
        except Exception:
            raise
        finally:
            pass

    def test_deletes_oldest_first_and_keeps_active(self, tmp_path: Path) -> None:
        """Over the cap the oldest directories are removed; keep_id always survives."""
        try:
            for name in ("20261210-100000-a", "20261210-110000-b", "20261210-120000-c"):
                self.c_MakeCapture(tmp_path, name, 1000)
            res = DebugRetentionPolicy.s_Enforce(tmp_path, 2500, "20261210-100000-a")
            assert res.m_is_ok() and res.m_get_data() == 1000
            left = sorted(p.name for p in tmp_path.iterdir())
            assert left == ["20261210-100000-a", "20261210-120000-c"]
        except Exception:
            raise
        finally:
            pass

    def test_under_cap_and_missing_directory_are_noops(self, tmp_path: Path) -> None:
        """Nothing is deleted when under the cap; a missing directory frees 0 bytes."""
        try:
            self.c_MakeCapture(tmp_path, "20261210-100000-a", 100)
            assert DebugRetentionPolicy.s_Enforce(tmp_path, 10_000, None).m_get_data() == 0
            assert (tmp_path / "20261210-100000-a").exists()
            missing = tmp_path / "nope"
            assert DebugRetentionPolicy.s_Enforce(missing, 10, None).m_get_data() == 0
        except Exception:
            raise
        finally:
            pass
