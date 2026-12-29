"""One watchdog / reconnect pass for the microphone input stream (KD-017)."""

import threading
from collections.abc import Callable
from dataclasses import replace

from src.audio.audio_device_info import AudioDeviceInfo
from src.audio.audio_engine_service import AudioEngineService
from src.audio.device_discovery_service import DeviceDiscoveryService
from src.audio.enums import AudioDeviceDirection, AudioEngineStatus
from src.audio.input_reconnect_constants import InputReconnectConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult


class InputReconnectPass:
    """Detects a microphone that stopped delivering audio and reopens it when it returns.

    Run by an ReconnectSupervisor thread. While the engine runs, a pass compares the counters of
    processed and failed blocks with the previous pass; STALL_CONFIRM_CHECKS passes without a new
    block mean the stream died (unplugged, disabled, taken over), so the engine is stopped
    with status INPUT_LOST. While INPUT_LOST, each pass re-initialises PortAudio through
    run_refresh (which closes and reopens the output sinks around the scan), finds the
    microphone again by name and sound system and restarts the engine on its new index. m_run
    returns the number of attempts so the supervisor backs off while the microphone stays away.

    An engine that could not start, because no microphone was plugged in, is started in the same
    way with the microphone that a start of the app would choose now.
    """

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        get_saved_mic_name: Callable[[], str],
        get_saved_host_api: Callable[[], str],
        run_refresh: Callable[
            [Callable[[], ServiceResult[list[AudioDeviceInfo]]]],
            ServiceResult[list[AudioDeviceInfo]],
        ],
        is_shut_down: Callable[[], bool],
        write_lock: threading.RLock,
    ) -> None:
        """Bind the engine, device discovery, the saved mic and the write gate."""
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_get_saved_mic_name: Callable[[], str] = get_saved_mic_name
            self.__m_get_saved_host_api: Callable[[], str] = get_saved_host_api
            self.__m_run_refresh = run_refresh
            self.__m_is_shut_down: Callable[[], bool] = is_shut_down
            self.__m_lock: threading.RLock = write_lock
            self.__m_last_blocks: tuple[int, int] | None = None  # processed, failed
            self.__m_stall_checks: int = 0
            self.__m_lost_name: str = ""
            self.__m_lost_host_api: str = ""  # the sound system it was opened through
            self.__m_lost_choice: tuple[int | None, str] = (None, "")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing InputReconnectPass: {exc}") from exc
        finally:
            pass

    def m_run(self) -> int:
        """Run one pass; 1 when it declared the mic lost or tried to reopen it, else 0.

        A pass that fails raises.
        """
        try:
            with self.__m_lock:
                if self.__m_is_shut_down():
                    return 0
                status = self.__m_engine.m_get_status()
                if status == AudioEngineStatus.RUNNING:
                    self.__m_lost_name = ""  # whichever mic runs now is the one to wait for
                    return self.__m_watch()
                self.__m_last_blocks = None
                self.__m_stall_checks = 0
                is_owed = self.__m_engine.m_is_start_owed()
                if status == AudioEngineStatus.INPUT_LOST or (is_owed and self.__m_lost_name):
                    return self.__m_try_reopen()
                if is_owed:
                    self.__m_rescan()
                    self.__m_start_owed()
                    return 1
                self.__m_lost_name = ""  # stopped or reconfigured by the user: nothing to wait for
                return 0
        except Exception as exc:  # the supervisor backs off on it
            raise RuntimeError(f"Microphone reconnect pass failed: {exc}") from exc
        finally:
            pass

    def __m_watch(self) -> int:
        """Count passes without a new block; stop the engine as INPUT_LOST after N.

        A block whose processing failed came from a live microphone, so it counts too.
        """
        try:
            blocks = (
                self.__m_engine.m_get_blocks_processed(),
                self.__m_engine.m_get_dsp_error_count(),
            )
            if blocks != self.__m_last_blocks:
                self.__m_last_blocks = blocks
                self.__m_stall_checks = 0
                return 0
            self.__m_stall_checks += 1
            if self.__m_stall_checks < InputReconnectConstants.STALL_CONFIRM_CHECKS:
                return 0
            self.__m_remember_lost_mic()
            self.__m_stall_checks = 0
            self.__m_last_blocks = None
            self.__m_stop_as_lost()
            RuntimeLog.s_Warning(
                InputReconnectConstants.MSG_LOST,
                RuntimeEventCategory.DEVICE,
                device=self.__m_lost_name,
            )
            return 1
        except Exception as exc:
            raise RuntimeError(f"Microphone watch failed: {exc}") from exc
        finally:
            pass

    def __m_stop_as_lost(self) -> bool:
        """Close the microphone and wait for it; a stop that fails is logged."""
        try:
            stopped = self.__m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            if stopped.m_is_err():
                RuntimeLog.s_Warning(
                    InputReconnectConstants.MSG_STOP_FAILED,
                    RuntimeEventCategory.DEVICE,
                    reason=stopped.m_get_message(),
                )
            return stopped.m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def __m_current_choice(self) -> tuple[int | None, str]:
        """Return the configured microphone index and the saved microphone name."""
        try:
            idx = self.__m_engine.m_get_config().m_input_device_index
            return (idx, self.__m_get_saved_mic_name().strip())
        except Exception:
            return (None, "")
        finally:
            pass

    def __m_remember_lost_mic(self) -> str:
        """Store and return the configured mic's name from the list it was opened from."""
        try:
            idx, saved_name = self.__m_current_choice()
            self.__m_lost_choice = (idx, saved_name)
            found = None if idx is None else self.__m_discovery.m_find_device_by_index(idx)
            device = None if found is None else found.m_get_data()
            self.__m_lost_name = saved_name if device is None else device.m_name
            self.__m_lost_host_api = (
                self.__m_get_saved_host_api() if device is None else device.m_host_api.value
            )
            return self.__m_lost_name
        except Exception:
            return ""
        finally:
            pass

    def m_run_refresh(
        self, scan_devices: Callable[[], ServiceResult[list[AudioDeviceInfo]]]
    ) -> ServiceResult[list[AudioDeviceInfo]]:
        """Run a forced device scan with the mic stream closed on purpose, then reopen the mic.

        PortAudio frees every open stream when it is re-initialised. Closing the engine's input
        first keeps its status true, and the mic is found again by name in the fresh list, so a
        device refresh from the webapp costs a short gap instead of a silent dead stream
        (KD-007, KD-011). A mic that was lost before and is plugged in again is reopened too,
        and an engine that could not start before is started.
        """
        try:
            with self.__m_lock:
                status = self.__m_engine.m_get_status()
                if status == AudioEngineStatus.RUNNING:
                    self.__m_remember_lost_mic()
                    self.__m_stop_as_lost()
                elif status == AudioEngineStatus.INPUT_LOST:
                    self.__m_keep_waiting_for_mic()
                try:
                    return self.__m_run_refresh(scan_devices)
                finally:
                    self.__m_reopen_after_refresh(status)
        except Exception as exc:
            raise RuntimeError(f"Device refresh failed: {exc}") from exc
        finally:
            pass

    def __m_reopen_after_refresh(self, former_status: AudioEngineStatus) -> bool:
        """Open the microphone again; a failure is logged, and the refresh keeps its own result."""
        try:
            if former_status in (AudioEngineStatus.RUNNING, AudioEngineStatus.INPUT_LOST):
                return self.__m_reopen_lost()
            return self.__m_engine.m_is_start_owed() and self.__m_start_owed()
        except Exception as exc:
            RuntimeLog.s_Error(
                InputReconnectConstants.MSG_REOPEN_FAILED, RuntimeEventCategory.DEVICE, exc=exc
            )
            return False
        finally:
            pass

    def __m_keep_waiting_for_mic(self) -> str:
        """Return the mic to wait for: the known one, or one saved while waiting (KD-047)."""
        try:
            if not self.__m_lost_name or self.__m_current_choice() != self.__m_lost_choice:
                self.__m_remember_lost_mic()
            return self.__m_lost_name
        except Exception:
            return self.__m_lost_name
        finally:
            pass

    def __m_is_default_wanted(self) -> bool:
        """Return True when no microphone was ever chosen: then the system's default one counts."""
        try:
            return not self.__m_lost_name and self.__m_lost_choice == (None, "")
        except Exception:
            return False
        finally:
            pass

    def __m_try_reopen(self) -> int:
        """Refresh the device list, find the lost mic by name and restart the engine on it."""
        try:
            if not self.__m_keep_waiting_for_mic() and not self.__m_is_default_wanted():
                return 1  # no name to look for; keep waiting with backoff
            self.__m_rescan()
            self.__m_reopen_lost()
            return 1
        except Exception as exc:  # logged once by the supervisor, which backs off
            raise RuntimeError(f"Reopening the microphone failed: {exc}") from exc
        finally:
            pass

    def __m_rescan(self) -> bool:
        """Read the devices anew; a scan that fails is logged and the old list stays."""
        try:
            scanned = self.__m_run_refresh(self.__m_discovery.m_restart_backend_and_scan)
            if scanned.m_is_err():
                RuntimeLog.s_Warning(
                    InputReconnectConstants.MSG_SCAN_FAILED,
                    RuntimeEventCategory.DEVICE,
                    reason=scanned.m_get_message(),
                )
            return scanned.m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def __m_start_owed(self) -> bool:
        """Start on the saved microphone, or on the default one when that is not there.

        False when there is none or it does not open; an error raises.
        """
        try:
            if self.__m_engine.m_is_running():  # a request started it during the scan
                return True
            saved_name = self.__m_get_saved_mic_name().strip()
            found = None
            if saved_name:
                found = self.__m_discovery.m_find_device_by_name(
                    saved_name, AudioDeviceDirection.INPUT, self.__m_get_saved_host_api()
                ).m_get_data()
            found = found or self.__m_discovery.m_get_default_input().m_get_data()
            if found is None:
                self.__m_forget_stale_number()
                return False
            if not self.__m_reopen_on(found):
                return False
            RuntimeLog.s_Info(
                InputReconnectConstants.MSG_STARTED,
                RuntimeEventCategory.DEVICE,
                device=found.m_name,
                index=found.m_index,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_forget_stale_number(self) -> bool:
        """Drop the configured number when a start is owed and no microphone is listed.

        Monitor or Record start the engine before the next pass, and by then the number may be
        that of another device.
        """
        try:
            if not self.__m_engine.m_is_start_owed() or self.__m_discovery.m_get_input_devices():
                return False
            if not self.__m_engine.m_forget_input_device():
                return False
            _index, lost_name = self.__m_lost_choice
            self.__m_lost_choice = (None, lost_name)  # the same one is awaited
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_follow_choice_of_scan(self) -> bool:
        """Wait for the mic saved during the scan; False when its request opened one itself.

        The name counts: the index belongs to the device list from before the scan.
        """
        try:
            _index, saved_name = self.__m_current_choice()
            _lost_index, lost_name = self.__m_lost_choice
            if saved_name and saved_name != lost_name:
                self.__m_lost_name = saved_name
                self.__m_lost_host_api = self.__m_get_saved_host_api()
                return True
            return not self.__m_engine.m_is_running()
        except Exception:
            return True
        finally:
            pass

    def __m_reopen_lost(self) -> bool:
        """Find the lost mic by name in the current device list and restart the engine on it.

        False when it is absent or does not open; an error raises.
        """
        try:
            if not self.__m_follow_choice_of_scan():
                return True
            found = (
                self.__m_discovery.m_get_default_input()
                if self.__m_is_default_wanted()
                else self.__m_discovery.m_find_device_by_name(
                    self.__m_lost_name, AudioDeviceDirection.INPUT, self.__m_lost_host_api
                )
            ).m_get_data()
            if found is None:
                self.__m_forget_stale_number()
                return False
            if not self.__m_reopen_on(found):
                return False
            RuntimeLog.s_Info(
                InputReconnectConstants.MSG_RECONNECTED,
                RuntimeEventCategory.DEVICE,
                device=found.m_name,
                index=found.m_index,
            )
            self.__m_lost_name = ""
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_reopen_on(self, device: AudioDeviceInfo) -> bool:
        """Restart the engine on device's new index; back to INPUT_LOST when it fails.

        An engine that never started stays failed instead, and its start is still owed. An error
        raises.
        """
        try:
            cfg = self.__m_engine.m_get_config()
            std_rate = cfg.m_sample_rate
            in_rate = device.m_pick_rate(std_rate) or cfg.m_input_sample_rate
            new_cfg = replace(cfg, m_input_device_index=device.m_index, m_input_sample_rate=in_rate)
            res = self.__m_engine.m_reopen_input(new_cfg)
            reason = res.m_get_message()
            if res.m_is_ok() and self.__m_engine.m_is_start_owed():  # so far only the config is set
                reason = self.__m_engine.m_start().m_get_message()
            if res.m_is_ok() and self.__m_engine.m_is_running():
                return True
            if not self.__m_engine.m_is_start_owed():
                self.__m_stop_as_lost()
            RuntimeLog.s_Warning(
                InputReconnectConstants.MSG_REOPEN_FAILED,
                RuntimeEventCategory.DEVICE,
                device=device.m_name,
                outcome=res.m_get_data(),
                reason=reason,
            )
            return False
        except Exception:
            raise
        finally:
            pass
