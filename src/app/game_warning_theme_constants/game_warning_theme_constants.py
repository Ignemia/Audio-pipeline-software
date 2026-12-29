"""Layout, colours and fonts of the game-start warning."""

from src.app.enums import GameWarningAction


class GameWarningThemeConstants:
    """Colours come from sv-0-tokens.styl; sizes are for 96 dpi."""

    WIDTH: int = 440
    HEIGHT: int = 240
    HEADER: tuple[int, int, int, int] = (0, 0, WIDTH, 36)
    HEADER_LINE: tuple[int, int, int, int] = (0, 35, WIDTH, 1)
    DOT: tuple[int, int, int, int] = (16, 14, 8, 8)
    HEADING_BOX: tuple[int, int, int, int] = (32, 8, 392, 20)
    MESSAGE_BOX: tuple[int, int, int, int] = (13, 47, 414, 42)
    NOTE_BOX: tuple[int, int, int, int] = (13, 93, 414, 20)
    BUTTON_BOXES: dict[GameWarningAction, tuple[int, int, int, int]] = {
        GameWarningAction.DISMISS: (16, 122, 150, 46),
        GameWarningAction.SMALLER_MODEL: (174, 122, 250, 46),
        GameWarningAction.NEVER_AGAIN: (16, 176, 408, 46),
    }
    # Dismiss takes the whole line when no smaller model can be offered beside it.
    DISMISS_ALONE_BOX: tuple[int, int, int, int] = (16, 122, 408, 46)
    LABEL_TOP: int = 5
    HOTKEY_TOP: int = 25
    LABEL_ROW_HEIGHT: int = 20
    HOTKEY_ROW_HEIGHT: int = 16
    HEADING_SIZE: int = 12
    MESSAGE_SIZE: int = 14
    NOTE_SIZE: int = 12
    LABEL_SIZE: int = 14
    HOTKEY_SIZE: int = 11
    BASE_DPI: float = 96.0  # the screen scaling at which the sizes apply
    RADIUS: int = 14  # the design's two-line choices

    BACKGROUND: int = 0xFF252334
    HEADER_COLOR: int = 0xFF252334
    BORDER: int = 0xFF3A374E
    WARNING: int = 0xFFFFC6A5
    TEXT: int = 0xFFF7F5FF
    TEXT_MUTED: int = 0xFFB7B2CC
    TEXT_ON_COLOR: int = 0xFF221F31
    # Per button: fill, fill under the mouse, label, hotkey. The design's buttons have no outline.
    BUTTON_COLORS: dict[GameWarningAction, tuple[int, int, int, int]] = {
        GameWarningAction.DISMISS: (0xFF37344B, 0xFF403D56, TEXT, TEXT_MUTED),
        GameWarningAction.SMALLER_MODEL: (0xFFC3B8FF, 0xFFD5CEFF, TEXT_ON_COLOR, 0xFF403D56),
        GameWarningAction.NEVER_AGAIN: (0xFFFFADB8, 0xFFFFC6D9, TEXT_ON_COLOR, 0xFF403D56),
    }
    FONT_NAME: str = "Segoe UI"
    BOLD_FONT_NAME: str = "Segoe UI Semibold"
    # The window frame as 0x00BBGGRR: --border-strong.
    BORDER_COLOR: int = 0x006F5155
