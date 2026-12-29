"""Thread-safe workstation state store with debounced layout persistence."""

import threading
from collections.abc import Callable

from src.config.debounced_flush_timer import DebouncedFlushTimer
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import StorageOrigin
from src.config.global_settings_model import GlobalSettingsModel
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.i_settings_repository import ISettingsRepository
from src.config.node_settings_model import NodeSettingsModel
from src.config.node_settings_model.enums import PresetChange
from src.config.pipeline_state_store_service.utils import (
    Config_Apply_Global_Patch,
    Config_Create_Environment_Default_Document,
    Config_Drop_Locked_Nodes,
    Config_Failed,
    Config_Merge_Node_Positions_Map,
    Config_Migrate_And_Parse_Document,
)
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_sync_status import SettingsSyncStatus
from src.config.state_store_constants import StateStoreConstants
from src.config.ui_window_settings import UiWindowSettings
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, AuditionSelection, GraphEdge


class PipelineStateStoreService(ISettingsDocumentStore):
    """Thread-safe workstation state store with debounced layout persistence (zero RT locks)."""

    def __init__(
        self,
        repository: ISettingsRepository,
        debounce_sec: float = StateStoreConstants.AUTOSAVE_DEBOUNCE_SEC,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        graph: AudioGraphService | None = None,
    ) -> None:
        """Initialize thread-safe pipeline state store."""
        try:
            self.__m_repository: ISettingsRepository = repository
            self.__m_env_policy: RuntimeEnvironmentPolicy | None = env_policy
            self.__m_graph: AudioGraphService | None = graph
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_document: UserSettingsDocument = (
                Config_Create_Environment_Default_Document(self.__m_env_policy, self.__m_graph)
            )
            self.__m_origin: StorageOrigin = StorageOrigin.FACTORY_DEFAULTS
            self.__m_warnings: list[str] = []
            self.__m_notice: str = ""
            self.__m_dirty: bool = False
            self.__m_revision: int = 0
            self.__m_save_count: int = 0
            self.__m_last_saved_iso: str = self.__m_document.m_get_saved_at_iso()
            self.__m_timer: DebouncedFlushTimer = DebouncedFlushTimer(
                debounce_sec, self.m_on_debounce_timer
            )
        except Exception as exc:
            raise ValueError("Failed to initialize PipelineStateStoreService") from exc
        finally:
            pass

    def m_initialize(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load persisted settings, healing primary disk file on migration or .bak recovery."""
        try:
            with self.__m_lock:
                self.__m_timer.m_open()
                load_res = self.__m_repository.m_load()
                outcome = load_res.m_get_data()
                if load_res.m_is_err() or outcome is None:
                    return ServiceResult.s_Err(
                        load_res.m_get_message(), code=load_res.m_get_code()
                    )

                if (
                    outcome.m_get_origin() == StorageOrigin.FACTORY_DEFAULTS
                    and self.__m_env_policy is not None
                    and self.__m_env_policy.m_is_implemented_only()
                ):
                    self.__m_document = Config_Create_Environment_Default_Document(
                        self.__m_env_policy, self.__m_graph
                    )
                else:
                    self.__m_document = Config_Drop_Locked_Nodes(
                        outcome.m_get_document(), self.__m_env_policy
                    )
                self.__m_origin = outcome.m_get_origin()
                dropped = self.__m_document.m_get_eq_presets().m_get_problems()
                self.__m_warnings = [*outcome.m_get_warnings(), *dropped]
                self.__m_notice = outcome.m_get_notice()
                self.__m_last_saved_iso = self.__m_document.m_get_saved_at_iso()
                self.__m_dirty = False

                stale = outcome.m_was_migrated() or self.__m_origin == StorageOrigin.DISK_BACKUP
                if stale and self.m_flush_now().m_is_err() and outcome.m_is_notice_for_save():
                    self.__m_notice = ""

                return ServiceResult.s_Ok(outcome, StateStoreConstants.MSG_INITIALIZED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StateStoreConstants.MSG_LOAD_FAILED}: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_add_warning(self, message: str) -> bool:
        """Append a non-fatal startup warning if not already recorded."""
        try:
            with self.__m_lock:
                if message and message not in self.__m_warnings:
                    self.__m_warnings.append(message)
                return True
        except Exception:
            return False
        finally:
            pass

    def m_get_document_snapshot(self) -> UserSettingsDocument:
        """Return the active UserSettingsDocument; it cannot be changed."""
        try:
            with self.__m_lock:
                return self.__m_document
        except Exception:
            return DefaultSettingsFactory.s_CreateDefaultDocument()
        finally:
            pass

    def m_get_state_dict(self) -> dict[str, object]:
        """Return serialized settings dictionary."""
        try:
            with self.__m_lock:
                return self.__m_document.m_to_dict()
        except Exception:
            return {}
        finally:
            pass

    def m_get_sync_status(self) -> SettingsSyncStatus:
        """Return current persistence status and counters."""
        try:
            with self.__m_lock:
                return SettingsSyncStatus(
                    storage_location=self.__m_repository.m_get_location_descriptor(),
                    origin=self.__m_origin,
                    dirty=self.__m_dirty,
                    last_saved_iso=self.__m_last_saved_iso,
                    revision=self.__m_revision,
                    save_count=self.__m_save_count,
                    warnings=tuple(self.__m_warnings),
                    notice=self.__m_notice,
                )
        except Exception as exc:
            raise RuntimeError("Failed to read sync status") from exc
        finally:
            pass

    def __m_schedule_debounced_flush_locked(self) -> bool:
        """Mark dirty and (re)start the debounce wait while holding __m_lock."""
        try:
            self.__m_dirty = True
            return self.__m_timer.m_schedule()
        except Exception:
            return False
        finally:
            pass

    def m_on_debounce_timer(self, expected_gen: int) -> bool:
        """Flush pending changes only if generation matches and store is not shut down."""
        try:
            with self.__m_lock:
                if not self.__m_timer.m_is_current(expected_gen) or not self.__m_dirty:
                    return False
                return self.m_flush_now().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def __m_replace_internal_locked(self, next_doc: UserSettingsDocument) -> bool:
        """Update in-memory document snapshot, mark dirty, and bump monotonic revision."""
        try:
            self.__m_document = next_doc
            self.__m_dirty = True
            self.__m_revision += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update_document(
        self, change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[UserSettingsDocument]:
        """Change the document in one step and save it; a refused or unsaved change is dropped."""
        try:
            with self.__m_lock:
                previous = self.__m_document
                prev_dirty, prev_revision = self.__m_dirty, self.__m_revision
                changed = change(previous)
                next_doc = changed.m_get_data()
                if changed.m_is_err() or next_doc is None:
                    return changed
                self.__m_replace_internal_locked(next_doc)
                flushed = self.m_flush_now()
                if flushed.m_is_err():
                    self.__m_document = previous
                    self.__m_dirty, self.__m_revision = prev_dirty, prev_revision
                    return ServiceResult.s_Err(flushed.m_get_message(), code=flushed.m_get_code())
                return ServiceResult.s_Ok(self.__m_document, changed.m_get_message())
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_UPDATE_FAILED, exc)
        finally:
            pass

    def m_update_global_settings(
        self, patch: dict[str, object]
    ) -> ServiceResult[GlobalSettingsModel]:
        """Update global settings, give a new app_mode to all nodes, and flush."""
        try:
            with self.__m_lock:
                apply_res = Config_Apply_Global_Patch(self.__m_document, patch)
                apply_data = apply_res.m_get_data()
                if apply_res.m_is_err() or apply_data is None:
                    return ServiceResult.s_Err(
                        apply_res.m_get_message(), code=apply_res.m_get_code()
                    )
                next_doc, next_global = apply_data
                self.__m_replace_internal_locked(next_doc)
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(), code=flush_res.m_get_code()
                    )
                return ServiceResult.s_Ok(
                    next_global, StateStoreConstants.MSG_GLOBAL_UPDATED
                )
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_GLOBAL_FAILED, exc)
        finally:
            pass

    def m_update_node_settings(
        self,
        node_id: str,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None = None,
        clear_active_preset: bool = False,
    ) -> ServiceResult[NodeSettingsModel]:
        """Update a single node's local settings (never affects siblings) and flush."""
        try:
            from src.api import NodeIdNormalizer

            with self.__m_lock:
                norm_id = NodeIdNormalizer.s_Normalize(node_id)
                nodes = self.__m_document.m_get_nodes()
                existing = nodes.get(norm_id)
                if existing is None:
                    existing = NodeSettingsModel(node_id=norm_id)

                preset: str | None | PresetChange = PresetChange.KEEP
                if clear_active_preset or active_preset is not None:
                    preset = None if clear_active_preset else active_preset
                updated = existing.m_with_updates(
                    enabled=enabled, mode=mode, params=params, active_preset=preset
                )
                nodes[norm_id] = updated

                next_doc = self.__m_document.m_with_updates(nodes=nodes)
                self.__m_replace_internal_locked(next_doc)
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(), code=flush_res.m_get_code()
                    )
                return ServiceResult.s_Ok(updated, StateStoreConstants.MSG_NODE_UPDATED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_NODE_FAILED, exc)
        finally:
            pass

    def m_update_graph_topology(
        self,
        edges: list[GraphEdge],
        active_nodes: list[str] | None = None,
    ) -> ServiceResult[bool]:
        """Persist updated DAG edges and optional active node visibility list."""
        try:
            with self.__m_lock:
                next_active = self.__m_document.m_get_active_nodes()
                if active_nodes is not None:
                    next_active = UserSettingsDocument.s_NormalizeActiveNodes(list(active_nodes))

                next_doc = self.__m_document.m_with_updates(
                    active_nodes=next_active,
                    edges=list(edges),
                )
                self.__m_replace_internal_locked(next_doc)
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(),
                        code=flush_res.m_get_code(),
                        data=False,
                    )
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_GRAPH_UPDATED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_GRAPH_FAILED, exc, data=False)
        finally:
            pass

    def m_update_active_nodes(self, active_nodes: list[str]) -> ServiceResult[list[str]]:
        """Update active node visibility set and schedule debounced persistence."""
        try:
            with self.__m_lock:
                deduped = UserSettingsDocument.s_NormalizeActiveNodes(list(active_nodes))
                next_doc = self.__m_document.m_with_updates(active_nodes=deduped)
                self.__m_replace_internal_locked(next_doc)
                self.__m_schedule_debounced_flush_locked()
                return ServiceResult.s_Ok(deduped, StateStoreConstants.MSG_LAYOUT_UPDATED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_ACTIVE_NODES_FAILED, exc)
        finally:
            pass

    def m_update_node_positions(
        self,
        positions: dict[str, dict[str, object]],
    ) -> ServiceResult[dict[str, dict[str, float]]]:
        """Validate/clamp 2D canvas positions and schedule debounced persistence."""
        try:
            if not isinstance(positions, dict):
                return ServiceResult.s_Err(
                    StateStoreConstants.MSG_INVALID_POSITIONS,
                    code=StatusCode.INVALID_PARAMETER,
                )

            with self.__m_lock:
                merge_res = Config_Merge_Node_Positions_Map(
                    self.__m_document.m_get_node_positions(), positions
                )
                merged = merge_res.m_get_data()
                if merge_res.m_is_err() or merged is None:
                    return ServiceResult.s_Err(
                        merge_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                    )

                next_doc = self.__m_document.m_with_updates(node_positions=merged)
                self.__m_replace_internal_locked(next_doc)
                self.__m_schedule_debounced_flush_locked()
                return ServiceResult.s_Ok(
                    {dom_id: place.m_to_dict() for dom_id, place in merged.items()},
                    StateStoreConstants.MSG_LAYOUT_UPDATED,
                )
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_POSITIONS_FAILED, exc)
        finally:
            pass

    def m_update_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """Persist active audition selection immediately."""
        try:
            with self.__m_lock:
                next_doc = self.__m_document.m_with_updates(audition=selection)
                self.__m_replace_internal_locked(next_doc)
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(),
                        code=flush_res.m_get_code(),
                        data=False,
                    )
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_AUDITION_UPDATED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_AUDITION_FAILED, exc, data=False)
        finally:
            pass

    def m_update_ui_window(self, width: int, height: int) -> ServiceResult[UiWindowSettings]:
        """Clamp UI window bounds and schedule debounced persistence."""
        try:
            with self.__m_lock:
                ui_cfg = UiWindowSettings(window_width=width, window_height=height)
                next_doc = self.__m_document.m_with_updates(ui=ui_cfg)
                self.__m_replace_internal_locked(next_doc)
                self.__m_schedule_debounced_flush_locked()
                return ServiceResult.s_Ok(ui_cfg, StateStoreConstants.MSG_LAYOUT_UPDATED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_UI_WINDOW_FAILED, exc)
        finally:
            pass

    def m_replace_document(
        self,
        raw_data: dict[str, object],
        strict: bool = True,
    ) -> ServiceResult[UserSettingsDocument]:
        """Migrate, validate (strictly unless strict is False) and persist a full replacement."""
        try:
            parse_res = Config_Migrate_And_Parse_Document(raw_data, strict)
            parsed_doc = parse_res.m_get_data()
            if parse_res.m_is_err() or parsed_doc is None:
                return ServiceResult.s_Err(
                    parse_res.m_get_message(), code=parse_res.m_get_code()
                )

            return self.m_store_document(parsed_doc)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_REPLACE_FAILED, exc)
        finally:
            pass

    def m_store_document(
        self, document: UserSettingsDocument
    ) -> ServiceResult[UserSettingsDocument]:
        """Make a finished document the current one and persist it."""
        try:
            with self.__m_lock:
                self.__m_replace_internal_locked(document)
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(), code=flush_res.m_get_code()
                    )
                return ServiceResult.s_Ok(
                    self.__m_document, StateStoreConstants.MSG_REPLACED
                )
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_REPLACE_FAILED, exc)
        finally:
            pass

    def m_reset_to_defaults(self) -> ServiceResult[UserSettingsDocument]:
        """Restore factory defaults; the user's own and hidden equalizer presets stay."""
        try:
            with self.__m_lock:
                fresh = Config_Create_Environment_Default_Document(
                    self.__m_env_policy, self.__m_graph
                ).m_with_updates(eq_presets=self.__m_document.m_get_eq_presets())
                self.__m_timer.m_cancel()
                self.__m_replace_internal_locked(fresh)
                self.__m_warnings.clear()
                flush_res = self.m_flush_now()
                if flush_res.m_is_err():
                    return ServiceResult.s_Err(
                        flush_res.m_get_message(), code=flush_res.m_get_code()
                    )
                return ServiceResult.s_Ok(
                    self.__m_document, StateStoreConstants.MSG_RESET_OK
                )
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_RESET_FAILED, exc)
        finally:
            pass

    def m_flush_now(self) -> ServiceResult[bool]:
        """Cancel any pending debounce timer, stamp timestamp, and save via repository."""
        try:
            with self.__m_lock:
                self.__m_timer.m_cancel()
                now_iso = DefaultSettingsFactory.s_UtcNowIso()
                stamped = self.__m_document.m_with_saved_timestamp(now_iso)
                save_res = self.__m_repository.m_save(stamped)
                if save_res.m_is_err():
                    return ServiceResult.s_Err(
                        save_res.m_get_message(),
                        code=save_res.m_get_code(),
                        data=False,
                    )
                self.__m_document = stamped
                self.__m_dirty = False
                self.__m_save_count += 1
                self.__m_last_saved_iso = now_iso
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_FLUSHED)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_FLUSH_FAILED, exc, data=False)
        finally:
            pass

    def m_shutdown(self) -> ServiceResult[bool]:
        """Mark store shut down, cancel pending timers, and flush dirty changes synchronously."""
        try:
            with self.__m_lock:
                self.__m_timer.m_close()
                if self.__m_dirty:
                    return self.m_flush_now()
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_SHUTDOWN_OK)
        except Exception as exc:
            return Config_Failed(StateStoreConstants.MSG_SHUTDOWN_FAILED, exc, data=False)
        finally:
            pass
