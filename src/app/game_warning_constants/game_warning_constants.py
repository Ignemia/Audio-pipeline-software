"""Texts, hotkeys and Windows constants of the game-start warning."""

from src.app.enums import GameWarningAction


class GameWarningConstants:
    """Texts, hotkeys and Windows constants of the game-start warning."""

    MESSAGE: str = (
        "You are running a GPU demanding AI denoise model, your game performance might take a hit."
    )
    TITLE: str = "ResonantAudio"
    # Ctrl+Shift+F-keys: Ctrl+Alt is AltGr, which types letters on many keyboards.
    HOTKEY_MODIFIERS: int = 0x4006
    BUTTONS: tuple[tuple[GameWarningAction, str, str, int], ...] = (
        (GameWarningAction.DISMISS, "Dismiss", "Ctrl+Shift+F9", 0x78),
        (GameWarningAction.NEVER_AGAIN, "Don't warn me again", "Ctrl+Shift+F10", 0x79),
        (
            GameWarningAction.SMALLER_MODEL,
            "Use a smaller model (restarts the app)",
            "Ctrl+Shift+F11",
            0x7A,
        ),
    )
    POLL_INTERVAL_S: float = 2.0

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
        {"vlc.exe", "mpv.exe", "mpc-hc64.exe", "mpc-be64.exe", "powerpnt.exe", "mstsc.exe"}
    )
