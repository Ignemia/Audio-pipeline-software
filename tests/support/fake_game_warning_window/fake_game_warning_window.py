"""Warning window without a screen."""

from collections.abc import Callable
from typing import Any

from src.dsp_core import ServiceResult


class FakeGameWarningWindow:
    """Records messages; a test presses a button through m_press."""

    def __init__(self) -> None:
        """Start closed."""
        try:
            self.m_messages: list[str] = []
            self.m_is_open: bool = False
            self.m_on_action: Callable[[Any], bool] | None = None
        except Exception:
            raise
        finally:
            pass

    def m_show(self, message: str, on_action: Callable[[Any], bool]) -> ServiceResult[bool]:
        """Open."""
        try:
            self.m_messages.append(message)
            self.m_is_open = True
            self.m_on_action = on_action
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close."""
        try:
            self.m_is_open = False
            return True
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
