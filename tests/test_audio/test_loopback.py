"""Unit and mock-stream tests for pure-ctypes WASAPI loopback & single-pop reference transport."""

import time
import numpy as np

from src.audio.loopback import (
    ILoopbackStream,
    ILoopbackStreamFactory,
    LoopbackDeviceInfo,
    LoopbackReferenceService,
    WasapiLoopbackStream,
)
from src.dsp_core import (
    AudioNode,
    IReferenceAwareNode,
    NodeImplementationStatus,
    ServiceResult,
)
from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_graph import AuditionSelection, AudioPipelineService


class MockLoopbackStream(ILoopbackStream):
    """Deterministic speaker packet source for loopback thread & drift tests."""

    def __init__(self, sample_rate: int = 48000) -> None:
        self._sample_rate: int = sample_rate
        self._packets: list[tuple[np.ndarray, bool]] = []
        self._started: bool = False

    def push_packet(self, samples: np.ndarray, is_silent: bool = False) -> bool:
        self._packets.append((samples.astype(np.float32), is_silent))
        return True

    def start(self) -> bool:
        self._started = True
        return True

    def stop(self) -> bool:
        self._started = False
        return True

    def close(self) -> bool:
        self._started = False
        return True

    def get_native_sample_rate(self) -> int:
        return self._sample_rate

    def read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        if not self._packets:
            return (np.zeros(0, dtype=np.float32), True)
        pkt, silent = self._packets.pop(0)
        return (pkt[:max_frames], silent)


