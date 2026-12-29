"""GET/PUT /api/output-routing: master-output destination, server monitor, virtual inputs."""

from __future__ import annotations

import threading
from collections.abc import Callable

from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.output_routing_constants import OutputRoutingConstants
from src.audio import (
    AudioDeviceInfo,
    AudioEngineService,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    HardwareOutputStreamService,
    MasterOutputConstants,
    MonitorOutputTarget,
    VirtualCableDetector,
    VirtualOutputSource,
)
from src.config import OutputRoutingSettings, PipelineStateStoreService, SettingsJsonKeys
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode


class OutputRoutingController(BaseApiController):
    """Streams the master output into a chosen virtual input and routes the server monitor."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        state_store: PipelineStateStoreService | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind engine output bus, device discovery, the settings store and the write gate.

        write_lock is shared with SettingsController so routing writes, settings replace/reset/
        import, device refresh and reconnect never interleave.
        """
        try:
            self.__m_lock: threading.RLock = write_lock
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_store: PipelineStateStoreService | None = state_store
            self.__m_detector: VirtualCableDetector = VirtualCableDetector()
            self.__m_routing: OutputRoutingSettings = OutputRoutingSettings()
            self.__m_monitor_name: str = ""
            self.__m_shut_down: bool = False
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

    def m_classify(self, device_name: str) -> VirtualOutputSource | None:
        """Return AUTO/USER when device_name is a virtual input, else None."""
        try:
            flags = self.__m_routing.m_get_user_virtual_outputs()
            return self.__m_detector.m_get_source(device_name, flags)
        except Exception:
            return None
        finally:
            pass

    def __m_find_output(self, name: str, allow_default: bool) -> AudioDeviceInfo | None:
        """Return the output of that name; allow_default: else the default, else the first."""
        try:
            self.__m_discovery.m_ensure_scanned()
            outputs = self.__m_discovery.m_get_output_devices()
            found = next((dev for dev in outputs if dev.m_get_name() == name), None)
            if found is not None or not allow_default:
                return found
            default = next((dev for dev in outputs if dev.m_is_default()), None)
            return default if default is not None else next(iter(outputs), None)
        except Exception:
            return None
        finally:
            pass

    def __m_is_recording_device(self, name: str) -> bool:
        """Return True when name is a capture-only endpoint (it cannot receive audio)."""
        try:
            outputs = {device.m_get_name() for device in self.__m_discovery.m_get_output_devices()}
            inputs = {device.m_get_name() for device in self.__m_discovery.m_get_input_devices()}
            return bool(name) and name in inputs and name not in outputs
        except Exception:
            return False
        finally:
            pass

    def __m_open_sink(
        self, sink: HardwareOutputStreamService, name: str, allow_default: bool
    ) -> bool:
        """Open sink on the named device at the engine rate/block; keep it if already open there.

        A capture-only device reports error with the reason; an absent one reports missing.
        """
        try:
            device = self.__m_find_output(name, allow_default)
            if device is None:
                if self.__m_is_recording_device(name):
                    return sink.m_set_error(name, MasterOutputConstants.MSG_RECORDING_DEVICE)
                return sink.m_set_missing(name)
            cfg = self.__m_engine.m_get_config()
            rate, block = cfg.m_get_sample_rate(), cfg.m_get_buffer_size_samples()
            if sink.m_is_open_on(device.m_get_index(), rate, block):
                return True
            opened = sink.m_open(device.m_get_index(), device.m_get_name(), rate, block)
            return opened.m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_apply_master(self) -> bool:
        """Open, close or mark missing the master-output stream; a no-op after m_shutdown."""
        try:
            if self.__m_shut_down:
                return False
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
        """Point the engine monitor at the browser page or a server device; no-op after shutdown."""
        try:
            if self.__m_shut_down:
                return False
            target = self.__m_routing.m_get_monitor_output_target()
            cfg = self.__m_engine.m_get_config()
            is_moved = True
            if cfg.m_get_monitor_target() != target:
                moved = self.__m_engine.m_reconfigure(
                    cfg.m_with_monitor_target(target), is_saved=True
                )
                is_moved = moved.m_is_ok()
                if not is_moved:
                    RuntimeLog.s_Warning(
                        OutputRoutingConstants.MSG_MONITOR_NOT_MOVED,
                        RuntimeEventCategory.DEVICE,
                        reason=moved.m_get_message(),
                    )
            sink = self.__m_engine.m_output_bus.m_get_monitor()
            if target != MonitorOutputTarget.HARDWARE_DEVICE:
                return sink.m_close() and is_moved
            return self.__m_open_sink(sink, self.__m_monitor_name, allow_default=True) and is_moved
        except Exception:
            return False
        finally:
            pass

    def m_apply_saved(self) -> bool:
        """Reload the persisted routing (after settings hydration) and apply it at startup."""
        try:
            with self.__m_lock:
                self.m_reload_from_store()
                master_ok = self.m_apply_master()
                monitor_ok = self.m_apply_monitor()
                return master_ok and monitor_ok
        except Exception:
            return False
        finally:
            pass

    def m_suspend_for_refresh(self) -> bool:
        """Close both sinks before PortAudio is re-initialised (it would free their streams)."""
        try:
            return self.__m_engine.m_output_bus.m_close_all()
        except Exception:
            return False
        finally:
            pass

    def m_resume_after_refresh(self) -> bool:
        """Re-open the saved routing on the refreshed device list (indices may have moved)."""
        try:
            master_ok = self.m_apply_master()
            monitor_ok = self.m_apply_monitor()
            return master_ok and monitor_ok
        except Exception:
            return False
        finally:
            pass

    def m_run_refresh(
        self, scan_devices: Callable[[], ServiceResult[list[AudioDeviceInfo]]]
    ) -> ServiceResult[list[AudioDeviceInfo]]:
        """Close the sinks, run the forced device scan and re-open them as one gated step.

        The sinks re-open even when the scan raises; the exception still reaches the caller.
        """
        try:
            with self.__m_lock:
                self.m_suspend_for_refresh()
                try:
                    return scan_devices()
                except Exception:
                    raise
                finally:
                    self.m_resume_after_refresh()
        except Exception:
            raise
        finally:
            pass

    def m_retry_failed(self) -> int:
        """Reconnect pass: mark stopped sinks, re-open retryable ones; return how many needed it.

        A sink needs it when its open failed or its device stopped the stream. A recording
        device, a missing device or no destination is never retried. Returns 0 when all is well
        and after m_shutdown, so a pass that was blocked on the gate never reopens a sink.
        A pass that fails raises.
        The count is of attempts, not failures: a successful reopen still counts as 1.
        """
        try:
            with self.__m_lock:
                if self.__m_shut_down:
                    return 0
                bus = self.__m_engine.m_output_bus
                attempted = 0
                pairs = (
                    (bus.m_get_master(), self.m_apply_master),
                    (bus.m_get_monitor(), self.m_apply_monitor),
                )
                for sink, apply_sink in pairs:
                    sink.m_close_if_stopped()
                    if sink.m_is_retryable():
                        attempted += 1
                        apply_sink()
                return attempted
        except Exception as exc:  # the supervisor backs off on it
            raise RuntimeError(f"Output reconnect pass failed: {exc}") from exc
        finally:
            pass

    def m_shutdown(self) -> bool:
        """Close both sinks under the write gate and refuse every later reopen; idempotent.

        Waits for any routing write, refresh or reconnect pass in flight, so none of them can
        reopen a sink after the launcher has shut the outputs down.
        """
        try:
            with self.__m_lock:
                self.__m_shut_down = True
                return self.__m_engine.m_output_bus.m_close_all()
        except Exception:
            return False
        finally:
            pass

    def m_is_shut_down(self) -> bool:
        """Return True once m_shutdown has run."""
        try:
            return self.__m_shut_down
        except Exception:
            return False
        finally:
            pass

    def m_build_routing_dict(self) -> dict[str, object]:
        """Return saved routing, the virtual-input list and live stream status."""
        try:
            virtual: list[dict[str, object]] = []
            self.__m_discovery.m_ensure_scanned()
            for device in self.__m_discovery.m_get_output_devices():
                src = self.m_classify(device.m_get_name())
                if src is not None:
                    virtual.append(
                        {
                            DeviceJsonKeys.INDEX: device.m_get_index(),
                            DeviceJsonKeys.NAME: device.m_get_name(),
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
        except Exception as exc:
            raise RuntimeError(f"Output routing unavailable: {exc}") from exc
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
        """PUT /api/output-routing: validate, save, then (re)open what changed, under the gate."""
        try:
            with self.__m_lock:
                keys = (
                    SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
                    SettingsJsonKeys.MONITOR_DEVICE_NAME,
                    SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
                )
                patch = {key: payload[key] for key in keys if key in payload}
                if not patch:
                    return ServiceResult.s_Err(
                        OutputRoutingConstants.MSG_EMPTY_PATCH, code=StatusCode.INVALID_PARAMETER
                    )
                raw_mon = patch.get(SettingsJsonKeys.MONITOR_DEVICE_NAME, self.__m_monitor_name)
                if not isinstance(raw_mon, str):
                    return ServiceResult.s_Err(
                        OutputRoutingConstants.MSG_MONITOR_NAME_STR,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                res = self.__m_routing.m_with_updates(patch)
                routing = res.m_get_data()
                if res.m_is_err() or routing is None:
                    return ServiceResult.s_Err(
                        res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                    )
                if self.__m_store is not None:
                    store_res = self.__m_store.m_update_global_settings(patch)
                    if store_res.m_is_err():
                        return ServiceResult.s_Err(
                            store_res.m_get_message(), code=store_res.m_get_code()
                        )
                self.__m_routing = routing
                self.__m_monitor_name = raw_mon.strip()
                is_applied = True
                if SettingsJsonKeys.MASTER_OUTPUT_DEVICE in patch:
                    is_applied = self.m_apply_master()
                if (
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET in patch
                    or SettingsJsonKeys.MONITOR_DEVICE_NAME in patch
                ):
                    is_applied = self.m_apply_monitor() and is_applied
                message = OutputRoutingConstants.MSG_UPDATED
                if not is_applied:
                    message = self.m_add_warnings(
                        message, ServiceResult.s_Err(ControllerConstants.WARN_OUTPUTS, data=False)
                    )
                return ServiceResult.s_Ok(self.m_build_routing_dict(), message)
        except Exception as exc:
            return ServiceResult.s_Err(f"Output routing update failed: {exc}")
        finally:
            pass

