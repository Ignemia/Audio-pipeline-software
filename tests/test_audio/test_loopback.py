"""Unit and mock-stream tests for pure-ctypes WASAPI loopback & single-pop reference transport."""

import math
import time

import numpy as np

from src.audio import (
    ILoopbackStream,
    ILoopbackStreamFactory,
    LoopbackDeviceInfo,
    LoopbackPacket,
    LoopbackReferenceService,
    WasapiLoopbackConstants,
    WasapiLoopbackStream,
)
from src.dsp_core import (
    AudioNode,
    IReferenceAwareNode,
    NodeConfigMode,
    NodeImplementationStatus,
    ServiceResult,
)
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class MockLoopbackStream(ILoopbackStream):
    """Deterministic speaker packet source for loopback thread & drift tests."""

    def __init__(self, sample_rate: int = 48000) -> None:
        self.m_sample_rate: int = sample_rate
        self._packets: list[tuple[np.ndarray, bool]] = []
        self._started: bool = False

    def push_packet(self, samples: np.ndarray, is_silent: bool = False) -> bool:
        self._packets.append((samples.astype(np.float32), is_silent))
        return True

    def m_start(self) -> bool:
        self._started = True
        return True

    def m_stop(self) -> bool:
        self._started = False
        return True

    def m_close(self) -> bool:
        self._started = False
        return True

    def m_get_native_sample_rate(self) -> int:
        return self.m_sample_rate

    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        if not self._packets:
            return (np.zeros(0, dtype=np.float32), True)
        pkt, silent = self._packets.pop(0)
        return (pkt[:max_frames], silent)


class MockLoopbackFactory(ILoopbackStreamFactory):
    """Factory yielding a mock render device list and MockLoopbackStream."""

    def __init__(self, sample_rate: int = 48000) -> None:
        self.stream: MockLoopbackStream = MockLoopbackStream(sample_rate=sample_rate)

    def m_list_render_devices(self) -> list[LoopbackDeviceInfo]:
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

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        _ = endpoint_id
        return ServiceResult.s_Ok(self.stream, "Mock loopback opened")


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

    def m_set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        self._ref = ref_buffer.copy()
        self._has_sig = has_signal
        self.seen_refs.append(self._ref)
        self.seen_sig.append(has_signal)
        return True

    def m_has_reference_signal(self) -> bool:
        return self._has_sig

    def m_create_audition_clone(self) -> AudioNode:
        clone = ReferenceEchoProbeNode(node_id=self.m_node_id)
        clone.m_sync_from(self)
        return clone

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        if self._ref.shape[0] == audio_buffer.shape[0]:
            return (audio_buffer - self._ref).astype(np.float32)
        return audio_buffer


