"""Keeps the windows that tests open away from the main screen and from the keyboard."""

import ctypes
import sys
from collections.abc import Callable
from typing import Any

from tools.vad_training.quiet_window import QuietWindow


class SecondScreen:
    """Test windows open on the first screen that is not the main one, if there is any.

    They stay behind other windows and never take the keyboard focus.
    """

    MARGIN: int = 40  # pixels from the screen's upper left corner

    @staticmethod
    def s_Corner() -> tuple[int, int] | None:
        """Return the upper left corner of the second screen; None with a single screen."""
        try:
            if sys.platform != "win32":
                return None
            corners: list[tuple[int, int]] = []
            long = ctypes.c_long * 4
            form = ctypes.WINFUNCTYPE(
                ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(long),
                ctypes.c_ssize_t,
            )

            def Note(_: Any, __: Any, area: Any, ___: Any) -> int:
                """Remember where a screen begins; 1 asks for the next one."""
                corners.append((int(area.contents[0]), int(area.contents[1])))
                return 1

            ctypes.windll.user32.EnumDisplayMonitors(None, None, form(Note), 0)
            others = [corner for corner in corners if corner != (0, 0)]  # the main one is at 0, 0
            return others[0] if others else None
        except (AttributeError, OSError):
            return None
        finally:
            pass

    @staticmethod
    def s_Opening(original: Callable[..., None]) -> Callable[..., None]:
        """Return a Tk constructor that puts the new window on the second screen."""
        try:
            corner = SecondScreen.s_Corner()
            place = "" if corner is None else "+{}+{}".format(
                *(value + SecondScreen.MARGIN for value in corner)
            )

            def Open(window: Any, *args: Any, **kwargs: Any) -> None:
                """Open as usual, then move before anything is drawn."""
                QuietWindow.s_Hold()
                original(window, *args, **kwargs)
                QuietWindow.s_Calm(window)
                if place:
                    window.wm_geometry(place)

            return Open
        except Exception:
            return original
        finally:
            pass
