"""M14: switching curves is never louder than the curves themselves; stops leave nothing behind."""

import threading
from typing import Any

import numpy as np
import pytest

from src.common import WorkerThread
from src.dsp_core import ServiceResult
from src.dsp_nodes.eq.eq_constants import EqConstants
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

    @staticmethod
    def c_OneBand(gain_db: float) -> list[float]:
        """Flat but for the 1 kHz band."""
        try:
            return [gain_db if band == 5 else 0.0 for band in range(len(EqProbe.BANDS_10))]
        except Exception:
            raise
        finally:
            pass

    def test_dragging_a_slider_ends_on_the_last_curve(self) -> None:
        """EQ-R12: a change in every block, also during a switch, neither bangs nor gets lost."""
        try:
            noise = np.random.default_rng(5).standard_normal(self.TOTAL + self.CHANGE_AT) * 0.1
            source = noise.astype(np.float32)
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(0.0))
            blocks: list[np.ndarray] = []
            last = 0.0
            for start in range(0, source.shape[0], EqProbe.BLOCK):
                if start < self.TOTAL:  # one second of dragging, then half a second to settle
                    last = 18.0 * float(np.sin(start / 5000.0))
                    batch = {"gains": self.c_OneBand(last)}
                    assert node.m_apply_parameter_batch(batch).m_is_ok()
                blocks.append(node.m_process(source[start : start + EqProbe.BLOCK].copy()).copy())
            out = np.concatenate(blocks)
            loudest, expected = (
                EqProbe.c_Run(
                    EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(gain)), source
                )
                for gain in (18.0, last)
            )
            assert np.max(np.abs(out)) <= 1.1 * np.max(np.abs(loudest))
            tail = EqProbe.RATE // 10
            np.testing.assert_allclose(out[-tail:], expected[-tail:], atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_a_reset_during_a_switch_leaves_the_new_curve(self) -> None:
        """EQ-R12: reset in mid-fade, the next audio is that of a fresh node with the new curve."""
        try:
            tone = np.random.default_rng(6).uniform(-0.3, 0.3, 4800).astype(np.float32)
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(-12.0))
            EqProbe.c_Run(node, tone)
            assert node.m_apply_parameter_batch({"gains": self.c_OneBand(12.0)}).m_is_ok()
            mid_fade_ms = EqConstants.WARMUP_MS + EqConstants.CROSSFADE_MS / 2.0
            EqProbe.c_Run(node, tone[: int(mid_fade_ms * EqProbe.RATE / 1000.0)])
            assert node.m_reset()
            fresh = EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(12.0))
            np.testing.assert_array_equal(EqProbe.c_Run(node, tone), EqProbe.c_Run(fresh, tone))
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

    def test_stopping_the_worker_designs_what_it_had_not_reached(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A change still waiting at the stop is heard afterwards."""
        node = EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(0.0))
        release = threading.Event()
        try:
            busy = threading.Event()
            original_design = EqDesigner.s_Design
            original_stop = WorkerThread.m_stop

            def held_design(settings: Any, sample_rate: int) -> Any:
                """Hold the first design until the stop."""
                try:
                    busy.set()
                    release.wait(5.0)
                    return original_design(settings, sample_rate)
                except Exception:
                    raise
                finally:
                    pass

            def release_and_stop(thread: WorkerThread, timeout_s: float) -> ServiceResult[bool]:
                """Release it only after the queue was dropped."""
                try:
                    release.set()
                    return original_stop(thread, timeout_s)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(held_design))
            monkeypatch.setattr(WorkerThread, "m_stop", release_and_stop)
            assert node.m_start_async_worker().m_is_ok()
            assert node.m_apply_parameter_batch({"gains": self.c_OneBand(6.0)}).m_is_ok()
            assert busy.wait(5.0)
            assert node.m_apply_parameter_batch({"gains": self.c_OneBand(-12.0)}).m_is_ok()
            assert node.m_stop_async_worker().m_is_ok()
            assert not node.m_is_async_worker_running()
            assert node.m_reset()
            tone = np.random.default_rng(9).uniform(-0.3, 0.3, 4800).astype(np.float32)
            EqProbe.c_Run(node, tone)  # take the newest design and finish a fade
            assert node.m_reset()
            expected = EqProbe.c_Configured(list(EqProbe.BANDS_10), self.c_OneBand(-12.0))
            np.testing.assert_allclose(
                EqProbe.c_Run(node, tone), EqProbe.c_Run(expected, tone), atol=1e-6
            )
        except Exception:
            raise
        finally:
            release.set()
            node.m_stop_async_worker()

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
