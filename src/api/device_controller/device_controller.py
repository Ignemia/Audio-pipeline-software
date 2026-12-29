"""Hardware microphone and WASAPI loopback device discovery controller."""

from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.output_routing_constants import OutputRoutingConstants
from src.audio import (
    AudioDeviceInfo,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    LoopbackJsonKeys,
    LoopbackReferenceService,
    VirtualCableDetector,
    VirtualOutputSource,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class DeviceController(BaseApiController):
    """Exposes GET /api/devices and POST /api/devices/refresh for device discovery."""

    def __init__(
        self,
        discovery: DeviceDiscoveryService,
        loopback_service: LoopbackReferenceService | None = None,
        virtual_classifier: Callable[[str], VirtualOutputSource | None] | None = None,
        refresh_guard: Callable[
            [Callable[[], ServiceResult[list[AudioDeviceInfo]]]],
            ServiceResult[list[AudioDeviceInfo]],
        ]
        | None = None,
    ) -> None:
        """Store discovery, loopback service, virtual-input classifier and refresh guard.

        refresh_guard wraps the forced rescan (PortAudio re-initialisation frees every open
        stream): it closes the output sinks, runs the scan and re-opens them as one step.
        """
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_loopback: LoopbackReferenceService | None = loopback_service
            self.__m_classify: Callable[[str], VirtualOutputSource | None] | None = (
                virtual_classifier
            )
            self.__m_refresh_guard = refresh_guard
            self.__m_virtual_detector: VirtualCableDetector = VirtualCableDetector()
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register hardware device endpoints."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_DEVICES,
                        self.m_get_devices,
                        RuntimeEventCategory.DEVICE,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_DEVICES_REFRESH,
                        self.m_refresh_devices,
                        RuntimeEventCategory.DEVICE,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_build_device_payload(self) -> dict[str, object]:
        """Return mic/output PortAudio endpoints plus optional WASAPI render loopback list."""
        try:
            payload = self.__m_discovery.m_build_api_payload()
            self.__m_annotate_inputs(payload)
            virtual_names: set[str] = set()
            if self.__m_classify is not None:
                virtual_names = self.__m_annotate_outputs(payload)
            if self.__m_loopback is not None:
                listed = self.__m_loopback.m_list_devices()
                if listed.m_is_err():  # without the list: the page keeps the one it has
                    payload[ApiResponseKeys.PLAYBACK_PROBLEM] = listed.m_get_message()
                    return payload
                # Task 21-002A: a virtual input never carries far-end audio, so AEC skips it.
                payload[ApiResponseKeys.PLAYBACK_OUTPUTS] = [
                    dev.m_to_dict()
                    for dev in listed.m_get_data() or []
                    if dev.m_to_dict().get(LoopbackJsonKeys.NAME) not in virtual_names
                ]
            return payload
        except Exception as exc:
            raise RuntimeError(f"Device list unavailable: {exc}") from exc
        finally:
            pass

    def __m_annotate_inputs(self, payload: dict[str, object]) -> bool:
        """Tag input devices with is_virtual so clients skip virtual capture devices by default."""
        try:
            inputs = payload.get(DeviceJsonKeys.INPUTS)
            if not isinstance(inputs, list):
                return False
            for dev in inputs:
                if not isinstance(dev, dict):
                    continue
                name = str(dev.get(DeviceJsonKeys.NAME, ""))
                dev[OutputRoutingConstants.KEY_IS_VIRTUAL] = (
                    self.__m_virtual_detector.m_is_virtual_microphone(name)
                )
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_annotate_outputs(self, payload: dict[str, object]) -> set[str]:
        """Tag outputs with is_virtual/virtual_source, add virtual_outputs; return virtual names."""
        try:
            names: set[str] = set()
            classify = self.__m_classify
            outputs = payload.get(DeviceJsonKeys.OUTPUTS)
            if classify is None or not isinstance(outputs, list):
                return names
            virtual: list[object] = []
            for dev in outputs:
                if not isinstance(dev, dict):
                    continue
                src = classify(str(dev.get(DeviceJsonKeys.NAME, "")))
                dev[OutputRoutingConstants.KEY_IS_VIRTUAL] = src is not None
                dev[OutputRoutingConstants.KEY_VIRTUAL_SOURCE] = src.value if src else None
                if src is not None:
                    names.add(str(dev.get(DeviceJsonKeys.NAME, "")))
                    virtual.append(dev)
            payload[OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS] = virtual
            return names
        except Exception:
            return set()
        finally:
            pass

    def m_get_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return the devices, scanned when none are cached; an error when they cannot be read."""
        try:
            scanned = self.__m_discovery.m_ensure_scanned()
            if scanned.m_is_err():
                return scanned.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_build_device_payload(),
                ControllerConstants.MSG_DEVICES_LISTED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.DEVICE)
        finally:
            pass

    def m_refresh_devices(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Force PortAudio refresh and return updated endpoint list."""
        try:
            scan_devices = self.__m_discovery.m_restart_backend_and_scan
            guard = self.__m_refresh_guard
            scan_res = guard(scan_devices) if guard is not None else scan_devices()
            if scan_res.m_is_err():
                return scan_res.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_build_device_payload(),
                ControllerConstants.MSG_DEVICES_REFRESHED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.DEVICE)
        finally:
            pass
