"""Live DSP telemetry snapshot REST controller."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.host_origin_guard import HostOriginGuard
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.api.telemetry_stream_service import TelemetryStreamService
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult
from src.visualizer import TelemetryCollectorService


class TelemetryController(BaseApiController):
    """Exposes GET /api/telemetry/snapshot for live browser meter and latency polling."""

    def __init__(
        self,
        telemetry: TelemetryCollectorService,
        stream: TelemetryStreamService | None = None,
        guard: HostOriginGuard | None = None,
    ) -> None:
        """Bind the snapshot producer and the optional SSE stream service and Host guard."""
        try:
            self.m_telemetry: TelemetryCollectorService = telemetry
            self.__m_stream: TelemetryStreamService | None = stream
            self.__m_guard: HostOriginGuard | None = guard
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the telemetry snapshot route and, when a stream is bound, its status route."""
        try:
            routes = [
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_TELEMETRY_SNAPSHOT,
                    self.m_get_snapshot,
                    RuntimeEventCategory.API,
                    is_polled=True,
                ),
            ]
            if self.__m_stream is not None:
                routes.append(
                    ApiRoute(
                        HttpMethod.GET,
                        TelemetryStreamConstants.ROUTE_TELEMETRY_STREAM_STATUS,
                        self.m_get_stream_status,
                        RuntimeEventCategory.API,
                        is_polled=True,
                    )
                )
            return self.m_register_all(router, routes)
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

    def m_get_stream_status(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return stream clients, seq, dropped frames, rate and the Host allow-list."""
        try:
            if self.__m_stream is None:
                return ServiceResult.s_Err(TelemetryStreamConstants.MSG_UNAVAILABLE)
            status = self.__m_stream.m_get_status_dict()
            if self.__m_guard is not None:
                status[ApiResponseKeys.ALLOWED_HOSTS] = sorted(self.__m_guard.m_get_allowed_hosts())
            return ServiceResult.s_Ok(status, TelemetryStreamConstants.MSG_STATUS)
        except Exception as exc:
            return ServiceResult.s_Err(f"Telemetry stream status failed: {exc}")
        finally:
            pass
