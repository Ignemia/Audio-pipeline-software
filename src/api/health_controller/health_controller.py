"""Health check REST controller."""

import time

from src import AppMetadata
from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.audio import AudioEngineService
from src.dsp_core import ServiceResult


class HealthController(BaseApiController):
    """Exposes GET /api/health returning app version, uptime, and audio engine status."""

    def __init__(self, engine: AudioEngineService) -> None:
        """Bind engine reference and record controller boot monotonic timestamp."""
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_boot_monotonic: float = time.monotonic()
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register GET /api/health."""
        try:
            return router.m_register_route(
                ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_HEALTH, self.m_get_health)
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_health(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return server version, uptime in seconds, and engine status."""
        try:
            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.NAME: AppMetadata.NAME,
                    ApiResponseKeys.VERSION: AppMetadata.VERSION,
                    ApiResponseKeys.UPTIME_SEC: round(
                        time.monotonic() - self.__m_boot_monotonic, 2
                    ),
                    ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                },
                ControllerConstants.MSG_HEALTHY,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Health query failed: {exc}")
        finally:
            pass
