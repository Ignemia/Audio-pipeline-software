"""Process handles, thread class and COM calls."""

import subprocess
import sys

import pytest

from src.win32 import AudioThreadPriority, ComMethodCaller, GuidStruct, ProcessHandle

IS_WINDOWS = sys.platform == "win32"


class TestWindowsCalls:
    """Nothing here needs a sound or graphics device."""

    @pytest.mark.skipif(not IS_WINDOWS, reason="Windows only")
    def test_process_handle_follows_a_process(self) -> None:
        """A running process has a name; it is gone after it ended."""
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        try:
            with ProcessHandle(child.pid) as handle:
                assert handle.m_get_value() is not None and handle.m_is_running()
                assert handle.m_get_program_name() == "python.exe"
                child.communicate(b"\n", timeout=20)
                assert not handle.m_is_running()
            assert handle.m_get_value() is None and not handle.m_close()
        except Exception:
            raise
        finally:
            child.kill()

    @pytest.mark.parametrize("pid", [0, -1, 0x7FFFFFFC])
    def test_no_such_process(self, pid: int) -> None:
        """A wrong id gives a closed handle, never an error."""
        try:
            with ProcessHandle(pid) as handle:
                assert handle.m_get_value() is None and not handle.m_is_running()
                assert handle.m_get_program_name() == ""
        except Exception:
            raise
        finally:
            pass

    def test_thread_priority_is_given_back_once(self) -> None:
        """Joining twice asks Windows once; a refusal is only reported."""
        try:
            asked: list[str] = []
            left: list[int] = []
            priority = AudioThreadPriority(
                lambda task: asked.append(task) or 7, lambda handle: left.append(handle) is None
            )
            assert priority.m_raise().m_is_ok() and priority.m_raise().m_is_ok()
            assert asked == [AudioThreadPriority.TASK]
            assert priority.m_restore() and not priority.m_restore()
            assert left == [7]
            assert AudioThreadPriority(lambda _task: 0).m_raise().m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_guid_and_empty_pointer(self) -> None:
        """A GUID survives the round trip; releasing nothing does nothing."""
        try:
            text = "770aae78-f26f-4dba-a829-253c83d1b387"
            assert GuidStruct.s_FromUuidStr(text).m_to_uuid_str() == text
            assert not ComMethodCaller.s_ReleaseCom(None)
        except Exception:
            raise
        finally:
            pass
