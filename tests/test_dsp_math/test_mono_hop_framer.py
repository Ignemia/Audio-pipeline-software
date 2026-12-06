"""MonoHopFramer: mono counterpart of AudioHopFramer (plan C5)."""

import numpy as np

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

HOP = 512


class TestMonoHopFramer:
    """Constant hops from arbitrary block sizes, order, loss-free, reset."""

    def test_arbitrary_block_sizes_yield_constant_hops_in_order(self) -> None:
        """Pushing 64/139/140/256-sample blocks yields contiguous HOP-sample hops without loss."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_MATH, "MonoHopFramer")
            fr = cls(HOP)
            src = np.arange(20000, dtype=np.float32)
            pos, hops, hop_buf = 0, [], np.zeros(HOP, dtype=np.float32)
            for size in (64, 139, 140, 256) * 40:
                if pos >= src.shape[0]:
                    break
                blk = src[pos : pos + size]
                assert fr.m_push(blk, blk.shape[0]) == blk.shape[0]
                pos += blk.shape[0]
                while fr.m_has_hop():
                    assert fr.m_pop_hop(hop_buf)
                    hops.append(hop_buf.copy())
            joined = np.concatenate(hops)
            np.testing.assert_array_equal(joined, src[: joined.shape[0]])
            assert joined.shape[0] == (pos // HOP) * HOP
        except Exception:
            raise
        finally:
            pass

    def test_reset_discards_partial_hop(self) -> None:
        """m_reset empties queued samples."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_MATH, "MonoHopFramer")
            fr = cls(HOP)
            fr.m_push(np.ones(HOP - 1, dtype=np.float32), HOP - 1)
            assert not fr.m_has_hop() and fr.m_reset()
            fr.m_push(np.ones(1, dtype=np.float32), 1)
            assert not fr.m_has_hop()
        except Exception:
            raise
        finally:
            pass