class TestLoopbackReferenceService:
    """Verifies non-blocking reads, PCM decoding, drift regulation, and shadow injection."""

    def test_pcm_decoding_formats_and_multichannel_mixdown(self) -> None:
        # 2 frames stereo float32 -> mono mean
        f32_raw = np.array([[0.5, -0.1], [0.2, 0.4]], dtype="<f4").tobytes()
        np.testing.assert_allclose(
            WasapiLoopbackStream.s_DecodePcmBytes(f32_raw, 2, 2, 32, True),
            np.array([0.2, 0.3], dtype=np.float32),
            atol=1e-6,
        )

        # 2 frames stereo int16
        i16_raw = np.array([[16384, 16384], [-16384, -16384]], dtype="<i2").tobytes()
        np.testing.assert_allclose(
            WasapiLoopbackStream.s_DecodePcmBytes(i16_raw, 2, 2, 16, False),
            np.array([0.5, -0.5], dtype=np.float32),
            atol=1e-4,
        )

        # 1 frame mono 24-bit (+0.5 ~= 4194304 = 0x400000 little endian: 00 00 40)
        i24_raw = bytes([0x00, 0x00, 0x40])
        np.testing.assert_allclose(
            WasapiLoopbackStream.s_DecodePcmBytes(i24_raw, 1, 1, 24, False),
            np.array([0.5], dtype=np.float32),
            atol=1e-5,
        )

    def test_nonblocking_silent_fallback_and_drift_regulation(self) -> None:
        factory = MockLoopbackFactory(sample_rate=48000)
        svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
        dst = np.ones(128, dtype=np.float32)

        # Disabled -> immediate False & zero-filled without blocking
        assert svc.m_read_aligned_block(dst, 128) is False
        np.testing.assert_allclose(dst, 0.0)

        assert svc.m_set_target_device("default", enabled=True).m_is_ok()
        # Push 10 excess blocks -> consumer m_read_aligned_block() trims backlog cleanly (SPSC-safe)
        for idx in range(10):
            factory.stream.push_packet(
                np.full(128, 0.1 * (idx + 1), dtype=np.float32), is_silent=False
            )

        deadline = time.monotonic() + 1.5
        while svc.m_ring.m_available_read() < 10 * 128 and time.monotonic() < deadline:
            time.sleep(0.01)

        has_sig = svc.m_read_aligned_block(dst, 128)
        assert has_sig is True
        assert svc.m_ring.m_available_read() <= 6 * 128
        assert float(np.mean(dst)) > 0.5
        assert svc.m_get_loopback_level_dbfs() > -30.0
        svc.m_stop()

    def test_single_pop_reference_shared_between_master_and_shadow_clones(self) -> None:
        graph = AudioGraphService()
        in_node = MicInputNode()
        in_node.m_set_parameter("dcBlock", False)
        aec_node = ReferenceEchoProbeNode("aec")
        out_node = VirtualOutputNode()
        graph.m_register_node(in_node)
        graph.m_register_node(aec_node)
        graph.m_register_node(out_node)
        graph.m_replace_edges(
            [
                GraphEdge("input", "aec"),
                GraphEdge("aec", "output"),
            ]
        )

        pipe = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=128)
        pipe.m_set_audition_selection(AuditionSelection.s_FromNodeIds(["aec"]))

        ref_block = np.full(128, 0.25, dtype=np.float32)
        mic_block = np.full(128, 0.25, dtype=np.float32)  # pure speaker echo matching ref!

        # Warm past 5 ms crossfade
        for _ in range(5):
            blk = pipe.m_process_block(mic_block, far_end_reference=ref_block, ref_has_signal=True)

        # Master cancelled echo (0.25 - 0.25 = 0.0) AND shadow clone in solo cancelled identically!
        np.testing.assert_allclose(blk.m_get_master_buffer(), 0.0, atol=1e-5)
        np.testing.assert_allclose(blk.m_get_monitor_buffer(), 0.0, atol=1e-5)
        assert len(aec_node.seen_refs) == 5
        assert all(aec_node.seen_sig)

    def test_eight_channel_virtual_surround_downmix_preserves_stereo_level(self) -> None:
        frames = 64
        buf = np.zeros((frames, 8), dtype="<f4")
        t = np.arange(frames, dtype=np.float32) / 48000.0
        stereo = (0.4 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
        buf[:, 0] = stereo  # Front Left
        buf[:, 1] = stereo  # Front Right; ch 2..7 silent (like SteelSeries Sonar 7.1)
        decoded = WasapiLoopbackStream.s_DecodePcmBytes(buf.tobytes(), frames, 8, 32, True)
        np.testing.assert_allclose(decoded, stereo, atol=1e-5)

    def test_update_sample_rate_while_running_restarts_safely(self) -> None:
        factory = MockLoopbackFactory(sample_rate=48000)
        svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
        assert svc.m_set_target_device("{mock-spk-1}", enabled=True).m_is_ok()
        assert svc.m_is_enabled() is True

        assert svc.m_update_sample_rate(sample_rate=48000, block_size=256) is True
        assert svc.m_is_enabled() is True
        assert svc.m_get_active_endpoint_id() == "{mock-spk-1}"

        factory.stream.push_packet(np.full(256, 0.3, dtype=np.float32), is_silent=False)
        deadline = time.monotonic() + 1.5
        while svc.m_ring.m_available_read() < 256 and time.monotonic() < deadline:
            time.sleep(0.01)

        dst = np.zeros(256, dtype=np.float32)
        assert svc.m_read_aligned_block(dst, 256) is True
        np.testing.assert_allclose(dst, 0.3, atol=1e-5)
        svc.m_stop()

    def test_loopback_packet_flags_and_timestamps(self) -> None:
        pkt = LoopbackPacket(
            samples=np.full(480, 0.2, dtype=np.float32),
            is_silent=False,
            is_discontinuity=True,
            dev_pos=960,
            qpc_ns=123_456_000,
            arrival_s=0.0,
        )
        assert pkt.m_frame_count() == 480
        assert pkt.m_is_discontinuity is True
        assert abs(pkt.m_effective_timestamp_s() - 0.123456) < 1e-9

        pkt_wall = LoopbackPacket(
            samples=np.zeros(480, dtype=np.float32),
            is_silent=True,
            qpc_ns=999_000_000,
            arrival_s=5.5,
        )
        assert pkt_wall.m_effective_timestamp_s() == 5.5


class PeriodicDriftMockStream(ILoopbackStream):
    """Periodic 480-frame hardware-like mock exposing native device period and event flags."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        self.m_sample_rate: int = sample_rate
        self._period_frames: int = period_frames
        self._started: bool = False

    def m_start(self) -> bool:
        self._started = True
        return True

    def m_stop(self) -> bool:
        self._started = False
        return True

    def m_close(self) -> bool:
        self._started = False
        return True

    def m_get_native_sample_rate(self) -> int:
        return self.m_sample_rate

    def m_get_device_period_frames(self) -> int:
        return self._period_frames

    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        _ = max_frames
        return (np.zeros(0, dtype=np.float32), True)


class PeriodicDriftMockFactory(ILoopbackStreamFactory):
    """Factory vending a PeriodicDriftMockStream."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        self.stream: PeriodicDriftMockStream = PeriodicDriftMockStream(
            sample_rate=sample_rate,
            period_frames=period_frames,
        )

    def m_list_render_devices(self) -> list[LoopbackDeviceInfo]:
        return [
            LoopbackDeviceInfo(
                endpoint_id="{mock-periodic}",
                name="Mock Periodic USB Speakers",
                sample_rate=self.stream.m_get_native_sample_rate(),
                channels=2,
                is_default=True,
            )
        ]

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        _ = endpoint_id
        return ServiceResult.s_Ok(self.stream, "Opened periodic mock")


