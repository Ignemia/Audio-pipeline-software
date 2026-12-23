"""Windows that never disturb what somebody is doing on the computer."""

import subprocess
from typing import Any


class QuietWindow:
    """Opens windows behind all others, without the keyboard or the mouse; programs get less time.

    On Windows, tkinter puts a window in front and gives it the keyboard with deiconify, which
    customtkinter calls for every new window. A click on the window or on its button in the task
    bar brings it to the front as usual.
    """

    # programs started with these flags have no console and give way to everything else
    BACKGROUND: int = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0
    )

    @staticmethod
    def s_Calm(window: Any) -> bool:
        """Let a new tkinter window appear quietly from now on; call it before it is shown."""
        try:
            window.deiconify = lambda: QuietWindow.s_Show(window)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Show(window: Any) -> bool:
        """Show a hidden window behind all others."""
        try:
            window.wm_state("normal")  # shows without activating, unlike deiconify
            window.lower()
            return True
        except Exception:
            raise
        finally:
            pass
