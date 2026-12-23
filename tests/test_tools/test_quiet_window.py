"""The training window and its programs never come before what somebody is doing."""

import ctypes
import subprocess
import sys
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
            user = ctypes.windll.user32
            user.GetForegroundWindow.restype = ctypes.c_void_p
            user.GetAncestor.restype = ctypes.c_void_p
            window = ui.CTk()
            QuietWindow.s_Calm(window)

            def Look() -> bool:
                """Whether the window is shown but not the active one."""
                own = user.GetAncestor(ctypes.c_void_p(window.winfo_id()), 2)
                return bool(window.winfo_viewable()) and own != user.GetForegroundWindow()

            seen: list[bool] = []
            window.after(250, lambda: seen.append(Look()))
            window.after(300, window.withdraw)
            window.after(350, window.deiconify)
            window.after(600, lambda: seen.append(Look()))
            window.after(650, window.destroy)
            window.mainloop()
            assert seen == [True, True]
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
