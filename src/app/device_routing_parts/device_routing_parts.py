"""The output routing and the threads that bring lost devices back."""

import threading

from src.app.solved_warning_cleaner import SolvedWarningCleaner
from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    InputReconnectConstants,
    InputReconnectPass,
    ReconnectSupervisor,
)
from src.config import OutputRoutingService, PipelineStateStoreService


class DeviceRoutingParts:
    """Shares one write gate between everything that opens or closes a sound device.

    Engine starts and changes, routing writes, settings replace/reset/import, device refresh and
    reconnect take it, so they never interleave across HTTP request threads. ARCHITECTURE.md,
    "Who changes what", lists every writer and the order of the locks.
    """

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        state_store: PipelineStateStoreService,
        write_lock: "threading.RLock | None" = None,
    ) -> None:
        """Nothing is opened and no thread runs yet; a test may bring its own write gate."""
        try:
            self.m_write_lock: threading.RLock = write_lock or threading.RLock()
            self.m_output_routing: OutputRoutingService = OutputRoutingService(
                engine=engine,
                discovery=discovery,
                state_store=state_store,
                write_lock=self.m_write_lock,
            )
            self.m_output_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.m_output_routing.m_retry_failed
            )
            self.m_input_pass: InputReconnectPass = InputReconnectPass(
                engine=engine,
                discovery=discovery,
                get_saved_mic_name=lambda: state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_name(),
                get_saved_host_api=lambda: state_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_host_api(),
                run_refresh=self.m_output_routing.m_run_refresh,
                is_shut_down=self.m_output_routing.m_is_shut_down,
                write_lock=self.m_write_lock,
            )
            self.__m_warnings: SolvedWarningCleaner = SolvedWarningCleaner(
                engine, discovery, state_store, state_store.m_drop_warnings, self.m_write_lock
            )
            self.m_input_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.__m_run_input_pass, thread_name=InputReconnectConstants.THREAD_NAME
            )
        except Exception as exc:
            raise RuntimeError(f"No device routing: {exc}") from exc
        finally:
            pass

    def __m_run_input_pass(self) -> int:
        """Look after the microphone, then take back the warnings that this or a user solved."""
        try:
            attempted = self.m_input_pass.m_run()
            self.__m_warnings.m_run()
            return attempted
        except Exception:
            raise
        finally:
            pass
