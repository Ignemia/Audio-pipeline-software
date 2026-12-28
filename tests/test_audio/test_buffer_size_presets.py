"""Unit tests for expanded power-of-two BufferSizePreset values (64..8192)."""

import time
from pathlib import Path

import numpy as np
import pytest

from src.api import BrowserAudioStreamService
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BufferSizePreset,
    DeviceDiscoveryService,
    DeviceJsonKeys,
    HardwareOutputStreamService,
    OutputSinkJsonKeys,
)
from src.config import GlobalSettingsModel, SettingsJsonKeys
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.persistent_api_harness import PersistentApiHarness
from tests.support.virtual_clock import VirtualClock


class TestBufferSizePresets:
    """Verifies 64..8192 presets across enum, settings, engine ring scaling, and hardware output."""

    ALL_PRESETS: tuple[int, ...] = (64, 128, 256, 512, 1024, 2048, 4096, 8192)
    INVALID_PRESETS: tuple[int, ...] = (0, 32, 96, 192, 384, 16384)

    def test_enum_and_global_settings_accept_all_eight_presets(self) -> None:
        """All 8 power-of-two buffer sizes resolve cleanly; unsupported sizes are rejected."""
        try:
            assert tuple(member.value for member in BufferSizePreset) == self.ALL_PRESETS
            for size in self.ALL_PRESETS:
                preset = BufferSizePreset.s_FromInt(size)
                assert preset is not None
                assert preset.value == size
                res = GlobalSettingsModel.s_FromDict({SettingsJsonKeys.BUFFER_SIZE: size})
                model = res.m_get_data()
                assert res.m_is_ok()
                assert model is not None
                assert model.m_get_buffer_size() == preset

            for bad in self.INVALID_PRESETS:
                assert BufferSizePreset.s_FromInt(bad) is None
                res = GlobalSettingsModel.s_FromDict({SettingsJsonKeys.BUFFER_SIZE: bad})
                assert res.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_deadline_follows_the_microphone_rate(self) -> None:
        """A 16 kHz microphone block of 512 samples lasts 32 ms, whatever the engine rate is."""
        try:
            config = AudioEngineConfig(
                sample_rate=48000,
                input_sample_rate=16000,
                buffer_size=BufferSizePreset.STABLE,
            )
            assert config.m_get_buffer_size_samples() == 512
            assert config.m_get_deadline_us() == pytest.approx(32000.0)
        except Exception:
            raise
        finally:
            pass

    def test_audio_engine_scales_input_ring_and_streams_8192_without_deadlock(
        self, tmp_path: Path
    ) -> None:
        """Engine scales in_ring capacity for 4096/8192 and processes 8192-sample blocks cleanly."""
        try:
            _ = tmp_path
            graph = AudioGraphService()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipeline = AudioPipelineService(graph_service=graph)
            telemetry = TelemetryCollectorService()
            browser_stream = BrowserAudioStreamService(chunk_frames=256)
            factory = MockAudioStreamFactory()
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=telemetry,
                browser_stream=browser_stream,
                stream_factory=factory,
                config=AudioEngineConfig(
                    input_device_index=1,
                    buffer_size=BufferSizePreset.EXTREME,
                    monitor_enabled=True,
                ),
            )
            assert engine.m_start().m_is_ok()
            metrics = engine.m_get_ring_metrics()
            assert metrics["input_ring"].m_get_capacity() == 32768
            assert factory.m_last_stream is not None

            chunk = np.full((1024, 1), 0.25, dtype=np.float32)
            for _ in range(16):
                factory.m_last_stream.m_inject_samples(chunk)

            deadline = time.monotonic() + 2.0
            while engine.m_get_blocks_processed() < 2 and time.monotonic() < deadline:
                time.sleep(0.005)

            assert engine.m_get_blocks_processed() >= 2
            end_metrics = engine.m_get_ring_metrics()
            assert end_metrics["input_ring"].m_get_overrun_count() == 0
            assert end_metrics["browser_monitor_ring"].m_get_overrun_count() == 0

            reconf = engine.m_reconfigure(
                AudioEngineConfig(
                    input_device_index=1,
                    buffer_size=BufferSizePreset.MAX_STABILITY,
                    monitor_enabled=True,
                )
            )
            assert reconf.m_is_ok()
            assert engine.m_get_ring_metrics()["input_ring"].m_get_capacity() == 16384
            assert engine.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_hardware_output_streams_8192_blocks_without_xruns(self) -> None:
        """HardwareOutputStreamService scales its ring for 8192-sample pushes with zero xruns."""
        try:
            clock = VirtualClock()
            rate = 48000
            dev = 480
            push = BufferSizePreset.EXTREME.value
            svc = HardwareOutputStreamService(MockAudioStreamFactory(), clock=clock.m_now)
            assert svc.m_open(3, "Dev", rate, push).m_is_ok()
            out = np.zeros((dev, 2), dtype=np.float32)
            blk = np.full(push, 0.1, dtype=np.float32)
            t_push, t_cb = 0.0, 0.0
            while t_cb < 6.0:
                if t_push <= t_cb:
                    clock.m_set(max(t_push, t_cb - dev / rate))
                    svc.m_push_block(blk)
                    t_push += push / rate
                    continue
                clock.m_set(t_cb)
                svc.m_audio_callback(out, dev, None, None)
                t_cb += dev / rate

            status = svc.m_get_status_dict()
            assert status[OutputSinkJsonKeys.OVERRUNS] == 0, status
            assert status[OutputSinkJsonKeys.UNDERRUNS] == 0, status
            assert status[OutputSinkJsonKeys.HARD_SKIPS] == 0, status
        except Exception:
            raise
        finally:
            pass

    def test_api_global_accepts_expanded_presets_and_persists_8192(self, tmp_path: Path) -> None:
        """PUT /api/global accepts all expanded buffer presets, rejects invalid, and persists."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = PersistentApiHarness(cfg_dir, rec_dir)
        try:
            for size in (512, 1024, 2048, 4096, 8192):
                code, resp = h1.m_request_json("PUT", "/api/global", {"buffer": size})
                assert code == 200, (size, resp)
                assert resp["data"]["engine_config"]["buffer_size"] == size

            bad_code, _ = h1.m_request_json("PUT", "/api/global", {"buffer": 384})
            assert bad_code == 400
        except Exception:
            raise
        finally:
            h1.m_shutdown()

        h2 = PersistentApiHarness(cfg_dir, rec_dir)
        try:
            code, state = h2.m_request_json("GET", "/api/state")
            assert code == 200
            assert state["data"]["engine_config"]["buffer_size"] == 8192
        except Exception:
            raise
        finally:
            h2.m_shutdown()

    def test_latency_to_buffer_preset_and_device_payload_fields(self) -> None:
        """BufferSizePreset.s_ForLatency maps native device periods; discovery exposes them."""
        try:
            assert BufferSizePreset.s_ForLatency(0.0, 48000) is None
            assert BufferSizePreset.s_ForLatency(-0.01, 48000) is None
            assert BufferSizePreset.s_ForLatency(0.0013, 48000) == BufferSizePreset.ULTRA_LOW
            assert BufferSizePreset.s_ForLatency(0.0025, 48000) == BufferSizePreset.LOW_LATENCY
            assert BufferSizePreset.s_ForLatency(0.010, 48000) == BufferSizePreset.STABLE
            assert BufferSizePreset.s_ForLatency(0.020, 48000) == BufferSizePreset.HIGH_STABILITY
            assert BufferSizePreset.s_ForLatency(0.040, 48000) == BufferSizePreset.HEAVY_LOAD
            assert BufferSizePreset.s_ForLatency(0.085, 48000) == BufferSizePreset.MAX_STABILITY
            assert BufferSizePreset.s_ForLatency(0.200, 48000) == BufferSizePreset.EXTREME

            backend = MockAudioBackendProvider()
            backend.m_devices[1][DeviceJsonKeys.DEFAULT_LOW_INPUT_LATENCY] = 0.003
            backend.m_devices[1][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.010
            backend.m_devices[2][DeviceJsonKeys.DEFAULT_LOW_INPUT_LATENCY] = 0.010
            backend.m_devices[2][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.020

            svc = DeviceDiscoveryService(backend=backend)
            assert svc.m_scan_devices().m_is_ok()
            mv7 = svc.m_find_device_by_index(1).m_get_data()
            legacy = svc.m_find_device_by_index(2).m_get_data()
            assert mv7 is not None and legacy is not None
            assert mv7.m_get_recommended_buffer_size(48000) == BufferSizePreset.STABLE
            assert legacy.m_get_recommended_buffer_size(48000) == BufferSizePreset.HIGH_STABILITY

            payload = svc.m_build_api_payload()
            inputs = payload[DeviceJsonKeys.INPUTS]
            assert isinstance(inputs, list)
            by_idx = {int(d[DeviceJsonKeys.INDEX]): d for d in inputs if isinstance(d, dict)}
            assert by_idx[1][DeviceJsonKeys.DEFAULT_INPUT_LATENCY_MS] == 10.0
            assert by_idx[1][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 512
            assert by_idx[2][DeviceJsonKeys.DEFAULT_INPUT_LATENCY_MS] == 20.0
            assert by_idx[2][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 1024
        except Exception:
            raise
        finally:
            pass

    def test_api_global_auto_matches_buffer_on_mic_change_and_allows_override(
        self, tmp_path: Path
    ) -> None:
        """Switching mic auto-selects its recommended buffer; explicit user buffer overrides."""
        backend = MockAudioBackendProvider()
        backend.m_devices[1][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.010
        backend.m_devices[2][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.020
        h = PersistentApiHarness(tmp_path / "cfg", tmp_path / "rec", backend=backend)
        try:
            # Verify /api/devices exposes latency and recommended buffer size
            dev_code, dev_resp = h.m_request_json("GET", "/api/devices")
            assert dev_code == 200
            inputs = dev_resp["data"][DeviceJsonKeys.INPUTS]
            by_idx = {int(d[DeviceJsonKeys.INDEX]): d for d in inputs}
            assert by_idx[1][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 512
            assert by_idx[2][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 1024

            # Switching to device 2 without explicit buffer auto-sets 1024
            code, resp = h.m_request_json("PUT", "/api/global", {"input_device_index": 2})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 1024

            # User overrides buffer manually afterward; override must stick
            code, resp = h.m_request_json("PUT", "/api/global", {"buffer": 256})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 256

            # Switching back to device 1 without explicit buffer auto-sets 512
            code, resp = h.m_request_json("PUT", "/api/global", {"input_device_index": 1})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 512

            # Switching to device 2 WITH explicit buffer honors the user's explicit value
            code, resp = h.m_request_json(
                "PUT", "/api/global", {"input_device_index": 2, "buffer": 2048}
            )
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 2048
        except Exception:
            raise
        finally:
            h.m_shutdown()
