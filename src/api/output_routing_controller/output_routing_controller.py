"""GET/PUT /api/output-routing: master-output destination, server monitor, virtual inputs."""

from __future__ import annotations

import threading

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.output_routing_constants import OutputRoutingConstants
from src.audio import DeviceJsonKeys
from src.config import OutputRoutingService, SettingsJsonKeys
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class OutputRoutingController(BaseApiController):
    """Reads and changes the output routing over HTTP."""

    WRITABLE: tuple[str, ...] = (
        SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
        SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
        SettingsJsonKeys.MONITOR_DEVICE_NAME,
        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
    )

    def __init__(self, routing: OutputRoutingService, *, write_lock: threading.RLock) -> None:
        """Bind the routing; write_lock is its gate, so an answer shows its own change."""
        try:
            self.__m_routing: OutputRoutingService = routing
            self.__m_lock: threading.RLock = write_lock
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register GET and PUT /api/output-routing."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_OUTPUT_ROUTING,
                        self.m_get_routing,
                        RuntimeEventCategory.DEVICE,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_OUTPUT_ROUTING,
                        self.m_put_routing,
                        RuntimeEventCategory.DEVICE,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_build_answer(self) -> dict[str, object]:
        """Return saved routing, the virtual-input list and live stream status."""
        try:
            virtual = [
                {
                    DeviceJsonKeys.INDEX: device.m_get_index(),
                    DeviceJsonKeys.NAME: device.m_get_name(),
                    OutputRoutingConstants.KEY_VIRTUAL_SOURCE: source.value,
                }
                for device, source in self.__m_routing.m_list_virtual_outputs()
            ]
            return {
                **self.__m_routing.m_get_saved(),
                OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS: virtual,
                OutputRoutingConstants.KEY_STATUS: self.__m_routing.m_get_stream_status(),
            }
        except Exception as exc:
            raise RuntimeError(f"Output routing unavailable: {exc}") from exc
        finally:
            pass

    def m_get_routing(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """GET /api/output-routing."""
        try:
            return ServiceResult.s_Ok(self.__m_build_answer(), OutputRoutingConstants.MSG_RETRIEVED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to read output routing: {exc}")
        finally:
            pass

    def m_put_routing(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """PUT /api/output-routing: validate, save, then (re)open what changed."""
        try:
            patch = {key: payload[key] for key in self.WRITABLE if key in payload}
            if not patch:
                return ServiceResult.s_Err(
                    OutputRoutingConstants.MSG_EMPTY_PATCH, code=StatusCode.INVALID_PARAMETER
                )
            with self.__m_lock:
                updated = self.__m_routing.m_update(patch)
                if updated.m_is_err():
                    return updated.m_as_error()
                message = OutputRoutingConstants.MSG_UPDATED
                if not updated.m_get_data():
                    message = self.m_add_warnings(
                        message, ServiceResult.s_Err(ControllerConstants.WARN_OUTPUTS, data=False)
                    )
                return ServiceResult.s_Ok(self.__m_build_answer(), message)
        except Exception as exc:
            return ServiceResult.s_Err(f"Output routing update failed: {exc}")
        finally:
            pass
