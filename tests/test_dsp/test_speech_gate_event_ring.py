"""SpeechGateEventRing: preallocated SPSC edge-event ring (plan G7)."""

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateEventRing:
    """FIFO order, bounded capacity, drop-newest with counter."""

    def test_fifo_and_overflow_drops_newest_with_counter(self) -> None:
        """Events pop in order; pushes beyond capacity are dropped and counted."""
        try:
            ring_cls = M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateEventRing")
            ev_cls = M13PlanLoader.s_Require(K.MODULE_CORE, "VoiceActivityEvent")
            ring = ring_cls()
            cap = ring.m_get_capacity()
            events = [ev_cls(active=bool(i % 2), probability=0.5, seq=i) for i in range(cap + 3)]
            accepted = sum(1 for e in events if ring.m_push(e))
            assert accepted == cap and ring.m_get_dropped() == 3
            out: list = []
            assert ring.m_pop_into(out, cap + 10) == cap
            assert [e.m_seq for e in out] == list(range(cap))
            assert ring.m_pop_into(out, 1) == 0
        except Exception:
            raise
        finally:
            pass
