"""Process handles, thread class and COM calls."""

import ctypes
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from src.win32 import (
    AudioThreadPriority,
    ComMethodCaller,
    GuidStruct,
    ProcessHandle,
    ProcessPowerThrottling,
)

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
                assert handle.m_get_program_name() == Path(sys.executable).name.lower()
                started = handle.m_get_start_time()
                assert started > 0
                child.communicate(b"\n", timeout=20)
                assert not handle.m_is_running() and handle.m_get_start_time() == started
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
                assert handle.m_get_program_name() == "" and handle.m_get_start_time() == 0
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

    @pytest.mark.parametrize(
        ("known", "asked", "is_ok"), [(5, [5], True), (1, [5, 1], True), (0, [5, 1], False)]
    )
    def test_timers_stay_exact_as_far_as_windows_knows_the_switch(
        self, known: int, asked: list[int], is_ok: bool
    ) -> None:
        """Windows 10 refuses the timer bit (4) and with it the call; the speed bit stays."""
        try:
            calls: list[int] = []
            throttling = ProcessPowerThrottling(
                lambda measures: calls.append(measures) is None and measures == known
            )
            assert throttling.m_forbid().m_is_ok() is is_ok
            assert calls == asked
        except Exception:
            raise
        finally:
            pass

    def test_this_system_takes_the_power_switch(self) -> None:
        """The real call: Windows accepts its layout; other systems have nothing to forbid."""
        try:
            assert ProcessPowerThrottling().m_forbid().m_is_ok()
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

    @staticmethod
    def c_FakeComObject(hresult: int) -> tuple[ctypes.c_void_p, list[tuple], list[Any]]:
        """Build a five-slot COM object with ctypes: its pointer, the calls, what to keep."""
        try:
            calls: list[tuple] = []
            factory = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
            plain = factory(ctypes.c_ulong, ctypes.c_void_p)
            valued = factory(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint)

            def slot_plain(slot: int) -> Any:
                """Record the call of a slot without arguments."""
                return plain(lambda this: calls.append((slot, this)) or 0)

            def slot_valued(slot: int) -> Any:
                """Record the call of a slot with two arguments and answer hresult."""
                return valued(
                    lambda this, first, second: calls.append((slot, this, first, second))
                    or hresult
                )

            methods = [slot_plain(0), slot_plain(1), slot_plain(2), slot_valued(3), slot_valued(4)]
            table = (ctypes.c_void_p * len(methods))(
                *[ctypes.cast(method, ctypes.c_void_p) for method in methods]
            )
            instance = ctypes.c_void_p(ctypes.addressof(table))
            pointer = ctypes.c_void_p(ctypes.addressof(instance))
            return pointer, calls, [methods, table, instance]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("hresult", [0, 1, -2147467259])
    def test_call_hr_uses_its_slot_and_passes_the_result_on(self, hresult: int) -> None:
        """Only the asked slot runs, with the object and the arguments; HRESULT comes back."""
        try:
            pointer, calls, _keep = self.c_FakeComObject(hresult)
            result = ComMethodCaller.s_CallHr(pointer, 4, [ctypes.c_int, ctypes.c_uint], [-5, 9])
            assert result == hresult
            assert calls == [(4, pointer.value, -5, 9)]
        except Exception:
            raise
        finally:
            pass

    def test_call_hr_answers_minus_one_when_it_cannot_call(self) -> None:
        """A wrong argument or an empty pointer gives -1 and calls nothing."""
        try:
            pointer, calls, _keep = self.c_FakeComObject(0)
            types = [ctypes.c_int, ctypes.c_uint]
            assert ComMethodCaller.s_CallHr(pointer, 4, types, ["text", 9]) == -1
            assert ComMethodCaller.s_CallHr(ctypes.c_void_p(0), 4, types, [1, 9]) == -1
            assert calls == []
        except Exception:
            raise
        finally:
            pass

    def test_release_calls_slot_two_once(self) -> None:
        """Release is the third slot of the table and runs exactly once."""
        try:
            pointer, calls, _keep = self.c_FakeComObject(0)
            assert ComMethodCaller.s_ReleaseCom(pointer)
            assert calls == [(2, pointer.value)]
            assert not ComMethodCaller.s_ReleaseCom(ctypes.c_void_p(0))
            assert len(calls) == 1
        except Exception:
            raise
        finally:
            pass
