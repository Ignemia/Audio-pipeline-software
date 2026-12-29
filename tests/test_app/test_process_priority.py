"""The app goes before other programs, unless whoever started it chose another priority."""

import sys

import pytest

from src.app import ProcessPriority
from src.win32 import ProcessPriorityClass

IS_WINDOWS = sys.platform == "win32"
NORMAL = ProcessPriorityClass.NORMAL if IS_WINDOWS else ProcessPriority.NICE_NORMAL
HIGH = ProcessPriorityClass.HIGH if IS_WINDOWS else ProcessPriority.NICE_HIGH
LOW = 0x4000 if IS_WINDOWS else 5  # below normal
REALTIME = 0x100 if IS_WINDOWS else -20


class TestProcessPriority:
    """A stand-in for the system: the tests run beside other programs and stay behind them."""

    @pytest.fixture(autouse=True)
    def m_system(self) -> bool:
        """Start with a process of normal priority on a system that allows every change."""
        try:
            self.m_level: int = NORMAL
            self.m_asked: list[int] = []
            self.m_is_allowed: bool = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_set(self, level: int) -> bool:
        """Take the new priority, or refuse it."""
        try:
            self.m_asked.append(level)
            if self.m_is_allowed:
                self.m_level = level
            return self.m_is_allowed
        except Exception:
            raise
        finally:
            pass

    def test_normal_becomes_high_and_never_realtime(self) -> None:
        """A second start in the same process asks for nothing."""
        try:
            priority = ProcessPriority(lambda: self.m_level, self.m_set)
            assert priority.m_raise().m_get_data() is True
            assert priority.m_raise().m_get_data() is False
            assert self.m_level == HIGH and self.m_asked == [HIGH]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("level", [LOW, REALTIME])
    def test_a_priority_from_outside_stays(self, level: int) -> None:
        """Test copies of the app are started low and stay behind a running game."""
        try:
            self.m_level = level
            result = ProcessPriority(lambda: self.m_level, self.m_set).m_raise()
            assert result.m_is_ok() and result.m_get_data() is False
            assert self.m_level == level and self.m_asked == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_admitted", [False, True])
    def test_a_refusal_is_an_error(self, is_admitted: bool) -> None:
        """Also when the call succeeds and changes nothing, as in a process with a fixed class."""
        try:
            self.m_is_allowed = False
            result = ProcessPriority(
                lambda: self.m_level, lambda level: self.m_set(level) or is_admitted
            ).m_raise()
            assert result.m_is_err() and result.m_get_message() == ProcessPriority.MSG_REFUSED
        except Exception:
            raise
        finally:
            pass

    def test_no_test_can_raise_the_real_process(self) -> None:
        """Keep_Test_Priority in tests/conftest.py refuses even the priority it already has."""
        try:
            assert not ProcessPriority.s_SystemSet(ProcessPriority.s_SystemGet())
        except Exception:
            raise
        finally:
            pass
