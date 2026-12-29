"""PUT /api/global: microphone, buffer size, monitor flag and app mode."""

import threading

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.audio import AudioEngineService
from src.config import (
    GlobalSettingsApplyService,
    GlobalUpdateRequest,
    ISettingsReader,
    SettingsAnswerBuilder,
    StateStoreConstants,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class GlobalSettingsController(BaseApiController):
    """Exposes PUT /api/global."""

    def __init__(
        self,
        apply_service: GlobalSettingsApplyService,
        engine: AudioEngineService,
        state_store: ISettingsReader,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind the service; write_lock is its gate, so an answer shows its own change."""
        try:
            self.__m_apply_service: GlobalSettingsApplyService = apply_service
            self.__m_engine: AudioEngineService = engine
            self.__m_state_store: ISettingsReader = state_store
            self.__m_write_lock: threading.RLock = write_lock
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the global settings endpoint."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_GLOBAL,
                        self.m_update_global,
                        RuntimeEventCategory.SETTINGS,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_describe_global(self) -> dict[str, object]:
        """Return the engine and the saved global settings and their state."""
        try:
            document = self.__m_state_store.m_get_document_snapshot()
            fields: dict[str, object] = {
                ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                ApiResponseKeys.ENGINE_CONFIG: self.__m_engine.m_get_config().m_to_dict(),
                ApiResponseKeys.GLOBAL_SETTINGS: document.m_get_global_settings().m_to_dict(),
            }
            return SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, fields)
        except Exception:
            raise
        finally:
            pass

    def m_update_global(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update global settings and reconfigure audio engine if stream settings changed."""
        try:
            parsed = GlobalUpdateRequest.s_Parse(payload)
            request = parsed.m_get_data()
            if request is None:
                return parsed.m_as_error()
            with self.__m_write_lock:
                updated = self.__m_apply_service.m_apply(request)
                outcome = updated.m_get_data()
                if outcome is None:
                    return updated.m_as_error()
                return self.m_answer_live(
                    self.__m_describe_global(),
                    outcome.m_message,
                    outcome.m_outputs,
                    outcome.m_speaker_capture,
                    self.m_check_saved(outcome.m_saved),
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_GLOBAL_NOT_APPLIED
            )
        finally:
            pass
