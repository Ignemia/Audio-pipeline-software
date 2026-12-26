"""The training window and its programs never come before what somebody is doing."""

import ctypes
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.training_run_queue.utils import Queue_Spawn

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestQuietWindow:
    """Focus, order of the windows and the share of the processor."""

    BELOW_NORMAL: int = 0x4000

    def test_opening_takes_no_focus(self) -> None:
        """A new window is visible, but not the active one, also when shown again."""
        try:
            ui: Any = pytest.importorskip("customtkinter")
            user = ctypes.WinDLL("user32")
            for name in ("GetForegroundWindow", "GetActiveWindow", "GetAncestor"):
                getattr(user, name).restype = ctypes.c_void_p
            QuietWindow.s_Release()
            assert QuietWindow.s_Hold() and QuietWindow.s_Hold(), "twice is the same as once"
            window = ui.CTk()
            QuietWindow.s_Calm(window)
            seen: list[tuple[bool, bool]] = []

            def Look(ask: bool = False) -> None:
                """Note whether the window is shown, and whether it is the active one."""
                own = user.GetAncestor(ctypes.c_void_p(window.winfo_id()), 2)
                if ask:
                    user.SetActiveWindow(ctypes.c_void_p(own))
                active = own in (user.GetForegroundWindow(), user.GetActiveWindow())
                seen.append((bool(window.winfo_viewable()), active))

            window.after(250, Look)
            window.after(300, window.withdraw)
            window.after(350, window.deiconify)
            window.after(600, Look)
            window.after(650, lambda: Look(True))
            window.after(700, window.destroy)
            window.mainloop()
            assert seen[:2] == [(True, False)] * 2, "it opens behind"
            assert seen[2] == (True, True), "later it can be used like any other window"
            assert not QuietWindow.s_Release(), "it ended by itself"
        except Exception:
            raise
        finally:
            pass

    def test_training_gives_way(self, tmp_path: Path) -> None:
        """A program that the queue starts has a lower priority than games and other programs."""
        try:
            code = (
                "import ctypes; k = ctypes.windll.kernel32; "
                "print(k.GetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess())))"
            )
            path = tmp_path / "log.txt"
            with open(path, "wb") as log:
                assert Queue_Spawn([sys.executable, "-c", code], tmp_path, log).wait(30) == 0
            assert int(path.read_text()) == self.BELOW_NORMAL
            assert QuietWindow.BACKGROUND & subprocess.CREATE_NO_WINDOW
        except Exception:
            raise
        finally:
            pass

    def test_opens_at_a_later_try(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Tk's start files cannot be read twice; then they can; never means an error."""
        try:
            monkeypatch.setattr(QuietWindow, "WAIT_SECONDS", 0.0)
            tried: list[int] = []

            def Make() -> str:
                """Fail at first."""
                tried.append(1)
                if len(tried) < 3:
                    raise tk.TclError("Can't find a usable tk.tcl")
                return "window"

            assert QuietWindow.s_Open(Make) == "window" and len(tried) == 3
            tried.clear()
            with monkeypatch.context() as patch:
                patch.setattr(QuietWindow, "TRIES", 2)
                with pytest.raises(tk.TclError):
                    QuietWindow.s_Open(Make)
        except Exception:
            raise
        finally:
            pass
