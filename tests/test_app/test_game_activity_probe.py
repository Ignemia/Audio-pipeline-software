"""GameActivityProbe decisions with every Windows call replaced; no window is opened."""

import ctypes
import os
import sys

import pytest

from src.app import GameActivityProbe
from tests.support.fake_windows_desktop import FakeWindowsDesktop

CAPTIONED = 0x00C00000


class TestGameActivityProbe:
    """Which window counts as a game, and how a found game is followed."""

    @pytest.fixture(name="desktop")
    def m_fake_desktop(self, monkeypatch: pytest.MonkeyPatch) -> FakeWindowsDesktop:
        """Replace user32, shell32, the registry and process handles."""
        try:
            fake = FakeWindowsDesktop()
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(ctypes, "WinDLL", fake.m_library, raising=False)
            monkeypatch.setitem(sys.modules, "winreg", fake.m_registry())
            module = sys.modules[GameActivityProbe.__module__]
            monkeypatch.setattr(module, "ProcessHandle", fake.m_process)
            return fake
        except Exception:
            raise
        finally:
            pass

    def test_plain_desktop_is_no_game(self, desktop: FakeWindowsDesktop) -> None:
        """Nothing in front and no Steam."""
        try:
            assert desktop.m_window == 0
            assert not GameActivityProbe().m_check_for_game()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("changes", "is_game"),
        [
            ({}, True),
            ({"m_style": CAPTIONED}, False),
            ({"m_area": (0, 0, 2560, 1400)}, False),
            ({"m_class_name": "Chrome_WidgetWin_1"}, False),
            ({"m_program": "vlc.exe"}, False),
            ({"m_style": CAPTIONED, "m_is_exclusive": True}, True),
        ],
    )
    def test_which_front_window_is_a_game(
        self, desktop: FakeWindowsDesktop, changes: dict[str, object], is_game: bool
    ) -> None:
        """Borderless full screen or exclusive Direct3D count; other windows do not."""
        try:
            desktop.m_window = desktop.WINDOW
            for name, value in changes.items():
                setattr(desktop, name, value)
            assert GameActivityProbe().m_check_for_game() is is_game
        except Exception:
            raise
        finally:
            pass

    def test_own_window_is_never_a_game(self, desktop: FakeWindowsDesktop) -> None:
        """A full-screen window of this process is ignored."""
        try:
            desktop.m_window = desktop.WINDOW
            desktop.m_pid = os.getpid()
            assert not GameActivityProbe().m_check_for_game()
        except Exception:
            raise
        finally:
            pass

    def test_found_game_is_followed_until_it_ends(self, desktop: FakeWindowsDesktop) -> None:
        """Alt+Tab keeps the session; the end of the process ends it."""
        try:
            probe = GameActivityProbe()
            desktop.m_window = desktop.WINDOW
            desktop.m_alive = {desktop.m_pid}
            assert probe.m_check_for_game()
            desktop.m_window = 0
            assert probe.m_check_for_game()
            desktop.m_alive = set()
            assert not probe.m_check_for_game()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("app_id", "is_game"), [(None, False), (0, False), (431960, False), (570, True)]
    )
    def test_steam_record(
        self, desktop: FakeWindowsDesktop, app_id: int | None, is_game: bool
    ) -> None:
        """A windowed Steam game counts; Wallpaper Engine and no game do not."""
        try:
            desktop.m_steam_app = app_id
            assert GameActivityProbe().m_check_for_game() is is_game
        except Exception:
            raise
        finally:
            pass
