"""GET/PUT /api/output-routing: master-output destination, server monitor, virtual inputs."""

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.enums import HttpMethod
from src.api.output_routing_constants import OutputRoutingConstants
from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    HardwareOutputStreamService,
    MonitorOutputTarget,
    VirtualCableDetector,
    VirtualOutputSource,
)
from src.config import OutputRoutingSettings, PipelineStateStoreService, SettingsJsonKeys
from src.dsp_core import ServiceResult, StatusCode


class OutputRoutingController(BaseApiController):
    """Streams the master output into a chosen virtual input and routes the server monitor."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        state_store: PipelineStateStoreService | None = None,
    ) -> None:
        """Bind engine output bus, device discovery and the settings store."""
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_store: PipelineStateStoreService | None = state_store
            self.__m_detector: VirtualCableDetector = VirtualCableDetector()
            self.__m_routing: OutputRoutingSettings = OutputRoutingSettings()
            self.__m_monitor_name: str = ""
            self.m_reload_from_store()
        except Exception:
            raise
        finally:
            pass

    def m_reload_from_store(self) -> bool:
        """Re-read routing and the monitor device name from the settings store."""
        try:
            if self.__m_store is None:
                return False
            glob = self.__m_store.m_get_document_snapshot().m_get_global_settings()
            self.__m_routing = glob.m_get_output_routing()
            self.__m_monitor_name = glob.m_get_monitor_device_name()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register GET and PUT /api/output-routing."""
        try:
            route = ApiRouteConstants.ROUTE_OUTPUT_ROUTING
            router.m_register_route(ApiRoute(HttpMethod.GET, route, self.m_get_routing))
            router.m_register_route(ApiRoute(HttpMethod.PUT, route, self.m_put_routing))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_classify(self, device_name: str) -> VirtualOutputSource | None:
        """Return AUTO/USER when device_name is a virtual input, else None."""
        try:
            flags = self.__m_routing.m_get_user_virtual_outputs()
            return self.__m_detector.m_get_source(device_name, flags)
        except Exception:
            return None
        finally:
            pass

    def __m_output_names(self) -> list[tuple[int, str]]:
        """Return (index, name) for every discovered output, scanning once if needed."""
        try:
            if not self.__m_discovery.m_get_cached_devices():
                self.__m_discovery.m_scan_devices(force_refresh=False)
            return [
                (d.m_get_index(), d.m_get_name()) for d in self.__m_discovery.m_get_output_devices()
            ]
        except Exception:
            return []
        finally:
            pass

    def __m_resolve_index(self, name: str, allow_default: bool) -> int | None:
        """Resolve a device name to its output index; optionally fall back to the default output."""
        try:
            for idx, dev_name in self.__m_output_names():
                if dev_name == name:
                    return idx
            if not allow_default:
                return None
            for dev in self.__m_discovery.m_get_output_devices():
                if dev.m_is_default():
                    return dev.m_get_index()
            names = self.__m_output_names()
            return names[0][0] if names else None
        except Exception:
            return None
        finally:
            pass

    def __m_open_sink(
        self, sink: HardwareOutputStreamService, name: str, allow_default: bool
    ) -> bool:
        """Open sink on the named device at the engine rate/block, or mark it missing."""
        try:
            idx = self.__m_resolve_index(name, allow_default)
            if idx is None:
                return sink.m_set_missing(name)
            label = next((n for i, n in self.__m_output_names() if i == idx), name)
            cfg = self.__m_engine.m_get_config()
            return sink.m_open(
                idx, label, cfg.m_get_sample_rate(), cfg.m_get_buffer_size_samples()
            ).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_apply_master(self) -> bool:
        """Open, close or mark missing the master-output destination stream."""
        try:
            sink = self.__m_engine.m_output_bus.m_get_master()
            dest = self.__m_routing.m_get_master_output_device()
            if not dest:
                return sink.m_close()
            return self.__m_open_sink(sink, dest, allow_default=False)
        except Exception:
            return False
        finally:
            pass

    def m_apply_monitor(self) -> bool:
        """Point the engine monitor at the browser page or a server-opened device."""
        try:
            target = self.__m_routing.m_get_monitor_output_target()
            cfg = self.__m_engine.m_get_config()
            if cfg.m_get_monitor_target() != target:
                self.__m_engine.m_reconfigure(cfg.m_with_monitor_target(target))
            sink = self.__m_engine.m_output_bus.m_get_monitor()
            if target != MonitorOutputTarget.HARDWARE_DEVICE:
                return sink.m_close()
            return self.__m_open_sink(sink, self.__m_monitor_name, allow_default=True)
        except Exception:
            return False
        finally:
            pass

    def m_apply_saved(self) -> bool:
        """Reload the persisted routing (after settings hydration) and apply it at startup."""
        try:
            self.m_reload_from_store()
            a = self.m_apply_master()
            b = self.m_apply_monitor()
            return a and b
        except Exception:
            return False
        finally:
            pass

    def m_build_routing_dict(self) -> dict[str, object]:
        """Return saved routing, the virtual-input list and live stream status."""
        try:
            virtual: list[dict[str, object]] = []
            for idx, name in self.__m_output_names():
                src = self.m_classify(name)
                if src is not None:
                    virtual.append(
                        {
                            DeviceJsonKeys.INDEX: idx,
                            DeviceJsonKeys.NAME: name,
                            OutputRoutingConstants.KEY_VIRTUAL_SOURCE: src.value,
                        }
                    )
            result: dict[str, object] = dict(self.__m_routing.m_to_dict())
            result[SettingsJsonKeys.MONITOR_DEVICE_NAME] = self.__m_monitor_name
            result[OutputRoutingConstants.KEY_VIRTUAL_OUTPUTS] = virtual
            result[OutputRoutingConstants.KEY_STATUS] = (
                self.__m_engine.m_output_bus.m_get_status_dict()
            )
            return result
        except Exception:
            return {}
        finally:
            pass

    def m_get_routing(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """GET /api/output-routing."""
        try:
            return ServiceResult.s_Ok(
                self.m_build_routing_dict(), OutputRoutingConstants.MSG_RETRIEVED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to read output routing: {exc}")
        finally:
            pass

    def m_put_routing(
        self, _params: dict[str, str], payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """PUT /api/output-routing: validate, persist, then (re)open only what changed."""
        try:
            keys = (
                SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
                SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
                SettingsJsonKeys.MONITOR_DEVICE_NAME,
                SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
            )
            patch = {k: payload[k] for k in keys if k in payload}
            if not patch:
                return ServiceResult.s_Err(
                    OutputRoutingConstants.MSG_EMPTY_PATCH, code=StatusCode.INVALID_PARAMETER
                )
            raw_mon = patch.get(SettingsJsonKeys.MONITOR_DEVICE_NAME, self.__m_monitor_name)
            if not isinstance(raw_mon, str):
                return ServiceResult.s_Err(
                    OutputRoutingConstants.MSG_MONITOR_NAME_STR, code=StatusCode.INVALID_PARAMETER
                )
            res = self.__m_routing.m_with_updates(patch)
            routing = res.m_get_data()
            if res.m_is_err() or routing is None:
                return ServiceResult.s_Err(res.m_get_message(), code=StatusCode.INVALID_PARAMETER)
            if self.__m_store is not None:
                store_res = self.__m_store.m_update_global_settings(patch, propagate_mode=False)
                if store_res.m_is_err():
                    return ServiceResult.s_Err(
                        store_res.m_get_message(), code=store_res.m_get_code()
                    )
            self.__m_routing = routing
            self.__m_monitor_name = raw_mon.strip()
            if SettingsJsonKeys.MASTER_OUTPUT_DEVICE in patch:
                self.m_apply_master()
            if (
                SettingsJsonKeys.MONITOR_OUTPUT_TARGET in patch
                or SettingsJsonKeys.MONITOR_DEVICE_NAME in patch
            ):
                self.m_apply_monitor()
            return ServiceResult.s_Ok(
                self.m_build_routing_dict(), OutputRoutingConstants.MSG_UPDATED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Output routing update failed: {exc}")
        finally:
            pass
