"""GameWarningWindow: a real window for a moment, without taking the keyboard."""

import ctypes
import os
import sys
import threading
from unittest.mock import MagicMock

import pytest

from src.app import (
    GameWarningAction,
    GameWarningConstants,
    GameWarningMessageHandler,
    GameWarningPainter,
    GameWarningThemeConstants,
    GameWarningWindow,
)
from src.diagnostics import RuntimeLog
from src.win32 import GlobalHotkeyListener


@pytest.mark.skipif(sys.platform != "win32", reason="native Windows window")
class TestGameWarningWindow:
    """Opened hidden and without the hotkeys, so nothing on the machine is disturbed."""

    MODULE: str = "src.app.game_warning_window.game_warning_window"
    WAIT_S: float = 60.0
    HIDDEN: int = 0
    SHOWN_WITHOUT_ACTIVATING: int = 4
    APP_SHOWS_WITH: int = GameWarningWindow.SHOW_WITHOUT_FOCUS  # before a test hides it

    EXTENDED_STYLE: int = -20
    NEVER_ACTIVATE: int = 0x08000000
    MESSAGE_MOUSE_ACTIVATE: int = 0x0021
    MESSAGE_COMMAND: int = 0x0111
    MESSAGE_MOUSE_UP: int = 0x0202

    @pytest.fixture(autouse=True)
    def m_prepare(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """No global hotkeys and nothing on the screen during tests."""
        try:
            monkeypatch.setattr(GameWarningWindow, "SHOW_WITHOUT_FOCUS", self.HIDDEN)
            monkeypatch.setattr(GlobalHotkeyListener, "m_start", lambda _: True)
            self.m_seen: list[GameWarningAction] = []
            self.m_done: threading.Event = threading.Event()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_choose(self, action: GameWarningAction) -> bool:
        """Record the choice."""
        try:
            self.m_seen.append(action)
            self.m_done.set()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Find() -> int:
        """The open warning window of this process, or 0.

        The running app shows the same window; a test must never press a button in that one.
        """
        try:
            if sys.platform != "win32":
                return 0
            user = ctypes.WinDLL("user32")
            user.FindWindowExW.restype = ctypes.c_void_p
            name, title = GameWarningWindow.CLASS_NAME, GameWarningConstants.TITLE
            handle = 0
            while handle := int(
                user.FindWindowExW(None, ctypes.c_void_p(handle), name, title) or 0
            ):
                owner = ctypes.c_ulong(0)
                user.GetWindowThreadProcessId(ctypes.c_void_p(handle), ctypes.byref(owner))
                if owner.value == os.getpid():
                    return handle
            return 0
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_WaitClosed() -> bool:
        """True once the window's thread has ended."""
        try:
            for thread in threading.enumerate():
                if thread.name == GameWarningConstants.WINDOW_THREAD_NAME:
                    thread.join(5.0)
            return TestGameWarningWindow.s_Find() == 0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("index", range(len(GameWarningConstants.BUTTONS)))
    def test_a_button_closes_the_window_and_reports_its_action(self, index: int) -> None:
        """Each button gives its own action, once."""
        try:
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            if sys.platform == "win32":
                handle = ctypes.c_void_p(self.s_Find())
                button = GameWarningMessageHandler.FIRST_BUTTON_ID + index
                ctypes.WinDLL("user32").PostMessageW(handle, self.MESSAGE_COMMAND, button, 0)
            assert self.m_done.wait(5.0)
            assert self.s_WaitClosed()
            assert self.m_seen == [GameWarningConstants.BUTTONS[index].m_action]
            assert not window.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_a_hotkey_presses_its_button_and_only_ours_are_named(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The hotkeys are the only answer that does not leave the game."""
        window = GameWarningWindow()
        try:
            dismiss, switch, never = GameWarningConstants.BUTTONS
            listener, log_warning = MagicMock(), MagicMock()
            listener.m_get_registered.return_value = frozenset(
                {dismiss.m_get_key_code(), switch.m_get_key_code()}
            )
            build_listener = MagicMock(return_value=listener)
            painters: list[GameWarningPainter] = []

            def build_painter(scale: float) -> GameWarningPainter:
                """Keep the painter that the window draws with."""
                try:
                    painters.append(GameWarningPainter(scale))
                    return painters[0]
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(f"{self.MODULE}.GlobalHotkeyListener", build_listener)
            monkeypatch.setattr(f"{self.MODULE}.GameWarningPainter", build_painter)
            monkeypatch.setattr(RuntimeLog, "s_Warning", log_warning)
            monkeypatch.setattr(GameWarningConstants, "WINDOW_READY_TIMEOUT_S", self.WAIT_S)
            assert window.m_show(self.m_choose).m_is_ok()
            listener.m_start.assert_called_once_with()
            assert [painters[0].m_get_hotkey_label(button) for button in (dismiss, switch)] == [
                dismiss.m_get_hotkey_label(),
                switch.m_get_hotkey_label(),
            ]
            assert painters[0].m_get_hotkey_label(never) == ""
            message = str(log_warning.call_args.args[0])
            assert message.endswith(f"not available: {never.m_get_hotkey_label()}")
            commands = build_listener.call_args.args[1]
            assert list(commands) == [
                button.m_get_key_code() for button in GameWarningConstants.BUTTONS
            ]
            assert commands[switch.m_get_key_code()]()
            assert self.m_done.wait(self.WAIT_S)
            assert self.m_seen == [GameWarningAction.SMALLER_MODEL]
        except Exception:
            raise
        finally:
            window.m_close()
            assert self.s_WaitClosed()

    def test_a_warning_of_another_process_is_not_found(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The user's own warning has the same class and title."""
        try:
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            assert self.s_Find() != 0
            with monkeypatch.context() as patch:
                patch.setattr(os, "getpid", lambda: 0)  # as if the window were not ours
                assert self.s_Find() == 0
            assert window.m_close() and self.s_WaitClosed()
        except Exception:
            raise
        finally:
            pass

    def test_a_click_on_the_right_button_switches_the_model(self) -> None:
        """Click positions follow the drawing; a click beside the buttons does nothing."""
        try:
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            if sys.platform == "win32":
                user = ctypes.WinDLL("user32")
                handle = ctypes.c_void_p(self.s_Find())
                scale = user.GetDpiForWindow(handle) / 96.0
                boxes = GameWarningThemeConstants.BUTTON_BOXES
                left, top, width, height = boxes[GameWarningAction.SMALLER_MODEL]
                for x, y in ((5, 5), (left + width // 2, top + height // 2)):
                    place = round(y * scale) << 16 | round(x * scale)
                    user.PostMessageW(handle, self.MESSAGE_MOUSE_UP, 0, place)
            assert self.m_done.wait(5.0) and self.s_WaitClosed()
            assert self.m_seen == [GameWarningAction.SMALLER_MODEL]
        except Exception:
            raise
        finally:
            pass

    def test_it_dismisses_itself_when_the_countdown_ends(self) -> None:
        """Nobody has to leave the game to get rid of it."""
        try:
            assert GameWarningConstants.AUTO_DISMISS_S == 30.0
            assert GameWarningWindow(0.4).m_show(self.m_choose).m_is_ok()
            assert self.m_done.wait(5.0) and self.s_WaitClosed()
            assert self.m_seen == [GameWarningAction.DISMISS]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("scale", [1.0, 1.5])
    def test_layout_and_drawing(self, scale: float) -> None:
        """Dismiss and switch share a line above the long button, at any screen scaling."""
        try:
            painter = GameWarningPainter(scale)
            dismiss, switch, never = GameWarningThemeConstants.BUTTON_BOXES.values()
            assert dismiss[1] == switch[1] < never[1]
            assert never[2] == switch[0] + switch[2] - dismiss[0]
            assert painter.m_get_size() == (round(440 * scale), round(240 * scale))
            for action, (left, top, _, _) in GameWarningThemeConstants.BUTTON_BOXES.items():
                place = (round((left + 4) * scale), round((top + 4) * scale))
                assert painter.m_find_button(*place) == action
            assert painter.m_find_button(1, 1) is None
            first, second, _ = GameWarningConstants.BUTTONS
            assert "30" in painter.s_Label(first, 30) and "30" not in painter.s_Label(second, 30)
            if sys.platform == "win32":
                graphics = ctypes.WinDLL("gdi32")
                graphics.CreateCompatibleDC.restype = ctypes.c_void_p
                canvas = graphics.CreateCompatibleDC(None)
                assert painter.m_paint(canvas, 30, GameWarningAction.SMALLER_MODEL)
                graphics.DeleteDC(ctypes.c_void_p(canvas))
            assert painter.m_close() and not painter.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_dismiss_fills_the_line_when_no_smaller_model_is_offered(self) -> None:
        """A missing button leaves neither a gap nor a place to click."""
        try:
            painter = GameWarningPainter()
            painter.m_set_offered(
                frozenset({GameWarningAction.DISMISS, GameWarningAction.NEVER_AGAIN})
            )
            boxes = painter.m_get_boxes()
            assert set(boxes) == {GameWarningAction.DISMISS, GameWarningAction.NEVER_AGAIN}
            left, top, width, _ = boxes[GameWarningAction.DISMISS]
            assert width == boxes[GameWarningAction.NEVER_AGAIN][2]
            assert painter.m_find_button(left + width - 4, top + 4) == GameWarningAction.DISMISS
            painter.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_closing_it_is_not_a_choice(self) -> None:
        """The app closes the window when the game ends; no action runs."""
        try:
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            assert window.m_close() and not window.m_close()
            assert self.s_WaitClosed()
            assert self.m_seen == []
        except Exception:
            raise
        finally:
            pass

    def test_a_test_shows_nothing(self) -> None:
        """The window works, but nobody at the computer sees it."""
        try:
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            if sys.platform == "win32":
                found = self.s_Find()
                assert found != 0
                assert not ctypes.WinDLL("user32").IsWindowVisible(ctypes.c_void_p(found))
            assert window.m_close() and self.s_WaitClosed()
        except Exception:
            raise
        finally:
            pass

    def test_it_never_takes_the_keyboard(self) -> None:
        """A full-screen game minimizes when it loses the focus, to a click just the same."""
        try:
            assert self.APP_SHOWS_WITH == self.SHOWN_WITHOUT_ACTIVATING
            window = GameWarningWindow()
            assert window.m_show(self.m_choose).m_is_ok()
            if sys.platform == "win32":
                user = ctypes.WinDLL("user32")
                user.GetForegroundWindow.restype = ctypes.c_void_p
                user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
                user.SendMessageW.restype = ctypes.c_ssize_t
                found = self.s_Find()
                assert found != 0
                assert user.GetForegroundWindow() != found
                handle = ctypes.c_void_p(found)
                assert user.GetWindowLongPtrW(handle, self.EXTENDED_STYLE) & self.NEVER_ACTIVATE
                answer = user.SendMessageW(handle, self.MESSAGE_MOUSE_ACTIVATE, 0, 0)
                assert answer == GameWarningMessageHandler.CLICK_WITHOUT_FOCUS == 3
            assert window.m_close() and self.s_WaitClosed()
        except Exception:
            raise
        finally:
            pass
