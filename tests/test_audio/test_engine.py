"""Unit tests for AudioEngineService with mock IAudioStreamFactory (hardware-free)."""

import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineService,
    AudioEngineStatus,
    BrowserAudioStreamService,
    BufferSizePreset,
    DualTrackRecorderService,
    ReconfigureOutcome,
    RecordingManifestKeys,
    SoundDeviceStreamFactory,
)
from src.diagnostics import RingWatcher, RuntimeLog
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService
from tests.support.browser_pcm_reader import BrowserPcmReader
from tests.support.engine_command_test_constants import EngineCommandTestConstants
from tests.support.fake_sound_device_module import FakeSoundDeviceModule
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory


class TestAudioEngineService:
    """Verifies engine start, stop and reconfigure rollback, and the monitor while recording."""

    @staticmethod
    def s_CreateStack(
        tmp_path: Path,
    ) -> tuple[
        AudioEngineService,
        MockAudioStreamFactory,
        BrowserAudioStreamService,
        DualTrackRecorderService,
        TelemetryCollectorService,
    ]:
        """Build full AudioEngineService test stack backed by MockAudioStreamFactory."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipeline = AudioPipelineService(graph_service=graph)
            telemetry = TelemetryCollectorService()
            browser_stream = BrowserAudioStreamService(chunk_frames=256)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)
            factory = MockAudioStreamFactory()
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=telemetry,
                browser_stream=browser_stream,
                recorder=recorder,
                stream_factory=factory,
                config=AudioEngineConfig(m_input_device_index=1, m_monitor_enabled=True),
            )
            return (engine, factory, browser_stream, recorder, telemetry)
        except Exception:
            raise
        finally:
            pass

    def test_monitor_keeps_playing_while_a_take_is_recorded(
        self, tmp_path: Path
    ) -> None:
        """Start, monitor, record beside the monitor, stop."""
        try:
            engine, factory, browser_stream, recorder, telemetry = self.s_CreateStack(tmp_path)
            try:
                assert engine.m_start().m_is_ok()
                assert engine.m_get_status() == AudioEngineStatus.RUNNING
                assert factory.m_last_stream is not None

                block = np.full((128, 1), 0.25, dtype=np.float32)
                for _ in range(4):
                    factory.m_last_stream.m_inject_samples(block)

                deadline = time.monotonic() + EngineCommandTestConstants.WORKER_WAIT_S
                while time.monotonic() < deadline:
                    if browser_stream.m_drop_stale_and_check_chunk():
                        break
                    time.sleep(0.005)

                assert browser_stream.m_drop_stale_and_check_chunk()
                pcm = np.frombuffer(browser_stream.m_read_pcm_chunk(), dtype="<f4")
                np.testing.assert_allclose(pcm, 0.25, atol=1e-5)

                assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
                before_blocks = engine.m_get_blocks_processed()
                for _ in range(4):
                    factory.m_last_stream.m_inject_samples(np.full((128, 1), 0.5, dtype=np.float32))

                deadline = time.monotonic() + EngineCommandTestConstants.WORKER_WAIT_S
                while (
                    engine.m_get_blocks_processed() < before_blocks + 4
                    or browser_stream.m_get_ring_metrics().m_get_unread_samples() < 768
                ) and time.monotonic() < deadline:
                    time.sleep(0.005)

                # The monitor keeps playing while a take is recorded (256 samples were left).
                live_pcm = BrowserPcmReader.s_ReadQueued(browser_stream)
                assert live_pcm.size == 768
                np.testing.assert_allclose(live_pcm[256:], 0.5, atol=1e-5)

                manifest = recorder.m_stop_recording().m_get_data()
                assert manifest is not None
                assert manifest.m_to_dict()[RecordingManifestKeys.FRAME_COUNT] == 512

                snap = telemetry.m_get_snapshot_dict()
                assert snap["audition_label"] == "Master Output"

                assert engine.m_stop().m_is_ok()
                assert engine.m_get_status() == AudioEngineStatus.STOPPED
            finally:
                recorder.m_stop_recording()
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_reconfigure_rollback_on_device_open_failure(self, tmp_path: Path) -> None:
        """Verify failed reconfigure rolls back cleanly to prior working stream config."""
        try:
            engine, factory, _, _, _ = self.s_CreateStack(tmp_path)
            try:
                assert engine.m_start().m_is_ok()
                preset = engine.m_get_config().m_buffer_size
                assert preset == BufferSizePreset.LOW_LATENCY

                ok_cfg = AudioEngineConfig(
                    m_input_device_index=1, m_buffer_size=BufferSizePreset.ULTRA_LOW
                )
                assert engine.m_reconfigure(ok_cfg).m_get_data() == ReconfigureOutcome.APPLIED
                assert engine.m_is_running() is True
                preset = engine.m_get_config().m_buffer_size
                assert preset == BufferSizePreset.ULTRA_LOW

                factory.m_fail_device_indices.add(99)
                bad_cfg = AudioEngineConfig(
                    m_input_device_index=99, m_buffer_size=BufferSizePreset.BALANCED
                )
                unusable = AudioEngineConfig(m_input_device_index=1, m_sample_rate=1)
                assert engine.m_reconfigure(unusable).m_get_data() == ReconfigureOutcome.REFUSED
                res = engine.m_reconfigure(bad_cfg)
                assert res.m_is_err()
                assert res.m_get_data() == ReconfigureOutcome.ROLLED_BACK
                assert engine.m_is_running() is True
                assert engine.m_get_config().m_input_device_index == 1
                preset = engine.m_get_config().m_buffer_size
                assert preset == BufferSizePreset.ULTRA_LOW

                assert engine.m_stop().m_is_ok()
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_sound_the_microphone_driver_lost_is_counted_and_logged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """QUALITY-AUDIO-21: PortAudio's "input overflow" is seen though our own ring is fine."""
        try:
            engine, factory, _, _, _ = self.s_CreateStack(tmp_path)
            lines: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Warning", lambda message, *_args, **_fields: lines.append(message)
            )
            watcher = RingWatcher(engine)
            watcher.m_poll()
            try:
                assert engine.m_start().m_is_ok()
                stream = factory.m_last_stream
                assert stream is not None
                block = np.zeros((128, 1), dtype=np.float32)
                for is_lost in (True, False, True):
                    stream.m_inject_samples(block, SimpleNamespace(input_overflow=is_lost))
                metrics = engine.m_get_ring_metrics()
                assert metrics[AudioEngineConstants.KEY_MICROPHONE].m_get_overrun_count() == 2
                assert metrics[AudioEngineConstants.KEY_INPUT_RING].m_get_overrun_count() == 0
                watcher.m_poll()
                assert lines == ["ring microphone overrun +2"]
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_a_change_resets_the_audio_path_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """SIMPLE-AUDIO-03: once per start, and once for a change made while stopped."""
        try:
            engine, factory, _, _, telemetry = self.s_CreateStack(tmp_path)
            blocks: list[int] = []
            monkeypatch.setattr(
                telemetry,
                "m_update_stream_timing",
                lambda **timing: blocks.append(timing["buffer_size"]),
            )
            try:
                staged = AudioEngineConfig(1, m_buffer_size=BufferSizePreset.STABLE)
                assert engine.m_reconfigure(staged).m_get_data() == ReconfigureOutcome.STAGED
                assert blocks == [512]
                assert engine.m_start().m_is_ok()
                blocks.clear()

                assert engine.m_reconfigure(AudioEngineConfig(m_input_device_index=1)).m_is_ok()
                assert blocks == [128]
                blocks.clear()

                factory.m_fail_device_indices.add(99)
                assert engine.m_reconfigure(AudioEngineConfig(m_input_device_index=99)).m_is_err()
                assert blocks == [128, 128]  # the refused start and the way back
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_start_fails_on_negotiated_sample_rate_mismatch(self, tmp_path: Path) -> None:
        """Engine refuses to start when PortAudio negotiates a mismatched sample rate."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
            graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipeline = AudioPipelineService(graph_service=graph)
            telemetry = TelemetryCollectorService()
            browser_stream = BrowserAudioStreamService(chunk_frames=256)
            recorder = DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None)

            library = FakeSoundDeviceModule(negotiated_rate=96000)
            factory = SoundDeviceStreamFactory(sounddevice_module=library.m_package)
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=telemetry,
                browser_stream=browser_stream,
                recorder=recorder,
                stream_factory=factory,
                config=AudioEngineConfig(m_input_device_index=1, m_monitor_enabled=True),
            )
            try:
                result = engine.m_start()
                assert result.m_is_err()
                assert "sample-rate mismatch" in result.m_get_message().lower()
                assert "requested 48000" in result.m_get_message()
                assert "negotiated 96000" in result.m_get_message()
                assert engine.m_get_status() == AudioEngineStatus.ERROR
                assert [stream.m_closed for stream in library.m_streams] == [True]
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_observed_callback_block_size_differs_from_preset_without_failing(
        self, tmp_path: Path
    ) -> None:
        """Oversized callback frames are processed without stopping the engine."""
        try:
            engine, factory, _, _, _ = self.s_CreateStack(tmp_path)
            try:
                assert engine.m_start().m_is_ok()

                assert factory.m_last_stream is not None
                oversized = np.zeros((1024, 1), dtype=np.float32)
                assert factory.m_last_stream.m_inject_samples(oversized) is True
                deadline = time.monotonic() + 20.0
                while engine.m_get_blocks_processed() == 0 and time.monotonic() < deadline:
                    time.sleep(0.01)
                assert engine.m_get_blocks_processed() > 0
                assert engine.m_is_running() is True

                assert engine.m_stop().m_is_ok()
            finally:
                engine.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_config_copy_keeps_every_value_that_is_not_changed(self) -> None:
        """replace changes the named values only and refuses a name that does not exist."""
        try:
            config = AudioEngineConfig(
                m_input_device_index=3,
                m_sample_rate=48000,
                m_input_sample_rate=44100,
                m_buffer_size=BufferSizePreset.STABLE,
                m_monitor_enabled=True,
            )
            moved = replace(config, m_input_device_index=None)

            assert moved.m_input_device_index is None
            assert moved.m_input_sample_rate == 44100
            assert moved.m_buffer_size == BufferSizePreset.STABLE
            assert moved.m_monitor_enabled is True
            mistyped: dict[str, Any] = {"m_buffer_sise": BufferSizePreset.STABLE}
            with pytest.raises(TypeError):
                replace(config, **mistyped)
        except Exception:
            raise
        finally:
            pass
