"""The restart limit and the aligned output of the denoise worker, without a thread."""

import numpy as np

from src.dsp_nodes.denoise import DenoiseConstants
from src.dsp_nodes.denoise.aligned_output_ring import AlignedOutputRing
from src.dsp_nodes.denoise.engine_restart_limiter import EngineRestartLimiter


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
