"""GpuSchedulingPriority: what Windows really applied is reported, never assumed."""

import sys
from typing import Any

import pytest

from tests.support.fake_gpu_priority_api import FakeGpuPriorityApi
from tests.support.milestone_plan_loader import MilestonePlanLoader

NORMAL = 2
HIGH = 4
REALTIME = 5


class TestGpuSchedulingPriority:
    """Scripted Windows calls, plus one harmless call on this process."""

    @staticmethod
    def c_Class() -> Any:
        """Return the planned class or skip."""
        try:
            return MilestonePlanLoader.s_Require(
                "M16", "src.dsp_inference", "GpuSchedulingPriority"
            )
        except Exception:
            raise
        finally:
            pass

    def test_priority_applied_or_reported(self) -> None:
        """High when on, Normal when off, an error when Windows refuses or ignores it."""
        try:
            api = FakeGpuPriorityApi()
            priority = self.c_Class()(setter=api.m_set, getter=api.m_get)
            assert priority.m_apply(True, 77).m_is_ok() and api.m_get(77) == HIGH
            assert priority.m_apply(False, 77).m_is_ok() and api.m_get(77) == NORMAL
            for broken in (FakeGpuPriorityApi(refuse=True), FakeGpuPriorityApi(ignore=True)):
                priority = self.c_Class()(setter=broken.m_set, getter=broken.m_get)
                refused = priority.m_apply(True, 77)
                assert refused.m_is_err() and "your game goes first" in refused.m_get_message()
                assert broken.m_get(77) == NORMAL
                assert REALTIME not in broken.m_requested
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows scheduler")
    def test_this_process(self) -> None:
        """The real call reads back what it set, and is undone afterwards."""
        priority = self.c_Class()()
        try:
            this = priority.THIS_PROCESS
            applied = priority.m_apply(True)
            assert priority.s_WindowsGet(this) == (HIGH if applied.m_is_ok() else NORMAL)
            assert priority.m_apply(False).m_is_ok() and priority.s_WindowsGet(this) == NORMAL
        except Exception:
            raise
        finally:
            pass
