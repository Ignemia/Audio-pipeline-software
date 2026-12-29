"""InputReconnectPass wired to a mock engine, mock device backend and in-memory settings."""

import threading
from collections.abc import Callable
from pathlib import Path

from src.audio import (
    AudioDeviceInfo,
    AudioEngineService,
    DeviceDiscoveryService,
    InputReconnectPass,
)
from src.config import InMemorySettingsRepository, PipelineStateStoreService
from src.dsp_core import ServiceResult
from tests.support.engine_stack import EngineStack
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class MicReconnectRig:
    """Engine on the mock "Shure MV7" (index 1) with helpers to unplug and replug it."""

    MIC_NAME: str = "Shure MV7"

    def __init__(self, tmp_path: Path) -> None:
        """Build the engine stack, discovery, settings store and the pass under test."""
        try:
            self.m_stack: EngineStack = EngineStack(tmp_path)
            self.m_engine: AudioEngineService = self.m_stack.m_engine
            self.m_backend: MockAudioBackendProvider = MockAudioBackendProvider()
            self.m_discovery: DeviceDiscoveryService = DeviceDiscoveryService(
                backend=self.m_backend
            )
            self.m_discovery.m_scan_devices()
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository()
            )
            self.m_refresh_calls: int = 0
            self.m_shut_down: bool = False
            self.m_pass: InputReconnectPass = InputReconnectPass(
                engine=self.m_engine,
                discovery=self.m_discovery,
                get_saved_mic_name=lambda: self.m_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_name(),
                get_saved_host_api=lambda: self.m_store.m_get_document_snapshot()
                .m_get_global_settings()
                .m_get_input_device_host_api(),
                run_refresh=self.__m_run_refresh,
                is_shut_down=lambda: self.m_shut_down,
                write_lock=threading.RLock(),
            )
            self.__m_mic_rows: list[dict[str, object]] = [
                d for d in self.m_backend.m_devices if d.get("name") == self.MIC_NAME
            ]
            self.__m_block_index: int = 0
        except Exception:
            raise
        finally:
            pass

    def __m_run_refresh(
        self, scan_devices: Callable[[], ServiceResult[list[AudioDeviceInfo]]]
    ) -> ServiceResult[list[AudioDeviceInfo]]:
        """Count refreshes and run the scan, like OutputRoutingService.m_run_refresh."""
        try:
            self.m_refresh_calls += 1
            return scan_devices()
        except Exception:
            raise
        finally:
            pass

    def m_feed_block(self) -> bool:
        """Inject one mic block and wait until the DSP worker has processed it."""
        try:
            before = self.m_engine.m_get_blocks_processed()
            self.m_stack.m_stream().m_inject_samples(self.m_stack.m_block(self.__m_block_index))
            self.__m_block_index += 1
            return self.m_stack.m_wait_until(
                lambda: self.m_engine.m_get_blocks_processed() > before
            )
        except Exception:
            raise
        finally:
            pass

    def m_unplug(self) -> bool:
        """Remove the mic from the device list (a forced rescan no longer finds it)."""
        try:
            self.m_backend.m_devices = [
                d for d in self.m_backend.m_devices if d.get("name") != self.MIC_NAME
            ]
            return True
        except Exception:
            raise
        finally:
            pass

    def m_replug_shifted(self) -> int:
        """Plug the mic back in one index later than before; return its new WASAPI index."""
        try:
            spacer: dict[str, object] = {
                "name": "USB Hub Audio",
                "hostapi": 0,
                "max_input_channels": 1,
                "max_output_channels": 0,
                "default_samplerate": 48000.0,
            }
            self.m_backend.m_devices = [spacer, *self.__m_mic_rows, *self.m_backend.m_devices]
            new_idx = 2  # spacer 0, MME mic 1, WASAPI mic 2
            return new_idx
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Stop the engine."""
        try:
            self.m_engine.m_stop()
            return True
        except Exception:
            raise
        finally:
            pass
