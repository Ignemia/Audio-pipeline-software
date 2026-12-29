"""REST access to the equalizer voice presets."""

from __future__ import annotations

import threading

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.eq_preset_report import EqPresetReport
from src.config import (
    EqPresetLibraryConstants,
    EqPresetLibraryModel,
    EqPresetLibraryService,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class EqPresetController(BaseApiController):
    """Exposes /api/eq/presets: list, save, rename, hide and delete."""

    def __init__(
        self, service: EqPresetLibraryService, write_lock: threading.RLock
    ) -> None:
        """write_lock is shared with settings replace and import, so they cannot undo a change."""
        try:
            self.__m_service: EqPresetLibraryService = service
            self.__m_lock: threading.RLock = write_lock
        except Exception as exc:
            raise RuntimeError("Failed to initialize EqPresetController") from exc
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the four routes."""
        try:
            listing = ApiRouteConstants.ROUTE_EQ_PRESETS
            item = ApiRouteConstants.ROUTE_EQ_PRESET_ITEM
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET, listing, self.m_get_presets, RuntimeEventCategory.SETTINGS
                    ),
                    ApiRoute(
                        HttpMethod.POST, listing, self.m_save_preset, RuntimeEventCategory.SETTINGS
                    ),
                    ApiRoute(
                        HttpMethod.PUT, item, self.m_update_preset, RuntimeEventCategory.SETTINGS
                    ),
                    ApiRoute(
                        HttpMethod.DELETE, item, self.m_delete_preset, RuntimeEventCategory.SETTINGS
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_answer(
        self, result: ServiceResult[EqPresetLibraryModel]
    ) -> ServiceResult[dict[str, object]]:
        """Return the library of a result as the page lists it."""
        try:
            library = result.m_get_data()
            if result.m_is_err() or library is None:
                return result.m_as_error()
            described = EqPresetReport.s_Describe(library)
            return ServiceResult.s_Ok(described, result.m_get_message())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_LIST_FAILED
            )
        finally:
            pass

    def m_get_presets(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """GET: the built-in and own presets."""
        try:
            return self.__m_answer(self.__m_service.m_get_library())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_LIST_FAILED
            )
        finally:
            pass

    def m_save_preset(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """POST: keep a curve under a name."""
        try:
            title_key = EqPresetLibraryConstants.KEY_TITLE
            curve_key = EqPresetLibraryConstants.KEY_CURVE
            if set(payload) != {title_key, curve_key}:
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_SAVE_BODY, StatusCode.INVALID_PARAMETER
                )
            with self.__m_lock:
                saved = self.__m_service.m_save(payload[title_key], payload[curve_key])
            new_preset = saved.m_get_data()
            if saved.m_is_err() or new_preset is None:
                return saved.m_as_error()
            listed = EqPresetReport.s_Describe(new_preset.m_library)
            listed[EqPresetLibraryConstants.KEY_SAVED_ID] = new_preset.m_preset_id
            return ServiceResult.s_Ok(listed, saved.m_get_message())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_SAVE_FAILED
            )
        finally:
            pass

    def m_update_preset(
        self, params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """PUT: rename an own preset, hide or show any preset but Flat."""
        try:
            preset_id = params.get(ApiRouteConstants.PARAM_PRESET_ID, "")
            with self.__m_lock:
                return self.__m_answer(self.__m_service.m_update(preset_id, payload))
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_CHANGE_FAILED
            )
        finally:
            pass

    def m_delete_preset(
        self, params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """DELETE: remove an own preset."""
        try:
            preset_id = params.get(ApiRouteConstants.PARAM_PRESET_ID, "")
            with self.__m_lock:
                return self.__m_answer(self.__m_service.m_delete(preset_id))
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_DELETE_FAILED
            )
        finally:
            pass
