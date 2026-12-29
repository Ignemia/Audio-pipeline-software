"""Settings persistence, reset, export/import, and UI layout REST controller."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime, timezone

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.settings_answer_builder import SettingsAnswerBuilder
from src.api.settings_controller.utils import (
    Api_Is_Engine_Refused,
    Api_Keep_Omitted_Global,
    Api_Keep_Omitted_Presets,
    Api_Validate_Document_Against_Graph,
)
from src.api.settings_layout_updater import SettingsLayoutUpdater
from src.config import (
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsDocumentReader,
    SettingsExportConstants,
    SettingsExportService,
    SettingsImportService,
    SettingsJsonKeys,
    SettingsRuntimeHydrator,
    SettingsSchemaConstants,
    StateStoreConstants,
    StateStoreJsonKeys,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService


class SettingsController(BaseApiController):
    """Exposes /api/settings* and /api/layout for full local settings persistence and reset."""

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
        write_lock (shared with OutputRoutingController) serialises replace, reset and import
        against routing writes, so a replace cannot write back a stale routing snapshot.
        """
        try:
            self.__m_lock: threading.RLock = write_lock
            self.__m_on_hydrated: Callable[[], bool] | None = on_hydrated
            self.__m_state_store: PipelineStateStoreService = state_store
            self.__m_layout: SettingsLayoutUpdater = SettingsLayoutUpdater(state_store)
            self.__m_hydrator: SettingsRuntimeHydrator = hydrator
            self.__m_graph: AudioGraphService | None = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            )
            self.__m_exporter: SettingsExportService = SettingsExportService()
            self.__m_importer: SettingsImportService = SettingsImportService(
                TolerantSettingsLoader(graph=graph, env_policy=self.__m_env_policy)
            )
        except Exception:
            raise
        finally:
            pass

    def __m_notify_hydrated(self) -> ServiceResult[bool]:
        """Run the post-hydration hook (output routing re-sync) when one is bound."""
        try:
            if self.__m_on_hydrated is None or self.__m_on_hydrated():
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(ControllerConstants.WARN_OUTPUTS, data=False)
        except Exception as exc:
            return ServiceResult.s_Err(f"{ControllerConstants.WARN_OUTPUTS}: {exc}", data=False)
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register settings and layout endpoints onto ApiRouter."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_SETTINGS,
                        self.m_get_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_SETTINGS,
                        self.m_replace_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_SETTINGS_SAVE,
                        self.m_save_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_SETTINGS_RESET,
                        self.m_reset_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_SETTINGS_EXPORT,
                        self.m_export_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                        self.m_import_settings,
                        RuntimeEventCategory.SETTINGS,
                    ),
                    ApiRoute(
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_LAYOUT,
                        self.__m_layout.m_update_layout,
                        RuntimeEventCategory.SETTINGS,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_settings(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return full serialized UserSettingsDocument and persistence status."""
        try:
            saved: dict[str, object] = {
                ApiResponseKeys.SETTINGS: self.__m_state_store.m_get_state_dict()
            }
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, saved),
                ControllerConstants.MSG_SETTINGS_RETRIEVED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings query failed: {exc}")
        finally:
            pass

    def m_replace_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """PUT /api/settings: validate, replace, make live and save, under the write gate."""
        try:
            with self.__m_lock:
                raw_settings = payload.get(ApiResponseKeys.SETTINGS)
                raw_doc = raw_settings if isinstance(raw_settings, dict) else payload
                if not isinstance(raw_doc, dict):
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_ROOT,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                if not any(section in raw_doc for section in SettingsJsonKeys.SECTIONS):
                    return ServiceResult.s_Err(  # the defaults would replace everything
                        SettingsSchemaConstants.MSG_NO_SECTION,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                saved_doc = self.__m_state_store.m_get_document_snapshot()
                raw_doc = Api_Keep_Omitted_Global(raw_doc, saved_doc.m_get_global_settings())
                raw_doc = Api_Keep_Omitted_Presets(raw_doc, saved_doc.m_get_eq_presets())

                reading = SettingsDocumentReader.s_ReadComplete(raw_doc)
                wanted = reading.m_get_data()
                if reading.m_is_err() or wanted is None:
                    return reading.m_as_error()
                validation = Api_Validate_Document_Against_Graph(
                    self.__m_graph, self.__m_env_policy, wanted
                )
                if validation.m_is_err():
                    return validation.m_as_error()

                replacement = self.__m_state_store.m_store_document(wanted)
                doc = replacement.m_get_data()
                if replacement.m_is_err() or doc is None:
                    return replacement.m_as_error()

                hydration = self.__m_hydrator.m_hydrate_runtime(doc, preserve_monitor=True)
                message = self.m_add_warnings(
                    replacement.m_get_message(), self.__m_notify_hydrated()
                )
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, doc, hydration, message
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings replace failed: {exc}")
        finally:
            pass

    def m_save_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force immediate flush of any pending debounced writes to disk."""
        try:
            flush_res = self.__m_state_store.m_flush_now()
            if flush_res.m_is_err():
                return flush_res.m_as_error()
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, {}),
                flush_res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings save failed: {exc}")
        finally:
            pass

    def m_reset_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/reset: restore the defaults, make them live, under the gate."""
        try:
            with self.__m_lock:
                reset_res = self.__m_state_store.m_reset_to_defaults()
                fresh_doc = reset_res.m_get_data()
                if reset_res.m_is_err() or fresh_doc is None:
                    return reset_res.m_as_error()

                hydration = self.__m_hydrator.m_hydrate_runtime(fresh_doc, preserve_monitor=False)
                message = self.m_add_warnings(
                    reset_res.m_get_message(), self.__m_notify_hydrated()
                )
                return SettingsAnswerBuilder.s_AfterHydration(
                    self.__m_state_store, fresh_doc, hydration, message
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings reset failed: {exc}")
        finally:
            pass

    def m_export_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return the audio-only export document plus server-built download metadata."""
        try:
            build_res = self.__m_exporter.m_build_export_document(
                self.__m_state_store.m_get_document_snapshot()
            )
            document = build_res.m_get_data()
            if build_res.m_is_err() or document is None:
                return build_res.m_as_error()
            filename = self.__m_exporter.m_build_filename(datetime.now(timezone.utc))
            disposition = ControllerConstants.CONTENT_DISPOSITION_TEMPLATE.format(filename=filename)
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.DOCUMENT: document,
                    ApiResponseKeys.FILENAME: filename,
                    ApiResponseKeys.DOWNLOAD_HEADERS: {
                        ControllerConstants.HEADER_CONTENT_DISPOSITION: disposition
                    },
                    ApiResponseKeys.SECTIONS: list(SettingsExportConstants.SECTION_NAMES),
                    ApiResponseKeys.SCHEMA_VERSION: SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                },
                build_res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings export failed: {exc}")
        finally:
            pass

    def m_import_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/import: merge a file onto the settings, under the write gate."""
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
                checked = Api_Validate_Document_Against_Graph(
                    self.__m_graph, self.__m_env_policy, document
                )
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
            if hydration_res.m_is_ok() and Api_Is_Engine_Refused(hydration, document, saved_doc):
                hydration_res = ServiceResult.s_Err(StateStoreConstants.MSG_RUNTIME_NOT_APPLIED)
            if hydration_res.m_is_err():
                return hydration_res.m_as_error({
                    ApiResponseKeys.HYDRATION: self.__m_put_back(saved_doc, hydration),
                    ApiResponseKeys.LIVE_APPLIED: False,
                    ApiResponseKeys.PERSISTED: False,
                })
            document, _removed_count = self.__m_hydrator.m_strip_invalid_params(document)
            document = self.__m_hydrator.m_take_live_params(document, saved_doc)
            document = self.__m_hydrator.m_take_live_wiring(document)
            replace_res = self.__m_state_store.m_store_document(document)
            stored = replace_res.m_get_data()
            if replace_res.m_is_err() or stored is None:
                return replace_res.m_as_error({
                    ApiResponseKeys.SETTINGS: document.m_to_dict(),
                    ApiResponseKeys.HYDRATION: hydration,
                    ApiResponseKeys.LIVE_APPLIED: True,
                    ApiResponseKeys.PERSISTED: False,
                })
            message = self.m_add_warnings(
                replace_res.m_get_message(), self.__m_notify_hydrated()
            )
            applied: dict[str, object] = {
                ApiResponseKeys.SETTINGS: stored.m_to_dict(),
                ApiResponseKeys.HYDRATION: hydration,
                ApiResponseKeys.LIVE_APPLIED: True,
                ApiResponseKeys.PERSISTED: True,
            }
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, applied),
                message,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Apply imported settings failed: {exc}")
        finally:
            pass
