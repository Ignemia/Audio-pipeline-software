"""Puts a whole settings document into the live audio and into the store."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import ClassVar

from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.global_settings_model import GlobalSettingsModel
from src.config.output_routing_settings import OutputRoutingSettings
from src.config.pipeline_state_store_service import PipelineStateStoreService
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_answer_builder import SettingsAnswerBuilder
from src.config.settings_document_reader import SettingsDocumentReader
from src.config.settings_graph_checker import SettingsGraphChecker
from src.config.settings_import_service import SettingsImportService
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_runtime_hydrator import SettingsRuntimeHydrator
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.state_store_constants import StateStoreConstants
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.tolerant_settings_loader import TolerantSettingsLoader
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService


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
        graph: AudioGraphService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        on_hydrated: Callable[[], bool] | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind store, hydrator, graph, policy and the post-hydration hook.

        on_hydrated runs after a replace, reset or import has been hydrated and persisted, so
        services holding their own runtime copy (server-side output routing) re-sync to it.
        write_lock (shared with OutputRoutingService) serialises replace, reset and import
        against routing writes, so a replace cannot write back a stale routing snapshot.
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
            return f"{StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP}: {exc}"
        finally:
            pass

    def __m_follow_settings(self, message: str) -> str:
        """Let the outputs follow new settings; return message, with a warning if they failed."""
        try:
            problem = self.__m_notify_hydrated()
            if not problem:
                return message
            RuntimeLog.s_Warning(problem, RuntimeEventCategory.SETTINGS)
            return f"{message}. {problem}"
        except Exception:
            return message
        finally:
            pass

    def m_replace(self, raw_doc: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Check a whole document, replace the settings with it, make them live and save them."""
        try:
            with self.__m_lock:
                if not any(section in raw_doc for section in SettingsJsonKeys.SECTIONS):
                    return ServiceResult.s_Err(  # the defaults would replace everything
                        SettingsSchemaConstants.MSG_NO_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                saved_doc = self.__m_state_store.m_get_document_snapshot()
                raw_doc = self.c_KeepOmittedGlobal(raw_doc, saved_doc.m_get_global_settings())
                raw_doc = self.c_KeepOmittedPresets(raw_doc, saved_doc.m_get_eq_presets())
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
                hydration = self.__m_hydrator.m_hydrate_runtime(document, preserve_monitor=True)
                message = self.__m_follow_settings(replaced.m_get_message())
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, document, hydration, message
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings replace failed: {exc}")
        finally:
            pass

    def m_reset(self) -> ServiceResult[dict[str, object]]:
        """Restore the defaults, make them live and save them."""
        try:
            with self.__m_lock:
                reset = self.__m_state_store.m_reset_to_defaults()
                document = reset.m_get_data()
                if reset.m_is_err() or document is None:
                    return reset.m_as_error()
                hydration = self.__m_hydrator.m_hydrate_runtime(document, preserve_monitor=False)
                message = self.__m_follow_settings(reset.m_get_message())
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, document, hydration, message
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings reset failed: {exc}")
        finally:
            pass

    def m_import(self, payload: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Merge a settings file onto the settings, make the result live and save it."""
        try:
            with self.__m_lock:
                return self.__m_importer.m_import_payload(
                    payload,
                    self.__m_state_store.m_get_document_snapshot(),
                    self.m_apply_imported_document,
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings import failed: {exc}")
        finally:
            pass

    def m_apply_built_document(
        self, document: UserSettingsDocument
    ) -> ServiceResult[dict[str, object]]:
        """Check a document made by the app against the graph, then make it live and save it."""
        try:
            with self.__m_lock:
                checked = self.__m_checker.m_check(document)
                if checked.m_is_err():
                    return checked.m_as_error()
                return self.m_apply_imported_document(document)
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings apply failed: {exc}")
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
    def c_KeepOmittedGlobal(
        raw_doc: dict[str, object],
        current: GlobalSettingsModel,
    ) -> dict[str, object]:
        """Return raw_doc with the server-kept global keys it omits taken from current.

        These are the output routing (master destination, monitor target, flagged virtual inputs)
        and the answer to the first-start question. A full PUT /api/settings from a client that
        does not know them must not silently reset them.
        """
        try:
            raw_global = raw_doc.get(SettingsJsonKeys.GLOBAL)
            if not isinstance(raw_global, dict):
                return raw_doc
            saved = current.m_get_output_routing().m_to_dict()
            merged: dict[str, object] = dict(raw_global)
            for key in OutputRoutingSettings.KEYS:
                if key not in merged and key in saved:
                    merged[key] = saved[key]
            # A page that does not know the first-start question must not bring it back.
            merged.setdefault(SettingsJsonKeys.USAGE_PROFILE, current.m_get_usage_profile().value)
            out: dict[str, object] = dict(raw_doc)
            out[SettingsJsonKeys.GLOBAL] = merged
            return out
        except Exception:
            return raw_doc
        finally:
            pass

    @staticmethod
    def c_KeepOmittedPresets(
        raw_doc: dict[str, object],
        current: EqPresetLibraryModel,
    ) -> dict[str, object]:
        """Return raw_doc with the saved preset library when the client sends none."""
        try:
            if SettingsJsonKeys.EQ_PRESETS in raw_doc:
                return raw_doc
            return {**raw_doc, SettingsJsonKeys.EQ_PRESETS: current.m_to_dict()}
        except Exception:
            return raw_doc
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
            hydration_res = self.__m_hydrator.m_hydrate_runtime(document, preserve_monitor=True)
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
            replace_res = self.__m_state_store.m_store_document(document)
            stored = replace_res.m_get_data()
            if replace_res.m_is_err() or stored is None:
                return replace_res.m_as_error({
                    StateStoreJsonKeys.SETTINGS: document.m_to_dict(),
                    StateStoreJsonKeys.HYDRATION: hydration,
                    StateStoreJsonKeys.LIVE_APPLIED: True,
                    StateStoreJsonKeys.PERSISTED: False,
                })
            message = self.__m_follow_settings(replace_res.m_get_message())
            applied: dict[str, object] = {
                StateStoreJsonKeys.SETTINGS: stored.m_to_dict(),
                StateStoreJsonKeys.HYDRATION: hydration,
                StateStoreJsonKeys.LIVE_APPLIED: True,
                StateStoreJsonKeys.PERSISTED: True,
            }
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, applied),
                message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Apply imported settings failed: {exc}")
        finally:
            pass
