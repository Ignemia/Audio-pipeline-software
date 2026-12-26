"""Runs test files with the pages on Dear PyGui instead of customtkinter."""

import ctypes
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tools.page_ui.page_modules import PageModules
from tools.page_ui.page_window import PageWindow


class PageLayer:
    """The stand-in modules hold for a whole process, so such tests get a process of their own.

    It has a desktop of its own as well: nobody sees its windows, and none can take the focus.
    """

    ROOT: Path = Path(__file__).resolve().parents[3]
    DESKTOP: str = "page_layer_tests"
    ALL_RIGHTS: int = 0x10000000
    LONGEST: float = 280.0  # seconds
    # the card belongs to a training of the user
    LIMITS: dict[str, str] = {
        "CUDA_VISIBLE_DEVICES": "-1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}

    @staticmethod
    def s_Hide() -> bool:
        """Put the windows of this thread on a desktop that is not shown."""
        try:
            user = ctypes.WinDLL("user32", use_last_error=True)
            user.CreateDesktopW.restype = ctypes.c_void_p
            desktop = user.CreateDesktopW(
                PageLayer.DESKTOP, None, None, 0, PageLayer.ALL_RIGHTS, None)
            if not desktop or not user.SetThreadDesktop(ctypes.c_void_p(desktop)):
                raise OSError(ctypes.get_last_error(), "no desktop for the tests")
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Main(arguments: list[str]) -> int:
        """Be the process: stand in, then run pytest."""
        try:
            PageLayer.s_Hide()
            PageModules.s_Install()
            parts: dict[str, Any] = dict(PageModules.PARTS)
            for name, part in parts.items():  # the tests look for the names of customtkinter
                if part is not PageWindow:
                    part.__name__ = name
            window: Any = PageWindow  # what the tests take from customtkinter and tkinter
            window.mainloop = lambda shown: shown.m_mainloop()
            window._window_exists = property(lambda shown: shown.m_open)
            vars(sys.modules["tkinter"])["Tk"] = type("Tk", (), {})
            return int(pytest.main(arguments))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(*arguments: str) -> str:
        """Run pytest in such a process; returns its last line, raises with all when it failed."""
        try:
            done = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("__init__.py")), *arguments,
                 "-q", "-p", "no:cacheprovider"],
                cwd=PageLayer.ROOT, env={**os.environ, **PageLayer.LIMITS}, capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=PageLayer.LONGEST,
                check=False)
            if done.returncode:
                raise AssertionError(done.stdout + done.stderr)
            return done.stdout.strip().splitlines()[-1]
        except Exception:
            raise
        finally:
            pass
