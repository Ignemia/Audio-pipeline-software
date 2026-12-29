"""SpeechGateEventRing: preallocated SPSC edge-event ring (plan G7)."""

from src.dsp_core import VoiceActivityEvent
from src.dsp_nodes.speech_gate import SpeechGateEventRing


class TestSpeechGateEventRing:
    """FIFO order, bounded capacity, drop-newest."""

    def test_fifo_and_overflow_drops_newest(self) -> None:
        """Events pop in order; pushes beyond capacity are dropped."""
        try:
            ring = SpeechGateEventRing()
            cap = ring.m_get_capacity()
            events = [
                VoiceActivityEvent(active=bool(i % 2), probability=0.5, seq=i)
                for i in range(cap + 3)
            ]
            accepted = sum(1 for e in events if ring.m_push(e))
            assert accepted == cap
            out: list = []
            assert ring.m_pop_into(out, cap + 10) == cap
            assert [e.m_seq for e in out] == list(range(cap))
            assert ring.m_pop_into(out, 1) == 0
        except Exception:
            raise
        finally:
            pass
