"""After a stall the echo reference is cut to the level it started with (QUALITY-AUDIO-29)."""

import numpy as np
import pytest

from src.audio import LoopbackClockSynchronizer, LoopbackPacket, LoopbackReadState
from src.dsp_core import ServiceResult
from src.dsp_math import ClockDriftController

RATE = 48000
PERIOD = 480
PERIOD_S = 0.01
GUARD = 240  # 5 ms against late packets
FILTER_SPAN = 32  # source samples the resampler takes beside the block


class TestLoopbackBacklogSkip:
    """The level after a read is a packet and the guard, whatever the length of the block."""

    @staticmethod
    def s_Queue(clock: LoopbackClockSynchronizer, first: int, frames: int) -> int:
        """Capture packets until frames are queued; returns the number of the next packet."""
        try:
            index = first
            while clock.m_get_ring().m_available_read() < frames:
                arrival_s = 1.0 + index * PERIOD_S
                packet = LoopbackPacket(np.zeros(PERIOD, dtype=np.float32), m_arrival_s=arrival_s)
                assert clock.m_ingest(packet)
                index += 1
            return index
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [1024, 4096, 8192])
    def test_only_a_long_stall_is_cut_and_down_to_the_start_level(self, block: int) -> None:
        """One late block is caught up by the next read; three are cut, once.

        The drift control stretches a block by at most 0.5 %.
        """
        try:
            clock = LoopbackClockSynchronizer(RATE, block)
            assert clock.m_configure(RATE, RATE, block, PERIOD).m_is_ok()
            ring = clock.m_get_ring()
            out = np.zeros(block, dtype=np.float32)
            start_level = GUARD + PERIOD // 2

            sent = self.s_Queue(clock, 0, block + GUARD + PERIOD)
            now_s = 1.0 + sent * PERIOD_S
            assert clock.m_read_block(out, block, now_s) is LoopbackReadState.ACTIVE

            sent = self.s_Queue(clock, sent, 2 * block + GUARD)
            now_s = 1.0 + sent * PERIOD_S
            assert clock.m_read_block(out, block, now_s) is LoopbackReadState.ACTIVE
            assert clock.m_get_diagnostics().m_hard_skip_count == 0
            assert ring.m_available_read() >= block

            sent = self.s_Queue(clock, sent, 4 * block + 4096)
            now_s = 1.0 + sent * PERIOD_S
            assert clock.m_read_block(out, block, now_s) is LoopbackReadState.ACTIVE
            assert clock.m_get_diagnostics().m_hard_skip_count == 1
            assert abs(ring.m_available_read() - start_level) <= FILTER_SPAN + block // 200
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Play(src_rate: int, block: int, stall_s: float) -> tuple[int, int]:
        """Play 2 s that stall after the first; returns the hard skips and the silent blocks.

        Packets and blocks that were due during the stall come at its end, packets first.
        """
        try:
            clock = LoopbackClockSynchronizer(RATE, block)
            packet_frames = src_rate // 100
            assert clock.m_configure(src_rate, RATE, block, packet_frames).m_is_ok()
            packets = [(index * PERIOD_S, True) for index in range(1, 200)]
            count = 2 * RATE // block
            blocks = [(index * block / RATE + 0.003, False) for index in range(1, count)]
            due = [
                (1.0 + stall_s if 1.0 <= time_s < 1.0 + stall_s else time_s, not is_packet)
                for time_s, is_packet in packets + blocks
            ]
            states: list[LoopbackReadState] = []
            out = np.zeros(block, dtype=np.float32)
            for time_s, is_block in sorted(due):
                if is_block:
                    states.append(clock.m_read_block(out, block, time_s))
                    continue
                sound = np.zeros(packet_frames, dtype=np.float32)
                assert clock.m_ingest(LoopbackPacket(sound, m_arrival_s=time_s))
            playing = states[states.index(LoopbackReadState.ACTIVE) :]
            silent = sum(state is not LoopbackReadState.ACTIVE for state in playing)
            return clock.m_get_diagnostics().m_hard_skip_count, silent
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [64, 512, 1024, 4096])
    @pytest.mark.parametrize("src_rate", [16000, 44100, 48000, 96000, 192000])
    def test_a_stall_as_long_as_windows_keeps_the_sound_loses_none(
        self, src_rate: int, block: int
    ) -> None:
        """The capture buffer of Windows holds 100 ms; a stall of 300 ms is still cut."""
        try:
            assert self.s_Play(src_rate, block, stall_s=0.1) == (0, 0)
            assert self.s_Play(src_rate, block, stall_s=0.3)[0] == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_longer_block_waits_until_the_drift_control_takes_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A refused block length never plays at the former level; the next block tries again."""
        try:
            block = 1024
            clock = LoopbackClockSynchronizer(RATE, block)
            assert clock.m_configure(RATE, RATE, block, PERIOD).m_is_ok()
            longer = 2 * block
            out = np.zeros(longer, dtype=np.float32)
            sent = self.s_Queue(clock, 0, longer + GUARD + PERIOD)
            now_s = 1.0 + sent * PERIOD_S
            refusal = ServiceResult.s_Err("refused", data=False)
            monkeypatch.setattr(ClockDriftController, "m_configure", lambda *_a, **_k: refusal)
            for _ in range(2):
                assert clock.m_read_block(out, longer, now_s) is LoopbackReadState.PRIMING
            monkeypatch.undo()
            assert clock.m_read_block(out, longer, now_s) is LoopbackReadState.ACTIVE
        except Exception:
            raise
        finally:
            pass
