"""Live DSP telemetry snapshot REST controller."""

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.dsp_core import ServiceResult
from src.visualizer import TelemetryCollectorService


class TelemetryController(BaseApiController):
    """Exposes GET /api/telemetry/snapshot for live browser meter and latency polling."""

    def __init__(self, telemetry: TelemetryCollectorService) -> None:
        """Bind TelemetryCollectorService snapshot producer."""
        try:
            self.m_telemetry: TelemetryCollectorService = telemetry
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register telemetry snapshot route."""
        try:
            return router.m_register_route(
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_TELEMETRY_SNAPSHOT,
                    self.m_get_snapshot,
                )
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_snapshot(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return latest pipeline Peak/RMS dBFS, per-node ns metrics, and headroom."""
        try:
            return ServiceResult.s_Ok(
                self.m_telemetry.m_get_snapshot_dict(),
                ControllerConstants.MSG_TELEMETRY_SNAPSHOT,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Telemetry query failed: {exc}")
        finally:
            pass
