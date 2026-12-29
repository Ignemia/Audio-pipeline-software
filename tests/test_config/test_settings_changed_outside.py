"""LocalJsonSettingsRepository beside a second running copy of the app."""

from pathlib import Path

from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    StorageConstants,
)


class TestSettingsChangedOutside:
    """What this app has not read is never replaced without a copy."""

    @staticmethod
    def c_Start(folder: Path) -> PipelineStateStoreService:
        """Return the settings store of one running copy of the app."""
        try:
            return PipelineStateStoreService(LocalJsonSettingsRepository(config_dir=folder))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_SetBuffer(store: PipelineStateStoreService, size: int) -> bool:
        """Change and save the buffer size."""
        try:
            return store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {"buffer_size": size}
                )
            ).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Notice(store: PipelineStateStoreService) -> str:
        """Return what the page tells the user."""
        try:
            return str(store.m_get_sync_status().m_to_dict()["notice"])
        except Exception:
            raise
        finally:
            pass

    def test_the_file_of_a_second_app_is_kept_once_and_named(self, tmp_path: Path) -> None:
        """Both apps save the whole document, so one would silently undo the other."""
        try:
            first, second = self.c_Start(tmp_path), self.c_Start(tmp_path)
            assert first.m_initialize().m_is_ok() and first.m_flush_now().m_is_ok()
            assert second.m_initialize().m_is_ok()
            assert self.c_SetBuffer(first, 64) and self.c_Notice(first) == ""
            changed = (tmp_path / "settings.json").read_text(encoding="utf-8")

            assert self.c_SetBuffer(second, 256)
            (kept,) = tmp_path.glob("settings.changed-outside*.json")
            assert kept.read_text(encoding="utf-8") == changed
            assert kept.name in self.c_Notice(second)

            assert self.c_SetBuffer(first, 128) and self.c_SetBuffer(second, 512)
            assert self.c_SetBuffer(first, 64) and self.c_SetBuffer(second, 256)
            assert len(list(tmp_path.glob("settings.changed-outside*.json"))) == 2  # one per app
        except Exception:
            raise
        finally:
            pass

    def test_a_file_that_was_never_loaded_is_kept(self, tmp_path: Path) -> None:
        """After a failed load the store has the default settings, and a click saves them."""
        try:
            owner = self.c_Start(tmp_path)
            assert owner.m_initialize().m_is_ok() and self.c_SetBuffer(owner, 64)
            mine = (tmp_path / "settings.json").read_text(encoding="utf-8")

            assert self.c_Start(tmp_path).m_flush_now().m_is_ok()
            (kept,) = tmp_path.glob("settings.changed-outside*.json")
            assert kept.read_text(encoding="utf-8") == mine
        except Exception:
            raise
        finally:
            pass

    def test_two_apps_never_write_to_the_same_temporary_file(self, tmp_path: Path) -> None:
        """One could publish the half-written file of the other."""
        try:
            store = self.c_Start(tmp_path)
            assert store.m_initialize().m_is_ok()
            for name in ("settings.json", "settings.json.bak"):
                (tmp_path / f"{name}{StorageConstants.TEMP_SUFFIX}").mkdir()
            assert self.c_SetBuffer(store, 64) and self.c_SetBuffer(store, 256)
        except Exception:
            raise
        finally:
            pass
