"""Keeps the master output and the server monitor on the devices the settings name."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace

from src.audio import (
    AudioDeviceInfo,
    AudioEngineService,
    DeviceConstants,
    DeviceDiscoveryService,
    HardwareOutputStreamService,
    MasterOutputConstants,
    MonitorOutputTarget,
    VirtualCableDetector,
    VirtualOutputSource,
)
from src.config.global_settings_model import GlobalSettingsModel
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.output_routing_settings import OutputRoutingSettings
from src.config.settings_document_editor import SettingsDocumentEditor
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.state_store_constants import StateStoreConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode


class OutputRoutingService:
    """Streams the master output into a chosen virtual input and routes the server monitor."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        state_store: ISettingsDocumentStore | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind engine output bus, device discovery, the settings store and the write gate.

        write_lock is shared with the other settings writers, so routing writes, settings
        replace/reset/import, device refresh and reconnect never interleave.
        """
        try:
            self.__m_lock: threading.RLock = write_lock
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_store: ISettingsDocumentStore | None = state_store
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

    def m_classify(self, device_name: str) -> VirtualOutputSource | None:
        """Return AUTO/USER when device_name is a virtual input, else None."""
        try:
            flags = self.__m_routing.m_get_user_virtual_outputs()
            return self.__m_detector.m_get_source(device_name, flags)
        except Exception:
            return None
        finally:
            pass

    def __m_find_output(
        self, name: str, allow_default: bool
    ) -> ServiceResult[AudioDeviceInfo | None]:
        """Return the output of that name; allow_default: else the default, else the first.

        None means that it is not there; devices that cannot be read are an error.
        """
        try:
            scanned = self.__m_discovery.m_ensure_scanned()
            if scanned.m_is_err():
                return scanned.m_as_error()
            outputs = self.__m_discovery.m_get_output_devices()
            found = next((dev for dev in outputs if dev.m_name == name), None)
            if found is not None or not allow_default:
                return ServiceResult.s_Ok(found)
            default = next((dev for dev in outputs if dev.m_is_default), None)
            return ServiceResult.s_Ok(
                default if default is not None else next(iter(outputs), None)
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, DeviceConstants.MSG_NO_DEVICE_RECORDS
            )
        finally:
            pass

    def __m_is_recording_device(self, name: str) -> bool:
        """Return True when name is a capture-only endpoint (it cannot receive audio)."""
        try:
            outputs = {device.m_name for device in self.__m_discovery.m_get_output_devices()}
            inputs = {device.m_name for device in self.__m_discovery.m_get_input_devices()}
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
        Devices that cannot be read report an error that is retried. An error raises.
        """
        try:
            found = self.__m_find_output(name, allow_default)
            if found.m_is_err():
                reason = MasterOutputConstants.MSG_DEVICES_UNREADABLE.format(
                    problem=found.m_get_message()
                )
                sink.m_set_error(name, reason, is_retryable=True)
                return False
            device = found.m_get_data()
            if device is None:
                if self.__m_is_recording_device(name):
                    return sink.m_set_error(name, MasterOutputConstants.MSG_RECORDING_DEVICE)
                return sink.m_set_missing(name)
            cfg = self.__m_engine.m_get_config()
            rate, block = cfg.m_sample_rate, cfg.m_get_buffer_size_samples()
            if sink.m_is_open_on(device.m_index, rate, block):
                return True
            opened = sink.m_open(device.m_index, device.m_name, rate, block)
            return opened.m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_apply_master(self) -> bool:
        """Open, close or mark missing the master-output stream; a no-op after m_shutdown."""
        try:
            return self.__m_route_master()
        except Exception:
            return False
        finally:
            pass

    def __m_route_master(self) -> bool:
        """Do the work of m_apply_master; an error raises."""
        try:
            if self.__m_shut_down:
                return False
            sink = self.__m_engine.m_get_output_bus().m_get_master()
            dest = self.__m_routing.m_get_master_output_device()
            if not dest:
                return sink.m_close()
            return self.__m_open_sink(sink, dest, allow_default=False)
        except Exception:
            raise
        finally:
            pass

    def m_apply_monitor(self) -> bool:
        """Point the engine monitor at the browser page or a server device; no-op after shutdown."""
        try:
            return self.__m_route_monitor()
        except Exception:
            return False
        finally:
            pass

    def __m_route_monitor(self) -> bool:
        """Do the work of m_apply_monitor; an error raises."""
        try:
            if self.__m_shut_down:
                return False
            target = self.__m_routing.m_get_monitor_output_target()
            cfg = self.__m_engine.m_get_config()
            is_moved = True
            if cfg.m_monitor_target != target:
                moved = self.__m_engine.m_reconfigure_saved(
                    replace(cfg, m_monitor_target=target)
                )
                is_moved = moved.m_is_ok()
                if not is_moved:
                    RuntimeLog.s_Warning(
                        StateStoreConstants.MSG_MONITOR_NOT_MOVED,
                        RuntimeEventCategory.DEVICE,
                        reason=moved.m_get_message(),
                    )
            sink = self.__m_engine.m_get_output_bus().m_get_monitor()
            if target != MonitorOutputTarget.HARDWARE_DEVICE:
                return sink.m_close() and is_moved
            return self.__m_open_sink(sink, self.__m_monitor_name, allow_default=True) and is_moved
        except Exception:
            raise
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
            return self.__m_engine.m_get_output_bus().m_close_all()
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
        A pass that fails raises, after both outputs had their turn.
        The count is of attempts, not failures: a successful reopen still counts as 1.
        """
        try:
            with self.__m_lock:
                if self.__m_shut_down:
                    return 0
                bus = self.__m_engine.m_get_output_bus()
                attempted = 0
                errors: list[Exception] = []
                pairs = (
                    (bus.m_get_master(), self.__m_route_master),
                    (bus.m_get_monitor(), self.__m_route_monitor),
                )
                for sink, apply_sink in pairs:
                    sink.m_close_if_stopped()
                    if sink.m_is_retryable():
                        attempted += 1
                        try:
                            apply_sink()
                        except Exception as exc:  # the other output still gets its turn
                            errors.append(exc)
                if errors:
                    reasons = "; ".join(str(error) for error in errors)
                    raise RuntimeError(reasons) from errors[0]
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
                return self.__m_engine.m_get_output_bus().m_close_all()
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

    def m_update(self, patch: dict[str, object]) -> ServiceResult[bool]:
        """Check and save new routing values, then (re)open what they change, under the gate.

        The result holds False when they are saved but a device could not be opened.
        """
        try:
            with self.__m_lock:
                monitor_name = patch.get(
                    SettingsJsonKeys.MONITOR_DEVICE_NAME, self.__m_monitor_name
                )
                if not isinstance(monitor_name, str):
                    return ServiceResult.s_Err(
                        StateStoreConstants.MSG_MONITOR_NAME_STR,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                checked = self.__m_routing.m_with_updates(patch)
                routing = checked.m_get_data()
                if checked.m_is_err() or routing is None:
                    return ServiceResult.s_Err(
                        checked.m_get_message(), code=StatusCode.INVALID_PARAMETER
                    )
                if self.__m_store is not None:
                    saved = self.__m_store.m_update_document(
                        lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, patch)
                    )
                    if saved.m_is_err():
                        return saved.m_as_error()
                self.__m_routing = routing
                self.__m_monitor_name = GlobalSettingsModel.s_ReadMonitorName(monitor_name)
                is_applied = True
                if SettingsJsonKeys.MASTER_OUTPUT_DEVICE in patch:
                    is_applied = self.m_apply_master()
                if (
                    SettingsJsonKeys.MONITOR_OUTPUT_TARGET in patch
                    or SettingsJsonKeys.MONITOR_DEVICE_NAME in patch
                ):
                    is_applied = self.m_apply_monitor() and is_applied
                return ServiceResult.s_Ok(is_applied)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_ROUTING_FAILED
            )
        finally:
            pass

    def m_get_saved(self) -> dict[str, object]:
        """Return the saved routing values and the name of the monitor device."""
        try:
            return {
                **self.__m_routing.m_to_dict(),
                SettingsJsonKeys.MONITOR_DEVICE_NAME: self.__m_monitor_name,
            }
        except Exception:
            raise
        finally:
            pass

    def m_list_virtual_outputs(
        self,
    ) -> ServiceResult[list[tuple[AudioDeviceInfo, VirtualOutputSource]]]:
        """Return every output that is a virtual input of another app, and who says so.

        An error when the devices cannot be read.
        """
        try:
            scanned = self.__m_discovery.m_ensure_scanned()
            if scanned.m_is_err():
                return scanned.m_as_error()
            classified = (
                (device, self.m_classify(device.m_name))
                for device in self.__m_discovery.m_get_output_devices()
            )
            return ServiceResult.s_Ok(
                [(device, source) for device, source in classified if source is not None]
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_stream_status(self) -> dict[str, object]:
        """Return the live state of both output streams."""
        try:
            return dict(self.__m_engine.m_get_output_bus().m_get_status_dict())
        except Exception:
            raise
        finally:
            pass
