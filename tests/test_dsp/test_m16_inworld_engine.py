"""Inworld in the node: a crash restarts the same model."""

from src.dsp_nodes.denoise import DenoiseHealth, DenoiseInferenceWorker
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.virtual_clock import VirtualClock


class TestInworldInNode:
    """Scripted engine and clock."""

    @staticmethod
    def c_HealthsInStartUp(
        worker: DenoiseInferenceWorker, engine: FakeDenoiseEngine
    ) -> list[DenoiseHealth]:
        """One hop after a restart: the health now and after each hop up to the first voice."""
        try:
            hop = DenoiseHarness.s_Tone(0.01)
            healths = [worker.m_get_health()]
            for _ in range(engine.m_get_core_latency_samples() // hop.size):
                worker.m_step_sync(hop, hop.size)
                healths.append(worker.m_get_health())
            return healths
        except Exception:
            raise
        finally:
            pass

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
            back = [DenoiseHealth.RUNNING]  # once the model's own delay of three hops is through
            assert self.c_HealthsInStartUp(worker, engine) == [DenoiseHealth.DRY] * 3 + back
            clock.m_set(4.0)
            engine.m_alive = False
            for _ in range(20):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 4 and worker.m_get_health() == DenoiseHealth.FAULT
            clock.m_set(70.0)
            for _ in range(2):
                worker.m_step_sync(hop, hop.size)
            assert engine.m_starts == 5
            # the fault stays until the restarted model has given a voice
            assert self.c_HealthsInStartUp(worker, engine) == [DenoiseHealth.FAULT] * 3 + back
        except Exception:
            raise
        finally:
            pass
