"""REST handlers of the VAD hook: connection status and the PTT wiring test edge."""

from src.api.api_route import ApiRoute
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.vad_hook_broadcaster_service import VadHookBroadcasterService
from src.api.vad_hook_constants import VadHookConstants as K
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
            ok = router.m_register_route(
                ApiRoute(HttpMethod.GET, K.ROUTE_VAD_STATUS, self.m_get_status)
            )
            return ok and router.m_register_route(
                ApiRoute(HttpMethod.POST, K.ROUTE_VAD_TEST, self.m_post_test)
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
            return ServiceResult.s_Ok(self.__m_broadcaster.m_get_status_dict(), K.MSG_STATUS)
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD hook status failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_post_test(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Broadcast a synthetic edge (active bool, hold_ms 0..5000, default 500, 0 = keep held)."""
        try:
            active = payload.get(K.KEY_ACTIVE)
            if not isinstance(active, bool):
                return ServiceResult.s_Err(K.MSG_ACTIVE_BOOL, StatusCode.INVALID_PARAMETER)
            hold = payload.get(
                K.KEY_HOLD_MS, payload.get(K.KEY_HOLD_MS_ALIAS, K.TEST_HOLD_DEFAULT_MS)
            )
            if isinstance(hold, bool) or not isinstance(hold, int):
                return ServiceResult.s_Err(K.MSG_HOLD_RANGE, StatusCode.INVALID_PARAMETER)
            if hold < K.TEST_HOLD_MIN_MS or hold > K.TEST_HOLD_MAX_MS:
                return ServiceResult.s_Err(K.MSG_HOLD_RANGE, StatusCode.INVALID_PARAMETER)
            res = self.__m_broadcaster.m_inject_test_event(active, hold)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR)
            return ServiceResult.s_Ok({"active": active, "hold_ms": hold}, K.MSG_TEST_SENT)
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD hook test failed: {exc}", StatusCode.ERROR)
        finally:
            pass
