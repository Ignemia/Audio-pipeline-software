"""The DSP worker reads only the newest packet timing; no packet may get lost (QUALITY-AUDIO-20)."""

import numpy as np

from src.audio import LoopbackPacket, LoopbackReferenceService, WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream.utils import Audio_Resolve_Packet_Qpc_Ns
from tests.support.periodic_drift_mock_factory import PeriodicDriftMockFactory

RATE = 48000
PERIOD = 480
BLOCK = 1024
PERIOD_S = 0.01


class TestLoopbackSkippedPackets:
    """Blocks of 21 ms and packets of 10 ms: the worker sees every second or third timing."""

    @staticmethod
    def s_Open() -> LoopbackReferenceService:
        """Return a clock-matched loopback service on a mock speaker."""
        try:
            factory = PeriodicDriftMockFactory(sample_rate=RATE, period_frames=PERIOD)
            svc = LoopbackReferenceService(factory=factory, sample_rate=RATE, block_size=BLOCK)
            assert svc.m_set_target_device("{mock-periodic}", enabled=True).m_is_ok()
            return svc
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Publish(svc: LoopbackReferenceService, index: int, broken: bool = False) -> bool:
        """Deliver packet number index the way the capture thread does."""
        try:
            packet = LoopbackPacket(
                np.zeros(PERIOD, dtype=np.float32),
                is_discontinuity=broken,
                arrival_s=1.0 + index * PERIOD_S,
            )
            return vars(svc)["_LoopbackReferenceService__m_clock"].m_ingest(packet)
        except Exception:
            raise
        finally:
            pass

    def test_skipped_packets_keep_the_learned_period(self) -> None:
        """Two or three packets per block still give a period of 10 ms, not of 21 ms."""
        svc = self.s_Open()
        try:
            out = np.zeros(BLOCK, dtype=np.float32)
            sent = 0
            for block in range(1, 301):
                while sent * PERIOD < block * BLOCK:
                    assert self.s_Publish(svc, sent)
                    sent += 1
                svc.m_read_aligned_block(out, BLOCK, now_s=1.0 + sent * PERIOD_S)
            clock = vars(svc)["_LoopbackReferenceService__m_clock"]
            dll = vars(clock)["_LoopbackClockSynchronizer__m_timing_dll"]
            assert abs(dll.m_get_period_estimate_s() - PERIOD_S) < 1e-5
            assert dll.m_get_packet_frames() == PERIOD
        except Exception:
            raise
        finally:
            svc.m_stop()

    def test_break_in_a_skipped_packet_is_counted(self) -> None:
        """A gap flagged on an older packet counts although a newer one replaced its timing."""
        svc = self.s_Open()
        try:
            out = np.zeros(BLOCK, dtype=np.float32)
            self.s_Publish(svc, 0)
            svc.m_read_aligned_block(out, BLOCK, now_s=1.0)
            self.s_Publish(svc, 1, broken=True)
            self.s_Publish(svc, 2)
            svc.m_read_aligned_block(out, BLOCK, now_s=1.03)
            svc.m_read_aligned_block(out, BLOCK, now_s=1.05)
            assert svc.m_get_diagnostics().m_discontinuity_count == 1
        except Exception:
            raise
        finally:
            svc.m_stop()

    def test_invalid_capture_time_is_not_used(self) -> None:
        """With the timestamp error flag the packet falls back to its arrival time."""
        try:
            flag = WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR
            assert Audio_Resolve_Packet_Qpc_Ns(flag, 5000) == 0
            assert Audio_Resolve_Packet_Qpc_Ns(0, 5000) == 5000 * WasapiLoopbackConstants.HNS_TO_NS
        except Exception:
            raise
        finally:
            pass
