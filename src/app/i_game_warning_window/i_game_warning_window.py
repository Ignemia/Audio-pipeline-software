"""What the warning service needs from a window."""

from collections.abc import Callable
from typing import Protocol

from src.app.enums import GameWarningAction
from src.dsp_core import ServiceResult


class IGameWarningWindow(Protocol):
    """A window that can open with a message and close."""

    def m_show(
        self, message: str, on_action: Callable[[GameWarningAction], bool]
    ) -> ServiceResult[bool]:
        """Open."""
        try:
            raise NotImplementedError(f"{message}: {on_action}")
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close."""
        try:
            raise NotImplementedError
        except Exception:
            raise
        finally:
            pass
