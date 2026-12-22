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
from src.api.settings_controller.utils import (
    Api_Apply_Checked_Document,
    Api_Apply_Ui_Layout_Update,
    Api_Keep_Omitted_Routing,
    Api_Validate_Document_Against_Graph,
)
from src.config import (
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsExportConstants,
    SettingsExportSections,
    SettingsExportService,
    SettingsImportService,
    SettingsJsonKeys,
    SettingsRuntimeHydrator,
    SettingsSchemaConstants,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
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
        exporter: SettingsExportService | None = None,
        importer: SettingsImportService | None = None,
        on_hydrated: Callable[[], bool] | None = None,
        write_lock: threading.RLock | None = None,
    ) -> None:
        """Bind store, hydrator, graph, policy, exporter, importer and the post-hydration hook.

        on_hydrated runs after a replace, reset or import has been hydrated and persisted, so
        services holding their own runtime copy (server-side output routing) re-sync to it.
        write_lock (shared with OutputRoutingController) serialises replace, reset and import
        against routing writes, so a replace cannot write back a stale routing snapshot.
        """
        try:
            self.__m_lock: threading.RLock = (
                write_lock if write_lock is not None else threading.RLock()
            )
            self.__m_on_hydrated: Callable[[], bool] | None = on_hydrated
            self.__m_state_store: PipelineStateStoreService = state_store
            self.__m_hydrator: SettingsRuntimeHydrator = hydrator
            self.__m_graph: AudioGraphService | None = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            )
            self.__m_exporter: SettingsExportService = (
                exporter if exporter is not None else SettingsExportService()
            )
            self.__m_importer: SettingsImportService = (
                importer
                if importer is not None
                else SettingsImportService(
                    TolerantSettingsLoader(graph=graph, env_policy=self.__m_env_policy)
                )
            )
        except Exception:
            raise
        finally:
            pass

    def __m_notify_hydrated(self) -> bool:
        """Run the post-hydration hook (output routing re-sync) when one is bound."""
        try:
            if self.__m_on_hydrated is None:
                return False
            return self.__m_on_hydrated()
        except Exception:
            return False
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register settings and layout endpoints onto ApiRouter."""
        try:
            router.m_register_route(
                ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_SETTINGS, self.m_get_settings)
            )
            router.m_register_route(
                ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_SETTINGS, self.m_replace_settings)
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_SETTINGS_SAVE,
                    self.m_save_settings,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_SETTINGS_RESET,
                    self.m_reset_settings,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_SETTINGS_EXPORT,
                    self.m_export_settings,
                )
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                    self.m_import_settings,
                )
            )
            router.m_register_route(
                ApiRoute(HttpMethod.PUT, ApiRouteConstants.ROUTE_LAYOUT, self.m_update_layout)
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_settings(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return full serialized UserSettingsDocument and persistence status."""
        try:
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.SETTINGS: self.__m_state_store.m_get_state_dict(),
                    ApiResponseKeys.SETTINGS_STATUS: (
                        self.__m_state_store.m_get_sync_status().m_to_dict()
                    ),
                },
                ControllerConstants.MSG_SETTINGS_RETRIEVED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings query failed: {exc}")
        finally:
            pass

    def m_replace_settings(
        self,
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """PUT /api/settings under the write gate."""
        try:
            with self.__m_lock:
                return self.__m_replace_settings_locked(params, payload)
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings replace failed: {exc}")
        finally:
            pass

    def __m_replace_settings_locked(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Validate strictly, replace document, re-hydrate runtime, and persist immediately."""
        try:
            raw_doc = (
                payload[ApiResponseKeys.SETTINGS]
                if ApiResponseKeys.SETTINGS in payload
                and isinstance(payload[ApiResponseKeys.SETTINGS], dict)
                else payload
            )
            if not isinstance(raw_doc, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_ROOT,
                    code=StatusCode.INVALID_PARAMETER,
                )
            raw_doc = Api_Keep_Omitted_Routing(
                raw_doc,
                self.__m_state_store.m_get_document_snapshot().m_get_global_settings(),
            )

            val_res = Api_Validate_Document_Against_Graph(
                self.__m_graph, self.__m_env_policy, raw_doc
            )
            if val_res.m_is_err():
                return ServiceResult.s_Err(val_res.m_get_message(), code=val_res.m_get_code())

            rep_res = self.__m_state_store.m_replace_document(raw_doc, strict=True)
            doc = rep_res.m_get_data()
            if rep_res.m_is_err() or doc is None:
                return ServiceResult.s_Err(rep_res.m_get_message(), code=rep_res.m_get_code())

            hyd_res = self.__m_hydrator.m_hydrate_runtime(doc, preserve_monitor=True)
            self.__m_notify_hydrated()
            replace_data: dict[str, object] = {
                ApiResponseKeys.SETTINGS: doc.m_to_dict(),
                ApiResponseKeys.SETTINGS_STATUS: (
                    self.__m_state_store.m_get_sync_status().m_to_dict()
                ),
                ApiResponseKeys.HYDRATION: hyd_res.m_get_data(),
            }
            if hyd_res.m_is_err():
                return ServiceResult.s_Err(
                    hyd_res.m_get_message(),
                    code=hyd_res.m_get_code(),
                    data=replace_data,
                )
            return ServiceResult.s_Ok(replace_data, rep_res.m_get_message())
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
                return ServiceResult.s_Err(
                    flush_res.m_get_message(), code=flush_res.m_get_code()
                )
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.SETTINGS_STATUS: (
                        self.__m_state_store.m_get_sync_status().m_to_dict()
                    ),
                },
                flush_res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings save failed: {exc}")
        finally:
            pass

    def m_reset_settings(
        self,
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/reset under the write gate."""
        try:
            with self.__m_lock:
                return self.__m_reset_settings_locked(params, payload)
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings reset failed: {exc}")
        finally:
            pass

    def __m_reset_settings_locked(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Restore factory default settings, re-hydrate runtime, and persist immediately."""
        try:
            reset_res = self.__m_state_store.m_reset_to_defaults(persist=True)
            fresh_doc = reset_res.m_get_data()
            if reset_res.m_is_err() or fresh_doc is None:
                return ServiceResult.s_Err(
                    reset_res.m_get_message(), code=reset_res.m_get_code()
                )

            hyd_res = self.__m_hydrator.m_hydrate_runtime(fresh_doc, preserve_monitor=False)
            self.__m_notify_hydrated()
            reset_data: dict[str, object] = {
                ApiResponseKeys.SETTINGS: fresh_doc.m_to_dict(),
                ApiResponseKeys.SETTINGS_STATUS: (
                    self.__m_state_store.m_get_sync_status().m_to_dict()
                ),
                ApiResponseKeys.HYDRATION: hyd_res.m_get_data(),
            }
            if hyd_res.m_is_err():
                return ServiceResult.s_Err(
                    hyd_res.m_get_message(),
                    code=hyd_res.m_get_code(),
                    data=reset_data,
                )
            return ServiceResult.s_Ok(reset_data, reset_res.m_get_message())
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
                self.__m_state_store.m_get_document_snapshot(),
                SettingsExportConstants.ALL_SECTIONS,
            )
            document = build_res.m_get_data()
            if build_res.m_is_err() or document is None:
                return ServiceResult.s_Err(
                    build_res.m_get_message(), code=build_res.m_get_code()
                )
            exported_at = datetime.now(timezone.utc)
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.DOCUMENT: document,
                    ApiResponseKeys.FILENAME: self.__m_exporter.m_build_filename(exported_at),
                    ApiResponseKeys.DOWNLOAD_HEADERS: {
                        SettingsExportConstants.HEADER_CONTENT_DISPOSITION: (
                            self.__m_exporter.m_build_content_disposition(exported_at)
                        ),
                    },
                    ApiResponseKeys.SECTIONS: SettingsExportSections.s_GetNames(
                        SettingsExportConstants.ALL_SECTIONS
                    ),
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
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/import under the write gate."""
        try:
            with self.__m_lock:
                return self.__m_import_settings_locked(params, payload)
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings import failed: {exc}")
        finally:
            pass

    def __m_import_settings_locked(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Tolerantly merge an exported or hand-edited file onto current settings."""
        try:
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
                return Api_Apply_Checked_Document(
                    self.__m_graph, self.__m_env_policy, document, self.m_apply_imported_document
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Settings apply failed: {exc}")
        finally:
            pass

    def m_apply_imported_document(
        self,
        document: UserSettingsDocument,
    ) -> ServiceResult[dict[str, object]]:
        """Apply a merged document to the live runtime first, persist to disk second (KD-004-6)."""
        try:
            hydration_res = self.__m_hydrator.m_hydrate_runtime(document, preserve_monitor=True)
            hydration = hydration_res.m_get_data()
            if hydration_res.m_is_err():
                return ServiceResult.s_Err(
                    hydration_res.m_get_message(),
                    code=hydration_res.m_get_code(),
                    data={
                        ApiResponseKeys.HYDRATION: hydration,
                        ApiResponseKeys.LIVE_APPLIED: False,
                        ApiResponseKeys.PERSISTED: False,
                    },
                )
            document = self.__m_hydrator.m_strip_invalid_params(document)[0]
            replace_res = self.__m_state_store.m_replace_document(
                document.m_to_dict(), strict=True
            )
            stored = replace_res.m_get_data()
            if replace_res.m_is_err() or stored is None:
                return ServiceResult.s_Err(
                    replace_res.m_get_message(),
                    code=replace_res.m_get_code(),
                    data={
                        ApiResponseKeys.SETTINGS: document.m_to_dict(),
                        ApiResponseKeys.HYDRATION: hydration,
                        ApiResponseKeys.LIVE_APPLIED: True,
                        ApiResponseKeys.PERSISTED: False,
                    },
                )
            self.__m_notify_hydrated()
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.SETTINGS: stored.m_to_dict(),
                    ApiResponseKeys.SETTINGS_STATUS: (
                        self.__m_state_store.m_get_sync_status().m_to_dict()
                    ),
                    ApiResponseKeys.HYDRATION: hydration,
                    ApiResponseKeys.LIVE_APPLIED: True,
                    ApiResponseKeys.PERSISTED: True,
                },
                replace_res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Apply imported settings failed: {exc}")
        finally:
            pass

    def m_update_layout(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update 2D node positions, active node set, and/or UI window bounds."""
        try:
            updated_fields: dict[str, object] = {}

            if SettingsJsonKeys.NODE_POSITIONS in payload:
                raw_pos = payload[SettingsJsonKeys.NODE_POSITIONS]
                if not isinstance(raw_pos, dict):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_INVALID_POSITIONS,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                pos_res = self.__m_state_store.m_update_node_positions(raw_pos)
                if pos_res.m_is_err():
                    return ServiceResult.s_Err(
                        pos_res.m_get_message(), code=pos_res.m_get_code()
                    )
                updated_fields[SettingsJsonKeys.NODE_POSITIONS] = pos_res.m_get_data()

            if SettingsJsonKeys.ACTIVE_NODES in payload:
                raw_active = payload[SettingsJsonKeys.ACTIVE_NODES]
                if not isinstance(raw_active, list):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_INVALID_ACTIVE_NODES,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                act_res = self.__m_state_store.m_update_active_nodes(
                    [str(nid) for nid in raw_active]
                )
                if act_res.m_is_err():
                    return ServiceResult.s_Err(
                        act_res.m_get_message(), code=act_res.m_get_code()
                    )
                updated_fields[SettingsJsonKeys.ACTIVE_NODES] = act_res.m_get_data()

            if SettingsJsonKeys.UI in payload:
                ui_res = Api_Apply_Ui_Layout_Update(
                    self.__m_state_store, payload[SettingsJsonKeys.UI]
                )
                if ui_res.m_is_err():
                    return ui_res
                updated_fields[SettingsJsonKeys.UI] = ui_res.m_get_data()

            if not updated_fields:
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_LAYOUT_EMPTY,
                    code=StatusCode.INVALID_PARAMETER,
                )

            updated_fields[ApiResponseKeys.SETTINGS_STATUS] = (
                self.__m_state_store.m_get_sync_status().m_to_dict()
            )
            return ServiceResult.s_Ok(updated_fields, ControllerConstants.MSG_LAYOUT_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Layout update failed: {exc}")
        finally:
            pass
