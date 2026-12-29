"""ScratchBuffer reports hidden audio-thread allocations as SCRATCH_REALLOCATED events."""

import numpy as np

from src.dsp_core import DspEventCode, DspLog
from src.dsp_math import ScratchBuffer


class TestScratchBufferEvent:
    """T-4003-36: growth pushes an event with (old, new); no growth pushes nothing."""

    def test_growth_emits_scratch_reallocated(self) -> None:
        """s_Ensure growth pushes SCRATCH_REALLOCATED(old, new); the no-growth path is silent."""
        try:
            ring = DspLog.s_GetEventRing()
            ring.m_drain(100_000)
            first = ScratchBuffer.s_Ensure(np.zeros(0, dtype=np.float32), 16)
            assert first.shape[0] == 16 and ring.m_drain(10) == []
            buf = np.zeros(8, dtype=np.float32)
            same = ScratchBuffer.s_Ensure(buf, 8)
            assert same is buf and ring.m_drain(10) == []
            grown = ScratchBuffer.s_Ensure(buf, 32)
            assert grown.shape[0] == 32
            events = ring.m_drain(10)
            assert len(events) == 1
            code, _slot, a, b, _t, _payload = events[0]
            assert code == int(DspEventCode.SCRATCH_REALLOCATED)
            assert (a, b) == (8.0, 32.0)
        except Exception:
            raise
        finally:
            DspLog.s_GetEventRing().m_drain(100_000)
