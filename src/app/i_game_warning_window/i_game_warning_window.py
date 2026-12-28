"""What the warning service needs from a window."""

from collections.abc import Callable
from typing import Protocol

from src.app.enums import GameWarningAction
from src.dsp_core import ServiceResult


class IGameWarningWindow(Protocol):
    """A window that can open with the warning and close."""

    def m_show(self, on_action: Callable[[GameWarningAction], bool]) -> ServiceResult[bool]:
        """Open the window.

        An OK result means the window is visible. on_action then runs at most once, on the
        window's thread, after a button, a hotkey or the countdown; m_close never calls it.
        """
        try:
            raise NotImplementedError(f"{on_action}")
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close the window without calling on_action; True when a window was open."""
        try:
            raise NotImplementedError
        except Exception:
            raise
        finally:
            pass
