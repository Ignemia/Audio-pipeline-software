"""One hop at a time through the denoise engine, without a thread and without an input ring."""

import numpy as np
import pytest

from src.dsp_nodes.denoise import DenoiseHealth
from src.dsp_nodes.denoise.aligned_output_ring import AlignedOutputRing
from src.dsp_nodes.denoise.denoise_hop_runner import DenoiseHopRunner
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine


class TestDenoiseHopRunner:
    """A scripted engine at the engine's own rate."""

    HOP: int = DenoiseHarness.HOP

    @staticmethod
    def c_Make(engine: FakeDenoiseEngine) -> tuple[DenoiseHopRunner, AlignedOutputRing]:
        """Return a runner at the start of a stream, and the ring it writes to."""
        try:
            ring = AlignedOutputRing(TestDenoiseHopRunner.HOP)
            runner = DenoiseHopRunner(ring, lambda: 0.0)
            assert engine.m_start().m_is_ok() and runner.m_set_engine(engine)
            assert runner.m_set_host_rate(DenoiseHarness.RATE).m_is_ok()
            assert ring.m_restart(0) and runner.m_begin_stream(clear_model=True)
            return runner, ring
        except Exception:
            raise
        finally:
            pass

    def m_pull(self, ring: AlignedOutputRing, out: np.ndarray) -> int:
        """Return how many samples of the next hop are usable."""
        try:
            assert ring.m_advance(self.HOP)
            return ring.m_pull(out, self.HOP, 0)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Fail(*_args: np.ndarray) -> bool:
        """Raise in place of cleaning the hop."""
        try:
            raise ValueError("scripted fault")
        except Exception:
            raise
        finally:
            pass

    def test_a_good_hop_is_passed_on(self) -> None:
        """The cleaned samples are in the ring, all usable, and the engine counts as healthy."""
        try:
            runner, ring = self.c_Make(FakeDenoiseEngine(core_latency=0, gain=0.5))
            out = np.zeros(self.HOP, np.float32)
            assert runner.m_run_hop(np.ones(self.HOP, np.float32))
            assert self.m_pull(ring, out) == self.HOP and np.all(out == 0.5)
            assert runner.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            pass

    def test_a_raising_engine_leaves_an_unusable_hop_in_its_place(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """What the model still holds from before is not usable either; then the voice is back."""
        try:
            engine = FakeDenoiseEngine(core_latency=self.HOP)
            runner, ring = self.c_Make(engine)
            hop, out = np.ones(self.HOP, np.float32), np.zeros(self.HOP, np.float32)
            with monkeypatch.context() as broken:
                broken.setattr(engine, "m_process_hop", self.c_Fail)
                assert not runner.m_run_hop(hop)
            assert self.m_pull(ring, out) == 0
            assert runner.m_get_health() == DenoiseHealth.FAULT
            assert [runner.m_run_hop(hop) for _ in range(2)] == [False, True]
            assert [self.m_pull(ring, out) for _ in range(2)] == [0, self.HOP]
            assert runner.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            pass

    def test_a_dead_engine_is_started_again(self) -> None:
        """The hop is lost, the priority is renewed, and the start-up of the model is hidden."""
        try:
            engine = FakeDenoiseEngine(core_latency=self.HOP)
            runner, _ring = self.c_Make(engine)
            renewed: list[bool] = []
            assert runner.m_set_on_restart(lambda: renewed.append(True) is None)
            engine.m_alive = False
            hop = np.ones(self.HOP, np.float32)
            assert [runner.m_run_hop(hop) for _ in range(3)] == [False, False, True]
            assert engine.m_starts == 2 and renewed == [True]
        except Exception:
            raise
        finally:
            pass

    def test_a_ring_that_refuses_the_hop_is_an_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The caller has to begin a new stream; that one works again."""
        try:
            runner, ring = self.c_Make(FakeDenoiseEngine(core_latency=0))
            hop, out = np.ones(self.HOP, np.float32), np.zeros(self.HOP, np.float32)
            with monkeypatch.context() as full:
                full.setattr(ring, "m_write", lambda *_args: False)
                with pytest.raises(RuntimeError, match="did not take the hop"):
                    runner.m_run_hop(hop)
            assert runner.m_report_failure(RuntimeError("scripted"))
            assert runner.m_get_health() == DenoiseHealth.FAULT
            assert ring.m_restart(0) and runner.m_begin_stream(clear_model=False)
            assert runner.m_run_hop(hop) and self.m_pull(ring, out) == self.HOP
            assert runner.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            pass