class MockLoopbackFactory(ILoopbackStreamFactory):
    """Factory yielding a mock render device list and MockLoopbackStream."""

    def __init__(self, sample_rate: int = 48000) -> None:
        self.stream: MockLoopbackStream = MockLoopbackStream(sample_rate=sample_rate)

    def list_render_devices(self) -> list[LoopbackDeviceInfo]:
        return [
            LoopbackDeviceInfo(
                endpoint_id="{mock-spk-1}",
                name="Mock Desktop Speakers",
                sample_rate=48000,
                channels=2,
                is_default=True,
            ),
            LoopbackDeviceInfo(
                endpoint_id="{mock-hp-2}",
                name="Mock USB Headphones",
                sample_rate=48000,
                channels=2,
                is_default=False,
            ),
        ]

    def open_loopback(self, _endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        return ServiceResult.ok(self.stream, "Mock loopback opened")


class ReferenceEchoProbeNode(AudioNode, IReferenceAwareNode):
    """Test helper capturing received reference buffers on Master and Shadow clones."""

    def __init__(self, node_id: str = "aec") -> None:
        super().__init__(
            node_id=node_id,
            name="Echo Probe",
            implementation_status=NodeImplementationStatus.IMPLEMENTED,
        )
        self.seen_refs: list[np.ndarray] = []
        self.seen_sig: list[bool] = []
        self._ref: np.ndarray = np.zeros(0, dtype=np.float32)
        self._has_sig: bool = False

    def set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        self._ref = ref_buffer.copy()
        self._has_sig = has_signal
        self.seen_refs.append(self._ref)
        self.seen_sig.append(has_signal)
        return True

    def has_reference_signal(self) -> bool:
        return self._has_sig

    def create_audition_clone(self) -> AudioNode:
        clone = ReferenceEchoProbeNode(node_id=self._node_id)
        clone.sync_from(self)
        return clone

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        if self._ref.shape[0] == audio_buffer.shape[0]:
            return (audio_buffer - self._ref).astype(np.float32)
        return audio_buffer


class TestLoopbackReferenceService:
    """Verifies non-blocking reads, PCM decoding, drift regulation, and shadow injection."""

    def test_pcm_decoding_formats_and_multichannel_mixdown(self) -> None:
        # 2 frames stereo float32 -> mono mean
        f32_raw = np.array([[0.5, -0.1], [0.2, 0.4]], dtype="<f4").tobytes()
        np.testing.assert_allclose(
            WasapiLoopbackStream.decode_pcm_bytes(f32_raw, 2, 2, 32, True),
            np.array([0.2, 0.3], dtype=np.float32),
            atol=1e-6,
        )

        # 2 frames stereo int16
        i16_raw = np.array([[16384, 16384], [-16384, -16384]], dtype="<i2").tobytes()
        np.testing.assert_allclose(
            WasapiLoopbackStream.decode_pcm_bytes(i16_raw, 2, 2, 16, False),
            np.array([0.5, -0.5], dtype=np.float32),
            atol=1e-4,
        )

        # 1 frame mono 24-bit (+0.5 ~= 4194304 = 0x400000 little endian: 00 00 40)
        i24_raw = bytes([0x00, 0x00, 0x40])
        np.testing.assert_allclose(
            WasapiLoopbackStream.decode_pcm_bytes(i24_raw, 1, 1, 24, False),
            np.array([0.5], dtype=np.float32),
            atol=1e-5,
        )

    def test_nonblocking_silent_fallback_and_drift_regulation(self) -> None:
        factory = MockLoopbackFactory(sample_rate=48000)
        svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
        dst = np.ones(128, dtype=np.float32)

        # Disabled -> immediate False & zero-filled without blocking
        assert svc.read_aligned_block(dst, 128) is False
        np.testing.assert_allclose(dst, 0.0)

        assert svc.set_target_device("default", enabled=True).is_ok()
        # Push 10 excess blocks -> consumer read_aligned_block() trims backlog cleanly (SPSC-safe)
        for idx in range(10):
            factory.stream.push_packet(np.full(128, 0.1 * (idx + 1), dtype=np.float32), is_silent=False)

        deadline = time.monotonic() + 1.5
        while svc._ring.available_read() < 10 * 128 and time.monotonic() < deadline:
            time.sleep(0.01)

        has_sig = svc.read_aligned_block(dst, 128)
        assert has_sig is True
        assert svc._ring.available_read() <= 6 * 128
        assert float(np.mean(dst)) > 0.5
        assert svc.get_loopback_level_dbfs() > -30.0
        svc.stop()

    def test_single_pop_reference_shared_between_master_and_shadow_clones(self) -> None:
        graph = AudioGraphService()
        in_node = MicInputNode()
        in_node.set_parameter("dcBlock", False)
        aec_node = ReferenceEchoProbeNode("aec")
        out_node = VirtualOutputNode()
        graph.register_node(in_node)
        graph.register_node(aec_node)
        graph.register_node(out_node)
        graph.replace_edges(
            [
                GraphEdge("input", "aec"),
                GraphEdge("aec", "output"),
            ]
        )

        pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
        pipe.set_audition_selection(AuditionSelection.from_node_ids(["aec"]))

        ref_block = np.full(128, 0.25, dtype=np.float32)
        mic_block = np.full(128, 0.25, dtype=np.float32)  # pure speaker echo matching ref!

        # Warm past 5 ms crossfade
        for _ in range(5):
            blk = pipe.process_block(mic_block, far_end_reference=ref_block, ref_has_signal=True)

        # Master cancelled echo (0.25 - 0.25 = 0.0) AND shadow clone in solo cancelled identically!
        np.testing.assert_allclose(blk.get_master_buffer(), 0.0, atol=1e-5)
        np.testing.assert_allclose(blk.get_monitor_buffer(), 0.0, atol=1e-5)
        assert len(aec_node.seen_refs) == 5
        assert all(aec_node.seen_sig)

    def test_eight_channel_virtual_surround_downmix_preserves_stereo_level(self) -> None:
        frames = 64
        buf = np.zeros((frames, 8), dtype="<f4")
        t = np.arange(frames, dtype=np.float32) / 48000.0
        stereo = (0.4 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
        buf[:, 0] = stereo  # Front Left
        buf[:, 1] = stereo  # Front Right; ch 2..7 silent (like SteelSeries Sonar 7.1)
        decoded = WasapiLoopbackStream.decode_pcm_bytes(buf.tobytes(), frames, 8, 32, True)
        np.testing.assert_allclose(decoded, stereo, atol=1e-5)

    def test_update_sample_rate_while_running_restarts_safely(self) -> None:
        factory = MockLoopbackFactory(sample_rate=48000)
        svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
        assert svc.set_target_device("{mock-spk-1}", enabled=True).is_ok()
        assert svc.is_enabled() is True

        assert svc.update_sample_rate(sample_rate=48000, block_size=256) is True
        assert svc.is_enabled() is True
        assert svc.get_active_endpoint_id() == "{mock-spk-1}"

        factory.stream.push_packet(np.full(256, 0.3, dtype=np.float32), is_silent=False)
        deadline = time.monotonic() + 1.5
        while svc._ring.available_read() < 256 and time.monotonic() < deadline:
            time.sleep(0.01)

        dst = np.zeros(256, dtype=np.float32)
        assert svc.read_aligned_block(dst, 256) is True
        np.testing.assert_allclose(dst, 0.3, atol=1e-5)
        svc.stop()
