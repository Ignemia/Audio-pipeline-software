"""Inworld in the node: a crash restarts the same model."""

from src.dsp_nodes.denoise import DenoiseHealth, DenoiseInferenceWorker
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.virtual_clock import VirtualClock


class TestInworldInNode:
    """Scripted engine and clock."""

    def test_child_crash_restarts_same_model(self) -> None:
        """Three restarts per minute, then a fault; a minute later it may try again."""
        try:
            clock = VirtualClock()
            engine = FakeDenoiseEngine()
            worker = DenoiseInferenceWorker(clock=clock.m_now)
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            hop = DenoiseHarness.s_Tone(0.01)
            for crash in range(1, 4):
                clock.m_set(float(crash))
                engine.m_alive = False
                worker.m_step_sync(hop, hop.size)
                worker.m_step_sync(hop, hop.size)
                assert engine.m_alive and engine.m_starts == 1 + crash
            assert worker.m_get_health() == DenoiseHealth.RUNNING
            clock.m_set(4.0)
            engine.m_alive = False
            for _ in range(20):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 4 and worker.m_get_health() == DenoiseHealth.FAULT
            clock.m_set(70.0)
            for _ in range(2):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 5 and worker.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            pass
