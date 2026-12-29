"""The output routing and the threads that bring lost devices back."""

import threading

from src.app.sound_parts import SoundParts
from src.audio import InputReconnectConstants, InputReconnectPass, ReconnectSupervisor
from src.config import OutputRoutingService, PipelineStateStoreService


class DeviceRoutingParts:
    """Shares one write gate between everything that opens or closes a sound device.

    Engine starts and changes, routing writes, settings replace/reset/import, device refresh and
    reconnect take it, so they never interleave across HTTP request threads. ARCHITECTURE.md,
    "Who changes what", lists every writer and the order of the locks.
    """

    def __init__(self, sound: SoundParts, state_store: PipelineStateStoreService) -> None:
        """Nothing is opened and no thread runs yet."""
        try:
            self.m_write_lock: threading.RLock = threading.RLock()
            self.m_output_routing: OutputRoutingService = OutputRoutingService(
                engine=sound.m_engine,
                discovery=sound.m_discovery,
                state_store=state_store,
                write_lock=self.m_write_lock,
            )
            self.m_output_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.m_output_routing.m_retry_failed
            )
            self.m_input_pass: InputReconnectPass = InputReconnectPass(
                engine=sound.m_engine,
                discovery=sound.m_discovery,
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
            self.m_input_reconnect: ReconnectSupervisor = ReconnectSupervisor(
                self.m_input_pass.m_run, thread_name=InputReconnectConstants.THREAD_NAME
            )
        except Exception as exc:
            raise RuntimeError(f"No device routing: {exc}") from exc
        finally:
            pass
