"""PipelineStateStoreService: a change that cannot be saved is kept and saved later."""

from collections.abc import Callable
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
    UserSettingsDocument,
)
from src.config.debounced_flush_timer import debounced_flush_timer
from src.config.node_settings_model import node_settings_model
from src.config.state_store_constants import StateStoreConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import NodeIds, ServiceResult
from src.dsp_graph import AuditionSelection, GraphEdge
from tests.support.manual_timer import ManualTimer
from tests.support.refusing_settings_repository import RefusingSettingsRepository


class TestStateStoreFullDisk:
    """Every way to change the settings, on a disk without room."""

    USER_BUFFER: int = 64  # not the factory value, so a reset changes something

    @staticmethod
    def c_Buffer(document: UserSettingsDocument) -> int:
        """Return the buffer size of the document."""
        try:
            return document.m_get_global_settings().m_get_buffer_size().value
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("change", "read"),
        [
            pytest.param(
                lambda store: store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                        document, {SettingsJsonKeys.BUFFER_SIZE: 256}
                    ),
                    SettingsSaving.NOW_OR_NEXT,
                ),
                lambda doc: TestStateStoreFullDisk.c_Buffer(doc) == 256,
                id="global",
            ),
            pytest.param(
                lambda store: store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_ChangeNode(
                        document, NodeIds.GATE, params={"thresh": -35.5}
                    ),
                    SettingsSaving.NOW_OR_NEXT,
                ),
                lambda doc: doc.m_get_nodes()[NodeIds.GATE].m_get_params().get("thresh") == -35.5,
                id="node",
            ),
            pytest.param(
                lambda store: store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_SetWiring(
                        document, [GraphEdge(NodeIds.INPUT, NodeIds.OUTPUT)]
                    ),
                    SettingsSaving.NOW_OR_NEXT,
                ),
                lambda doc: len(doc.m_get_edges()) == 1,
                id="graph",
            ),
            pytest.param(
                lambda store: store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_SetAudition(
                        document, AuditionSelection.s_FromNodeIds([NodeIds.GATE])
                    ),
                    SettingsSaving.NOW_OR_NEXT,
                ),
                lambda doc: doc.m_get_audition().m_selected_ids == (NodeIds.GATE,),
                id="audition",
            ),
            pytest.param(
                lambda store: store.m_store_document(
                    DefaultSettingsFactory.s_CreateDefaultDocument(), SettingsSaving.NOW_OR_NEXT
                ),
                lambda doc: (
                    TestStateStoreFullDisk.c_Buffer(doc) != TestStateStoreFullDisk.USER_BUFFER
                ),
                id="imported",
            ),
        ],
    )
    def test_refused_save_keeps_the_change_for_the_next_one(
        self,
        change: Callable[[PipelineStateStoreService], ServiceResult[object]],
        read: Callable[[UserSettingsDocument], bool],
        tmp_path: Path,
    ) -> None:
        """The user is told, the old file stays, and nothing is lost once there is room."""
        try:
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            user_choice: dict[str, object] = {SettingsJsonKeys.BUFFER_SIZE: self.USER_BUFFER}
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, user_choice),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_ok()
            old_file = repo.m_get_settings_path().read_bytes()
            assert not read(store.m_get_document_snapshot())

            repo.m_is_full = True
            refused = change(store)
            assert refused.m_is_err() and refused.m_get_message() == repo.REFUSAL
            assert read(store.m_get_document_snapshot())
            assert store.m_get_sync_status().m_is_dirty()
            assert repo.m_get_settings_path().read_bytes() == old_file

            repo.m_is_full = False
            assert store.m_flush_now().m_is_ok()
            assert not store.m_get_sync_status().m_is_dirty()
            loaded = LocalJsonSettingsRepository(config_dir=tmp_path).m_load().m_get_data()
            assert loaded is not None and read(loaded.m_get_document())
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("action", ["replace", "reset"])
    def test_refused_save_takes_back_what_is_not_live(self, action: str, tmp_path: Path) -> None:
        """Nobody hears the refused document, so no later save may write it."""
        try:
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            user_choice: dict[str, object] = {SettingsJsonKeys.BUFFER_SIZE: self.USER_BUFFER}
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, user_choice)
            ).m_is_ok()
            store.m_add_warning("a former warning")
            before, status = store.m_get_state_dict(), store.m_get_sync_status()

            repo.m_is_full = True
            if action == "reset":
                refused = store.m_reset_to_defaults()
            else:
                refused = store.m_store_document(DefaultSettingsFactory.s_CreateDefaultDocument())
            assert refused.m_is_err() and refused.m_get_message() == repo.REFUSAL
            assert store.m_get_state_dict() == before
            assert store.m_get_sync_status().m_to_dict() == status.m_to_dict()

            repo.m_is_full = False
            assert store.m_flush_now().m_is_ok()
            loaded = LocalJsonSettingsRepository(config_dir=tmp_path).m_load().m_get_data()
            assert loaded is not None
            assert self.c_Buffer(loaded.m_get_document()) == self.USER_BUFFER
        except Exception:
            raise
        finally:
            pass

    def test_a_save_that_fails_at_the_shutdown_is_reported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The last chance of the change: the user's files stay whole and the log says why."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            errors: list[tuple[str, object]] = []

            def Keep_Error(
                message: str, _category: RuntimeEventCategory, /, **fields: object
            ) -> bool:
                """Note the message and its reason."""
                try:
                    errors.append((message, fields.get("reason")))
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(RuntimeLog, "s_Error", Keep_Error)
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            for samples in (self.USER_BUFFER, 128):  # the second save leaves a backup
                choice: dict[str, object] = {SettingsJsonKeys.BUFFER_SIZE: samples}
                assert store.m_update_document(
                    lambda document, values=choice: SettingsDocumentEditor.s_ChangeGlobal(
                        document, values
                    )
                ).m_is_ok()
            files = (repo.m_get_settings_path(), repo.m_get_backup_path())
            before = [file.read_bytes() for file in files]
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.BUFFER_SIZE: 256}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()

            repo.m_is_full = True
            stopped = store.m_shutdown()
            assert stopped.m_is_err() and stopped.m_get_message() == repo.REFUSAL
            assert (StateStoreConstants.MSG_SHUTDOWN_FAILED, repo.REFUSAL) in errors
            assert [file.read_bytes() for file in files] == before
            assert timers and all(timer.m_cancelled for timer in timers)
        except Exception:
            raise
        finally:
            pass

    def test_the_shutdown_writes_what_could_not_be_saved_before(self, tmp_path: Path) -> None:
        """There is room again when the app is closed."""
        try:
            repo = RefusingSettingsRepository(tmp_path)
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            repo.m_is_full = True
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.BUFFER_SIZE: 256}
                ),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_err()
            repo.m_is_full = False
            assert store.m_shutdown().m_is_ok()
            loaded = LocalJsonSettingsRepository(config_dir=tmp_path).m_load().m_get_data()
            assert loaded is not None and self.c_Buffer(loaded.m_get_document()) == 256
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("copied", ["m_get_params", "m_to_dict", "m_with_updates"])
    def test_a_lack_of_memory_never_reaches_the_file(
        self, copied: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A half copied document used to look finished, and was saved over the settings."""
        try:
            store = PipelineStateStoreService(LocalJsonSettingsRepository(config_dir=tmp_path))
            assert store.m_initialize().m_is_ok()
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, NodeIds.GATE, params={"thresh": -35.5}
                ),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_ok()
            old_file = (tmp_path / "settings.json").read_bytes()
            gate = store.m_get_document_snapshot().m_get_nodes()[NodeIds.GATE]

            def Run_Out_Of_Memory(_value: object) -> bool:
                """Fail as copying a large curve beside a game does."""
                raise MemoryError("no room")

            with monkeypatch.context() as full:
                full.setattr(node_settings_model, "deepcopy", Run_Out_Of_Memory)
                with pytest.raises(RuntimeError):
                    arguments = {"params": {"thresh": -20.0}} if copied == "m_with_updates" else {}
                    getattr(gate, copied)(**arguments)
                assert store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_ChangeNode(
                        document, NodeIds.GATE, params={"thresh": -20.0}
                    ),
                    SettingsSaving.NOW_OR_NEXT,
                ).m_is_err()
                assert store.m_flush_now().m_is_err()
            assert (tmp_path / "settings.json").read_bytes() == old_file
        except Exception:
            raise
        finally:
            pass
