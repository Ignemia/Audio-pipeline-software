"""PipelineStateStoreService: a save that nobody asked for is tried again when it fails."""

import json
from pathlib import Path

import pytest

from src.config import (
    InMemorySettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsSaveOutcome,
    SettingsSaving,
    SettingsSchemaConstants,
    StateStoreConstants,
    UserSettingsDocument,
)
from src.config.debounced_flush_timer import debounced_flush_timer
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from tests.support.manual_timer import ManualTimer
from tests.support.refusing_settings_repository import RefusingSettingsRepository

FIRST_WAIT: float = StateStoreConstants.AUTOSAVE_RETRY_SEC


class TestStateStoreAutosave:
    """The disk is full for a while; the timers are fired by hand."""

    @pytest.mark.parametrize("notice", ["", "another file was in the way"])
    def test_only_the_notice_of_a_save_reaches_the_user(
        self, monkeypatch: pytest.MonkeyPatch, notice: str
    ) -> None:
        """How a repository words its success is not a warning."""
        try:
            repo = InMemorySettingsRepository()
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()

            def save(_document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
                """Succeed in other words than those of the file repository."""
                try:
                    return ServiceResult.s_Ok(SettingsSaveOutcome(notice), "written")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(repo, "m_save", save)
            assert store.m_flush_now().m_is_ok()
            warnings = store.m_get_sync_status().m_to_dict()["warnings"]
            assert warnings == ([notice] if notice else [])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Resize(store: PipelineStateStoreService, width: int) -> bool:
        """Change the window size, which is saved a moment later."""
        try:
            return store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": width}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_IsWarned(store: PipelineStateStoreService) -> bool:
        """Return True while the status says that changes are not saved."""
        try:
            warnings = str(store.m_get_sync_status().m_to_dict()["warnings"])
            return StateStoreConstants.MSG_AUTOSAVE_FAILED in warnings
        except Exception:
            raise
        finally:
            pass

    def test_a_live_change_that_a_save_refused_is_tried_again(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A file held for a moment must not leave the change in memory until the next one."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()

            repo.m_is_full = True
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": 1601}
                ),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_err()
            assert timers[-1].m_interval == FIRST_WAIT

            repo.m_is_full = False
            assert timers[-1].m_fire()
            assert not store.m_get_sync_status().m_is_dirty()
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_automatic_save_is_repeated_with_a_longer_wait(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It is logged, the status says so, and both end with the save that works."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            logged: list[str] = []

            def Take_Error(message: str, *_others: object, **_fields: object) -> bool:
                """Remember what would go to the log."""
                logged.append(message)
                return True

            monkeypatch.setattr(RuntimeLog, "s_Error", Take_Error)
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            repo.m_is_full = True
            assert self.c_Resize(store, 1400)
            timers[-1].m_fire()
            assert self.c_IsWarned(store) and store.m_get_sync_status().m_is_dirty()
            assert timers[-1].m_interval == FIRST_WAIT
            timers[-1].m_fire()
            assert timers[-1].m_interval == 2 * FIRST_WAIT
            assert logged == [StateStoreConstants.MSG_AUTOSAVE_FAILED] * 2

            repo.m_is_full = False
            timers[-1].m_fire()
            assert not store.m_get_sync_status().m_is_dirty() and not self.c_IsWarned(store)
            saved = json.loads(repo.m_get_settings_path().read_text(encoding="utf-8"))
            assert saved["ui"]["window_width"] == 1400
            repo.m_is_full = True
            assert self.c_Resize(store, 1500)
            timers[-1].m_fire()
            assert timers[-1].m_interval == FIRST_WAIT
        except Exception:
            raise
        finally:
            pass

    def test_a_document_that_no_file_can_hold_is_tried_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A repeated save could never work; the timer that started it must not start again."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            tries: list[UserSettingsDocument] = []

            def Refuse(document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
                """Answer as for a value that JSON cannot hold."""
                try:
                    tries.append(document)
                    return ServiceResult.s_Err("not savable", code=StatusCode.INVALID_PARAMETER)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(repo, "m_save", Refuse)
            assert self.c_Resize(store, 1400)
            timers[-1].m_fire()
            assert self.c_IsWarned(store) and timers[-1].m_cancelled
            timers[-1].m_fire()
            assert len(tries) == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_change_does_not_stop_the_save_of_an_earlier_one(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The refused save stopped the timer of the card that was moved just before."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            assert self.c_Resize(store, 1400)
            repo.m_is_full = True
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {"buffer_size": 64}
                )
            ).m_is_err()
            repo.m_is_full = False
            timers[-1].m_fire()
            saved = json.loads(repo.m_get_settings_path().read_text(encoding="utf-8"))
            assert saved["ui"]["window_width"] == 1400
            assert saved["global"]["buffer_size"] != 64
        except Exception:
            raise
        finally:
            pass

    def test_an_upgrade_that_is_saved_later_is_reported_then(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The first save at the start fails, the repeated one works."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            repo = RefusingSettingsRepository(tmp_path)
            older = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION - 1
            path = repo.m_get_settings_path()
            path.write_text(json.dumps({"schema_version": older}), encoding="utf-8")
            repo.m_is_full = True
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            assert store.m_get_sync_status().m_to_dict()["notice"] == ""
            repo.m_is_full = False
            timers[-1].m_fire()
            assert f"settings.v{older}.json" in str(store.m_get_sync_status().m_to_dict()["notice"])
            assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == older + 1
        except Exception:
            raise
        finally:
            pass
