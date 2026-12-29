"""Warning window without a screen."""

from collections.abc import Callable
from typing import Any

from src.dsp_core import ServiceResult, StatusCode


class FakeGameWarningWindow:
    """Counts the openings; a test presses a button through m_press."""

    def __init__(self, open_fails: bool = False) -> None:
        """Start closed; open_fails = no window can be shown, like a refused Windows call."""
        try:
            self.m_open_fails: bool = open_fails
            self.m_shown_count: int = 0
            self.m_is_open: bool = False
            self.m_on_action: Callable[[Any], bool] | None = None
        except Exception:
            raise
        finally:
            pass

    def m_show(self, on_action: Callable[[Any], bool]) -> ServiceResult[bool]:
        """Open, unless opening is set to fail."""
        try:
            self.m_shown_count += 1
            if self.m_open_fails:
                return ServiceResult.s_Err("no window", StatusCode.ERROR, False)
            self.m_is_open = True
            self.m_on_action = on_action
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close without calling on_action; True when a window was open."""
        try:
            was_open, self.m_is_open = self.m_is_open, False
            return was_open
        except Exception:
            raise
        finally:
            pass

    def m_press(self, action: Any) -> bool:
        """Press a button of the open window."""
        try:
            assert self.m_is_open and self.m_on_action is not None
            return self.m_on_action(action)
        except Exception:
            raise
        finally:
            pass
