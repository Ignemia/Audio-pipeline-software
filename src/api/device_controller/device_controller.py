"""Hardware microphone and WASAPI loopback device discovery controller."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.audio import DeviceDiscoveryService, LoopbackReferenceService
from src.dsp_core import ServiceResult


class DeviceController(BaseApiController):
    """Exposes GET /api/devices and POST /api/devices/refresh for device discovery."""

    def __init__(
        self,
        discovery: DeviceDiscoveryService,
        loopback_service: LoopbackReferenceService | None = None,
    ) -> None:
        """Store hardware device discovery and optional WASAPI loopback reference service."""
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_loopback: LoopbackReferenceService | None = loopback_service
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register hardware device endpoints."""
        try:
            router.m_register_route(
                ApiRoute(HttpMethod.GET, ApiRouteConstants.ROUTE_DEVICES, self.m_get_devices)
            )
            router.m_register_route(
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_DEVICES_REFRESH,
                    self.m_refresh_devices,
                )
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_build_device_payload(self) -> dict[str, object]:
        """Return mic/output PortAudio endpoints plus optional WASAPI render loopback list."""
        try:
            payload = self.__m_discovery.m_build_api_payload()
            if self.__m_loopback is not None:
                payload[ApiResponseKeys.PLAYBACK_OUTPUTS] = [
                    dev.m_to_dict() for dev in self.__m_loopback.m_list_devices()
                ]
            return payload
        except Exception:
            return {}
        finally:
            pass

    def m_get_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Scan devices if cache is empty and return API payload."""
        try:
            if not self.__m_discovery.m_get_cached_devices():
                self.__m_discovery.m_scan_devices(force_refresh=False)
            return ServiceResult.s_Ok(
                self.__m_build_device_payload(),
                ControllerConstants.MSG_DEVICES_LISTED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to list devices: {exc}")
        finally:
            pass

    def m_refresh_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force PortAudio refresh and return updated endpoint list."""
        try:
            self.__m_discovery.m_scan_devices(force_refresh=True)
            return ServiceResult.s_Ok(
                self.__m_build_device_payload(),
                ControllerConstants.MSG_DEVICES_REFRESHED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to refresh devices: {exc}")
        finally:
            pass
