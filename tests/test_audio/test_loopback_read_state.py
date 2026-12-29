"""A block without speaker sound says why (FUNC-AUDIO-03)."""

from unittest.mock import MagicMock

import numpy as np
import pytest

from src.audio import (
    LoopbackClockSynchronizer,
    LoopbackJsonKeys,
    LoopbackPacket,
    LoopbackReadState,
    LoopbackReferenceService,
)
from src.dsp_math import PacketTimingDll, RingCopy
from tests.support.periodic_drift_mock_factory import PeriodicDriftMockFactory

RATE = 48000
PERIOD = 480
BLOCK = 1024
PERIOD_S = PERIOD / RATE


class TestLoopbackReadState:
    """Off, filling, playing, quiet, run dry and failed are told apart."""

    @staticmethod
    def s_Read(svc: LoopbackReferenceService, now_s: float) -> LoopbackReadState:
        """Read one block into a dirty buffer; only a block with a signal may hold sound."""
        try:
            out = np.full(BLOCK, 0.7, dtype=np.float32)
            state = svc.m_read_aligned_block(out, BLOCK, now_s=now_s)
            assert state.m_has_signal() == bool(np.any(out))
            assert svc.m_get_status_dict()[LoopbackJsonKeys.REFERENCE] == state.value
            return state
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Deliver(svc: LoopbackReferenceService, first: int, count: int, level: float) -> float:
        """Deliver packets the way the capture thread does; returns the time of the last one."""
        try:
            clock = vars(svc)["_LoopbackReferenceService__m_clock"]
            samples = np.full(PERIOD, level, dtype=np.float32)
            for index in range(first, first + count):
                clock.m_ingest(LoopbackPacket(samples, m_arrival_s=1.0 + index * PERIOD_S))
            return 1.0 + (first + count - 1) * PERIOD_S
        except Exception:
            raise
        finally:
            pass

    def test_every_state_is_told_apart(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The state follows what the speaker delivers, and an exception is counted."""
        factory = PeriodicDriftMockFactory(sample_rate=RATE, period_frames=PERIOD)
        svc = LoopbackReferenceService(factory=factory, sample_rate=RATE, block_size=BLOCK)
        try:
            assert self.s_Read(svc, 1.0) is LoopbackReadState.OFF
            assert svc.m_start_capture("{mock-periodic}").m_is_ok()
            assert self.s_Read(svc, 1.0) is LoopbackReadState.PRIMING

            now_s = self.s_Deliver(svc, 0, 8, 0.5)
            assert self.s_Read(svc, now_s) is LoopbackReadState.ACTIVE
            states = [self.s_Read(svc, now_s) for _ in range(5)]
            assert LoopbackReadState.UNDERRUN in states
            assert states[-1] is LoopbackReadState.PRIMING

            now_s = self.s_Deliver(svc, 8, 8, 0.0)
            svc.m_get_ring().m_skip(svc.m_get_ring().m_available_read() - 8 * PERIOD)
            assert self.s_Read(svc, now_s) is LoopbackReadState.SILENT

            def c_Fail(*_args: object) -> bool:
                """Fail like a broken converter."""
                raise RuntimeError("converter broken")

            monkeypatch.setattr(
                LoopbackClockSynchronizer, "_LoopbackClockSynchronizer__m_convert_block", c_Fail
            )
            assert self.s_Read(svc, now_s) is LoopbackReadState.FAILED
            assert svc.m_get_status_dict()[LoopbackJsonKeys.READ_ERROR_COUNT] == 1
        except Exception:
            raise
        finally:
            svc.m_stop()

    def test_errors_that_leave_it_priming_are_counted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ARCH-R3-15: a packet or a timing that fails is in the status, on each side once."""
        factory = PeriodicDriftMockFactory(sample_rate=RATE, period_frames=PERIOD)
        svc = LoopbackReferenceService(factory=factory, sample_rate=RATE, block_size=BLOCK)
        try:
            assert svc.m_start_capture("{mock-periodic}").m_is_ok()
            failure = MagicMock(side_effect=RuntimeError("broken"))
            with monkeypatch.context() as broken:
                broken.setattr(RingCopy, "s_CopyIn", failure)
                self.s_Deliver(svc, 0, 2, 0.5)
                broken.setattr(PacketTimingDll, "m_update", failure)
                assert self.s_Read(svc, 1.0) is LoopbackReadState.PRIMING
            status = svc.m_get_status_dict()
            assert status[LoopbackJsonKeys.PACKET_ERROR_COUNT] == 2
            assert status[LoopbackJsonKeys.READ_ERROR_COUNT] == 1
        except Exception:
            raise
        finally:
            svc.m_stop()
