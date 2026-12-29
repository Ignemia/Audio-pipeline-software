"""The restart limit and the aligned output of the denoise worker, without a thread."""

import numpy as np
import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseHealth, DenoiseInferenceWorker
from src.dsp_nodes.denoise.aligned_output_ring import AlignedOutputRing
from src.dsp_nodes.denoise.engine_restart_limiter import EngineRestartLimiter
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine


class TestDenoiseWorkerParts:
    """A scripted clock and plain blocks."""

    def test_too_many_restarts_are_a_fault_until_a_good_hop(self) -> None:
        """The minute starts with the first of the counted restarts."""
        try:
            now = [0.0]
            limiter = EngineRestartLimiter(lambda: now[0])
            for _ in range(DenoiseConstants.MAX_RESTARTS):
                assert limiter.m_begin_restart()
            assert not limiter.m_is_fault()
            assert not limiter.m_begin_restart()
            assert limiter.m_is_fault()
            assert limiter.m_note_good_hop() and not limiter.m_is_fault()
            now[0] = DenoiseConstants.RESTART_WINDOW_S
            assert limiter.m_begin_restart()
        except Exception:
            raise
        finally:
            pass

    def test_slow_failing_starts_become_a_fault(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Three starts that take 40 s each never fall into one minute; a rest follows them."""
        now = [0.0]
        engine = FakeDenoiseEngine()
        worker = DenoiseInferenceWorker(lambda: now[0])
        starts: list[float] = []

        def start_slowly() -> ServiceResult[bool]:
            """Fail after 40 s."""
            starts.append(now[0])
            now[0] += 40.0
            return ServiceResult.s_Err("no memory", StatusCode.ERROR, False)

        try:
            assert engine.m_start().m_is_ok()
            assert worker.m_configure(DenoiseHarness.RATE, engine).m_is_ok()
            engine.m_alive = False
            monkeypatch.setattr(engine, "m_start", start_slowly)
            hop = DenoiseHarness.s_Tone(0.01)
            for _ in range(10):
                worker.m_step_sync(hop, DenoiseHarness.HOP)
            assert starts == [0.0, 40.0, 80.0]
            assert worker.m_get_health() == DenoiseHealth.FAULT
            now[0] += DenoiseConstants.RESTART_WINDOW_S
            monkeypatch.undo()
            worker.m_step_sync(hop, DenoiseHarness.HOP)  # starts again
            worker.m_step_sync(hop, DenoiseHarness.HOP)
            assert worker.m_get_health() == DenoiseHealth.RUNNING
        except Exception:
            raise
        finally:
            worker.m_close_engine()

    def test_late_and_failed_samples_keep_their_place(self) -> None:
        """A block is as long as what is there and good; the next one is on time again."""
        try:
            ring = AlignedOutputRing(10)
            out = np.zeros(10, np.float32)
            assert ring.m_restart(0) and ring.m_begin_stream()
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 0  # nothing cleaned yet
            assert ring.m_is_missing() and ring.m_has_new_misses()
            assert not ring.m_has_new_misses()
            assert ring.m_write(np.arange(10, dtype=np.float32), True)
            assert ring.m_write(np.arange(10, 20, dtype=np.float32), True)
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 10  # the late block is skipped, not played
            assert np.array_equal(out, np.arange(10, 20, dtype=np.float32))
            assert not ring.m_is_missing()
            assert ring.m_write(np.arange(20, 25, dtype=np.float32), True)
            assert ring.m_write(np.zeros(5, np.float32), False)
            assert ring.m_advance(10)
            assert ring.m_pull(out, 10, 0) == 5
        except Exception:
            raise
        finally:
            pass

    def test_the_start_up_of_the_model_is_not_played(self) -> None:
        """What comes before first_voice stays hidden."""
        try:
            ring = AlignedOutputRing(20)
            out = np.zeros(10, np.float32)
            assert ring.m_restart(10) and ring.m_begin_stream()
            assert ring.m_write(np.arange(20, dtype=np.float32), True)
            assert ring.m_advance(10) and ring.m_pull(out, 10, 0) == 0
            assert ring.m_advance(10) and ring.m_pull(out, 10, 0) == 10
            assert out[0] == 10.0
        except Exception:
            raise
        finally:
            pass
