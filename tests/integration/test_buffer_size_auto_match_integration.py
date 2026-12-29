"""Integration tests for mic-matched buffer sizing and full-chain 512/8192 streaming."""

import time
import wave
from pathlib import Path

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    BufferSizePreset,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    DualTrackRecorderService,
    LoopbackReferenceService,
    RecorderConstants,
    RecordingManifestKeys,
    TrackKind,
)
from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsRuntimeHydrator,
)
from src.dsp_graph import AudioPipelineService, AuditionSelection
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory

pytestmark = pytest.mark.integration


class TestBufferSizeAutoMatchIntegration:
    """Verifies fresh-install hydration auto-matching and full-graph 512/8192 streaming."""

    @staticmethod
    def s_ReadWavFloat(path: Path) -> np.ndarray:
        """Read a 16-bit mono WAV file into float32 samples in [-1.0, 1.0]."""
        try:
            with wave.open(str(path), "rb") as wf:
                raw = wf.readframes(wf.getnframes())
            return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_BuildFreshStack(
        cfg_dir: Path,
        rec_dir: Path,
        backend: MockAudioBackendProvider,
    ) -> tuple[
        PipelineStateStoreService,
        SettingsRuntimeHydrator,
        AudioEngineService,
        MockAudioStreamFactory,
        DualTrackRecorderService,
    ]:
        """Compose discovery, default graph, engine, store, and hydrator."""
        try:
            discovery = DeviceDiscoveryService(backend=backend)
            discovery.m_scan_devices()
            graph = DefaultPipelineCatalog.s_BuildGraph()
            pipeline = AudioPipelineService(graph_service=graph)
            telemetry = TelemetryCollectorService()
            browser = BrowserAudioStreamService(chunk_frames=256)
            recorder = DualTrackRecorderService(storage_dir=rec_dir, environment_mode=None)
            loopback = LoopbackReferenceService(factory=MockLoopbackFactory())
            factory = MockAudioStreamFactory()
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=telemetry,
                browser_stream=browser,
                recorder=recorder,
                stream_factory=factory,
                loopback_service=loopback,
            )
            repo = LocalJsonSettingsRepository(config_dir=cfg_dir)
            store = PipelineStateStoreService(repository=repo, debounce_sec=0.05)
            hydrator = SettingsRuntimeHydrator(
                discovery=discovery,
                graph=graph,
                pipeline=pipeline,
                engine=engine,
            )
            return (store, hydrator, engine, factory, recorder)
        except Exception:
            raise
        finally:
            pass

    def test_fresh_install_hydrates_mic_recommended_buffer_and_restart_preserves_override(
        self, tmp_path: Path
    ) -> None:
        """Fresh startup auto-matches 10 ms mic to 512; saved manual override survives restart."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        backend = MockAudioBackendProvider()
        backend.m_devices[1][DeviceJsonKeys.DEFAULT_LOW_INPUT_LATENCY] = 0.003
        backend.m_devices[1][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.010

        store1, hydrator1, engine1, _, _ = self.s_BuildFreshStack(cfg_dir, rec_dir, backend)
        try:
            assert store1.m_initialize().m_is_ok()
            hyd1 = hydrator1.m_hydrate_runtime(store1.m_get_document_snapshot())
            assert hyd1.m_is_ok()
            assert engine1.m_get_config().m_input_device_index == 1
            assert engine1.m_get_config().m_buffer_size == BufferSizePreset.STABLE

            # User explicitly overrides buffer size to 256 and saves it with the resolved mic
            upd = store1.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document,
                    {
                        SettingsJsonKeys.INPUT_DEVICE_INDEX: 1,
                        SettingsJsonKeys.INPUT_DEVICE_NAME: "Shure MV7 USB Microphone",
                        SettingsJsonKeys.BUFFER_SIZE: BufferSizePreset.BALANCED.value,
                    },
                )
            )
            assert upd.m_is_ok()
            assert store1.m_flush_now().m_is_ok()
        except Exception:
            raise
        finally:
            store1.m_shutdown()
            engine1.m_stop()

        # Second startup loads persisted settings and must preserve the user's 256 override
        store2, hydrator2, engine2, _, _ = self.s_BuildFreshStack(cfg_dir, rec_dir, backend)
        try:
            assert store2.m_initialize().m_is_ok()
            hyd2 = hydrator2.m_hydrate_runtime(store2.m_get_document_snapshot())
            assert hyd2.m_is_ok()
            assert engine2.m_get_config().m_input_device_index == 1
            assert engine2.m_get_config().m_buffer_size == BufferSizePreset.BALANCED
        except Exception:
            raise
        finally:
            store2.m_shutdown()
            engine2.m_stop()

    def test_full_default_pipeline_streams_and_records_at_512_and_8192_without_overruns(
        self, tmp_path: Path
    ) -> None:
        """The full default graph streams and records cleanly at 512 and 8192 samples."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        backend = MockAudioBackendProvider()
        _, _, engine, factory, recorder = self.s_BuildFreshStack(cfg_dir, rec_dir, backend)
        try:
            t = np.arange(512, dtype=np.float32) / 48000.0
            tone_512 = (0.2 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32).reshape(-1, 1)

            for preset, expected_cap, inject_chunks, min_blocks in (
                (BufferSizePreset.STABLE, 4096, 8, 4),
                (BufferSizePreset.EXTREME, 32768, 32, 2),
            ):
                reconf = engine.m_reconfigure(
                    AudioEngineConfig(
                        m_input_device_index=1,
                        m_buffer_size=preset,
                        m_monitor_enabled=True,
                    )
                )
                assert reconf.m_is_ok()
                if not engine.m_is_running():
                    assert engine.m_start().m_is_ok()

                assert engine.m_get_ring_metrics()["input_ring"].m_get_capacity() == expected_cap
                assert factory.m_last_stream is not None
                assert recorder.m_start_recording(AuditionSelection()).m_is_ok()

                # Three rounds: a take starts to hold sound once the filters let the first out.
                for _ in range(3):
                    wanted_blocks = (
                        engine.m_get_blocks_processed() + inject_chunks * 512 // preset.value
                    )
                    for _ in range(inject_chunks):
                        factory.m_last_stream.m_inject_samples(tone_512)
                        time.sleep(0.002)

                    deadline = time.monotonic() + 5.0
                    while (
                        engine.m_get_blocks_processed() < wanted_blocks
                        and time.monotonic() < deadline
                    ):
                        time.sleep(0.01)
                    assert engine.m_get_blocks_processed() >= wanted_blocks

                manifest = recorder.m_stop_recording().m_get_data()
                assert manifest is not None
                frame_count = int(str(manifest.m_to_dict()[RecordingManifestKeys.FRAME_COUNT]))
                assert frame_count >= min_blocks * preset.value

                rec_id = manifest.m_recording_id
                suffixes = RecorderConstants.TRACK_SUFFIXES
                raw_wav = self.s_ReadWavFloat(rec_dir / f"{rec_id}{suffixes[TrackKind.RAW_INPUT]}")
                proc_wav = self.s_ReadWavFloat(
                    rec_dir / f"{rec_id}{suffixes[TrackKind.PROCESSED_MONITOR]}"
                )
                assert raw_wav.shape[0] == frame_count
                assert proc_wav.shape[0] == frame_count
                assert np.isfinite(raw_wav).all() and np.isfinite(proc_wav).all()
                assert float(np.max(np.abs(proc_wav))) <= 1.0

                metrics = engine.m_get_ring_metrics()
                assert metrics["input_ring"].m_get_overrun_count() == 0
                assert engine.m_get_dsp_error_count() == 0
                assert engine.m_get_dsp_health()["degraded"] is False
        except Exception:
            raise
        finally:
            engine.m_stop()
