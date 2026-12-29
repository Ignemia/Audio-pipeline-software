"""Texts, hotkeys and Windows constants of the game-start warning."""

from src import AppMetadata
from src.app.enums import GameWarningAction
from src.app.game_warning_button import GameWarningButton


class GameWarningConstants:
    """Texts, hotkeys and Windows constants of the game-start warning."""

    MESSAGE: str = (
        "You are running a GPU demanding AI denoise model, your game performance might take a hit."
    )
    TITLE: str = AppMetadata.NAME
    HEADING: str = f"{AppMetadata.NAME}  \u00b7  AI Denoise"
    NOTE: str = "Switching restarts the app. Your microphone pauses for a few seconds."
    AUTO_DISMISS_S: float = 30.0
    BUTTONS: tuple[GameWarningButton, ...] = (
        GameWarningButton(GameWarningAction.DISMISS, "Dismiss", 9),
        GameWarningButton(GameWarningAction.SMALLER_MODEL, "Switch to a smaller model", 10),
        GameWarningButton(GameWarningAction.NEVER_AGAIN, "Don't show me this warning again", 11),
    )
    POLL_INTERVAL_S: float = 2.0
    WINDOW_THREAD_NAME: str = "game-warning-window"
    WINDOW_READY_TIMEOUT_S: float = 2.0
    HOTKEY_THREAD_NAME: str = "game-warning-hotkeys"
    HOTKEY_READY_TIMEOUT_S: float = 1.0
    TIMER_MS: int = 100  # how often the countdown is redrawn
    MARGIN_PX: int = 16  # distance from the top right corner of the screen

    NOTIFY_D3D_FULL_SCREEN: int = 3
    STEAM_KEY: str = "Software\\Valve\\Steam"
    STEAM_VALUE: str = "RunningAppID"
    STEAM_IGNORED_APPS: frozenset[int] = frozenset({431960})  # Wallpaper Engine
    IGNORED_WINDOW_CLASSES: frozenset[str] = frozenset(
        {
            "progman",
            "workerw",
            "shell_traywnd",
            "xamlexplorerhostislandwindow",
            "chrome_widgetwin_1",
            "mozillawindowclass",
        }
    )
    IGNORED_PROGRAMS: frozenset[str] = frozenset(
        {
            "vlc.exe",
            "mpv.exe",
            "mpc-hc64.exe",
            "mpc-be64.exe",
            "powerpnt.exe",
            "mstsc.exe",
            "obs64.exe",  # its full-screen projector
            "obs32.exe",
        }
    )
