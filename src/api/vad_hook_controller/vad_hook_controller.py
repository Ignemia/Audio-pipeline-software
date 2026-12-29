"""REST handlers of the VAD hook: connection status and the PTT wiring test edge."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.vad_hook_broadcaster_service import VadHookBroadcasterService
from src.api.vad_hook_constants import VadHookConstants
from src.common import JsonNumber
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class VadHookController(BaseApiController):
    """Exposes GET /api/hooks/vad/status and POST /api/hooks/vad/test."""

    def __init__(self, broadcaster: VadHookBroadcasterService) -> None:
        """Bind the broadcaster service."""
        try:
            self.__m_broadcaster: VadHookBroadcasterService = broadcaster
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the status and test routes (the SSE stream is served by the HTTP handler)."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        VadHookConstants.ROUTE_VAD_STATUS,
                        self.m_get_status,
                        RuntimeEventCategory.API,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        VadHookConstants.ROUTE_VAD_TEST,
                        self.m_post_test,
                        RuntimeEventCategory.API,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_status(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return the nodes, client count, dropped frames and last edge age."""
        try:
            return ServiceResult.s_Ok(
                self.__m_broadcaster.m_get_status_dict(), VadHookConstants.MSG_STATUS
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD hook status failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_post_test(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Broadcast a synthetic edge (active, hold_ms in TEST_HOLD_* limits, 0 = keep held)."""
        try:
            active = payload.get(VadHookConstants.KEY_ACTIVE)
            if not isinstance(active, bool):
                return ServiceResult.s_Err(
                    VadHookConstants.MSG_ACTIVE_BOOL, StatusCode.INVALID_PARAMETER
                )
            hold = JsonNumber.s_Int(
                payload.get(
                    VadHookConstants.KEY_HOLD_MS,
                    payload.get(
                        VadHookConstants.KEY_HOLD_MS_ALIAS, VadHookConstants.TEST_HOLD_DEFAULT_MS
                    ),
                )
            )
            if (
                hold is None
                or hold < VadHookConstants.TEST_HOLD_MIN_MS
                or hold > VadHookConstants.TEST_HOLD_MAX_MS
            ):
                return ServiceResult.s_Err(
                    VadHookConstants.MSG_HOLD_RANGE, StatusCode.INVALID_PARAMETER
                )
            res = self.__m_broadcaster.m_inject_test_event(active, hold)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR)
            return ServiceResult.s_Ok(
                {ApiResponseKeys.ACTIVE: active, VadHookConstants.KEY_HOLD_MS: hold},
                VadHookConstants.MSG_TEST_SENT,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD hook test failed: {exc}", StatusCode.ERROR)
        finally:
            pass
