"""M14: switching curves is never louder than the curves themselves; stops leave nothing behind."""

import threading
from typing import Any

import numpy as np
import pytest

from src.common import WorkerThread
from src.dsp_core import ServiceResult
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_designer import EqDesigner
from tests.support.eq_probe import EqProbe


class TestEqTransitions:
    """Filter hand-over, worker restarts and audition copies."""

    CHANGE_AT: int = 24000
    TOTAL: int = 48000

    @classmethod
    def c_Peak(cls, first: list[float], second: list[float], block: int) -> tuple[float, float]:
        """Peak after switching first to second, and the loudest of input and both curves."""
        try:
            noise = np.random.default_rng(3).standard_normal(cls.TOTAL) * 0.1
            source = noise.astype(np.float32)
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), first)
            blocks: list[np.ndarray] = []
            for start in range(0, cls.TOTAL, block):
                if start >= cls.CHANGE_AT > start - block:
                    assert node.m_apply_parameter_batch({"gains": second}).m_is_ok()
                blocks.append(node.m_process(source[start : start + block].copy()).copy())
            steady = [np.max(np.abs(source))]
            for gains in (first, second):
                alone = EqProbe.c_Run(EqProbe.c_Configured(list(EqProbe.BANDS_10), gains), source)
                steady.append(np.max(np.abs(alone)))
            return float(np.max(np.abs(np.concatenate(blocks)))), float(max(steady))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [128, 480, 4096])
    @pytest.mark.parametrize(
        ("first", "second"),
        [
            ([-6, 0, 12, -18, 3, 3, 6, 6, 3, 0], [-6, 0, -18, -18, 3, 3, 6, 6, 3, 0]),
            ([0, 0, 0, 0, 0, 0, -18, -18, -18, 0], [0, -18, -18, -18, 0, 0, 0, 0, 0, 0]),
            ([0, -18, -18, -18, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, -18, -18, -18, 0]),
            ([-18, 0, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0, 0, -18]),
            ([12, 0, -12, 6, 0, 18, 0, -6, 3, 9], [-12, 18, 9, -6, 12, -9, 3, 0, 18, -17]),
        ],
    )
    def test_switching_curves_does_not_bang(
        self, first: list[float], second: list[float], block: int
    ) -> None:
        """EQ-R12: no louder than the louder of the input and the two curves."""
        try:
            peak, steady = self.c_Peak(first, second, block)
            assert peak <= 1.1 * steady
        except Exception:
            raise
        finally:
            pass

    def test_a_stopped_worker_forgets_its_queue(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A request queued before the stop is not designed after the next start."""
        worker = EqDesignWorker(EqDesignSlot())
        release = threading.Event()
        try:
            designed: list[Any] = []
            busy = threading.Event()

            def slow_design(settings: Any, _sample_rate: int) -> Any:
                """Record the request and wait briefly so another one queues behind it."""
                try:
                    designed.append(settings)
                    busy.set()
                    release.wait(2.0)
                    return ServiceResult.s_Ok(settings)
                except Exception:
                    raise
                finally:
                    pass

            orig_stop = WorkerThread.m_stop

            def release_and_stop(thread: WorkerThread, timeout_s: float) -> ServiceResult[bool]:
                """Release the running design only after EqDesignWorker.m_stop cleared the queue."""
                try:
                    release.set()
                    return orig_stop(thread, timeout_s)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(slow_design))
            monkeypatch.setattr(WorkerThread, "m_stop", release_and_stop)
            settings: list[Any] = ["running", "queued"]
            assert worker.m_start().m_is_ok()
            assert worker.m_submit(settings[0], EqProbe.RATE)
            assert busy.wait(2.0)
            assert worker.m_submit(settings[1], EqProbe.RATE)
            assert worker.m_stop().m_is_ok()
            assert worker.m_start().m_is_ok()
            assert worker.m_stop().m_is_ok()
            assert designed == ["running"]
        except Exception:
            raise
        finally:
            release.set()
            worker.m_stop()

    def test_an_audition_copy_designs_nothing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """EQ-R12: the copy is made on the audio thread, so making it must not design."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [6.0] * 10)
            calls: list[int] = []

            def count_design(*_request: object) -> Any:
                """Count and refuse."""
                try:
                    calls.append(1)
                    raise AssertionError("designed while cloning")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(count_design))
            clone = node.m_create_audition_clone()
            tone = np.full(EqProbe.BLOCK, 0.1, dtype=np.float32)
            assert np.array_equal(EqProbe.c_Run(node, tone), EqProbe.c_Run(clone, tone))
            assert calls == []
        except Exception:
            raise
        finally:
            pass
