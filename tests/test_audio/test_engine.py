"""Unit tests for AudioEngineService with mock IAudioStreamFactory (hardware-free)."""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from src.api import BrowserAudioStreamService
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    AudioEngineStatus,
    BufferSizePreset,
    DualTrackRecorderService,
    IAudioStreamFactory,
    IManagedAudioStream,
    WindowsComApartmentScope,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import TelemetryCollectorService


class MockManagedStream(IManagedAudioStream):
    """In-memory audio stream stub exposing push_block() to simulate hardware mic callbacks."""

    def __init__(self, callback: Callable[[np.ndarray, int, object, object], bool]) -> None:
        self._callback = callback
        self._active: bool = False
        self.closed: bool = False

    def m_start(self) -> bool:
        self._active = True
        return True

    def m_stop(self) -> bool:
        self._active = False
        return True

    def m_close(self) -> bool:
        self._active = False
        self.closed = True
        return True

    def m_is_active(self) -> bool:
        return self._active

    def inject_samples(self, samples: np.ndarray) -> bool:
        return self._callback(samples, int(samples.shape[0]), None, None)


class MockAudioStreamFactory(IAudioStreamFactory):
    """Stream factory allowing controlled device failure injection for rollback tests."""

    def __init__(self) -> None:
        self.fail_device_indices: set[int] = set()
        self.last_stream: MockManagedStream | None = None
        self.open_count: int = 0

    def m_open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        _ = (sample_rate, block_size)
        self.open_count += 1
        if device_index is not None and device_index in self.fail_device_indices:
            return ServiceResult.s_Err(
                f"Simulated mic open error for index {device_index}", StatusCode.ERROR
            )
        stream = MockManagedStream(callback)
        self.last_stream = stream
        return ServiceResult.s_Ok(stream, "Mock stream opened")


