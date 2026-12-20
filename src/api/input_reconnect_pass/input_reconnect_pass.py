"""One watchdog / reconnect pass for the microphone input stream (KD-017)."""

import threading
from collections.abc import Callable

from src.api.input_reconnect_constants import InputReconnectConstants
from src.audio import (
    AudioDeviceDirection,
    AudioDeviceInfo,
    AudioEngineConfig,
    AudioEngineService,
    AudioEngineStatus,
    DeviceDiscoveryService,
)
from src.config import PipelineStateStoreService, SettingsJsonKeys
from src.diagnostics import RuntimeEventCategory, RuntimeLog


class InputReconnectPass:
    """Detects a microphone that stopped delivering audio and reopens it when it returns.

    Run by an OutputReconnectSupervisor thread. While the engine runs, a pass compares the
    processed-block counter with the previous pass; STALL_CONFIRM_CHECKS passes without a new
    block mean the stream died (unplugged, disabled, taken over), so the engine is stopped
    with status INPUT_LOST. While INPUT_LOST, each pass re-initialises PortAudio through
    fn_run_refresh (which closes and reopens the output sinks around the scan), finds the
    microphone again by name and restarts the engine on its new index. m_run returns the
    number of attempts so the supervisor backs off while the microphone stays away.
    """

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        state_store: PipelineStateStoreService,
        fn_run_refresh: Callable[[Callable[[], object]], object],
        fn_is_shut_down: Callable[[], bool],
        write_lock: threading.RLock,
    ) -> None:
        """Bind the engine, device discovery, saved settings and the shared write gate."""
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_state_store: PipelineStateStoreService = state_store
            self.__m_fn_run_refresh: Callable[[Callable[[], object]], object] = fn_run_refresh
            self.__m_fn_is_shut_down: Callable[[], bool] = fn_is_shut_down
            self.__m_lock: threading.RLock = write_lock
            self.__m_last_blocks: int = -1
            self.__m_stall_checks: int = 0
            self.__m_lost_name: str = ""
            self.__m_lost_choice: tuple[int | None, str] = (None, "")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing InputReconnectPass: {exc}") from exc
        finally:
            pass

    def m_get_lost_device_name(self) -> str:
        """Return the name of the microphone being waited for ('' when none is lost)."""
        try:
            return self.__m_lost_name
        except Exception:
            return ""
        finally:
            pass

    def m_run(self) -> int:
        """Run one pass; return 1 when it declared the mic lost or tried to reopen it, else 0."""
        try:
            with self.__m_lock:
                if self.__m_fn_is_shut_down():
                    return 0
                status = self.__m_engine.m_get_status()
                if status == AudioEngineStatus.RUNNING:
                    self.__m_lost_name = ""  # whichever mic runs now is the one to wait for
                    return self.__m_watch()
                self.__m_last_blocks = -1
                self.__m_stall_checks = 0
                if status == AudioEngineStatus.INPUT_LOST:
                    return self.__m_try_reopen()
                self.__m_lost_name = ""  # stopped or reconfigured by the user: nothing to wait for
                return 0
        except Exception:
            return 0
        finally:
            pass

    def __m_watch(self) -> int:
        """Count passes without a new processed block; stop the engine as INPUT_LOST after N."""
        try:
            blocks = self.__m_engine.m_get_blocks_processed()
            if blocks != self.__m_last_blocks:
                self.__m_last_blocks = blocks
                self.__m_stall_checks = 0
                return 0
            self.__m_stall_checks += 1
            if self.__m_stall_checks < InputReconnectConstants.STALL_CONFIRM_CHECKS:
                return 0
            self.__m_remember_lost_mic()
            self.__m_stall_checks = 0
            self.__m_last_blocks = -1
            self.__m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            RuntimeLog.s_Warning(
                InputReconnectConstants.MSG_LOST,
                RuntimeEventCategory.DEVICE,
                device=self.__m_lost_name,
            )
            return 1
        except Exception:
            return 0
        finally:
            pass

    def __m_current_choice(self) -> tuple[int | None, str]:
        """Return the configured microphone index and the saved microphone name."""
        try:
            idx = self.__m_engine.m_get_config().m_get_input_device_index()
            glob = self.__m_state_store.m_get_state_dict().get(SettingsJsonKeys.GLOBAL)
            name = glob.get(SettingsJsonKeys.INPUT_DEVICE_NAME) if isinstance(glob, dict) else None
            return (idx, name.strip() if isinstance(name, str) else "")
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
            self.__m_lost_name = saved_name if device is None else device.m_get_name()
            return self.__m_lost_name
        except Exception:
            return ""
        finally:
            pass

    def m_run_refresh(self, fn_scan: Callable[[], object]) -> object:
        """Run a forced device scan with the mic stream closed on purpose, then reopen the mic.

        PortAudio frees every open stream when it is re-initialised. Closing the engine's input
        first keeps its status true, and the mic is found again by name in the fresh list, so a
        device refresh from the webapp costs a short gap instead of a silent dead stream
        (KD-007, KD-011).
        """
        try:
            with self.__m_lock:
                running = self.__m_engine.m_get_status() == AudioEngineStatus.RUNNING
                if running:
                    self.__m_remember_lost_mic()
                    self.__m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
                try:
                    return self.__m_fn_run_refresh(fn_scan)
                finally:
                    if running:
                        self.__m_reopen_lost()
        except Exception as exc:
            raise RuntimeError(f"Device refresh failed: {exc}") from exc
        finally:
            pass

    def __m_try_reopen(self) -> int:
        """Refresh the device list, find the lost mic by name and restart the engine on it."""
        try:
            if not self.__m_lost_name or self.__m_current_choice() != self.__m_lost_choice:
                self.__m_remember_lost_mic()  # another mic was saved while waiting (KD-047)
            if not self.__m_lost_name:
                return 1  # no name to look for; keep waiting with backoff
            self.__m_fn_run_refresh(lambda: self.__m_discovery.m_scan_devices(force_refresh=True))
            self.__m_reopen_lost()
            return 1
        except Exception:
            return 1
        finally:
            pass

    def __m_reopen_lost(self) -> bool:
        """Find the lost mic by name in the current device list and restart the engine on it."""
        try:
            found = self.__m_discovery.m_find_device_by_name(
                self.__m_lost_name, AudioDeviceDirection.INPUT
            ).m_get_data()
            if found is None or not self.__m_reopen_on(found):
                return False
            RuntimeLog.s_Info(
                InputReconnectConstants.MSG_RECONNECTED,
                RuntimeEventCategory.DEVICE,
                device=found.m_get_name(),
                index=found.m_get_index(),
            )
            self.__m_lost_name = ""
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_reopen_on(self, device: AudioDeviceInfo) -> bool:
        """Restart the engine on device's new index; back to INPUT_LOST when it fails."""
        try:
            cfg = self.__m_engine.m_get_config()
            std_rate = cfg.m_get_sample_rate()
            in_rate = cfg.m_get_input_sample_rate()
            if device.m_get_supported_rates():
                in_rate = (
                    std_rate
                    if device.m_supports_rate(std_rate)
                    else device.m_get_supported_rates()[0]
                )
            new_cfg = AudioEngineConfig(
                input_device_index=device.m_get_index(),
                sample_rate=std_rate,
                input_sample_rate=in_rate,
                buffer_size=cfg.m_get_buffer_size_preset(),
                monitor_target=cfg.m_get_monitor_target(),
                monitor_enabled=cfg.m_is_monitor_enabled(),
            )
            res = self.__m_engine.m_reconfigure(new_cfg)
            if res.m_is_ok() and self.__m_engine.m_is_running():
                return True
            self.__m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            RuntimeLog.s_Warning(
                InputReconnectConstants.MSG_REOPEN_FAILED,
                RuntimeEventCategory.DEVICE,
                device=device.m_get_name(),
                reason=res.m_get_message(),
            )
            return False
        except Exception:
            return False
        finally:
            pass
