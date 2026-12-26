"""M14: one designer at a time and nothing lost, also when a stop takes too long."""

import threading
import time
from typing import Any

import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_design_slot import EqDesignSlot
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_designer import EqDesigner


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
