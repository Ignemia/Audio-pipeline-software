"""SpscRingBuffer lives in dsp_math (Q1) and is still re-exported by src.audio."""

import numpy as np

from src.audio import SpscRingBuffer as AudioRing
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpscRingBufferRelocation:
    """One class, two import paths, unchanged drop-newest semantics."""

    def test_same_class_from_both_packages(self) -> None:
        """src.dsp_math.SpscRingBuffer is the class re-exported by src.audio."""
        try:
            math_ring = M13PlanLoader.s_Require(K.MODULE_MATH, "SpscRingBuffer")
            assert math_ring is AudioRing
        except Exception:
            raise
        finally:
            pass

    def test_drop_newest_overrun_counter_and_wraparound(self) -> None:
        """Writes beyond capacity are dropped (newest) and counted; data wraps correctly."""
        try:
            ring = M13PlanLoader.s_Require(K.MODULE_MATH, "SpscRingBuffer")(1024)
            cap = ring.m_get_capacity()
            assert cap & (cap - 1) == 0
            data = np.arange(cap + 10, dtype=np.float32)
            assert ring.m_write(data) == cap and ring.m_get_overrun_count() >= 1
            out = np.zeros(cap, dtype=np.float32)
            assert ring.m_read_into(out) == cap
            np.testing.assert_array_equal(out, data[:cap])
            ring.m_write(data[:100])
            assert ring.m_read_into(out[:60]) == 60 and ring.m_available_read() == 40
        except Exception:
            raise
        finally:
            pass
