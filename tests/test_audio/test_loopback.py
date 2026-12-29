"""Unit and mock-stream tests for pure-ctypes WASAPI loopback & single-pop reference."""

import time

import numpy as np
import pytest

from src.audio import (
    LoopbackJsonKeys,
    LoopbackPacket,
    LoopbackReadState,
    LoopbackReferenceService,
    LoopbackSyncConstants,
    WasapiMixFormat,
)
from src.audio.wasapi_loopback_stream.dsp import Audio_Decode_Loopback_Bytes
from src.dsp_graph import AudioGraphService, AudioPipelineService, AuditionSelection, GraphEdge
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.mock_loopback_factory import MockLoopbackFactory
from tests.support.reference_echo_probe_node import ReferenceEchoProbeNode


class TestLoopbackReferenceService:
    """Verifies non-blocking reads, PCM decoding, backlog trimming, and shadow injection."""

    def test_pcm_decoding_formats_and_multichannel_mixdown(self) -> None:
        """Verify float32, int16, and int24 WASAPI PCM frame decoding."""
        try:
            f32_raw = np.array([[0.5, -0.1], [0.2, 0.4]], dtype="<f4").tobytes()
            np.testing.assert_allclose(
                Audio_Decode_Loopback_Bytes(
                    f32_raw, 2, WasapiMixFormat(48000, 2, 32, 8, True)
                ),
                np.array([0.2, 0.3], dtype=np.float32),
                atol=1e-6,
            )

            i16_raw = np.array([[16384, 16384], [-16384, -16384]], dtype="<i2").tobytes()
            np.testing.assert_allclose(
                Audio_Decode_Loopback_Bytes(
                    i16_raw, 2, WasapiMixFormat(48000, 2, 16, 4, False)
                ),
                np.array([0.5, -0.5], dtype=np.float32),
                atol=1e-4,
            )

            i24_raw = bytes([0x00, 0x00, 0x40])
            np.testing.assert_allclose(
                Audio_Decode_Loopback_Bytes(
                    i24_raw, 1, WasapiMixFormat(48000, 1, 24, 3, False)
                ),
                np.array([0.5], dtype=np.float32),
                atol=1e-5,
            )
        except Exception:
            raise
        finally:
            pass

    def test_nonblocking_silent_fallback_and_backlog_trimming(self) -> None:
        """Verify disabled zero-fill and both backlog trims of a device with a period."""
        try:
            factory = MockLoopbackFactory(sample_rate=48000, period_frames=480)
            svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
            try:
                dst = np.ones(128, dtype=np.float32)

                assert svc.m_read_aligned_block(dst, 128) is LoopbackReadState.OFF
                np.testing.assert_allclose(dst, 0.0)

                assert svc.m_start_capture("default").m_is_ok()
                for idx in range(8):
                    factory.m_stream.m_push_packet(
                        np.full(480, 0.1 * (idx + 1), dtype=np.float32), is_silent=False
                    )

                deadline = time.monotonic() + 10.0
                while svc.m_get_ring().m_available_read() < 8 * 480 and time.monotonic() < deadline:
                    time.sleep(0.01)
                assert svc.m_get_ring().m_available_read() == 8 * 480

                # First read: the backlog is cut to the start fill (at most 848) before playing.
                assert svc.m_read_aligned_block(dst, 128) is LoopbackReadState.ACTIVE
                assert svc.m_get_ring().m_available_read() <= 848
                assert float(np.mean(dst)) > 0.5
                assert svc.m_get_diagnostics().m_primed is True
                assert svc.m_get_diagnostics().m_hard_skip_count == 0
                level_dbfs = svc.m_get_status_dict()[LoopbackJsonKeys.LEVEL_DBFS]
                assert float(str(level_dbfs)) > -30.0

                # While playing: a queue above the limit is skipped to 608 less the block.
                limit = round(LoopbackSyncConstants.BACKLOG_KEPT_S * 48000)
                packets = limit // 480 + 2
                queued = svc.m_get_ring().m_available_read()
                for _ in range(packets):
                    factory.m_stream.m_push_packet(np.full(480, 0.9, dtype=np.float32))
                deadline = time.monotonic() + 10.0
                filled = queued + packets * 480
                while svc.m_get_ring().m_available_read() < filled and time.monotonic() < deadline:
                    time.sleep(0.01)
                assert svc.m_get_ring().m_available_read() == filled

                assert svc.m_read_aligned_block(dst, 128) is LoopbackReadState.ACTIVE
                assert svc.m_get_diagnostics().m_hard_skip_count == 1
                assert abs(svc.m_get_ring().m_available_read() - (608 - 128)) <= 32
            finally:
                svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_single_pop_reference_shared_between_master_and_shadow_clones(self) -> None:
        """Verify far-end reference reaches both master node and audition shadow clone."""
        try:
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
            AuditionSwitcher.s_Switch(pipe, AuditionSelection.s_FromNodeIds(["aec"]))

            ref_block = np.full(128, 0.25, dtype=np.float32)
            mic_block = np.full(128, 0.25, dtype=np.float32)

            blk = pipe.m_process_block(
                mic_block, far_end_reference=ref_block, ref_has_signal=True
            )
            for _ in range(4):
                blk = pipe.m_process_block(
                    mic_block, far_end_reference=ref_block, ref_has_signal=True
                )

            np.testing.assert_allclose(blk.m_master_buffer, 0.0, atol=1e-5)
            np.testing.assert_allclose(blk.m_monitor_buffer, 0.0, atol=1e-5)
            assert len(aec_node.m_seen_refs) == 5
            assert all(aec_node.m_seen_sig)
        except Exception:
            raise
        finally:
            pass

    def test_eight_channel_virtual_surround_downmix_preserves_stereo_level(self) -> None:
        """Verify 8-channel surround decoding downmixes FL/FR without attenuation from silent ch."""
        try:
            frames = 64
            buf = np.zeros((frames, 8), dtype="<f4")
            t = np.arange(frames, dtype=np.float32) / 48000.0
            stereo = (0.4 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
            buf[:, 0] = stereo
            buf[:, 1] = stereo
            decoded = Audio_Decode_Loopback_Bytes(
                buf.tobytes(), frames, WasapiMixFormat(48000, 8, 32, 32, True)
            )
            np.testing.assert_allclose(decoded, stereo, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_update_sample_rate_while_running_restarts_safely(self) -> None:
        """Verify updating sample rate/block size restarts active stream safely."""
        try:
            factory = MockLoopbackFactory(sample_rate=48000)
            svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
            try:
                assert svc.m_start_capture(MockLoopbackFactory.SPEAKERS).m_is_ok()
                assert svc.m_is_enabled() is True

                assert svc.m_update_sample_rate(sample_rate=48000, block_size=256).m_is_ok()
                assert svc.m_is_enabled() is True
                assert svc.m_get_active_endpoint_id() == MockLoopbackFactory.SPEAKERS

                for _ in range(4):
                    factory.m_stream.m_push_packet(np.full(480, 0.3, dtype=np.float32))
                deadline = time.monotonic() + 10.0
                while svc.m_get_ring().m_available_read() < 4 * 480 and time.monotonic() < deadline:
                    time.sleep(0.01)

                dst = np.zeros(256, dtype=np.float32)
                # The converter starts up in the first block.
                assert svc.m_read_aligned_block(dst, 256) is LoopbackReadState.ACTIVE
                assert svc.m_read_aligned_block(dst, 256) is LoopbackReadState.ACTIVE
                np.testing.assert_allclose(dst, 0.3, atol=1e-5)
            finally:
                svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("endpoint_id", "refusal"),
        [("{unplugged}", ""), ("default", "m_can_open"), ("default", "m_can_start")],
    )
    def test_a_speaker_that_cannot_be_captured_is_reported(
        self, endpoint_id: str, refusal: str
    ) -> None:
        """An unknown speaker, a refused open and a refused start leave the capture off."""
        try:
            factory = MockLoopbackFactory()
            if refusal:
                setattr(factory, refusal, False)
            svc = LoopbackReferenceService(factory=factory, sample_rate=48000, block_size=128)
            try:
                assert svc.m_start_capture(endpoint_id).m_is_err()
                assert svc.m_is_enabled() is False
            finally:
                svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_loopback_packet_flags_and_timestamps(self) -> None:
        """Verify LoopbackPacket frame count, discontinuity flag, and timestamp fallback."""
        try:
            pkt = LoopbackPacket(
                m_samples=np.full(480, 0.2, dtype=np.float32),
                m_is_silent=False,
                m_is_discontinuity=True,
                m_qpc_ns=123_456_000,
                m_arrival_s=0.0,
            )
            assert pkt.m_frame_count() == 480
            assert pkt.m_is_discontinuity is True
            assert abs(pkt.m_effective_timestamp_s() - 0.123456) < 1e-9

            pkt_wall = LoopbackPacket(
                m_samples=np.zeros(480, dtype=np.float32),
                m_is_silent=True,
                m_qpc_ns=999_000_000,
                m_arrival_s=5.5,
            )
            assert pkt_wall.m_effective_timestamp_s() == 5.5
        except Exception:
            raise
        finally:
            pass