class TestAudioEngineService:
    """Verifies engine start/stop/reconfigure rollback and exclusive monitor vs. A/B recording
    routing.
    """

    @staticmethod
    def _create_stack(
        tmp_path: Path,
    ) -> tuple[
        AudioEngineService,
        MockAudioStreamFactory,
        BrowserAudioStreamService,
        DualTrackRecorderService,
        TelemetryCollectorService,
    ]:
        graph = AudioGraphService()
        graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.m_replace_edges([GraphEdge("input", "output")])
        pipeline = AudioPipelineService(graph_service=graph)
        telemetry = TelemetryCollectorService()
        browser_stream = BrowserAudioStreamService(chunk_frames=256)
        recorder = DualTrackRecorderService(storage_dir=tmp_path)
        factory = MockAudioStreamFactory()
        engine = AudioEngineService(
            pipeline=pipeline,
            telemetry=telemetry,
            browser_stream=browser_stream,
            recorder=recorder,
            stream_factory=factory,
            config=AudioEngineConfig(input_device_index=1, monitor_enabled=True),
        )
        return (engine, factory, browser_stream, recorder, telemetry)

    def test_start_stream_browser_monitor_and_exclusive_recording_diversion(
        self, tmp_path: Path
    ) -> None:
        engine, factory, browser_stream, recorder, telemetry = self._create_stack(tmp_path)

        assert engine.m_start().m_is_ok()
        assert engine.m_get_status() == AudioEngineStatus.RUNNING
        assert factory.last_stream is not None

        # 1. Monitoring enabled, not recording -> audio flows to BrowserAudioStreamService
        block = np.full((128, 1), 0.25, dtype=np.float32)
        for _ in range(4):
            factory.last_stream.inject_samples(block)

        deadline = time.monotonic() + 2.0
        while not browser_stream.m_has_chunk_ready(256) and time.monotonic() < deadline:
            time.sleep(0.005)

        assert browser_stream.m_has_chunk_ready(256)
        pcm = np.frombuffer(browser_stream.m_read_pcm_chunk(256), dtype="<f4")
        np.testing.assert_allclose(pcm, 0.25, atol=1e-5)

        # 2. Activate A/B recording -> live browser stream muted & audio diverted exclusively to
        # recorder
        browser_stream.m_set_recording_mute(True)
        assert recorder.m_start_recording(AuditionSelection()).m_is_ok()
        before_blocks = engine.m_get_blocks_processed()
        for _ in range(4):
            factory.last_stream.inject_samples(np.full((128, 1), 0.5, dtype=np.float32))

        deadline = time.monotonic() + 2.0
        while (
            engine.m_get_blocks_processed() < before_blocks + 4 and time.monotonic() < deadline
        ):
            time.sleep(0.005)

        # Browser stream returns silence while muted for recording
        muted_pcm = np.frombuffer(browser_stream.m_read_pcm_chunk(256), dtype="<f4")
        np.testing.assert_array_equal(muted_pcm, np.zeros(256, dtype="<f4"))

        manifest = recorder.m_stop_recording().m_get_data()
        assert manifest is not None
        assert manifest.m_get_frame_count() == 512

        # Telemetry collected non-empty snapshot
        snap = telemetry.m_get_snapshot_dict()
        assert snap["audition_label"] == "Master Output"

        assert engine.m_stop().m_is_ok()
        assert engine.m_get_status() == AudioEngineStatus.STOPPED

    def test_reconfigure_rollback_on_device_open_failure(self, tmp_path: Path) -> None:
        engine, factory, _, _, _ = self._create_stack(tmp_path)
        assert engine.m_start().m_is_ok()
        assert engine.m_get_config().m_get_buffer_size_preset() == BufferSizePreset.BALANCED

        # Valid live reconfigure to 64 samples
        ok_cfg = AudioEngineConfig(input_device_index=1, buffer_size=BufferSizePreset.ULTRA_LOW)
        assert engine.m_reconfigure(ok_cfg).m_is_ok()
        assert engine.m_is_running() is True
        assert engine.m_get_config().m_get_buffer_size_preset() == BufferSizePreset.ULTRA_LOW

        # Broken device index 99 -> fails and rolls back cleanly to working config (index 1, 64
        # samples)
        factory.fail_device_indices.add(99)
        bad_cfg = AudioEngineConfig(input_device_index=99, buffer_size=BufferSizePreset.STABLE)
        res = engine.m_reconfigure(bad_cfg)
        assert res.m_is_err()
        assert engine.m_is_running() is True
        assert engine.m_get_config().m_get_input_device_index() == 1
        assert engine.m_get_config().m_get_buffer_size_preset() == BufferSizePreset.ULTRA_LOW

        assert engine.m_stop().m_is_ok()

    def test_start_fails_on_negotiated_sample_rate_mismatch(self, tmp_path: Path) -> None:
        """Engine refuses to start when PortAudio negotiates a different sample rate than
        requested (e.g. hardware locked at 96 kHz while engine expects 48 kHz).
        """
        graph = AudioGraphService()
        graph.m_register_node(PassthroughAudioNode("input", "Mic Input"))
        graph.m_register_node(PassthroughAudioNode("output", "Virtual Output"))
        graph.m_replace_edges([GraphEdge("input", "output")])
        pipeline = AudioPipelineService(graph_service=graph)
        telemetry = TelemetryCollectorService()
        browser_stream = BrowserAudioStreamService(chunk_frames=256)
        recorder = DualTrackRecorderService(storage_dir=tmp_path)

        class _FakeInputStream:
            def __init__(self, **kwargs: object) -> None:
                self.samplerate = 96000  # Wrong: requested 48000
                self.blocksize = kwargs.get("blocksize", 128)
                self._callback = kwargs.get("callback")

            def start(self) -> None:
                pass

            def stop(self) -> None:
                pass

            def close(self) -> None:
                pass

        class _FakeSoundDeviceModule:
            InputStream = _FakeInputStream

        from src.audio import SoundDeviceStreamFactory

        factory = SoundDeviceStreamFactory(sounddevice_module=_FakeSoundDeviceModule())
        engine = AudioEngineService(
            pipeline=pipeline,
            telemetry=telemetry,
            browser_stream=browser_stream,
            recorder=recorder,
            stream_factory=factory,
            config=AudioEngineConfig(input_device_index=1, monitor_enabled=True),
        )
        result = engine.m_start()
        assert result.m_is_err()
        assert "sample-rate mismatch" in result.m_get_message().lower()
        assert "requested 48000" in result.m_get_message()
        assert "negotiated 96000" in result.m_get_message()
        assert engine.m_get_status() == AudioEngineStatus.ERROR

    def test_observed_callback_block_size_differs_from_preset_without_failing(
        self, tmp_path: Path
    ) -> None:
        """Hardware delivering larger blocks than the configured preset is diagnostics, not an
        error: the engine records the delivered frame count and keeps running because the SPSC
        ring decouples callback size from the fixed-size DSP worker blocks.
        """
        engine, factory, _, _, _ = self._create_stack(tmp_path)
        assert engine.m_get_negotiated_input_block_size() == 0
        assert engine.m_start().m_is_ok()

        assert factory.last_stream is not None
        oversized = np.zeros((1024, 1), dtype=np.float32)
        assert factory.last_stream.inject_samples(oversized) is True
        assert engine.m_get_negotiated_input_block_size() == 1024
        assert engine.m_is_running() is True

        assert engine.m_stop().m_is_ok()
        assert engine.m_get_negotiated_input_block_size() == 0

    def test_com_apartment_scope_and_browser_stream_session_invalidation(self) -> None:
        with WindowsComApartmentScope() as scope:
            assert isinstance(scope, WindowsComApartmentScope)
            assert scope.m_enter_apartment() is True
        assert scope.m_leave_apartment() is True

        stream = BrowserAudioStreamService(chunk_frames=128)
        s1 = stream.m_begin_session()
        assert stream.m_is_session_current(s1) is True
        s2 = stream.m_begin_session()
        assert stream.m_is_session_current(s1) is False
        assert stream.m_is_session_current(s2) is True

        stream.m_reset()
        assert stream.m_is_session_current(s2) is False
