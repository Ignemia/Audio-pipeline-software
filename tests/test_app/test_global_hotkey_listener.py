"""GlobalHotkeyListener against a user32 stand-in: the keys, their actions, the release."""

import ctypes
import sys
import threading
from functools import partial

import pytest

from src.app import (
    GameWarningAction,
    GameWarningButton,
    GameWarningConstants,
    GameWarningPainter,
)
from src.win32 import GlobalHotkeyListener, WindowMessage
from tests.support.fake_hotkey_library import FakeHotkeyLibrary


class TestGlobalHotkeyListener:
    """No real key is registered."""

    OTHER_MESSAGE: int = 0x0100  # a plain key press

    def test_keys_run_their_own_action_and_are_given_back(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """F10 runs only its action, another message runs none, stop releases all three."""
        fake = FakeHotkeyLibrary()
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(ctypes, "WinDLL", fake.m_library, raising=False)
        keys = [button.m_get_key_code() for button in GameWarningConstants.BUTTONS]
        ran: list[int] = []
        smaller_ran = threading.Event()

        def record(key: int) -> bool:
            """Note which action ran."""
            ran.append(key)
            smaller_ran.set()
            return True

        listener = GlobalHotkeyListener(
            GameWarningButton.HOTKEY_MODIFIERS,
            {key: partial(record, key) for key in keys},
            GameWarningConstants.HOTKEY_THREAD_NAME,
            GameWarningConstants.HOTKEY_READY_TIMEOUT_S,
        )
        try:
            assert listener.m_start()
            modifiers = GameWarningButton.HOTKEY_MODIFIERS
            assert fake.m_registered == [(key, modifiers, key) for key in keys]
            fake.m_post(self.OTHER_MESSAGE, keys[1])
            fake.m_post(WindowMessage.HOTKEY, keys[1])
            assert smaller_ran.wait(10.0)
            threads = [
                thread
                for thread in threading.enumerate()
                if thread.name == GameWarningConstants.HOTKEY_THREAD_NAME
            ]
            assert listener.m_stop()
            for thread in threads:
                thread.join(10.0)
            assert ran == [keys[1]]
            assert fake.m_released == keys
        except Exception:
            raise
        finally:
            listener.m_stop()

    def test_a_key_another_program_owns_is_not_reported_as_ours(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The warning must not name a hotkey that does nothing."""
        painter = GameWarningPainter()  # before user32 is replaced: it loads GDI+
        fake = FakeHotkeyLibrary()
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(ctypes, "WinDLL", fake.m_library, raising=False)
        keys = [button.m_get_key_code() for button in GameWarningConstants.BUTTONS]
        fake.m_taken = {keys[1]}
        listener = GlobalHotkeyListener(
            GameWarningButton.HOTKEY_MODIFIERS,
            {key: partial(int, key) for key in keys},
            GameWarningConstants.HOTKEY_THREAD_NAME,
            GameWarningConstants.HOTKEY_READY_TIMEOUT_S,
        )
        try:
            assert listener.m_start()
            assert listener.m_get_registered() == {keys[0], keys[2]}
            painter.m_set_hotkeys(frozenset({GameWarningAction.DISMISS}))
            first, second, _ = GameWarningConstants.BUTTONS
            assert painter.m_get_hotkey_label(first) == first.m_get_hotkey_label()
            assert painter.m_get_hotkey_label(second) == ""
        except Exception:
            raise
        finally:
            listener.m_stop()
            painter.m_close()

