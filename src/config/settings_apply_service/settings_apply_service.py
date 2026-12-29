"""Puts a whole settings document into the live audio and into the store."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import ClassVar

from src.config.enums import SettingsSaving
from src.config.global_settings_patch import GlobalSettingsPatch
from src.config.pipeline_state_store_service import PipelineStateStoreService
from src.config.removed_detector_replacer import RemovedDetectorReplacer
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_answer_builder import SettingsAnswerBuilder
from src.config.settings_document_reader import SettingsDocumentReader
from src.config.settings_graph_checker import SettingsGraphChecker
from src.config.settings_import_service import SettingsImportService
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_runtime_hydrator import SettingsRuntimeHydrator
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.state_store_constants import StateStoreConstants
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.tolerant_settings_loader import TolerantSettingsLoader
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import INodeGraphView


class SettingsApplyService:
    """Replaces, resets and imports the settings, live and saved, one request at a time."""

    # What AudioEngineService.m_reconfigure takes from the global settings.
    ENGINE_SETTINGS: ClassVar[tuple[str, ...]] = (
        SettingsJsonKeys.INPUT_DEVICE_NAME,
        SettingsJsonKeys.INPUT_DEVICE_HOST_API,
        SettingsJsonKeys.INPUT_DEVICE_INDEX,
        SettingsJsonKeys.BUFFER_SIZE,
        SettingsJsonKeys.SAMPLE_RATE,
        SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
    )

    def __init__(
        self,
        state_store: PipelineStateStoreService,
        hydrator: SettingsRuntimeHydrator,
        graph: INodeGraphView | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        on_hydrated: Callable[[], bool] | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind store, hydrator, graph, policy and the post-hydration hook.

        on_hydrated runs after a replace, reset or import has been hydrated and persisted, so
        services holding their own runtime copy (server-side output routing) re-sync to it.
        write_lock (shared with OutputRoutingService) serialises replace, reset and import
        against routing writes, so a replace cannot write back a stale routing snapshot. The
        changes of nodes, wires and layout, which do not take it, wait at m_hold_changes.
        """
        try:
            policy = env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            self.__m_lock: threading.RLock = write_lock
            self.__m_on_hydrated: Callable[[], bool] | None = on_hydrated
            self.__m_state_store: PipelineStateStoreService = state_store
            self.__m_hydrator: SettingsRuntimeHydrator = hydrator
            self.__m_checker: SettingsGraphChecker = SettingsGraphChecker(graph, policy)
            self.__m_importer: SettingsImportService = SettingsImportService(
                TolerantSettingsLoader(graph=graph, env_policy=policy)
            )
        except Exception:
            raise
        finally:
            pass

    def __m_notify_hydrated(self) -> str:
        """Run the post-hydration hook when one is bound; return its problem or nothing."""
        try:
            if self.__m_on_hydrated is None or self.__m_on_hydrated():
                return ""
            return StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP
            ).m_get_message()
        finally:
            pass

    def __m_follow_settings(self) -> str:
        """Let the outputs follow new settings; return and log the problem, empty for none."""
        try:
            problem = self.__m_notify_hydrated()
            if problem:
                RuntimeLog.s_Warning(problem, RuntimeEventCategory.SETTINGS)
            return problem
        except Exception:
            return ""
        finally:
            pass

    def m_replace(self, raw_doc: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Check a whole document, replace the settings with it, make them live and save them."""
        try:
            with self.__m_lock, self.__m_state_store.m_hold_changes():
                if not any(section in raw_doc for section in SettingsJsonKeys.SECTIONS):
                    return ServiceResult.s_Err(  # the defaults would replace everything
                        SettingsSchemaConstants.MSG_NO_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                saved_doc = self.__m_state_store.m_get_document_snapshot()
                raw_doc = self.c_FillOmitted(raw_doc, saved_doc)
                raw_doc, was_replaced = RemovedDetectorReplacer.s_Replace(raw_doc)
                reading = SettingsDocumentReader.s_ReadComplete(raw_doc)
                wanted = reading.m_get_data()
                if reading.m_is_err() or wanted is None:
                    return reading.m_as_error()
                checked = self.__m_checker.m_check(wanted)
                if checked.m_is_err():
                    return checked.m_as_error()
                replaced = self.__m_state_store.m_store_document(wanted)
                document = replaced.m_get_data()
                if replaced.m_is_err() or document is None:
                    return replaced.m_as_error()
                hydration = self.__m_hydrator.m_hydrate_runtime(
                    document, preserve_monitor=True, in_given_order=True
                )
                warning = self.__m_follow_settings()
                message = replaced.m_get_message()
                if was_replaced:
                    message = f"{message}. {SettingsSchemaConstants.MSG_DETECTOR_REMOVED}"
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, document, hydration, message, warning
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_REPLACE_FAILED
            )
        finally:
            pass

    def m_reset(self) -> ServiceResult[dict[str, object]]:
        """Restore the defaults, make them live and save them."""
        try:
            with self.__m_lock, self.__m_state_store.m_hold_changes():
                reset = self.__m_state_store.m_reset_to_defaults()
                document = reset.m_get_data()
                if reset.m_is_err() or document is None:
                    return reset.m_as_error()
                hydration = self.__m_hydrator.m_hydrate_runtime(document, preserve_monitor=False)
                warning = self.__m_follow_settings()
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, document, hydration, reset.m_get_message(), warning
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_RESET_FAILED
            )
        finally:
            pass

    def m_import(self, payload: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Merge a settings file onto the settings, make the result live and save it."""
        try:
            with self.__m_lock, self.__m_state_store.m_hold_changes():
                return self.__m_importer.m_import_payload(
                    payload,
                    self.__m_state_store.m_get_document_snapshot(),
                    self.m_apply_imported_document,
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_IMPORT_FAILED
            )
        finally:
            pass

    def m_apply_built_document(
        self, build: Callable[[], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[dict[str, object]]:
        """Build a document from the current one, check it, make it live and save it."""
        try:
            with self.__m_lock, self.__m_state_store.m_hold_changes():
                built = build()
                document = built.m_get_data()
                if built.m_is_err() or document is None:
                    return built.m_as_error()
                checked = self.__m_checker.m_check(document)
                if checked.m_is_err():
                    return checked.m_as_error()
                return self.m_apply_imported_document(document)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_APPLY_FAILED
            )
        finally:
            pass

    def __m_put_back(
        self, saved_doc: UserSettingsDocument, hydration: dict[str, object] | None
    ) -> dict[str, object]:
        """Make the saved document live again; return hydration, with a warning if that fails."""
        try:
            refused = dict(hydration or {})
            if self.__m_hydrator.m_hydrate_runtime(saved_doc, preserve_monitor=True).m_is_err():
                known = refused.get(StateStoreJsonKeys.WARNINGS)
                refused[StateStoreJsonKeys.WARNINGS] = [
                    *(known if isinstance(known, list) else []),
                    StateStoreConstants.MSG_NOT_PUT_BACK,
                ]
            return refused
        except Exception as exc:
            raise RuntimeError("Failed to put the saved settings back") from exc
        finally:
            pass

    @staticmethod
    def c_FillOmitted(
        raw_doc: dict[str, object], saved_doc: UserSettingsDocument
    ) -> dict[str, object]:
        """Return raw_doc with what it leaves out taken from the saved settings.

        That is every section, every global value and every part of the graph and the layout.
        A client that does not know one of them must not put it back to its default without a
        word. The result is upgraded to the current version first, so that no upgrade step
        takes a saved value for an old one. A document without a version is one of today, as in
        an import; only a settings file without one is of the first version.
        """
        try:
            keys = SettingsJsonKeys
            filled = {
                keys.SCHEMA_VERSION: SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                keys.EQ_PRESETS: saved_doc.m_get_eq_presets().m_to_dict(),
                **raw_doc,
            }
            raw_global = raw_doc.get(keys.GLOBAL, {})
            if isinstance(raw_global, dict):
                saved_global = saved_doc.m_get_global_settings().m_to_dict()
                for key, aliases, _read, _message in GlobalSettingsPatch.s_Fields():
                    if any(alias in raw_global for alias in aliases):
                        saved_global.pop(key, None)  # given under its other name
                filled[keys.GLOBAL] = {**saved_global, **raw_global}
            upgrade = SettingsSchemaMigrator.s_Migrate(filled)
            current = upgrade.m_get_data()
            if upgrade.m_is_err() or current is None:
                return filled  # the reader names what is wrong
            saved = saved_doc.m_to_dict()
            for section in (keys.NODES, keys.GRAPH, keys.LAYOUT, keys.UI):
                part, kept = current.get(section), saved[section]
                if section not in raw_doc:
                    current[section] = kept
                elif section not in (keys.GRAPH, keys.LAYOUT):
                    continue
                elif isinstance(part, dict) and isinstance(kept, dict):
                    current[section] = {**kept, **part}
            return current
        except Exception as exc:
            raise RuntimeError("Failed to complete the settings") from exc
        finally:
            pass

    @staticmethod
    def c_IsEngineRefused(
        hydration: dict[str, object] | None,
        document: UserSettingsDocument,
        saved_doc: UserSettingsDocument,
    ) -> bool:
        """Return True when the engine kept its old microphone, rate or buffer against document.

        An engine that already did not run as saved does not stop a document that keeps those.
        """
        try:
            if hydration is None or hydration.get(StateStoreJsonKeys.ENGINE_APPLIED) is not False:
                return False
            wanted = document.m_get_global_settings().m_to_dict()
            saved = saved_doc.m_get_global_settings().m_to_dict()
            return any(wanted[key] != saved[key] for key in SettingsApplyService.ENGINE_SETTINGS)
        except Exception as exc:
            raise RuntimeError("Failed to compare the engine settings") from exc
        finally:
            pass

    def m_apply_imported_document(
        self,
        document: UserSettingsDocument,
    ) -> ServiceResult[dict[str, object]]:
        """Apply a merged document to the live runtime first, persist to disk second (KD-004-6).

        When the live runtime takes only a part of it, the saved document is made live again.
        """
        try:
            saved_doc = self.__m_state_store.m_get_document_snapshot()
            hydration_res = self.__m_hydrator.m_hydrate_runtime(
                document, preserve_monitor=True, in_given_order=True
            )
            hydration = hydration_res.m_get_data()
            if hydration_res.m_is_ok() and self.c_IsEngineRefused(hydration, document, saved_doc):
                hydration_res = ServiceResult.s_Err(StateStoreConstants.MSG_RUNTIME_NOT_APPLIED)
            if hydration_res.m_is_err():
                return hydration_res.m_as_error({
                    StateStoreJsonKeys.HYDRATION: self.__m_put_back(saved_doc, hydration),
                    StateStoreJsonKeys.LIVE_APPLIED: False,
                    StateStoreJsonKeys.PERSISTED: False,
                })
            document, _removed_count = self.__m_hydrator.m_strip_invalid_params(document)
            document = self.__m_hydrator.m_take_live_params(document, saved_doc)
            document = self.__m_hydrator.m_take_live_wiring(document)
            replace_res = self.__m_state_store.m_store_document(
                document, SettingsSaving.NOW_OR_NEXT
            )
            # The change is live, saved or not, so the outputs follow before the save is judged.
            warning = self.__m_follow_settings()
            message = SettingsAnswerBuilder.s_JoinWarning(replace_res.m_get_message(), warning)
            stored = replace_res.m_get_data()
            if replace_res.m_is_err() or stored is None:
                failed = ServiceResult.s_Err(message, code=replace_res.m_get_code())
                return failed.m_as_error({
                    StateStoreJsonKeys.SETTINGS: document.m_to_dict(),
                    StateStoreJsonKeys.HYDRATION: hydration,
                    StateStoreJsonKeys.LIVE_APPLIED: True,
                    StateStoreJsonKeys.PERSISTED: False,
                })
            applied: dict[str, object] = {
                StateStoreJsonKeys.SETTINGS: stored.m_to_dict(),
                StateStoreJsonKeys.HYDRATION: hydration,
                StateStoreJsonKeys.LIVE_APPLIED: True,
                StateStoreJsonKeys.PERSISTED: True,
            }
            applied = SettingsAnswerBuilder.s_WithWarning(applied, warning)
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, applied),
                message,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_APPLY_IMPORTED_FAILED
            )
        finally:
            pass
