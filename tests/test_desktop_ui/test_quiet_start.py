"""A window appears without disturbing, and can be used as usual afterwards."""

import ctypes
import sys
from collections.abc import Iterator
from ctypes import wintypes
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.quiet_start import QuietStart

pytest.importorskip("dearpygui")
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestQuietStart:
    """Checked with another window of the same thread that is in use."""

    @staticmethod
    def c_User() -> Any:
        """Return the Windows calls with their types."""
        try:
            user = ctypes.WinDLL("user32")
            for name in ("GetActiveWindow", "GetWindow", "GetTopWindow"):
                getattr(user, name).restype = ctypes.c_void_p
            user.CreateWindowExW.restype = ctypes.c_void_p
            return user
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Used(cls) -> int:
        """Return a plain window that is in use."""
        try:
            user = cls.c_User()
            own = user.CreateWindowExW(
                0, "STATIC", "in use", 0x10CF0000, 0, 0, 300, 200, None, None, None, None)
            user.SetActiveWindow(ctypes.c_void_p(own))
            assert own and user.GetActiveWindow() == own
            return int(own)
        except Exception:
            raise
        finally:
            pass

    def test_does_not_activate(self) -> None:
        """The other window stays active and in front; the new one is visible and in place."""
        user, own = self.c_User(), self.c_Used()
        try:
            seen: dict[str, Any] = {}
            loop = DesktopLoop()

            def Steps(script: DesktopScript) -> Iterator[None]:
                """Look at both windows, then use the new one."""
                handle, place = script.m_loop.m_handle, wintypes.RECT()
                yield
                user.GetWindowRect(ctypes.c_void_p(handle), ctypes.byref(place))
                seen.update(handle=handle, active=user.GetActiveWindow(),
                            left=place.left,
                            visible=user.IsWindowVisible(ctypes.c_void_p(handle)))
                order, one = [], user.GetTopWindow(None)
                while one:
                    order.append(one)
                    one = user.GetWindow(ctypes.c_void_p(one), 2)  # the next one behind it
                seen["behind"] = order.index(handle) > order.index(own)
                user.SetActiveWindow(ctypes.c_void_p(handle))
                seen["later"] = user.GetActiveWindow() == handle
                yield

            script = DesktopScript(loop, Steps)
            assert loop.m_run("quiet", (400, 300), lambda: True) == 0 and script.m_check()
            assert seen["active"] == own, "the window took the focus"
            assert seen["behind"], "the window came to the front"
            assert seen["visible"] and seen["left"] == DesktopLoop.PLACE[0]
            assert loop.m_refused > 0, "Dear PyGui did not try: the hook is not needed any more"
            assert seen["later"], "it can be used like any other window"
            assert not user.IsWindow(ctypes.c_void_p(seen["handle"])), "it is really closed"
        except Exception:
            raise
        finally:
            user.DestroyWindow(ctypes.c_void_p(own))

    def test_nothing_without_a_window(self) -> None:
        """A window that was not made is an error, and the hook is gone again."""
        try:
            with pytest.raises(RuntimeError):
                QuietStart.s_Show(lambda: 0, (0, 0))
            own = self.c_Used()  # another window can be activated again
            self.c_User().DestroyWindow(ctypes.c_void_p(own))
        except Exception:
            raise
        finally:
            pass
