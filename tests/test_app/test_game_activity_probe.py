"""GameActivityProbe decisions with every Windows call replaced; no window is opened."""

import ctypes
import os
import sys

import pytest

from src.app import GameActivityProbe, GameSessionState, RunningGameDetector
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
            assert GameActivityProbe().m_find_session() == 0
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
            ({"m_program": "obs64.exe"}, False),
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
            assert (GameActivityProbe().m_find_session() != 0) is is_game
        except Exception:
            raise
        finally:
            pass

    def test_own_window_is_never_a_game(self, desktop: FakeWindowsDesktop) -> None:
        """A full-screen window of this process is ignored."""
        try:
            desktop.m_window = desktop.WINDOW
            desktop.m_pid = os.getpid()
            assert GameActivityProbe().m_find_session() == 0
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
            assert probe.m_find_session() == 1
            desktop.m_window = 0
            assert probe.m_find_session() == 1
            desktop.m_alive = set()
            assert probe.m_find_session() == 0
        except Exception:
            raise
        finally:
            pass

    def test_another_full_screen_program_starts_a_session_once(
        self, desktop: FakeWindowsDesktop
    ) -> None:
        """A program wrongly taken for a game must not hide the game; Alt+Tab adds nothing."""
        try:
            detector = RunningGameDetector(GameActivityProbe().m_find_session)
            desktop.m_window = desktop.WINDOW
            desktop.m_alive = {100, 200}
            seen = []
            for process_id in (100, 100, 200, 100, 200):
                desktop.m_pid = process_id
                seen.append(detector.m_poll())
            started, running = GameSessionState.STARTED, GameSessionState.RUNNING
            assert seen == [started, running, started, running, running]
        except Exception:
            raise
        finally:
            pass

    def test_a_reused_process_id_is_not_the_ended_game(self, desktop: FakeWindowsDesktop) -> None:
        """Windows gives the number of an ended process to the next one."""
        try:
            probe = GameActivityProbe()
            desktop.m_window = desktop.WINDOW
            desktop.m_alive = {desktop.m_pid}
            desktop.m_started = {desktop.m_pid: 1000}
            assert probe.m_find_session() == 1
            desktop.m_window = 0
            desktop.m_started = {desktop.m_pid: 2000}
            assert probe.m_find_session() == 0
        except Exception:
            raise
        finally:
            pass

    def test_a_steam_game_that_goes_full_screen_is_the_same_game(
        self, desktop: FakeWindowsDesktop
    ) -> None:
        """Steam knows the game before its window fills the screen, and a little longer after."""
        try:
            probe = GameActivityProbe()
            desktop.m_steam_app = 570
            assert probe.m_find_session() == 1
            desktop.m_window, desktop.m_alive = desktop.WINDOW, {desktop.m_pid}
            assert probe.m_find_session() == 1
            desktop.m_window, desktop.m_alive = 0, set()
            assert probe.m_find_session() == 1
            desktop.m_steam_app = 0
            assert probe.m_find_session() == 0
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
            assert (GameActivityProbe().m_find_session() != 0) is is_game
        except Exception:
            raise
        finally:
            pass
