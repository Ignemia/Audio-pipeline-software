"""M14: one designer at a time and nothing lost, also when a stop takes too long."""

import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np
import pytest

from src.common import WorkerThread
from src.dsp_core import DspLog, DspLogSeverity, ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_designer import EqDesigner
from src.dsp_nodes.eq.eq_node import EqNode
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from tests.support.eq_probe import EqProbe
from tests.support.recording_dsp_log_sink import RecordingDspLogSink


class TestEqDesignWorker:
    """The first design hangs until it is released; the request itself stands in for its result."""

    RATE: int = 48000
    WAIT_S: float = 5.0
    SHORT_JOIN_S: float = 0.05
    PROMPT_S: float = 1.0

    @pytest.fixture(name="hanging")
    def m_hanging(self, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
        """Replace the design; return what was designed, by which thread and how many at once."""
        try:
            guard = threading.Lock()
            state: dict[str, Any] = {
                "designed": [],
                "threads": [],
                "active": 0,
                "most_active": 0,
                "busy": threading.Event(),
                "release": threading.Event(),
            }

            def design(settings: Any, _sample_rate: int) -> ServiceResult[Any]:
                """Record the call and wait for the release."""
                try:
                    with guard:
                        state["designed"].append(settings)
                        state["threads"].append(threading.get_ident())
                        state["active"] += 1
                        state["most_active"] = max(state["most_active"], state["active"])
                    state["busy"].set()
                    assert state["release"].wait(self.WAIT_S)
                    return ServiceResult.s_Ok(settings)
                finally:
                    with guard:
                        state["active"] -= 1

            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(design))
            monkeypatch.setattr(EqConstants, "WORKER_JOIN_SECONDS", self.SHORT_JOIN_S)
            return state
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_WaitUntil(cls, slot: EqDesignSlot, expected: str) -> bool:
        """Wait until the slot holds the expected design."""
        try:
            deadline = time.monotonic() + cls.WAIT_S
            while time.monotonic() < deadline:
                if str(slot.m_read()) == expected:
                    return True
                time.sleep(0.002)
            return False
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_StopWhileBusy(cls, hanging: dict[str, Any]) -> tuple[EqDesignWorker, EqDesignSlot]:
        """A worker whose stop timed out in "running" while "queued" was waiting."""
        try:
            slot = EqDesignSlot()
            worker = EqDesignWorker(slot)
            requests: list[Any] = ["running", "queued"]
            assert worker.m_start().m_is_ok()
            assert worker.m_submit(requests[0], cls.RATE)
            assert hanging["busy"].wait(cls.WAIT_S)
            assert worker.m_submit(requests[1], cls.RATE)
            assert worker.m_stop().m_is_err() and worker.m_is_running()
            return worker, slot
        except Exception:
            raise
        finally:
            pass

    def test_restart_after_a_timed_out_stop_keeps_one_designer(
        self, hanging: dict[str, Any]
    ) -> None:
        """The hanging thread goes on with the newest request; the queued one stays forgotten."""
        try:
            worker, slot = self.c_StopWhileBusy(hanging)
            newest: Any = "newest"
            assert worker.m_start().m_is_ok()
            assert worker.m_submit(newest, self.RATE)
            time.sleep(self.SHORT_JOIN_S)
            hanging["release"].set()
            assert self.c_WaitUntil(slot, "newest")
            assert hanging["designed"] == ["running", "newest"]
            assert hanging["most_active"] == 1 and len(set(hanging["threads"])) == 1
            assert worker.m_stop().m_is_ok() and not worker.m_is_running()
        except Exception:
            raise
        finally:
            hanging["release"].set()

    def test_request_after_a_timed_out_stop_is_not_lost(self, hanging: dict[str, Any]) -> None:
        """The leaving thread designs it; once it has left, the caller designs."""
        try:
            worker, slot = self.c_StopWhileBusy(hanging)
            requests: list[Any] = ["last", "without thread"]
            assert worker.m_submit(requests[0], self.RATE)
            hanging["release"].set()
            assert self.c_WaitUntil(slot, "last")
            deadline = time.monotonic() + self.WAIT_S
            while worker.m_is_running() and time.monotonic() < deadline:
                time.sleep(0.002)
            assert not worker.m_is_running()
            assert threading.get_ident() not in hanging["threads"]
            assert worker.m_submit(requests[1], self.RATE)
            assert hanging["threads"][-1] == threading.get_ident()
            assert str(slot.m_read()) == "without thread"
            assert hanging["designed"] == ["running", "last", "without thread"]
            assert hanging["most_active"] == 1
        except Exception:
            raise
        finally:
            hanging["release"].set()

    def test_an_idle_thread_stops_promptly_and_starts_again(self) -> None:
        """The sleeping thread is woken by the stop, not by the end of the waiting time."""
        try:
            worker = EqDesignWorker(EqDesignSlot())
            for _ in range(3):
                assert worker.m_start().m_is_ok() and worker.m_start().m_is_ok()
                time.sleep(0.02)
                began = time.monotonic()
                assert worker.m_stop().m_is_ok() and worker.m_stop().m_is_ok()
                assert time.monotonic() - began < self.PROMPT_S
                assert not worker.m_is_running()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Refuse(*_request: object) -> ServiceResult[Any]:
        """A design that fails."""
        try:
            return ServiceResult.s_Err("no filter for this", StatusCode.CONFLICT)
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_design_is_logged_and_the_old_curve_stays(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The sound does not change, the log says why, and the report returns the code."""
        sink = RecordingDspLogSink()
        try:
            noise = np.random.default_rng(8).uniform(-0.5, 0.5, 4800).astype(np.float32)
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [9.0] * 10)
            wet = EqProbe.c_Run(node, noise)
            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(self.c_Refuse))
            DspLog.s_InstallSink(sink)
            assert node.m_apply_parameter_batch({"gains": [-9.0] * 10}).m_is_ok()
            assert node.m_reset()
            np.testing.assert_array_equal(EqProbe.c_Run(node, noise), wet)
            logged = [(entry[0], entry[2]) for entry in sink.m_entries]
            assert (DspLogSeverity.ERROR, "no filter for this") in logged
            report = node.m_get_response_curve()
            assert report.m_is_err()
            assert report.m_get_code() == StatusCode.CONFLICT
        except Exception:
            raise
        finally:
            DspLog.s_InstallSink(None)

    def test_a_thread_that_cannot_start_leaves_the_request_to_the_caller(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The request queued meanwhile is designed here, and so are all later ones."""
        try:
            slot = EqDesignSlot()
            worker = EqDesignWorker(slot)
            requests: list[Any] = ["left over", "later"]

            def refuse(
                _thread: WorkerThread, prepare: Callable[[], object]
            ) -> ServiceResult[bool]:
                """Open the queue, let a request in, then report that no thread started."""
                try:
                    prepare()
                    assert worker.m_submit(requests[0], self.RATE)
                    assert slot.m_read() is None
                    return ServiceResult.s_Err("no thread", StatusCode.ERROR, False)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(
                EqDesigner,
                "s_Design",
                staticmethod(lambda settings, _rate: ServiceResult.s_Ok(settings)),
            )
            monkeypatch.setattr(WorkerThread, "m_start", refuse)
            started = worker.m_start()
            assert started.m_is_err()
            assert started.m_get_code() == StatusCode.ERROR
            assert str(slot.m_read()) == "left over"
            assert worker.m_submit(requests[1], self.RATE)
            assert str(slot.m_read()) == "later"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("threaded", [False, True])
    def test_a_failed_design_is_tried_again(
        self, monkeypatch: pytest.MonkeyPatch, threaded: bool
    ) -> None:
        """The same settings are designed again after a failure, but not after a success."""
        try:
            node = EqNode()
            if threaded:
                assert node.m_start_async_worker().m_is_ok()
            original = EqDesigner.s_Design
            calls: list[bool] = []
            finished = threading.Semaphore(0)

            def design(settings: Any, sample_rate: int) -> ServiceResult[Any]:
                """Refuse the first design only."""
                try:
                    calls.append(True)
                    if len(calls) == 1:
                        return ServiceResult.s_Err("no design", StatusCode.ERROR)
                    return original(settings, sample_rate)
                finally:
                    finished.release()

            monkeypatch.setattr(EqDesigner, "s_Design", staticmethod(design))
            assert node.m_set_parameter(EqParamKeys.OUT_GAIN, 3.0).m_is_ok()
            assert finished.acquire(timeout=self.WAIT_S)
            deadline = time.monotonic() + self.WAIT_S
            while not node.m_on_parameters_changed() and time.monotonic() < deadline:
                time.sleep(0.002)  # the thread may still be noting the failure
            assert finished.acquire(timeout=self.WAIT_S)
            assert node.m_stop_async_worker().m_is_ok() or not threaded
            repeated = len(calls)
            assert repeated >= 2
            assert not node.m_on_parameters_changed()
            assert len(calls) == repeated
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()