class TestPeriodicClockDriftLoopbackAndAec:
    """Verifies consumer-pull ASRC LoopbackReferenceService with +200 ppm drift & AEC convergence.
    """

    def test_periodic_asrc_200ppm_drift_eliminates_slips_and_restores_aec_erle(self) -> None:
        rng = np.random.default_rng(42)
        sr = 48000
        ppm = 200.0
        rate_ratio = 1.0 + ppm * 1e-6
        dur_s = 12.0
        n_mic = int(dur_s * sr)
        n_spk = math.ceil(n_mic * rate_ratio) + 4096

        # Build realistic band-limited far-end playback signal at drifted speaker clock
        raw = rng.standard_normal(n_spk).astype(np.float64)
        fft = np.fft.rfft(raw)
        freqs = np.fft.rfftfreq(n_spk, d=1.0 / float(sr))
        fft[(freqs < 200.0) | (freqs > 4000.0)] = 0.0
        x_spk = (np.fft.irfft(fft, n=n_spk) * 0.25).astype(np.float32)

        # Build 20 ms room IR @ 20 ms acoustic delay (safely causal past ~12.9 ms ASRC buffer)
        ir_len = 960
        t_ir = np.arange(ir_len, dtype=np.float64) / float(sr)
        ir = np.zeros(ir_len, dtype=np.float64)
        ir[0] = 1.0
        ir += 0.25 * rng.standard_normal(ir_len) * np.exp(-t_ir / 0.010)
        ir = (ir / np.sqrt(np.sum(ir**2)) * 0.6).astype(np.float32)

        idx_f = np.arange(n_mic, dtype=np.float64) * rate_ratio
        spk_on_mic = np.interp(
            idx_f, np.arange(n_spk, dtype=np.float64), x_spk.astype(np.float64)
        ).astype(np.float32)
        ac_delay = 960  # 20 ms acoustic + DAC/ADC latency
        mic_echo = np.zeros(n_mic, dtype=np.float32)
        conv = np.convolve(spk_on_mic, ir, mode="full")[:n_mic]
        mic_echo[ac_delay:] = conv[: n_mic - ac_delay]
        mic_sig = mic_echo + (rng.standard_normal(n_mic) * 0.001).astype(np.float32)

        factory = PeriodicDriftMockFactory(sample_rate=sr, period_frames=480)
        svc = LoopbackReferenceService(factory=factory, sample_rate=sr, block_size=256)
        assert svc.m_set_target_device("{mock-periodic}", enabled=True).m_is_ok()
        # Stop background thread so test drives deterministic virtual timestamps cleanly
        svc.m_stop_event.set()
        if svc.m_thread is not None:
            svc.m_thread.join(timeout=1.0)
            svc.m_thread = None

        aec = EchoCancellationNode()
        aec.m_apply_parameter_batch(
            {
                "cancelSpeakerLoop": True,
                "aecStrength": 75.0,
                "tailMs": 128.0,
                "delayMode": "auto",
                "dereverbEnabled": False,
                "divergenceGuard": True,
            },
            enabled=True,
            mode=NodeConfigMode.BASIC,
        )

        pkt_frames = 480
        true_pkt_period_s = float(pkt_frames) / (float(sr) * rate_ratio)
        cons_period_s = 256.0 / 44100.0
        pkt_idx = 0
        next_pkt_t = true_pkt_period_s
        next_wake = next_pkt_t + float(rng.uniform(-0.002, 0.002))
        t_cons = cons_period_s
        phase_44 = 0
        mic_pos = 0
        pkt_seq = 0
        in_pow_late = 0.0
        out_pow_late = 0.0
        ref_buf = np.zeros(512, dtype=np.float32)
        blk_len = 256

        while mic_pos + 280 < n_mic:
            while next_wake <= t_cons and (pkt_idx + 1) * pkt_frames <= n_spk:
                chunk = x_spk[pkt_idx * pkt_frames : (pkt_idx + 1) * pkt_frames]
                svc.m_ring.m_write(chunk)
                pkt_seq += 1
                svc.m_pkt_seq = pkt_seq
                qpc_ts = next_pkt_t + float(rng.uniform(-1.5e-5, 1.5e-5))
                svc.m_latest_pkt_snap = (pkt_seq, pkt_frames, qpc_ts, False)
                pkt_idx += 1
                next_pkt_t = float(pkt_idx + 1) * true_pkt_period_s
                next_wake = max(next_wake + 0.001, next_pkt_t + float(rng.uniform(-0.002, 0.002)))

            num = 256 * 160 - phase_44
            blk_len = (num + 146) // 147
            phase_44 = (phase_44 + blk_len * 147) - 256 * 160
            m_blk = mic_sig[mic_pos : mic_pos + blk_len]
            mic_pos += blk_len

            ref_view = ref_buf[:blk_len]
            has_ref = svc.m_read_aligned_block(ref_view, blk_len, now_s=t_cons)
            aec.m_set_reference_buffer(ref_view, has_ref)
            y = aec.m_process(m_blk)

            if t_cons >= 7.0:
                in_pow_late += float(np.sum(m_blk.astype(np.float64) ** 2))
                out_pow_late += float(np.sum(y.astype(np.float64) ** 2))
            t_cons += cons_period_s

        diag = svc.m_get_diagnostics()
        status = svc.m_get_status_dict()
        true_erle_db = 10.0 * math.log10(in_pow_late / max(1e-12, out_pow_late))
        assert diag.m_primed is True
        assert diag.m_underrun_count == 0
        assert diag.m_hard_skip_count == 0
        assert abs(diag.m_drift_ppm - ppm) < 25.0
        assert WasapiLoopbackConstants.KEY_DRIFT_PPM in status
        assert WasapiLoopbackConstants.KEY_UNDERRUN_COUNT in status
        assert true_erle_db > 25.0, (
            f"Expected >25 dB ERLE with Step 1 ASRC, got {true_erle_db:.1f} dB"
        )

        # Verify discontinuity ingestion + stall recovery cleanly re-primes
        svc.m_pkt_seq += 1
        svc.m_latest_pkt_snap = (svc.m_pkt_seq, pkt_frames, t_cons + 0.01, True)
        svc.m_ring.m_reset()  # simulate stall draining ring
        assert svc.m_read_aligned_block(ref_buf[:blk_len], blk_len, now_s=t_cons + 0.02) is False
        diag_after = svc.m_get_diagnostics()
        assert diag_after.m_discontinuity_count == 1
        assert diag_after.m_underrun_count == 1
        assert diag_after.m_primed is False
        svc.m_stop()
