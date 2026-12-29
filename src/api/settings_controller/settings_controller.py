"""Settings persistence, reset, export/import, and UI layout REST controller."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.settings_layout_updater import SettingsLayoutUpdater
from src.config import (
    ISettingsDocumentStore,
    SettingsAnswerBuilder,
    SettingsApplyService,
    SettingsExportConstants,
    SettingsExportService,
    SettingsSchemaConstants,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class SettingsController(BaseApiController):
    """Exposes /api/settings* and /api/layout for full local settings persistence and reset."""

    def __init__(
        self,
        state_store: ISettingsDocumentStore,
        apply_service: SettingsApplyService,
        save_now: Callable[[], ServiceResult[bool]],
    ) -> None:
        """state_store gives the answers, apply_service changes everything at once.

        save_now writes the settings without waiting for the next automatic save.
        """
        try:
            self.__m_state_store: ISettingsDocumentStore = state_store
            self.__m_save_now: Callable[[], ServiceResult[bool]] = save_now
            self.__m_apply: SettingsApplyService = apply_service
            self.__m_layout: SettingsLayoutUpdater = SettingsLayoutUpdater(state_store)
            self.__m_exporter: SettingsExportService = SettingsExportService()
        except Exception:
            raise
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
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_replace_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """PUT /api/settings: a whole document, bare or in the field "settings"."""
        try:
            raw_settings = payload.get(ApiResponseKeys.SETTINGS)
            return self.__m_apply.m_replace(
                raw_settings if isinstance(raw_settings, dict) else payload
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_save_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force immediate flush of any pending debounced writes to disk."""
        try:
            flush_res = self.__m_save_now()
            if flush_res.m_is_err():
                return flush_res.m_as_error()
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, {}),
                flush_res.m_get_message(),
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_reset_settings(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/reset: restore the defaults and make them live."""
        try:
            return self.__m_apply.m_reset()
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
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
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_import_settings(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """POST /api/settings/import: merge a file onto the settings."""
        try:
            return self.__m_apply.m_import(payload)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass
